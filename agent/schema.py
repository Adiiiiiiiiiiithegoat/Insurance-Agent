from pricing import generic

def empty_motor_schema():
    return {
        "type": "motor",
        "car_value": None,
        "coverage_type": None,
        "driver_age": None,
        "experience_years": None,
        "accidents_last_3_years": None,
        "claim_free_years": None,
        "claim_free_years_min": None,
        "claim_free_years_max": None,
        "addons": []
    }

def empty_life_schema():
    return {
        "type": "life",
        "coverage_amount": None,
        "policy_type": None,
        "term_years": None,
        "age": None,
        "gender": None,
        "smoker": None,          # explicitly None so it always gets asked
        "health_class": None,
        "occupation_risk": None,
        "riders": []
    }

def is_ready_for_motor_quote(schema):
    required = ["car_value", "coverage_type", "driver_age", "experience_years", "accidents_last_3_years"]
    has_required = all(schema[f] is not None for f in required)
    has_claim_info = schema["claim_free_years"] is not None or schema["claim_free_years_min"] is not None
    return has_required and has_claim_info

def is_ready_for_life_quote(schema):
    required = ["coverage_amount", "policy_type", "age", "gender", "smoker", "health_class", "occupation_risk"]
    has_required = all(schema[f] is not None for f in required)
    if schema["policy_type"] == "term" and schema["term_years"] is None:
        return False
    return has_required

def is_ready_for_quote(schema):
    if schema.get("type") in generic.products():
        return not generic.missing(schema)
    if schema.get("type") == "life":
        return is_ready_for_life_quote(schema)
    return is_ready_for_motor_quote(schema)

def missing_motor_fields(schema):
    fields = []
    if schema["car_value"] is None:
        fields.append("car value in OMR")
    if schema["coverage_type"] is None:
        fields.append("coverage type (comprehensive or third party)")
    if schema["driver_age"] is None:
        fields.append("driver age")
    if schema["experience_years"] is None:
        fields.append("years of driving experience")
    if schema["accidents_last_3_years"] is None:
        fields.append("number of accidents in the last 3 years")
    if schema["claim_free_years"] is None and schema["claim_free_years_min"] is None:
        fields.append("claim-free years (exact number or a range)")
    return fields

def missing_life_fields(schema):
    fields = []
    if schema["coverage_amount"] is None:
        fields.append("coverage amount in OMR")
    if schema["policy_type"] is None:
        fields.append("policy type (term, whole life, or universal life)")
    if schema["policy_type"] == "term" and schema["term_years"] is None:
        fields.append("term length in years")
    if schema["age"] is None:
        fields.append("age")
    if schema["gender"] is None:
        fields.append("gender (male or female)")
    if schema["smoker"] is None:
        fields.append("smoking status (do you smoke yes or no)")
    if schema["health_class"] is None:
        fields.append("health class (excellent, good, average, or below average)")
    if schema["occupation_risk"] is None:
        fields.append("occupation risk level (low risk = office/student/retired, medium risk = driver/nurse/sales, high risk = construction/military/mining)")
    return fields

def missing_fields(schema):
    if schema.get("type") in generic.products():
        return generic.missing(schema)
    if schema.get("type") == "life":
        return missing_life_fields(schema)
    return missing_motor_fields(schema)


def empty_schema(insurance_type):
    if insurance_type == "life":
        return empty_life_schema()
    if insurance_type in generic.products():
        return generic.empty_schema(insurance_type)
    return empty_motor_schema()


INT_FIELDS = {"car_value", "driver_age", "experience_years", "accidents_last_3_years", "claim_free_years",
              "claim_free_years_min", "claim_free_years_max", "coverage_amount", "term_years", "age"}
BOOL_FIELDS = {"smoker"}
CHOICE_FIELDS = {"coverage_type", "policy_type", "gender", "health_class", "occupation_risk"}


def coerce(schema):
    """Fix value types the LLM gets wrong ("10,000" -> 10000, "yes" -> True, "Europe" -> "europe")."""
    ints, bools, choices = set(INT_FIELDS), set(BOOL_FIELDS), set(CHOICE_FIELDS)
    if schema.get("type") in generic.products():
        for f, spec in generic.fields(schema["type"]).items():
            {"int": ints, "bool": bools, "choice": choices}[spec["type"]].add(f)
    for f, v in schema.items():
        if v is None or isinstance(v, bool) and f in bools:
            continue
        if f in ints:
            try:
                schema[f] = int(float(str(v).replace(",", "")))
            except ValueError:
                schema[f] = None
        elif f in bools:
            schema[f] = str(v).strip().lower() in ("true", "yes", "y", "1")
        elif f in choices and isinstance(v, str):
            schema[f] = v.strip().lower().replace(" ", "_")
    if not isinstance(schema.get("addons"), list):
        schema["addons"] = []
    return schema
