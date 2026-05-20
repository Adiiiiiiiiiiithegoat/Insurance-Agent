import requests
import json
import os
from dotenv import load_dotenv
from agent.schema import missing_fields

load_dotenv()

# ── Single source of truth ────────────────────────────────────────────────────
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.1-8b-instant"


def groq_headers():
    return {
        "Authorization": f"Bearer {os.getenv('GROQ_API_KEY')}",
        "Content-Type": "application/json"
    }


def _call_groq_raw(messages, max_tokens=500, temperature=0):
    """Low-level Groq call. Returns non-empty content string or None."""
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
        try:
            data = response.json()
        except (json.JSONDecodeError, ValueError):
            print(f"[Groq error] Non-JSON response: {response.text[:200]}")
            return None
        if "error" in data:
            print(f"[Groq error] {data['error']}")
            return None
        content = data["choices"][0]["message"]["content"]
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


def extract_motor_schema(messages, current_schema):
    schema_prompt = f"""You are extracting motor insurance information from a conversation.

Current collected data:
{json.dumps(current_schema, indent=2)}

Extract ANY of these fields if mentioned:
- car_value: value of car in OMR (integer only)
- coverage_type: "comprehensive" or "third_party"
- driver_age: age of driver (integer only)
- experience_years: years of driving experience (integer only)
- accidents_last_3_years: number of accidents (integer only, "nope"/"none"/"no" = 0)
- claim_free_years: exact claim-free years (integer only)
- claim_free_years_min: minimum of range if user gives range
- claim_free_years_max: maximum of range if user gives range
- addons: list from ["agency_repair", "gcc_extension", "roadside_assistance", "personal_accident", "natural_perils"]

Rules:
- Only update fields where clear info was found
- Keep existing values if no new info found
- Return ONLY valid JSON, nothing else
- "comp" or "comprehensive" or "full" = "comprehensive"
- "third party" or "TPL" or "third" = "third_party"
- "nope", "none", "no accidents", "clean" = 0 for accidents
- car_value must be in OMR
- If user gives range for claim_free_years use min/max fields
- If user says "I don't remember" set claim_free_years_min to 0 and claim_free_years_max to 3

Return updated schema as JSON:"""

    conversation_text = "\n".join([
        f"{msg['role'].upper()}: {msg['content']}"
        for msg in messages[-8:]
    ])
    return _call_extractor(schema_prompt, conversation_text, current_schema)


def extract_life_schema(messages, current_schema):
    schema_prompt = f"""You are extracting life insurance information from a conversation.

Current collected data:
{json.dumps(current_schema, indent=2)}

Extract ANY of these fields if clearly mentioned:
- coverage_amount: coverage amount in OMR (integer only)
- policy_type: "term", "whole_life", or "universal_life"
- term_years: length of term in years (integer only, only for term policies)
- age: age of the person (integer only, must be 18-75)
- gender: "male" or "female"
- smoker: true or false (boolean)
- health_class: "excellent", "good", "average", or "below_average"
- occupation_risk: "low_risk", "medium_risk", or "high_risk"
- riders: list from ["accidental_death_benefit", "critical_illness", "disability_waiver", "child_term_rider"]

Occupation mapping rules:
- student, retired, housewife, teacher, accountant, office worker, doctor, IT = "low_risk"
- driver, nurse, sales, retail, mechanic, businessman = "medium_risk"
- construction, military, mining, pilot, firefighter, police = "high_risk"

Smoker mapping rules:
- "yes", "i smoke", "smoker", "i do smoke", "started smoking" = true
- "no", "non-smoker", "i don't smoke", "never smoked" = false
- Only update smoker field if user CLEARLY states smoking status

Policy type mapping:
- "universal" or "universal life" = "universal_life"
- "whole" or "whole life" = "whole_life"
- "term" = "term"

Health mapping:
- "excellent", "great", "perfect" = "excellent"
- "good", "fine", "okay" = "good"
- "average", "normal" = "average"
- "poor", "bad", "below average", "below_average" = "below_average"

Rules:
- Only update fields where CLEAR information was given
- Keep existing values if no new info found
- NEVER set smoker unless user explicitly said yes or no
- Return ONLY valid JSON, nothing else

Return updated schema as JSON:"""

    conversation_text = "\n".join([
        f"{msg['role'].upper()}: {msg['content']}"
        for msg in messages[-8:]
    ])
    return _call_extractor(schema_prompt, conversation_text, current_schema)


def extract_schema_from_conversation(messages, current_schema):
    if current_schema.get("type") == "life":
        return extract_life_schema(messages, current_schema)
    return extract_motor_schema(messages, current_schema)


def _call_extractor(prompt, conversation_text, current_schema):
    content = _call_groq_raw(
        [{"role": "user", "content": prompt + "\n\nConversation:\n" + conversation_text}],
        max_tokens=500,
        temperature=0
    )
    if content is None:
        return current_schema
    # Strip markdown fences
    cleaned = content.strip()
    if "```" in cleaned:
        parts = cleaned.split("```")
        for part in parts:
            part = part.strip()
            if part.startswith("json"):
                part = part[4:].strip()
            if part.startswith("{"):
                cleaned = part
                break
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        print(f"[Schema extractor] JSON parse error: {e} | Raw: {repr(content[:200])}")
        return current_schema


# ── Question generation with repeat prevention ────────────────────────────────

# Friendly display names so the question reads naturally
FIELD_DISPLAY = {
    # motor
    "car value in OMR": "car value in OMR",
    "coverage type (comprehensive or third party)": "coverage type",
    "driver age": "driver age",
    "years of driving experience": "years of driving experience",
    "number of accidents in the last 3 years": "number of accidents in the last 3 years",
    "claim-free years (exact number or a range)": "claim-free years",
    # life
    "coverage amount in OMR": "coverage amount in OMR",
    "policy type (term, whole life, or universal life)": "policy type",
    "term length in years": "term length in years",
    "age": "age",
    "gender (male or female)": "gender",
    "smoking status (do you smoke yes or no)": "smoking status",
    "health class (excellent, good, average, or below average)": "health class",
    "occupation risk level (low risk = office/student/retired, medium risk = driver/nurse/sales, high risk = construction/military/mining)": "occupation risk",
}

# Hardcoded fallback questions per field — used when LLM fails or repeats
FALLBACK_QUESTIONS = {
    # motor
    "car value in OMR": "What is the value of your car in OMR?",
    "coverage type (comprehensive or third party)": "Would you like comprehensive or third party coverage?",
    "driver age": "How old is the driver?",
    "years of driving experience": "How many years of driving experience do you have?",
    "number of accidents in the last 3 years": "How many accidents have you had in the last 3 years?",
    "claim-free years (exact number or a range)": "How many claim-free years do you have? (exact number or range like 2-4)",
    # life
    "coverage amount in OMR": "What coverage amount would you like in OMR?",
    "policy type (term, whole life, or universal life)": "Would you like term, whole life, or universal life insurance?",
    "term length in years": "How many years would you like the term to be?",
    "age": "What is your age?",
    "gender (male or female)": "Are you male or female?",
    "smoking status (do you smoke yes or no)": "Do you smoke? (yes or no)",
    "health class (excellent, good, average, or below average)": "How would you describe your health? (excellent, good, average, or below average)",
    "occupation risk level (low risk = office/student/retired, medium risk = driver/nurse/sales, high risk = construction/military/mining)": "What is your occupation risk level? Low risk = office/student/retired, medium = driver/sales/nurse, high = construction/military.",
}


def get_next_question(schema, messages, force_field=None):
    missing = missing_fields(schema)
    if not missing:
        return None

    insurance_type = schema.get("type", "motor")
    asked = schema.get("_asked_fields", [])

    if force_field:
        next_field = force_field
        # Don't add to _asked_fields — it hasn't been answered yet
    else:
        next_field = None
        for field in missing:
            if field not in asked:
                next_field = field
                break

        if next_field is None:
            schema["_asked_fields"] = []
            next_field = missing[0]

        if "_asked_fields" not in schema:
            schema["_asked_fields"] = []
        schema["_asked_fields"].append(next_field)

    display_name = FIELD_DISPLAY.get(next_field, next_field)
    # ... rest of function unchanged

    prompt = f"""You are a friendly {insurance_type} insurance assistant collecting information for a quote.

Ask the customer about ONLY this one piece of information: {display_name}

Strict rules:
- ONE question only — never use "and" to join two questions
- No listing other things you need
- Maximum 20 words
- Friendly and natural tone
- Currency is always OMR
- For occupation risk, give examples: low risk = office/student/retired, medium = driver/sales, high = construction/military

Write only the question, nothing else:"""

    result = _call_groq_raw(
        [{"role": "user", "content": prompt}],
        max_tokens=50,
        temperature=0.3
    )

    if result is None or not result.strip():
        return FALLBACK_QUESTIONS.get(next_field, f"Could you tell me your {display_name}?")

    return result.strip()


def detect_mid_question_intent(user_message, current_field):
    """Detect if user is asking for explanation instead of answering."""
    result = _call_groq_raw(
        [{"role": "user", "content": f"""We asked the user about: {current_field}
They replied: "{user_message}"

Is this reply:
A) An ANSWER to the question (they gave us the information we need)
B) A QUESTION or request for EXPLANATION (they want to understand the options better)

Reply with only one letter: A or B"""}],
        max_tokens=5,
        temperature=0
    )
    if result is None:
        return "A"
    return "B" if "B" in result.strip().upper() else "A"


def explain_insurance_term(term, insurance_type):
    """Explain an insurance option clearly and briefly."""
    result = _call_groq_raw(
        [{"role": "user", "content": f"""Explain "{term}" in the context of {insurance_type} insurance.
Keep it to 2-3 sentences maximum.
Be clear and simple — no jargon.
End with "So which would you like to go with?" if it's a choice between options."""}],
        max_tokens=100,
        temperature=0.3
    )
    if result is None:
        return f"{term} is an insurance option. Please choose one to continue."
    return result
