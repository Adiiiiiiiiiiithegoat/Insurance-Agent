import yaml
import os

# ── Load rules once at import time — not on every calculation ────────────────
_rules = None


def load_life_rules():
    global _rules
    if _rules is None:
        rules_path = os.path.join(os.path.dirname(__file__), "life_rules.yaml")
        with open(rules_path, "r") as f:
            _rules = yaml.safe_load(f)
    return _rules


def get_age_factor(age, rules):
    if age <= 25:
        return rules["age_factors"]["18_to_25"]
    elif age <= 30:
        return rules["age_factors"]["26_to_30"]
    elif age <= 35:
        return rules["age_factors"]["31_to_35"]
    elif age <= 40:
        return rules["age_factors"]["36_to_40"]
    elif age <= 45:
        return rules["age_factors"]["41_to_45"]
    elif age <= 50:
        return rules["age_factors"]["46_to_50"]
    elif age <= 55:
        return rules["age_factors"]["51_to_55"]
    elif age <= 60:
        return rules["age_factors"]["56_to_60"]
    elif age <= 65:
        return rules["age_factors"]["61_to_65"]
    else:
        return rules["age_factors"]["over_65"]


def get_term_multiplier(term_years, rules):
    if term_years <= 10:
        return rules["term_length_multipliers"]["10_years"]
    elif term_years <= 15:
        return rules["term_length_multipliers"]["15_years"]
    elif term_years <= 20:
        return rules["term_length_multipliers"]["20_years"]
    elif term_years <= 25:
        return rules["term_length_multipliers"]["25_years"]
    else:
        return rules["term_length_multipliers"]["30_years"]


def calculate_life_premium(data):
    rules = load_life_rules()
    breakdown = {}

    coverage = data.get("coverage_amount", 0)
    policy_type = data.get("policy_type", "term")

    base_premium = (coverage / 1000) * rules["base_rate_per_1000"]
    breakdown["base_premium"] = round(base_premium, 2)
    breakdown["coverage_amount"] = coverage

    type_multiplier = rules["policy_type_multipliers"].get(policy_type, 1.0)
    after_policy_type = round(base_premium * type_multiplier, 2)
    breakdown["policy_type"] = policy_type
    breakdown["policy_type_multiplier"] = type_multiplier
    breakdown["after_policy_type"] = after_policy_type  # stored field, not recalculated inline

    if policy_type == "term":
        term_years = data.get("term_years", 20)
        term_multiplier = get_term_multiplier(term_years, rules)
        breakdown["term_years"] = term_years
        breakdown["term_multiplier"] = term_multiplier
    else:
        term_multiplier = 1.0
        breakdown["term_years"] = "lifetime"
        breakdown["term_multiplier"] = 1.0

    age = data.get("age", 30)
    age_factor = get_age_factor(age, rules)
    breakdown["age"] = age
    breakdown["age_factor"] = age_factor

    gender = data.get("gender", "male")
    gender_factor = rules["gender_factors"].get(gender, 1.0)
    breakdown["gender"] = gender
    breakdown["gender_factor"] = gender_factor

    smoker = data.get("smoker", False)
    smoker_factor = rules["smoker_factors"]["smoker"] if smoker else rules["smoker_factors"]["non_smoker"]
    breakdown["smoker"] = smoker
    breakdown["smoker_factor"] = smoker_factor

    health_class = data.get("health_class", "good")
    health_factor = rules["health_factors"].get(health_class, 1.0)
    breakdown["health_class"] = health_class
    breakdown["health_factor"] = health_factor

    occupation_risk = data.get("occupation_risk", "low_risk")
    occupation_factor = rules["occupation_factors"].get(occupation_risk, 1.0)
    breakdown["occupation_risk"] = occupation_risk
    breakdown["occupation_factor"] = occupation_factor

    combined_premium = (
        base_premium
        * type_multiplier
        * term_multiplier
        * age_factor
        * gender_factor
        * smoker_factor
        * health_factor
        * occupation_factor
    )
    breakdown["combined_premium"] = round(combined_premium, 2)

    riders = data.get("riders", [])
    rider_total = 0
    rider_breakdown = {}
    for rider in riders:
        if rider in rules["riders"]:
            amount = rules["riders"][rider]
            rider_breakdown[rider] = amount
            rider_total += amount

    breakdown["riders"] = rider_breakdown
    breakdown["rider_total"] = rider_total

    pre_vat = combined_premium + rider_total
    breakdown["pre_vat_total"] = round(pre_vat, 2)

    vat_amount = pre_vat * rules["vat"]
    breakdown["vat"] = round(vat_amount, 2)

    final = pre_vat + vat_amount
    final = max(final, rules["minimum_premium"])
    breakdown["final_premium"] = round(final, 2)
    breakdown["currency"] = "OMR"
    breakdown["frequency"] = "annual"

    return breakdown


def format_life_quote(b):
    lines = []
    lines.append("=== LIFE INSURANCE QUOTE ===")
    lines.append(f"Coverage Amount:        OMR {b['coverage_amount']:,}")
    lines.append(f"Policy Type:            {b['policy_type'].replace('_', ' ').title()}")
    if b["term_years"] != "lifetime":
        lines.append(f"Term Length:            {b['term_years']} years")
    lines.append("")
    lines.append(f"Base Premium:           OMR {b['base_premium']}")
    # Use the stored field — consistent with every other line
    lines.append(f"After Policy Type:      OMR {b['after_policy_type']}")
    lines.append(f"Age Factor ({b['age']}):      x{b['age_factor']}")
    lines.append(f"Gender Factor:          x{b['gender_factor']}")
    lines.append(f"Smoker Factor:          x{b['smoker_factor']}")
    lines.append(f"Health Factor:          x{b['health_factor']}")
    lines.append(f"Occupation Factor:      x{b['occupation_factor']}")
    lines.append(f"Combined Premium:       OMR {b['combined_premium']}")

    if b["riders"]:
        for rider, amount in b["riders"].items():
            lines.append(f"Rider ({rider}): OMR {amount}")

    lines.append(f"VAT (5%):               OMR {b['vat']}")
    lines.append("─────────────────────────────")
    lines.append(f"TOTAL ANNUAL PREMIUM:   OMR {b['final_premium']}")
    lines.append(f"MONTHLY EQUIVALENT:     OMR {round(b['final_premium'] / 12, 2)}")
    return "\n".join(lines)


def validate_life_inputs(data):
    errors = []
    coverage = data.get("coverage_amount", 0)
    if not coverage or coverage <= 0:
        errors.append("Coverage amount must be greater than 0")
    if coverage > 5000000:
        errors.append("Coverage amount seems very high — please verify (max OMR 5,000,000)")
    age = data.get("age", 0)
    if age < 18:
        errors.append("Must be at least 18 to apply for life insurance")
    if age > 75:
        errors.append("Life insurance is generally not available above age 75")
    return errors


if __name__ == "__main__":
    test = {
        "coverage_amount": 50000,
        "policy_type": "term",
        "term_years": 20,
        "age": 35,
        "gender": "male",
        "smoker": False,
        "health_class": "good",
        "occupation_risk": "low_risk",
        "riders": ["critical_illness"]
    }
    breakdown = calculate_life_premium(test)
    print(format_life_quote(breakdown))
