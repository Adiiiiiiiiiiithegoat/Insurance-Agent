"""Self-check for pricing and the quote conversation. No LLM calls. Run: python test_agent.py"""
import os
import tempfile

import agent.collector
import llm
import main
import storage
import utils.logger
from agent.schema import coerce, is_ready_for_quote, missing_fields
from main import ARABIC_DIGITS, _parse_update_from_message, handle_turn, new_session, price, start_quote
from pricing import generic
from pricing.engine import calculate_premium
from pricing.life_engine import calculate_life_premium

# Motor: 250 base +40% age +15% exp = 387.5, -10% NCD = 348.75, +37.5 agency +15 roadside, +5% VAT
motor = {"type": "motor", "car_value": 10000, "coverage_type": "comprehensive", "driver_age": 23,
         "experience_years": 2, "accidents_last_3_years": 0, "claim_free_years": 1,
         "addons": ["agency_repair", "roadside_assistance"]}
assert calculate_premium(motor)["final_premium"] == 421.31

# Life: 60 base x1.30 term x1.35 age = 105.3, +120 critical illness, +5% VAT
life = {"type": "life", "coverage_amount": 50000, "policy_type": "term", "term_years": 20, "age": 35,
        "gender": "male", "smoker": False, "health_class": "good", "occupation_risk": "low_risk",
        "riders": ["critical_illness"]}
assert abs(calculate_life_premium(life)["final_premium"] - 236.57) < 0.011

# Travel: (3 + 10 days x 0.6) x1.3 Europe x2 travellers = 23.4, +5% VAT
travel = coerce({**generic.empty_schema("travel"), "trip_days": "10", "destination": "Europe",
                 "traveller_age": "30", "travellers": 2})
assert travel["trip_days"] == 10 and travel["destination"] == "europe"
assert is_ready_for_quote(travel) and generic.validate(travel) == []
assert price(travel) == 24.57
assert generic.calculate({**travel, "traveller_age": 65})["final_premium"] == 44.23  # x1.8 age band

# Home: (10 + 120 building + 80 contents) x0.9 alarm = 189, +5% VAT
home = {**generic.empty_schema("home"), "property_type": "villa", "building_value": 100000,
        "contents_value": 20000, "security_alarm": True, "claims_last_3_years": 0}
assert price(home) == 198.45

# Health: 300 standard, age 35, 1 member, +5% VAT; bool "no" coerced to False
health = coerce({**generic.empty_schema("health"), "plan": "standard", "age": 35, "members": 1,
                 "smoker": "no", "pre_existing_conditions": False})
assert health["smoker"] is False and price(health) == 315.0

# Every product's sample input prices without error (what the admin panel checks before saving)
for p in generic.products():
    assert price(generic.sample(p)) > 0, p

# Validation and missing fields
assert generic.validate({**travel, "destination": "mars"})
assert missing_fields(generic.empty_schema("travel"))[0] == "trip length in days"

# Age carries over between products; Arabic digits normalised; local update parse
assert start_quote("health", {"type": "motor", "driver_age": 41})["age"] == 41
assert "٣٠ يوم".translate(ARABIC_DIGITS) == "30 يوم"
assert _parse_update_from_message("change my car value to 15,000", motor) == ("car_value", 15000)

print("pricing checks passed")

# ── Whole quote conversations with the LLM switched off ──────────────────────
# Plain answers are parsed by rules, so quoting still works when the model is down.
llm.ask = agent.collector._call_groq_raw = main.call_groq = lambda *a, **k: None
os.environ.pop("DATABASE_URL", None)  # local file storage for the check
storage.HISTORY_PATH = os.path.join(tempfile.mkdtemp(), "history.jsonl")


def run(*turns):
    state = new_session()
    return state, [handle_turn(state, t) for t in turns]


state, replies = run("home", "villa", "100,000", "20000 OMR", "yes", "none")
assert replies[0].startswith("Is the home an apartment"), replies[0]
assert "TOTAL PREMIUM:          OMR 198.45" in replies[-1], replies[-1]
assert not state["in_quote_mode"]

state, replies = run("car", "10000", "comprehensive", "30", "8 years", "no accidents", "5")
assert "TOTAL PREMIUM:          OMR 210.0" in replies[-1], replies[-1]  # 250 -20% NCD +5% VAT

# Arabic: Arabic choice words and digits; reply text in Arabic (2 members x 300 +5% VAT)
state, replies = run("تأمين صحي", "قياسي", "٣٥", "2", "لا", "لا")
assert state["lang"] == "ar" and "إليك عرض السعر" in replies[-1] and "OMR 630.0" in replies[-1], replies[-1]

# Nonsense answer: same question again, nothing skipped
state, replies = run("travel", "banana")
assert replies[1].startswith("Sorry, I didn't catch that. How many days"), replies[1]

# Regression: "no" while age is being asked must not become age 0 (age can legitimately be 0)
state, replies = run("health", "standard", "لا")
assert state["schema"]["age"] is None and replies[-1].startswith("عذراً، لم أفهم"), (state["schema"], replies[-1])

# One number in a short sentence is read; "10k" and years are left to the model
qa = agent.collector.quick_answer
assert qa(generic.empty_schema("health"), "age of the main member", "عمري ٣٥ سنة".translate(ARABIC_DIGITS)) == {"age": 35}
assert qa(motor, "driver age", "I'm 30") == {"driver_age": 30}
assert qa(motor, "car value in OMR", "about 10k") is None
assert qa(motor, "years of driving experience", "since 2015") is None
assert qa(life, "occupation risk level (low risk = office/student/retired, medium risk = driver/nurse/sales, "
                "high risk = construction/military/mining)", "Low risk") == {"occupation_risk": "low_risk"}

# The quote summary is readable
state, replies = run("home", "villa", "100000", "20000", "yes", "none")
assert "Security alarm: yes" in replies[-1], replies[-1]

assert len(utils.logger.read_history()) == 4
print("conversation checks passed")

# Web chat extras: tap-to-answer options, progress, quote card, language kept on digit-only answers
state = main.new_session()
main.handle_turn(state, "تأمين سفر")
main.handle_turn(state, "10")
assert state["lang"] == "ar", "a digit-only answer flipped the chat to English"
hints = main.ui_hints(state)
assert [o["value"] for o in hints["options"]] == ["gcc", "asia", "europe", "worldwide"], hints
assert hints["options"][2]["label"] == "أوروبا" and hints["progress"]["step"] == 2, hints
for answer, lang in (("europe", "ar"), ("34", None), ("2", None)):
    main.handle_turn(state, answer, lang)
card = main.LAST_QUOTE.get()
assert state["lang"] == "ar" and card["total"] == "OMR 24.57", (state["lang"], card)
assert ["الوجهة: أوروبا", "×1.3"] in card["rows"] and ["عدد المسافرين", "2"] in card["details"], card
assert main.ui_hints(state) == {"options": [], "progress": None}
print("web chat checks passed")

# Edge cases from a real session: impossible answers are rejected on the spot and asked again
state, replies = run("motor", "10000", "co", "17")
assert state["schema"]["coverage_type"] == "comprehensive", state["schema"]  # unique start of an option
assert replies[-1] == "Drivers in Oman must be at least 18. How old is the driver?", replies[-1]
assert state["schema"]["driver_age"] is None
state, replies = run("motor", "10000", "co", "30", "-5")
assert replies[-1].startswith("That can't be a negative number. How many years of driving"), replies[-1]
state, replies = run("motor", "10000", "co", "20", "8")
assert replies[-1].startswith("A 20-year-old can have at most 2 years"), replies[-1]
state, replies = run("motor", "10000", "co", "30", "8", "-10000")
assert replies[-1].startswith("That can't be a negative number. How many accidents"), replies[-1]
state, replies = run("motor", "10000", "co", "30", "8", "0", "100000")
assert replies[-1].startswith("That's above the maximum of 60."), replies[-1]
state, replies = run("motor", "10000", "co", "30", "8", "0", "12")
assert replies[-1].startswith("Claim-free years can't be more than your 8 years"), replies[-1]
state, replies = run("motor", "10000", "co", "30", "8", "0", "5", "change my driver age to 15")
assert replies[-1] == "Drivers in Oman must be at least 18. Your quote hasn't changed.", replies[-1]
assert state["schema"]["driver_age"] == 30
state, replies = run("تأمين سفر", "0")
assert replies[-1].startswith("الحد الأدنى هو 1."), replies[-1]
assert len(utils.logger.read_history()) == 4 + 1 + 1  # the travel and motor quotes above; rejected answers log nothing
print("edge case checks passed")
