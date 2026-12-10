import json
from agent.schema import missing_fields
from llm import LANG, ask as _call_groq_raw, ask_json
from pricing import generic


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


def extract_generic_schema(messages, current_schema):
    name = current_schema["type"]
    lines = []
    for f, spec in generic.fields(name).items():
        kind = {"int": "integer only", "bool": "true or false",
                "choice": "one of " + ", ".join(f'"{o}"' for o in spec.get("options", []))}[spec["type"]]
        lines.append(f"- {f}: {spec['label']} ({kind})")
    addons = list(generic.load(name).get("addons", {}))
    schema_prompt = f"""You are extracting {generic.load(name)['name'].lower()} information from a conversation.
The conversation may be in English or Arabic.

Current collected data:
{json.dumps({k: v for k, v in current_schema.items() if not k.startswith("_")}, indent=2)}

Extract ANY of these fields if clearly mentioned:
{chr(10).join(lines)}
- addons: list from {addons} (only if the user asks for them)

Rules:
- Only update fields where CLEAR information was given
- Keep existing values if no new info found
- Money is in OMR
- Return ONLY valid JSON, nothing else

Return updated schema as JSON:"""
    conversation_text = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in messages[-8:])
    return _call_extractor(schema_prompt, conversation_text, current_schema)


def extract_schema_from_conversation(messages, current_schema):
    if current_schema.get("type") in generic.products():
        return extract_generic_schema(messages, current_schema)
    if current_schema.get("type") == "life":
        return extract_life_schema(messages, current_schema)
    return extract_motor_schema(messages, current_schema)


def _call_extractor(prompt, conversation_text, current_schema):
    """Returns only the known, non-internal fields the model sent back."""
    result = ask_json([{"role": "user", "content": prompt + "\n\nConversation:\n" + conversation_text}],
                      max_tokens=500, context="Schema extractor")
    if not isinstance(result, dict):
        return {}
    return {k: v for k, v in result.items() if k in current_schema and k != "type" and not k.startswith("_")}


# ── Question generation with repeat prevention ────────────────────────────────

# Fixed question per field: exact options, no model drift
QUESTIONS = {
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


def question_for(insurance_type, label):
    if insurance_type in generic.products():
        return generic.fields(insurance_type)[generic.field_for_label(insurance_type, label)]["question"]
    return QUESTIONS.get(label, f"Could you tell me your {label}?")


def get_next_question(schema, messages, force_field=None):
    missing = missing_fields(schema)
    if not missing:
        return None

    if force_field:
        next_field = force_field  # re-ask; not counted as asked
    else:
        asked = schema.setdefault("_asked_fields", [])
        next_field = next((f for f in missing if f not in asked), None)
        if next_field is None:
            asked.clear()
            next_field = missing[0]
        asked.append(next_field)

    schema["_current"] = next_field
    question = question_for(schema.get("type", "motor"), next_field)
    if LANG.get() != "ar":
        return question
    translated = _call_groq_raw([{"role": "user", "content":
                                  f"Translate this insurance question for a customer. Keep the options and "
                                  f"OMR. Write only the translated question.\n\n{question}"}],
                                max_tokens=120, reply=True)
    return translated.strip() if translated else question


QUESTION_START = ("what", "which", "how", "why", "explain", "difference", "can you", "could you", "tell me",
                  "is ", "does ", "do i", "should", "ما هو", "ما هي", "ما الفرق", "ماذا", "كيف", "لماذا", "هل", "ايش", "وش", "اشرح")


def detect_mid_question_intent(user_message, current_field):
    """A = answering our question, B = asking us something. Rule-based: the model misread bare numbers."""
    msg = user_message.strip().lower()
    return "B" if "?" in msg or "؟" in msg or msg.startswith(QUESTION_START) else "A"


# ── Plain answers parsed without the model ───────────────────────────────────

# label -> (field, kind, options) for motor and life; YAML products describe themselves
BUILTIN_FIELDS = {
    "car value in OMR": ("car_value", "int", None),
    "coverage type (comprehensive or third party)": ("coverage_type", "choice", ["comprehensive", "third_party"]),
    "driver age": ("driver_age", "int", None),
    "years of driving experience": ("experience_years", "int", None),
    "number of accidents in the last 3 years": ("accidents_last_3_years", "count", None),
    "claim-free years (exact number or a range)": ("claim_free_years", "count", None),
    "coverage amount in OMR": ("coverage_amount", "int", None),
    "policy type (term, whole life, or universal life)": ("policy_type", "choice", ["term", "whole_life", "universal_life"]),
    "term length in years": ("term_years", "int", None),
    "age": ("age", "int", None),
    "gender (male or female)": ("gender", "choice", ["male", "female"]),
    "smoking status (do you smoke yes or no)": ("smoker", "bool", None),
    "health class (excellent, good, average, or below average)": ("health_class", "choice", ["excellent", "good", "average", "below_average"]),
    "occupation risk level (low risk = office/student/retired, medium risk = driver/nurse/sales, high risk = construction/military/mining)":
        ("occupation_risk", "choice", ["low_risk", "medium_risk", "high_risk"]),
}
CHOICE_ALIASES = {"comp": "comprehensive", "full": "comprehensive", "third party": "third_party", "tpl": "third_party",
                  "whole life": "whole_life", "low": "low_risk", "medium": "medium_risk", "mid": "medium_risk",
                  "high": "high_risk", "low risk": "low_risk", "medium risk": "medium_risk", "high risk": "high_risk", "universal life": "universal_life", "below average": "below_average",
                  "ذكر": "male", "أنثى": "female", "انثى": "female", "شامل": "comprehensive", "ضد الغير": "third_party",
                  "شقة": "apartment", "فيلا": "villa", "تاون هاوس": "townhouse",
                  "أساسي": "basic", "اساسي": "basic", "قياسي": "standard", "متميز": "premium", "بريميوم": "premium",
                  "الخليج": "gcc", "آسيا": "asia", "اسيا": "asia", "أوروبا": "europe", "اوروبا": "europe",
                  "جميع أنحاء العالم": "worldwide", "العالم": "worldwide"}
YES = {"yes", "y", "yeah", "yep", "sure", "true", "i do", "i smoke", "نعم", "ايوه", "أيوه", "اي", "أجل"}
NO = {"no", "n", "nope", "nah", "false", "i don't", "i dont", "never", "لا", "كلا", "ابدا", "أبدا"}
ZERO = {"none", "no", "zero", "nil", "nope", "never", "no accidents", "no claims", "لا", "لا يوجد", "ولا شي",
        "صفر", "ما في", "مافي"}
NUMBER = r"\s*(\d[\d,]*(?:\.\d+)?)\s*(?:years?|yrs?|omr|rial|rials|ر\.?ع\.?|ريال|سنة|سنوات|عام|أعوام|days?|يوم|أيام|people|persons?|أشخاص)?\s*"


def quick_answer(schema, label, message):
    """{field: value} if the message is a plain answer to `label`, else None (let the model read it)."""
    import re
    t = schema.get("type")
    if t in generic.products():
        field = generic.field_for_label(t, label)
        spec = generic.fields(t)[field]
        kind, options = spec["type"], spec.get("options")
        if spec.get("count"):
            kind = "count"  # "none" means 0
    elif label in BUILTIN_FIELDS:
        field, kind, options = BUILTIN_FIELDS[label]
    else:
        return None

    msg = message.strip().lower().rstrip(".!")
    if kind in ("int", "count"):
        if kind == "count" and msg in ZERO:
            return {field: 0}
        m = re.fullmatch(NUMBER, msg)
        if m:
            return {field: int(float(m.group(1).replace(",", "")))}
        # One number in a short sentence ("I'm 30", "عمري 35 سنة"), but not "10k" or a year like 2015
        nums = re.findall(r"\d[\d,]*(?:\.\d+)?", msg)
        if len(nums) == 1 and len(msg) <= 40 and not re.search(r"\d\s*(k|m|thousand|million|ألف|الف|مليون)\b", msg):
            n = int(float(nums[0].replace(",", "")))
            if not (1950 <= n <= 2035 and "OMR" not in label):
                return {field: n}
        return None
    if kind == "bool":
        return {field: True} if msg in YES else {field: False} if msg in NO else None
    value = CHOICE_ALIASES.get(msg, msg.replace(" ", "_").replace("-", "_"))
    return {field: value} if value in (options or []) else None


def explain_insurance_term(term, insurance_type):
    """Explain an insurance option clearly and briefly."""
    result = _call_groq_raw(
        [{"role": "user", "content": f"""Explain "{term}" in the context of {insurance_type} insurance.
Keep it to 2-3 sentences maximum.
Be clear and simple — no jargon. Do not ask a question at the end."""}],
        max_tokens=150,
        temperature=0.3,
        reply=True
    )
    if result is None:
        return f"{term} is an insurance option. Please choose one to continue."
    return result
