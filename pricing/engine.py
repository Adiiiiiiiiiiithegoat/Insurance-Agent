import yaml
import os

# ── Load rules once at import time — not on every calculation ────────────────
_rules = None


def load_rules():
    global _rules
    if _rules is None:
        rules_path = os.path.join(os.path.dirname(__file__), "rules.yaml")
        with open(rules_path, "r") as f:
            _rules = yaml.safe_load(f)
    return _rules


def get_age_loading(age, rules):
    if age < 21:
        return rules["age_loadings"]["under_21"]
    elif age <= 24:
        return rules["age_loadings"]["21_to_24"]
    elif age <= 29:
        return rules["age_loadings"]["25_to_29"]
    elif age <= 55:
        return rules["age_loadings"]["30_to_55"]
    elif age <= 70:
        return rules["age_loadings"]["56_to_70"]
    else:
        return rules["age_loadings"]["over_70"]


def get_experience_loading(years, rules):
    if years < 1:
        return rules["experience_loadings"]["under_1_year"]
    elif years <= 2:
        return rules["experience_loadings"]["1_to_2_years"]
    elif years <= 5:
        return rules["experience_loadings"]["3_to_5_years"]
    else:
        return rules["experience_loadings"]["over_5_years"]


def get_accident_loading(accidents, rules):
    if accidents == 0:
        return rules["accident_loadings"]["0_accidents"]
    elif accidents == 1:
        return rules["accident_loadings"]["1_accident"]
    elif accidents == 2:
        return rules["accident_loadings"]["2_accidents"]
    else:
        return rules["accident_loadings"]["3_plus_accidents"]


def get_ncd(accidents, claim_free_years, rules):
    try:
        claim_free_years = int(float(str(claim_free_years).split("-")[0]))
    except Exception:
        claim_free_years = 0

    if accidents > 0:
        return 0.0
    if claim_free_years >= 3:
        return rules["no_claims_discount"]["3_plus"]
    elif claim_free_years == 2:
        return rules["no_claims_discount"]["2_years"]
    elif claim_free_years == 1:
        return rules["no_claims_discount"]["1_year"]
    else:
        return rules["no_claims_discount"]["0_years"]


def calculate_premium(data):
    rules = load_rules()
    breakdown = {}

    coverage = data.get("coverage_type", "comprehensive")
    car_value = data.get("car_value", 0)

    if coverage == "comprehensive":
        base_premium = car_value * rules["base_rate"]["comprehensive"]
    else:
        base_premium = rules["base_rate"]["third_party"]
    breakdown["base_premium"] = round(base_premium, 2)

    age = data.get("driver_age", 30)
    age_rate = get_age_loading(age, rules)
    age_loading = base_premium * age_rate
    breakdown["age_loading"] = round(age_loading, 2)
    breakdown["age_loading_pct"] = f"{int(age_rate * 100)}%"

    exp_years = data.get("experience_years", 5)
    exp_rate = get_experience_loading(exp_years, rules)
    exp_loading = base_premium * exp_rate
    breakdown["experience_loading"] = round(exp_loading, 2)
    breakdown["experience_loading_pct"] = f"{int(exp_rate * 100)}%"

    accidents = data.get("accidents_last_3_years", 0)
    acc_rate = get_accident_loading(accidents, rules)
    acc_loading = base_premium * acc_rate
    breakdown["accident_loading"] = round(acc_loading, 2)
    breakdown["accident_loading_pct"] = f"{int(acc_rate * 100)}%"

    subtotal = base_premium + age_loading + exp_loading + acc_loading
    breakdown["subtotal_before_discount"] = round(subtotal, 2)

    claim_free_years = data.get("claim_free_years", 0)
    ncd_rate = get_ncd(accidents, claim_free_years, rules)
    ncd_amount = subtotal * ncd_rate
    breakdown["no_claims_discount"] = round(ncd_amount, 2)
    breakdown["no_claims_discount_pct"] = f"{int(ncd_rate * 100)}%"

    after_discount = subtotal - ncd_amount
    breakdown["after_discount"] = round(after_discount, 2)

    addons = data.get("addons", [])
    addon_total = 0
    addon_breakdown = {}
    for addon in addons:
        if addon in rules["addons"]:
            val = rules["addons"][addon]
            amount = base_premium * val if isinstance(val, float) else val
            addon_breakdown[addon] = round(amount, 2)
            addon_total += amount

    breakdown["addons"] = addon_breakdown
    breakdown["addon_total"] = round(addon_total, 2)

    pre_vat = after_discount + addon_total
    breakdown["pre_vat_total"] = round(pre_vat, 2)

    vat_amount = pre_vat * rules["vat"]
    breakdown["vat"] = round(vat_amount, 2)

    final = pre_vat + vat_amount
    final = max(final, rules["minimum_premium"])
    breakdown["final_premium"] = round(final, 2)
    breakdown["currency"] = "OMR"

    return breakdown


def calculate_premium_range(data):
    """Calculate min and max premium when claim_free_years is a range."""
    data_best = data.copy()
    data_best["claim_free_years"] = data.get("claim_free_years_max", 0)

    data_worst = data.copy()
    data_worst["claim_free_years"] = data.get("claim_free_years_min", 0)

    best = calculate_premium(data_best)
    worst = calculate_premium(data_worst)
    return worst, best  # worst = higher premium, best = lower premium


def format_quote(breakdown):
    lines = []
    lines.append("=== MOTOR INSURANCE QUOTE ===")
    lines.append(f"Base Premium:           OMR {breakdown['base_premium']}")

    if breakdown["age_loading"] > 0:
        lines.append(f"Age Loading ({breakdown['age_loading_pct']}):      OMR {breakdown['age_loading']}")
    if breakdown["experience_loading"] > 0:
        lines.append(f"Experience Loading ({breakdown['experience_loading_pct']}): OMR {breakdown['experience_loading']}")
    if breakdown["accident_loading"] > 0:
        lines.append(f"Accident Loading ({breakdown['accident_loading_pct']}):  OMR {breakdown['accident_loading']}")

    lines.append(f"Subtotal:               OMR {breakdown['subtotal_before_discount']}")

    if breakdown["no_claims_discount"] > 0:
        lines.append(f"No Claims Discount (-{breakdown['no_claims_discount_pct']}): -OMR {breakdown['no_claims_discount']}")

    if breakdown["addons"]:
        for addon, amount in breakdown["addons"].items():
            lines.append(f"Add-on ({addon}):   OMR {amount}")

    lines.append(f"VAT (5%):               OMR {breakdown['vat']}")
    lines.append("─────────────────────────────")
    lines.append(f"TOTAL PREMIUM:          OMR {breakdown['final_premium']}")
    return "\n".join(lines)


def format_range_quote(worst, best):
    lines = []
    lines.append("=== MOTOR INSURANCE QUOTE (ESTIMATED RANGE) ===")
    lines.append(f"Base Premium:           OMR {worst['base_premium']}")

    if worst["age_loading"] > 0:
        lines.append(f"Age Loading:            OMR {worst['age_loading']}")
    if worst["experience_loading"] > 0:
        lines.append(f"Experience Loading:     OMR {worst['experience_loading']}")
    if worst["accident_loading"] > 0:
        lines.append(f"Accident Loading:       OMR {worst['accident_loading']}")

    lines.append(f"No Claims Discount:     -{worst['no_claims_discount_pct']} to -{best['no_claims_discount_pct']}")
    lines.append(f"VAT (5%):               OMR {worst['vat']} to OMR {best['vat']}")
    lines.append("─────────────────────────────────────────")
    lines.append(f"ESTIMATED RANGE:        OMR {best['final_premium']} to OMR {worst['final_premium']}")
    return "\n".join(lines)


def validate_motor_inputs(data):
    errors = []
    car_value = data.get("car_value", 0)
    if not car_value or car_value <= 0:
        errors.append("Car value must be greater than 0")
    if car_value > 500000:
        errors.append("Car value seems unusually high — please verify (max OMR 500,000)")

    age = data.get("driver_age", 0)
    if age < 17:
        errors.append("Driver must be at least 17 years old")
    if age > 100:
        errors.append("Please enter a valid age")

    experience = data.get("experience_years", 0)
    if experience < 0:
        errors.append("Experience years cannot be negative")
    # Fixed: use `age is not None and age != 0` instead of truthy check on age
    if age is not None and age != 0 and experience > age - 16:
        errors.append(f"Experience years ({experience}) cannot exceed age minus 16")

    accidents = data.get("accidents_last_3_years", 0)
    if accidents < 0:
        errors.append("Accidents cannot be negative")
    if accidents > 20:
        errors.append("Please enter a realistic number of accidents")
    return errors


if __name__ == "__main__":
    test_data = {
        "car_value": 10000,
        "coverage_type": "comprehensive",
        "driver_age": 23,
        "experience_years": 2,
        "accidents_last_3_years": 0,
        "claim_free_years": 1,
        "addons": ["agency_repair", "roadside_assistance"]
    }
    breakdown = calculate_premium(test_data)
    print(format_quote(breakdown))
