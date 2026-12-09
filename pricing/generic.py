"""Pricing engine for insurance types defined entirely in pricing/products/<name>.yaml.

premium = (flat + sum(rate * numeric field)) * factor for each field * multiply_by fields
          + add-ons, + VAT, floored at minimum_premium.
Add a new insurance type by dropping in a YAML file; no code changes."""
import glob
import os

import yaml

PRODUCTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "products")
_cache = {}


def products():
    """Names of all YAML-defined products, e.g. ['health', 'home', 'travel']."""
    return sorted(os.path.splitext(os.path.basename(p))[0]
                  for p in glob.glob(os.path.join(PRODUCTS_DIR, "*.yaml")))


def load(name):
    if name not in _cache:
        with open(os.path.join(PRODUCTS_DIR, f"{name}.yaml"), encoding="utf-8") as f:
            _cache[name] = yaml.safe_load(f)
    return _cache[name]


def clear_cache():
    _cache.clear()


def fields(name):
    return load(name)["fields"]


def empty_schema(name):
    schema = {"type": name, "addons": []}
    schema.update({f: None for f in fields(name)})
    return schema


def missing(schema):
    """Labels of required fields still unknown, in YAML order."""
    return [spec["label"] for f, spec in fields(schema["type"]).items() if schema.get(f) is None]


def field_for_label(name, label):
    return next((f for f, s in fields(name).items() if s["label"] == label), None)


def sample(name):
    """Smallest valid input, used to sanity-check edited rules."""
    s = empty_schema(name)
    for f, spec in fields(name).items():
        s[f] = (spec["options"][0] if spec["type"] == "choice"
                else spec.get("min", 1) if spec["type"] == "int" else False)
    return s


def _factor(spec, value):
    if isinstance(spec, list):  # numeric bands: [{max: 30, factor: 1.0}, ...]; last band catches the rest
        return next((b["factor"] for b in spec if value <= b["max"]), spec[-1]["factor"])
    return spec.get(value, spec.get(str(value).lower(), 1.0))  # choice or bool lookup


def calculate(data):
    r = load(data["type"])
    b = {"type": data["type"], "lines": []}

    base = r["base"].get("flat", 0) + sum(rate * data[f] for f, rate in r["base"].get("per_unit", {}).items())
    b["base_premium"] = round(base, 2)
    total = base
    for f, spec in r.get("factors", {}).items():
        factor = _factor(spec, data[f])
        total *= factor
        if factor != 1:
            b["lines"].append((f"{f.replace('_', ' ')} = {data[f]}", f"x{factor}"))
    for f in r.get("multiply_by", []):
        total *= data[f]
        b["lines"].append((f.replace("_", " "), f"x{data[f]}"))
    b["after_factors"] = round(total, 2)

    b["addons"] = {}
    for a in data.get("addons") or []:
        if a in r.get("addons", {}):
            amount = r["addons"][a]
            amount = base * amount if isinstance(amount, float) and amount < 1 else amount
            b["addons"][a] = round(amount, 2)
    pre_vat = total + sum(b["addons"].values())
    b["vat"] = round(pre_vat * r["vat"], 2)
    b["final_premium"] = round(max(pre_vat + b["vat"], r["minimum_premium"]), 2)
    b["currency"] = "OMR"
    return b


def format_quote(b):
    name = load(b["type"])["name"].upper()
    lines = [f"=== {name} QUOTE ===", f"Base Premium:           OMR {b['base_premium']}"]
    lines += [f"{label}: {f}" for label, f in b["lines"]]
    lines.append(f"After Factors:          OMR {b['after_factors']}")
    lines += [f"Add-on ({a}):   OMR {amt}" for a, amt in b["addons"].items()]
    lines += [f"VAT (5%):               OMR {b['vat']}", "─────────────────────────────",
              f"TOTAL PREMIUM:          OMR {b['final_premium']}"]
    return "\n".join(lines)


def validate(data):
    errors = []
    for f, spec in fields(data["type"]).items():
        v = data.get(f)
        if spec["type"] == "int" and isinstance(v, int):
            if v < spec.get("min", 0) or v > spec.get("max", 10**9):
                errors.append(f"{spec['label']} must be between {spec.get('min', 0)} and {spec.get('max')}")
        elif spec["type"] == "choice" and v not in spec["options"]:
            errors.append(f"{spec['label']} must be one of: {', '.join(spec['options'])}")
        elif spec["type"] == "int" and not isinstance(v, int):
            errors.append(f"{spec['label']} must be a whole number")
    return errors
