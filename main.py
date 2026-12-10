import contextvars
import json
import re
from rag.retriever import search
from llm import ask as call_groq, ask_json, LANG
from agent.schema import (empty_motor_schema, empty_life_schema, empty_schema, is_ready_for_quote,
                          missing_fields, coerce)
from agent.collector import (extract_schema_from_conversation, get_next_question,
                              detect_mid_question_intent, explain_insurance_term, quick_answer,
                              option, options_for, ar_label, ar_value, answer_problem, clear_bad_answers)
from pricing.engine import calculate_premium, format_quote, calculate_premium_range, format_range_quote
from pricing.life_engine import calculate_life_premium, format_life_quote
from pricing import generic
from utils.logger import log_quote


def call_groq_json(messages, max_tokens=150, temperature=0, context=""):
    return ask_json(messages, max_tokens=max_tokens, context=context)


def respond(messages):
    """Customer-facing answer, in the user's language."""
    return call_groq(messages, max_tokens=500, temperature=0.3, reply=True)

# ── RAG ───────────────────────────────────────────────────────────────────────

def get_rag_context(user_message):
    query = user_message
    if LANG.get() == "ar":  # the policy documents are in English; keyword search needs English words
        query = call_groq([{"role": "user", "content": "Translate this insurance question into English. "
                            f"Write only the translation.\n\n{user_message}"}], max_tokens=80) or user_message
    results = search(query, k=5)
    if not results:
        return None
    return "".join(f"\n[Excerpt {i + 1} - {r['source']}, page {r['page'] + 1}]\n{r['text']}\n"
                   for i, r in enumerate(results))

# ── System Prompt ─────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are a helpful assistant that specializes in motor, life, home, health and travel insurance in Oman.
You can answer general questions on any topic, but you are especially knowledgeable about insurance policies.
When policy excerpts are provided, base your insurance answers on those excerpts.
If unsure about an insurance detail, say so honestly.
Do not make up policy details not in the excerpts provided.
Keep responses clear and concise: under 150 words, plain text, no headings. Answer directly."""

# ── Intent Detection ──────────────────────────────────────────────────────────

def detect_intent(user_message):
    low = user_message.strip().lower()
    if re.match(r"(what if|ماذا لو)\b", low):  # unambiguous phrasings skip the model call
        return "whatif"
    if re.match(r"((change|update|set) (my|the) |(غيّر|غير|عدّل|عدل) )", low):
        return "update"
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
    types = ["motor", "life"] + generic.products()
    result = call_groq([{
        "role": "user",
        "content": f"""Which kind of insurance does this message (English or Arabic) ask about?
motor = car/vehicle, life = life cover, home = house/apartment/contents, health = medical, travel = trips abroad.
Message: {user_message}
Reply with exactly one word: {", ".join(types)}, or unclear"""
    }], max_tokens=5, temperature=0)

    if not result:
        return "unclear"
    result = result.strip().lower()
    if "car" in result:
        return "motor"
    return next((t for t in types if t in result), "unclear")

# ── Quote Calculation ─────────────────────────────────────────────────────────

def calculate_and_present(schema, messages):
    """Run validation, calculate premium, present to user."""
    if schema.get("type") in generic.products():
        errors = generic.validate(schema)
    elif schema.get("type") == "life":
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

    if schema.get("type") in generic.products():
        breakdown = generic.calculate(schema)
        quote_text = generic.format_quote(breakdown)
        log_quote(schema, breakdown["final_premium"])
        profile_summary = "".join(
            f"\n- {f.replace('_', ' ').capitalize()}: "
            f"{({True: 'yes', False: 'no'}[schema[f]] if isinstance(schema[f], bool) else schema[f])}"
            for f in generic.fields(schema["type"]))
        profile_summary += f"\n- Add-ons: {', '.join(schema['addons']).replace('_', ' ') or 'None'}"
    elif schema.get("type") == "life":
        breakdown = calculate_life_premium(schema)
        log_quote(schema, breakdown["final_premium"])
        quote_text = format_life_quote(breakdown)
        profile_summary = f"""
- Coverage: OMR {schema['coverage_amount']:,}
- Policy: {schema['policy_type']} {'(' + str(schema.get('term_years', '')) + ' years)' if schema.get('term_years') else '(lifetime)'}
- Age: {schema['age']}
- Gender: {schema['gender']}
- Smoker: {'yes' if schema['smoker'] else 'no'}
- Health: {schema['health_class'].replace('_', ' ')}
- Occupation: {schema['occupation_risk'].replace('_', ' ')}
- Riders: {', '.join(schema['riders']).replace('_', ' ') or 'None'}"""
    else:
        is_range = schema.get("claim_free_years") is None and schema.get("claim_free_years_min") is not None
        if is_range:
            worst, best = calculate_premium_range(schema)
            quote_text = format_range_quote(worst, best)
            log_quote(schema, best["final_premium"], worst["final_premium"])
        else:
            breakdown = calculate_premium(schema)
            quote_text = format_quote(breakdown)
            log_quote(schema, breakdown["final_premium"])
        profile_summary = f"""
- Car value: OMR {schema['car_value']:,}
- Coverage: {schema['coverage_type'].replace('_', ' ')}
- Driver age: {schema['driver_age']}
- Experience: {schema['experience_years']} years
- Accidents: {schema['accidents_last_3_years']}
- Claim-free years: {schema.get('claim_free_years') or f"{schema.get('claim_free_years_min')}-{schema.get('claim_free_years_max')}"}
- Add-ons: {', '.join(schema['addons']).replace('_', ' ') or 'None'}"""

    # The quote is shown exactly as the pricing engine produced it: no model rewording of money figures.
    LAST_QUOTE.set(quote_card(schema["type"], quote_text, profile_summary))
    if LANG.get() == "ar":
        return (f"إليك عرض السعر بناءً على بياناتك:{profile_summary}\n\n{quote_text}\n\n"
                "يمكنك أن تسأل «ماذا لو غيّرت ...؟» لمعرفة أثر أي تغيير، أو تقول «غيّر ... إلى ...» لتحديث العرض، "
                "أو تسأل أي سؤال عن الوثيقة.")
    return (f"Here's your quote, based on:{profile_summary}\n\n{quote_text}\n\n"
            "You can ask \"what if I change X?\" to see how a change affects the price, say \"change my X to Y\" "
            "to update the quote, or ask anything about the policy.")

def quote_card(insurance_type, quote_text, profile):
    """The same quote as data, for the web chat's quote card."""
    card = {"type": insurance_type, "title": "", "total": None, "monthly": None, "rows": [], "details": []}
    for line in quote_text.splitlines():
        if line.startswith("==="):
            card["title"] = line.strip("= ").title()
        elif ":" in line:
            label, value = (x.strip() for x in line.rsplit(":", 1))
            if label.startswith(("TOTAL", "ESTIMATED")):
                card["total"] = value
            elif label.startswith("MONTHLY"):
                card["monthly"] = value
            else:
                name, _, val = label.replace("_", " ").partition(" = ")  # generic factor lines: "destination = europe"
                words = name.split()  # sentence case, keeping acronyms like VAT
                name = " ".join(w if w.isupper() and len(w) > 1 else w.lower() for w in words)
                name = name[:1].upper() + name[1:]
                card["rows"].append([f"{name}: {val}" if val else name, value.replace("x", "×", 1) if value.startswith("x") else value])
    card["details"] = [[x.strip() for x in line[2:].split(":", 1)] for line in profile.strip().splitlines()
                       if line.startswith("- ") and ":" in line]
    if LANG.get() == "ar":
        card["rows"] = [[ar_label(label), value] for label, value in card["rows"]]
        card["details"] = [[ar_label(label), ar_value(value)] for label, value in card["details"]]
    return card


# ── Quote Flow ────────────────────────────────────────────────────────────────

def handle_quote_flow(user_message, messages, schema):
    if not schema.get("type"):  # we asked "which insurance?" and this is the answer
        insurance_type = detect_insurance_type(user_message)
        if insurance_type == "unclear":
            return CLARIFY_TYPE, schema, True
        schema = start_quote(insurance_type, schema)  # then read any details they already gave

    missing = missing_fields(schema)
    current_field = schema.get("_current") if schema.get("_current") in missing else (missing or [None])[0]
    if missing:
        intent = detect_mid_question_intent(user_message, current_field)

        if intent == "B":
            explanation = explain_insurance_term(user_message, schema.get("type", "motor"))
            # Force re-ask of the SAME field, don't advance to next
            next_q = get_next_question(schema, messages, force_field=current_field)
            full_answer = f"{explanation}\n\n{next_q}"
            return full_answer, schema, True

    before = {k: v for k, v in schema.items() if not k.startswith("_")}
    plain = quick_answer(schema, current_field, user_message) if missing else None
    schema.update(plain or extract_schema_from_conversation(messages, schema))
    coerce(schema)

    bad = clear_bad_answers(schema)  # impossible values ("-5", a 17-year-old driver) are asked again right away
    if bad:
        problem, label = bad
        return f"{problem} {get_next_question(schema, messages, force_field=label)}", schema, True

    understood_nothing = before == {k: v for k, v in schema.items() if not k.startswith("_")}
    if missing and schema.get("_asked_fields") and understood_nothing:  # ask the same thing again
        again = get_next_question(schema, messages, force_field=current_field)
        sorry = "عذراً، لم أفهم ذلك. " if LANG.get() == "ar" else "Sorry, I didn't catch that. "
        return sorry + again, schema, True

    if is_ready_for_quote(schema):
        answer = calculate_and_present(schema, messages)
        return answer, schema, False
    else:
        next_q = get_next_question(schema, messages)
        return next_q, schema, True

# ── Update Handler ────────────────────────────────────────────────────────────

# Valid field names for each insurance type — used to validate LLM output
MOTOR_FIELDS = {"car_value", "coverage_type", "driver_age", "experience_years",
                "accidents_last_3_years", "claim_free_years", "addons"}
LIFE_FIELDS = {"coverage_amount", "policy_type", "term_years", "age", "gender",
               "smoker", "health_class", "occupation_risk", "riders"}

def valid_fields_for(schema):
    t = schema.get("type", "motor")
    if t in generic.products():
        return set(generic.fields(t)) | {"addons"}
    return LIFE_FIELDS if t == "life" else MOTOR_FIELDS


def enum_hints(schema):
    """Valid values for choice fields, for the LLM prompt."""
    t = schema.get("type", "motor")
    if t in generic.products():
        return "\n".join(f"{f} valid values: {', '.join(s['options'])}"
                         for f, s in generic.fields(t).items() if s["type"] == "choice")
    return """health_class valid values: excellent, good, average, below_average
coverage_type valid values: comprehensive, third_party
policy_type valid values: term, whole_life, universal_life
occupation_risk valid values: low_risk, medium_risk, high_risk"""


def price(schema):
    """Final premium for any insurance type (range quotes priced at the low claim-free end)."""
    if schema.get("type") in generic.products():
        return generic.calculate(schema)["final_premium"]
    if schema.get("type") == "life":
        return calculate_life_premium(schema)["final_premium"]
    s = dict(schema, claim_free_years=schema.get("claim_free_years") or schema.get("claim_free_years_min") or 0)
    return calculate_premium(s)["final_premium"]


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
    valid_fields = valid_fields_for(schema)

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
    numeric = {"car_value", "coverage_amount", "driver_age", "age", "experience_years",
               "accidents_last_3_years", "claim_free_years", "term_years"}
    if schema.get("type") in generic.products():
        numeric |= {f for f, s in generic.fields(schema["type"]).items() if s["type"] == "int"}
    if detected_field in numeric:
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
        return apply_update(schema, field, value, messages)

    # Step 3: Fall back to LLM — but with a much tighter, safer prompt
    insurance_type = schema.get("type", "motor")
    valid_fields = sorted(valid_fields_for(schema))

    prompt = f"""Extract the field and new value from this insurance update request (English or Arabic).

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

{enum_hints(schema)}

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
            return ask
        return None

    detected_field = change.get("field")
    detected_value = change.get("value")

    if detected_field not in valid_fields_for(schema):
        return None

    # Normalise value through aliases if it's a string enum
    if isinstance(detected_value, str) and detected_field in FIELD_VALUE_ALIASES:
        normalised = FIELD_VALUE_ALIASES[detected_field].get(detected_value.lower().strip())
        if normalised:
            detected_value = normalised

    if detected_value is None:
        ask = f"What would you like to change your {detected_field.replace('_', ' ')} to?"
        return ask

    return apply_update(schema, detected_field, detected_value, messages)


def apply_update(schema, field, value, messages):
    """Change one answer and re-quote, unless the new value can't be used."""
    old = dict(schema)
    schema[field] = value
    coerce(schema)
    problem = answer_problem(schema, field)
    if problem:
        schema.clear()
        schema.update(old)
        unchanged = " لم يتغير عرض السعر." if LANG.get() == "ar" else " Your quote hasn't changed."
        return problem + unchanged
    return calculate_and_present(schema, messages)

# ── What-If Handler ───────────────────────────────────────────────────────────

def handle_whatif(user_message, messages, schema):
    """Handle hypothetical what-if questions."""
    if not schema or not is_ready_for_quote(schema):
        return None

    insurance_type = schema.get("type", "motor")
    valid_fields = sorted(valid_fields_for(schema))

    prompt = f"""Extract the hypothetical field change from this what-if question (English or Arabic).

Schema type: {insurance_type}
Valid fields: {valid_fields}
User asked: "{user_message}"

You MUST respond with ONLY a raw JSON object. No explanation, no markdown, no backticks.
Example responses:
{{"field": "health_class", "value": "below_average"}}
{{"field": "smoker", "value": true}}
{{"field": "car_value", "value": 15000}}
{{"field": null, "value": null}}

{enum_hints(schema)}

JSON only:"""

    change = call_groq_json(
        [{"role": "user", "content": prompt}],
        max_tokens=60,
        temperature=0,
        context="handle_whatif"
    )

    if not change or change.get("field") not in valid_fields_for(schema):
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

    hypothetical = coerce(dict(schema, **{detected_field: detected_value}))

    try:
        orig_total = price(schema)
        new_total = price(hypothetical)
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
        return respond(full_messages) or (
            f"If your {detected_field.replace('_', ' ')} were {detected_value}, your premium would be "
            f"OMR {new_total} instead of OMR {orig_total} (OMR {abs_diff} {direction}).")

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
        return fallback, schema, False

    # What-if question
    if intent == "whatif" and schema:
        answer = handle_whatif(user_message, messages, schema)
        if answer:
            return answer, schema, False
        fallback = "I couldn't understand the hypothetical. Try something like: \"what if I had 2 accidents?\"."
        return fallback, schema, False

    # New quote
    if intent == "quote":
        insurance_type = detect_insurance_type(user_message)

        if insurance_type == "unclear":
            return CLARIFY_TYPE, {}, True
        return handle_quote_flow(user_message, messages, start_quote(insurance_type, schema))

    # Policy question — RAG only, no general fallback bleed-through
    if intent == "policy":
        context = get_rag_context(user_message)
        if context:
            enriched = f"""The user asked: {user_message}

Relevant policy excerpts:
{context}

Answer accurately based on excerpts. If not relevant, answer normally."""
            full_messages = [{"role": "system", "content": SYSTEM_PROMPT}] + messages[:-1] + [{"role": "user", "content": enriched}]
            return respond(full_messages), schema, False

    # General fallback (also catches policy with no RAG context)
    full_messages = [{"role": "system", "content": SYSTEM_PROMPT}] + messages
    return respond(full_messages), schema, False

# ── Session handling (shared by the CLI and the API) ──────────────────────────

CLARIFY_TYPE = "Sure! Which insurance would you like a quote for: motor, life, home, health, or travel?"

# Typing just the insurance name (English or Arabic) jumps straight into a quote
SHORTCUTS = {
    "motor": "motor", "motor insurance": "motor", "car": "car", "car insurance": "motor",
    "life": "life", "life insurance": "life", "home": "home", "home insurance": "home",
    "health": "health", "health insurance": "health", "medical insurance": "health",
    "travel": "travel", "travel insurance": "travel",
    "تأمين سيارة": "motor", "تأمين السيارة": "motor", "سيارة": "motor", "تأمين المركبات": "motor",
    "تأمين على الحياة": "life", "تأمين الحياة": "life", "حياة": "life",
    "تأمين المنزل": "home", "تأمين منزل": "home", "منزل": "home",
    "تأمين صحي": "health", "التأمين الصحي": "health", "صحي": "health",
    "تأمين سفر": "travel", "تأمين السفر": "travel", "سفر": "travel",
}
SHORTCUTS["car"] = "motor"
RESET_WORDS = {"new quote", "start over", "reset", "start again", "عرض جديد", "ابدأ من جديد"}
ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٫٬", "01234567890123456789.,")


def start_quote(insurance_type, old_schema):
    """Fresh schema for a new quote, carrying the person's age across products."""
    schema = empty_schema(insurance_type)
    age = old_schema.get("age") or old_schema.get("driver_age")
    if age:
        for f in ("age", "driver_age"):
            if f in schema:
                schema[f] = age
    return schema


LAST_QUOTE = contextvars.ContextVar("last_quote", default=None)  # set when a turn produces a quote
PRODUCTS = ["motor", "life", *generic.products()]


def ui_hints(state):
    """Quick replies and progress for the web chat, after a turn."""
    schema = state["schema"]
    if state["in_quote_mode"] and not schema.get("type"):
        return {"options": [option(p) for p in PRODUCTS], "progress": None}
    if state["in_quote_mode"] and schema.get("type"):
        missing = missing_fields(schema)
        total = max(schema.get("_total") or len(missing), len(missing), 1)
        return {"options": options_for(schema),
                "progress": {"type": schema["type"], "step": total - len(missing) + 1, "total": total}}
    return {"options": [], "progress": None}


def new_session():
    return {"messages": [], "schema": {}, "in_quote_mode": False, "lang": "en"}


def handle_turn(state, user_input, lang=None):
    """One user message in, one assistant reply out. Mutates state.
    lang: the UI language when the answer was a tapped option; otherwise read from the text."""
    LAST_QUOTE.set(None)
    user_input = user_input.strip().translate(ARABIC_DIGITS)
    if lang in ("en", "ar"):
        state["lang"] = lang
    elif re.search("[؀-ۿ]", user_input):
        state["lang"] = "ar"
    elif re.search("[A-Za-z]", user_input):
        state["lang"] = "en"
    # digits only ("35"): keep the language of the conversation
    state.setdefault("lang", "en")
    LANG.set(state["lang"])
    key = user_input.lower().rstrip("!.؟?")

    if key in RESET_WORDS:
        state.update(new_session(), lang=state["lang"])
        if state["lang"] == "ar":
            return "حسناً، لنبدأ من جديد. أي تأمين تريد عرض سعر له: سيارة، حياة، منزل، صحي، أم سفر؟"
        return "Sure! Let's start fresh. " + CLARIFY_TYPE.replace("Sure! ", "")

    messages = state["messages"]
    if key in SHORTCUTS:
        if state["schema"].get("type") != SHORTCUTS[key]:
            state["schema"] = start_quote(SHORTCUTS[key], state["schema"])
        state["in_quote_mode"] = True
        messages.append({"role": "user", "content": user_input})
        answer = get_next_question(state["schema"], messages)
        messages.append({"role": "assistant", "content": answer})
        return answer

    messages.append({"role": "user", "content": user_input})
    try:
        answer, state["schema"], state["in_quote_mode"] = chat(
            user_input, messages, state["schema"], state["in_quote_mode"])
    except Exception:
        import traceback
        traceback.print_exc()
        answer = None
    if not answer:
        messages.pop()
        if state["lang"] == "ar":
            return "عذراً، حدث خطأ. يرجى المحاولة مرة أخرى."
        return "Sorry, something went wrong on my side. Please try again."
    messages.append({"role": "assistant", "content": answer})
    del messages[:-40]  # ponytail: keep the last 40 turns; older context isn't needed for quoting
    return answer


# ── CLI ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    state = new_session()
    print("=== Insurance Assistant ===")
    print("Quotes for motor, life, home, health and travel insurance, plus policy questions.")
    print("English or Arabic. Type 'new quote' to start fresh, or 'quit' to exit\n")
    while True:
        user_input = input("You: ")
        if user_input.strip().lower() == "quit":
            print("Goodbye!")
            break
        if user_input.strip():
            print(f"AI: {handle_turn(state, user_input)}\n")
