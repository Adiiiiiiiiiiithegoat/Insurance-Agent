from dotenv import load_dotenv
import os
import requests
import json
from rag.retriever import search
from agent.schema import empty_motor_schema, empty_life_schema, is_ready_for_quote, missing_fields
from agent.collector import (extract_schema_from_conversation, get_next_question,
                              detect_mid_question_intent, explain_insurance_term)
from pricing.engine import calculate_premium, format_quote, calculate_premium_range, format_range_quote
from pricing.life_engine import calculate_life_premium, format_life_quote

load_dotenv()

# ── Single source of truth for Groq config ───────────────────────────────────
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.1-8b-instant"


def groq_headers():
    return {
        "Authorization": f"Bearer {os.getenv('GROQ_API_KEY')}",
        "Content-Type": "application/json"
    }

# ── Helpers ───────────────────────────────────────────────────────────────────

def add_user_message(messages, text):
    messages.append({"role": "user", "content": text})


def add_assistant_message(messages, text):
    messages.append({"role": "assistant", "content": text})


def call_groq(messages, max_tokens=100, temperature=0):
    """Call Groq with full HTTP + content validation. Always returns a non-empty string or None."""
    try:
        response = requests.post(
            url=GROQ_URL,
            headers=groq_headers(),
            json={
                "model": GROQ_MODEL,
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": temperature
            },
            timeout=30
        )
        if response.status_code != 200:
            print(f"[Groq error] HTTP {response.status_code}: {response.text[:200]}")
            return None
        # Guard: response body might not be JSON on certain errors
        try:
            data = response.json()
        except (json.JSONDecodeError, ValueError):
            print(f"[Groq error] Response was not JSON: {response.text[:200]}")
            return None
        if "error" in data:
            print(f"[Groq error] {data['error']}")
            return None
        content = data["choices"][0]["message"]["content"]
        # Treat blank/whitespace-only content the same as None
        return content if content and content.strip() else None
    except requests.exceptions.Timeout:
        print("[Groq error] Request timed out")
        return None
    except requests.exceptions.RequestException as e:
        print(f"[Groq error] Network error: {e}")
        return None
    except (KeyError, IndexError) as e:
        print(f"[Groq error] Unexpected response shape: {e}")
        return None


def call_groq_json(messages, max_tokens=150, temperature=0, context=""):
    """
    Call Groq and parse the response as JSON.
    Returns parsed dict/list on success, or None on any failure.
    Handles markdown fences, leading text, and empty responses gracefully.
    """
    raw = call_groq(messages, max_tokens=max_tokens, temperature=temperature)
    if not raw:
        return None

    # Strip markdown fences if model wrapped the JSON
    cleaned = raw.strip()
    if "```" in cleaned:
        # Extract content between fences
        parts = cleaned.split("```")
        for part in parts:
            part = part.strip()
            if part.startswith("json"):
                part = part[4:].strip()
            if part.startswith("{") or part.startswith("["):
                cleaned = part
                break

    # If model prefixed the JSON with prose, find the first { or [
    if not cleaned.startswith("{") and not cleaned.startswith("["):
        brace = cleaned.find("{")
        bracket = cleaned.find("[")
        start = min(x for x in [brace, bracket] if x != -1) if any(x != -1 for x in [brace, bracket]) else -1
        if start != -1:
            cleaned = cleaned[start:]

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        if context:
            print(f"[{context}] JSON parse failed. Raw: {repr(raw[:200])}")
        return None


# ── Streaming ─────────────────────────────────────────────────────────────────

def stream_response(messages):
    try:
        response = requests.post(
            url=GROQ_URL,
            headers=groq_headers(),
            json={
                "model": GROQ_MODEL,
                "messages": messages,
                "max_tokens": 2000,
                "temperature": 0.3,
                "stream": True
            },
            stream=True,
            timeout=60
        )
        if response.status_code != 200:
            print(f"[Stream error] HTTP {response.status_code}: {response.text[:200]}")
            return None
    except requests.exceptions.RequestException as e:
        print(f"[Stream error] {e}")
        return None

    full_response = ""
    for chunk in response.iter_lines():
        if chunk:
            chunk_str = chunk.decode("utf-8")
            if chunk_str.startswith(":"):
                continue
            if chunk_str.startswith("data: "):
                chunk_str = chunk_str[6:]
                if chunk_str == "[DONE]":
                    break
                try:
                    data = json.loads(chunk_str)
                    delta = data["choices"][0]["delta"].get("content", "")
                    if delta:
                        print(delta, end="", flush=True)
                        full_response += delta
                except (json.JSONDecodeError, KeyError, IndexError):
                    pass

    print()
    return full_response if full_response.strip() else None

# ── RAG ───────────────────────────────────────────────────────────────────────

def get_rag_context(user_message):
    results = search(user_message, k=5)
    if not results:
        return None
    context = ""
    for i, result in enumerate(results):
        context += f"\n[Excerpt {i+1} - Page {result.metadata.get('page')}]\n"
        context += result.page_content + "\n"
    return context

# ── System Prompt ─────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are a helpful assistant that specializes in motor and life insurance.
You can answer general questions on any topic, but you are especially knowledgeable about insurance policies.
When policy excerpts are provided, base your insurance answers on those excerpts.
If unsure about an insurance detail, say so honestly.
Do not make up policy details not in the excerpts provided.
Keep responses clear and concise. Answer directly without unnecessary elaboration."""

# ── Intent Detection ──────────────────────────────────────────────────────────

def detect_intent(user_message):
    result = call_groq([{
        "role": "user",
        "content": f"""Classify this message into exactly one category:
- "quote": user explicitly wants a price quote calculated for themselves
- "update": user wants to change a specific value in their existing quote (e.g. "change my car value", "I actually smoke", "update my age", "update my health class")
- "whatif": user is asking a hypothetical question about how a change would affect their premium
- "policy": user wants information about insurance — explanations, coverage details, how things work
- "general": anything else

Message: {user_message}

Reply with only one word: quote, update, whatif, policy, or general"""
    }], max_tokens=10, temperature=0)

    if not result:
        return "policy"
    result = result.strip().lower()
    if "quote" in result:
        return "quote"
    elif "update" in result:
        return "update"
    elif "whatif" in result:
        return "whatif"
    elif "policy" in result:
        return "policy"
    else:
        return "general"


def detect_insurance_type(user_message):
    result = call_groq([{
        "role": "user",
        "content": f"""Does this message mention motor/car/vehicle insurance or life insurance?
Message: {user_message}
Reply with exactly one word: motor, life, or unclear"""
    }], max_tokens=5, temperature=0)

    if not result:
        return "unclear"
    result = result.strip().lower()
    if "motor" in result or "car" in result:
        return "motor"
    elif "life" in result:
        return "life"
    return "unclear"

# ── Quote Calculation ─────────────────────────────────────────────────────────

def calculate_and_present(schema, messages):
    """Run validation, calculate premium, present to user."""
    if schema.get("type") == "life":
        from pricing.life_engine import validate_life_inputs
        errors = validate_life_inputs(schema)
    else:
        from pricing.engine import validate_motor_inputs
        errors = validate_motor_inputs(schema)

    if errors:
        error_msg = "I noticed a few issues:\n"
        for e in errors:
            error_msg += f"• {e}\n"
        error_msg += "\nCould you double-check these?"
        return error_msg

    if schema.get("type") == "life":
        breakdown = calculate_life_premium(schema)
        quote_text = format_life_quote(breakdown)
        profile_summary = f"""
- Coverage: OMR {schema['coverage_amount']:,}
- Policy: {schema['policy_type']} {'(' + str(schema.get('term_years', '')) + ' years)' if schema.get('term_years') else '(lifetime)'}
- Age: {schema['age']}, Gender: {schema['gender']}
- Smoker: {'Yes' if schema['smoker'] else 'No'}
- Health: {schema['health_class']}
- Occupation: {schema['occupation_risk']}
- Riders: {schema['riders'] if schema['riders'] else 'None'}"""
    else:
        is_range = schema.get("claim_free_years") is None and schema.get("claim_free_years_min") is not None
        if is_range:
            worst, best = calculate_premium_range(schema)
            quote_text = format_range_quote(worst, best)
        else:
            breakdown = calculate_premium(schema)
            quote_text = format_quote(breakdown)
        profile_summary = f"""
- Car value: OMR {schema['car_value']}
- Coverage: {schema['coverage_type']}
- Driver age: {schema['driver_age']}, Experience: {schema['experience_years']} years
- Accidents: {schema['accidents_last_3_years']}
- Claim-free years: {schema.get('claim_free_years') or f"{schema.get('claim_free_years_min')}-{schema.get('claim_free_years_max')}"}
- Add-ons: {schema['addons'] if schema['addons'] else 'None'}"""

    present_prompt = f"""Present this insurance quote to the customer naturally and professionally.
Use OMR as currency. Format as a clean structured list.
After the quote mention they can:
- Ask "what if I change X" to see how changes affect the premium
- Say "change my X to Y" to update a specific value and get a new quote
- Ask any questions about the policy
Keep it concise.

Quote:
{quote_text}

Profile:{profile_summary}"""

    full_messages = [{"role": "system", "content": SYSTEM_PROMPT}] + [{"role": "user", "content": present_prompt}]
    print("AI: ", end="", flush=True)
    return stream_response(full_messages)

# ── Quote Flow ────────────────────────────────────────────────────────────────

def handle_quote_flow(user_message, messages, schema):
    missing = missing_fields(schema)
    if missing:
        current_field = missing[0]
        intent = detect_mid_question_intent(user_message, current_field)

        if intent == "B":
            explanation = explain_insurance_term(user_message, schema.get("type", "motor"))
            # Force re-ask of the SAME field, don't advance to next
            next_q = get_next_question(schema, messages, force_field=current_field)
            full_answer = f"{explanation}\n\n{next_q}"
            print("AI: ", end="", flush=True)
            print(full_answer)
            return full_answer, schema, True
    # ... rest of function unchanged

    updated_schema = extract_schema_from_conversation(messages, schema)
    schema.update(updated_schema)

    if is_ready_for_quote(schema):
        answer = calculate_and_present(schema, messages)
        return answer, schema, False
    else:
        next_q = get_next_question(schema, messages)
        print("AI: ", end="", flush=True)
        print(next_q)
        return next_q, schema, True

# ── Update Handler ────────────────────────────────────────────────────────────

# Valid field names for each insurance type — used to validate LLM output
MOTOR_FIELDS = {"car_value", "coverage_type", "driver_age", "experience_years",
                "accidents_last_3_years", "claim_free_years", "addons"}
LIFE_FIELDS = {"coverage_amount", "policy_type", "term_years", "age", "gender",
               "smoker", "health_class", "occupation_risk", "riders"}

# Human-readable aliases the user might say → actual field names
FIELD_ALIASES = {
    # life
    "health": "health_class",
    "health status": "health_class",
    "health class": "health_class",
    "health condition": "health_class",
    "smoke": "smoker",
    "smoking": "smoker",
    "smoking status": "smoker",
    "coverage": "coverage_amount",
    "policy": "policy_type",
    "term": "term_years",
    "occupation": "occupation_risk",
    "job": "occupation_risk",
    "risk": "occupation_risk",
    # motor
    "car": "car_value",
    "car price": "car_value",
    "vehicle value": "car_value",
    "age": "driver_age",
    "driver age": "driver_age",
    "experience": "experience_years",
    "accidents": "accidents_last_3_years",
    "accident": "accidents_last_3_years",
    "claim free": "claim_free_years",
    "claim-free": "claim_free_years",
    "ncd": "claim_free_years",
}

# Valid values for enum fields
FIELD_VALUE_ALIASES = {
    "coverage_type": {
        "comp": "comprehensive", "full": "comprehensive",
        "third": "third_party", "tpl": "third_party", "third party": "third_party",
    },
    "health_class": {
        "excellent": "excellent", "great": "excellent", "perfect": "excellent",
        "good": "good", "fine": "good", "okay": "good",
        "average": "average", "normal": "average", "ok": "average",
        "below average": "below_average", "poor": "below_average", "bad": "below_average",
        "below_average": "below_average",
    },
    "policy_type": {
        "whole": "whole_life", "whole life": "whole_life",
        "universal": "universal_life", "universal life": "universal_life",
        "term": "term",
    },
    "occupation_risk": {
        "low": "low_risk", "low risk": "low_risk",
        "medium": "medium_risk", "medium risk": "medium_risk", "mid": "medium_risk",
        "high": "high_risk", "high risk": "high_risk",
    },
}


def _parse_update_from_message(user_message, schema):
    """
    Try to extract (field, value) from the user message without calling the LLM.
    Returns (field, value) or (None, None).
    """
    msg_lower = user_message.lower().strip()
    insurance_type = schema.get("type", "motor")
    valid_fields = LIFE_FIELDS if insurance_type == "life" else MOTOR_FIELDS

    # Resolve field alias
    detected_field = None
    for alias, canonical in FIELD_ALIASES.items():
        if alias in msg_lower and canonical in valid_fields:
            detected_field = canonical
            break

    # Also check if a canonical field name itself is in the message
    if not detected_field:
        for field in valid_fields:
            if field.replace("_", " ") in msg_lower or field in msg_lower:
                detected_field = field
                break

    if not detected_field:
        return None, None

    # Try to extract value from message for enum fields
    # Sort by alias length descending so "below average" matches before "average"
    if detected_field in FIELD_VALUE_ALIASES:
        for alias, canonical_val in sorted(FIELD_VALUE_ALIASES[detected_field].items(), key=lambda x: -len(x[0])):
            if alias in msg_lower:
                return detected_field, canonical_val

    # For smoker (boolean)
    if detected_field == "smoker":
        if any(w in msg_lower for w in ["yes", "true", "i smoke", "smoker", "do smoke"]):
            return detected_field, True
        if any(w in msg_lower for w in ["no", "false", "non-smoker", "don't smoke", "not smoke"]):
            return detected_field, False

    # For numeric fields — extract first number found
    if detected_field in {"car_value", "coverage_amount", "driver_age", "age",
                          "experience_years", "accidents_last_3_years", "claim_free_years",
                          "term_years"}:
        import re
        nums = re.findall(r'\d+(?:,\d+)*(?:\.\d+)?', user_message.replace(",", ""))
        if nums:
            try:
                val = int(float(nums[0]))
                return detected_field, val
            except ValueError:
                pass

    # Field identified but value unclear — return field only so LLM can handle value
    return detected_field, None


def handle_update(user_message, messages, schema):
    """User wants to change a specific field in existing quote."""
    if not schema:
        return None

    # Step 1: Try fast local parse first (no LLM needed)
    field, value = _parse_update_from_message(user_message, schema)

    # Step 2: If local parse got both field and value, apply directly
    if field and value is not None:
        schema[field] = value
        print("AI: ", end="", flush=True)
        return calculate_and_present(schema, messages)

    # Step 3: Fall back to LLM — but with a much tighter, safer prompt
    insurance_type = schema.get("type", "motor")
    valid_fields = sorted(LIFE_FIELDS if insurance_type == "life" else MOTOR_FIELDS)

    prompt = f"""Extract the field and new value from this insurance update request.

Schema type: {insurance_type}
Valid fields: {valid_fields}
Current values: {json.dumps({k: v for k, v in schema.items() if k != 'type'}, indent=2)}
User said: "{user_message}"

You MUST respond with ONLY a raw JSON object. No explanation, no markdown, no backticks.
Example responses:
{{"field": "health_class", "value": "below_average"}}
{{"field": "car_value", "value": 12000}}
{{"field": "smoker", "value": true}}
{{"field": null, "value": null}}

health_class valid values: excellent, good, average, below_average
coverage_type valid values: comprehensive, third_party
policy_type valid values: term, whole_life, universal_life
occupation_risk valid values: low_risk, medium_risk, high_risk

JSON only:"""

    change = call_groq_json(
        [{"role": "user", "content": prompt}],
        max_tokens=60,
        temperature=0,
        context="handle_update"
    )

    if not change:
        # Step 4: If LLM also failed but we at least know the field, ask user for value
        if field:
            ask = f"What would you like to change your {field.replace('_', ' ')} to?"
            print("AI: ", end="", flush=True)
            print(ask)
            return ask
        return None

    detected_field = change.get("field")
    detected_value = change.get("value")

    if not detected_field:
        return None

    # Normalise value through aliases if it's a string enum
    if isinstance(detected_value, str) and detected_field in FIELD_VALUE_ALIASES:
        normalised = FIELD_VALUE_ALIASES[detected_field].get(detected_value.lower().strip())
        if normalised:
            detected_value = normalised

    if detected_value is None:
        ask = f"What would you like to change your {detected_field.replace('_', ' ')} to?"
        print("AI: ", end="", flush=True)
        print(ask)
        return ask

    schema[detected_field] = detected_value
    print("AI: ", end="", flush=True)
    return calculate_and_present(schema, messages)

# ── What-If Handler ───────────────────────────────────────────────────────────

def handle_whatif(user_message, messages, schema):
    """Handle hypothetical what-if questions."""
    if not schema or not is_ready_for_quote(schema):
        return None

    insurance_type = schema.get("type", "motor")
    valid_fields = sorted(LIFE_FIELDS if insurance_type == "life" else MOTOR_FIELDS)

    prompt = f"""Extract the hypothetical field change from this what-if question.

Schema type: {insurance_type}
Valid fields: {valid_fields}
User asked: "{user_message}"

You MUST respond with ONLY a raw JSON object. No explanation, no markdown, no backticks.
Example responses:
{{"field": "health_class", "value": "below_average"}}
{{"field": "smoker", "value": true}}
{{"field": "car_value", "value": 15000}}
{{"field": null, "value": null}}

health_class valid values: excellent, good, average, below_average
coverage_type valid values: comprehensive, third_party
occupation_risk valid values: low_risk, medium_risk, high_risk

JSON only:"""

    change = call_groq_json(
        [{"role": "user", "content": prompt}],
        max_tokens=60,
        temperature=0,
        context="handle_whatif"
    )

    if not change or not change.get("field"):
        return None

    detected_field = change["field"]
    detected_value = change.get("value")

    # Normalise enum values
    if isinstance(detected_value, str) and detected_field in FIELD_VALUE_ALIASES:
        normalised = FIELD_VALUE_ALIASES[detected_field].get(detected_value.lower().strip())
        if normalised:
            detected_value = normalised

    if detected_value is None:
        return None

    hypothetical = schema.copy()
    hypothetical[detected_field] = detected_value

    try:
        if schema.get("type") == "life":
            original = calculate_life_premium(schema)
            new = calculate_life_premium(hypothetical)
        else:
            orig_schema = schema.copy()
            orig_schema["claim_free_years"] = orig_schema.get("claim_free_years") or 0
            hyp_schema = hypothetical.copy()
            hyp_schema["claim_free_years"] = hyp_schema.get("claim_free_years") or 0
            original = calculate_premium(orig_schema)
            new = calculate_premium(hyp_schema)

        orig_total = original["final_premium"]
        new_total = new["final_premium"]
        difference = round(new_total - orig_total, 2)
        direction = "more" if difference > 0 else "less"
        abs_diff = abs(difference)

        whatif_prompt = f"""The user asked: "{user_message}"

If {detected_field} changed to {detected_value}:
- Original premium: OMR {orig_total}
- New premium: OMR {new_total}
- Difference: OMR {abs_diff} {direction}

Explain this briefly and naturally in 2-3 sentences.
Tell them the new premium and the difference clearly.
Mention they can say "update my {detected_field.replace('_', ' ')}" if they want to apply this change."""

        full_messages = [{"role": "system", "content": SYSTEM_PROMPT}] + [{"role": "user", "content": whatif_prompt}]
        print("AI: ", end="", flush=True)
        return stream_response(full_messages)

    except Exception as e:
        print(f"[handle_whatif] Calculation error: {e}")
        return None

# ── Main Chat ─────────────────────────────────────────────────────────────────

def chat(user_message, messages, schema, in_quote_mode):
    # Stay in quote collection mode
    if in_quote_mode:
        return handle_quote_flow(user_message, messages, schema)

    intent = detect_intent(user_message)

    # Update existing quote
    if intent == "update" and schema:
        answer = handle_update(user_message, messages, schema)
        if answer:
            return answer, schema, False
        fallback = "I couldn't work out what to update. Try phrasing it like: \"change my health class to below average\"."
        print("AI: ", end="", flush=True)
        print(fallback)
        return fallback, schema, False

    # What-if question
    if intent == "whatif" and schema:
        answer = handle_whatif(user_message, messages, schema)
        if answer:
            return answer, schema, False
        fallback = "I couldn't understand the hypothetical. Try something like: \"what if I had 2 accidents?\"."
        print("AI: ", end="", flush=True)
        print(fallback)
        return fallback, schema, False

    # New quote
    if intent == "quote":
        insurance_type = detect_insurance_type(user_message)

        if insurance_type == "unclear":
            clarify = "Sure! Would you like a quote for motor insurance (car) or life insurance?"
            print("AI: ", end="", flush=True)
            print(clarify)
            return clarify, schema, True

        elif insurance_type == "life":
            new_schema = empty_life_schema()
            if schema.get("driver_age"):
                new_schema["age"] = schema["driver_age"]
            if schema.get("age"):
                new_schema["age"] = schema["age"]
            schema = new_schema
            return handle_quote_flow(user_message, messages, schema)

        else:
            new_schema = empty_motor_schema()
            if schema.get("age"):
                new_schema["driver_age"] = schema["age"]
            if schema.get("driver_age"):
                new_schema["driver_age"] = schema["driver_age"]
            schema = new_schema
            return handle_quote_flow(user_message, messages, schema)

    # Policy question — RAG only, no general fallback bleed-through
    if intent == "policy":
        context = get_rag_context(user_message)
        if context:
            enriched = f"""The user asked: {user_message}

Relevant policy excerpts:
{context}

Answer accurately based on excerpts. If not relevant, answer normally."""
            full_messages = [{"role": "system", "content": SYSTEM_PROMPT}] + messages[:-1] + [{"role": "user", "content": enriched}]
            print("AI: ", end="", flush=True)
            return stream_response(full_messages), schema, False

    # General fallback (also catches policy with no RAG context)
    full_messages = [{"role": "system", "content": SYSTEM_PROMPT}] + messages
    print("AI: ", end="", flush=True)
    return stream_response(full_messages), schema, False

# ── Entry Point ───────────────────────────────────────────────────────────────

messages = []
schema = {}
in_quote_mode = False

print("=== Insurance Assistant ===")
print("I can help with motor or life insurance quotes, and answer policy questions!")
print("Type 'new quote' to start fresh, or 'quit' to exit\n")

while True:
    user_input = input("You: ")

    if user_input.lower() == "quit":
        print("Goodbye!")
        break

    if user_input.lower() in ["new quote", "start over", "reset", "start again"]:
        schema = {}
        in_quote_mode = False
        messages = []
        print("AI: Sure! Let's start fresh. Would you like a motor insurance quote or a life insurance quote?\n")
        continue

    # ── Motor shortcut — user first, assistant second ─────────────────────────
    if user_input.lower() in ["motor", "motor insurance", "car", "car insurance"]:
        if not schema or schema.get("type") != "motor":
            old_schema = schema
            schema = empty_motor_schema()
            if old_schema.get("age"):
                schema["driver_age"] = old_schema["age"]
            if old_schema.get("driver_age"):
                schema["driver_age"] = old_schema["driver_age"]
        in_quote_mode = True
        add_user_message(messages, user_input)
        next_q = get_next_question(schema, messages)
        print(f"AI: Great! {next_q}\n")
        add_assistant_message(messages, next_q)
        continue

    # ── Life shortcut — user first, assistant second ──────────────────────────
    if user_input.lower() in ["life", "life insurance"]:
        if not schema or schema.get("type") != "life":
            old_schema = schema
            new_schema = empty_life_schema()
            if old_schema.get("driver_age"):
                new_schema["age"] = old_schema["driver_age"]
            if old_schema.get("age"):
                new_schema["age"] = old_schema["age"]
            schema = new_schema
        in_quote_mode = True
        add_user_message(messages, user_input)
        next_q = get_next_question(schema, messages)
        print(f"AI: Great! {next_q}\n")
        add_assistant_message(messages, next_q)
        continue

    add_user_message(messages, user_input)

    try:
        result = chat(user_input, messages, schema, in_quote_mode)
        answer, schema, in_quote_mode = result

        if answer:
            add_assistant_message(messages, answer)
            print()
        else:
            print("Something went wrong, please try again.")
            messages.pop()

    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"\nError: {str(e)}\n")
        if messages:
            messages.pop()
