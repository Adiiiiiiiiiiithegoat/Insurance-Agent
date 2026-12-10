"""Web backend: chat API for the widget, plus the admin panel.
Run: uvicorn server:app --port 8000   (then open http://localhost:8000)"""
import os
import secrets
import time
import uuid
from collections import defaultdict, deque

import yaml
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel, Field

import main
from pricing import engine, generic, life_engine
from utils.logger import read_history

ROOT = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(ROOT, "web")

app = FastAPI(title="Insurance Agent")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("ALLOWED_ORIGINS", "*").split(","),
                   allow_methods=["GET", "POST"], allow_headers=["Content-Type"])

# ponytail: in-memory sessions, lost on restart and not shared across workers; move to Redis if scaled out
sessions = {}
MAX_SESSIONS = 1000

# Every message costs LLM tokens, so cap messages per visitor IP per minute.
# ponytail: per-process and keyed on the direct client IP; behind a proxy, key on X-Forwarded-For instead
RATE_LIMIT = int(os.getenv("CHAT_RATE_LIMIT", "15"))
_hits = defaultdict(deque)


def rate_limit(request: Request):
    now = time.monotonic()
    if len(_hits) > 10_000:
        _hits.clear()
    q = _hits[request.client.host if request.client else "?"]
    while q and now - q[0] > 60:
        q.popleft()
    if len(q) >= RATE_LIMIT:
        raise HTTPException(429, "Too many messages. Please wait a minute and try again.")
    q.append(now)


# ── Chat API ─────────────────────────────────────────────────────────────────

class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    session_id: str | None = Field(default=None, max_length=64)


@app.post("/api/chat", dependencies=[Depends(rate_limit)])
def chat(body: ChatIn):
    sid = body.session_id if body.session_id in sessions else uuid.uuid4().hex
    if sid not in sessions:
        if len(sessions) >= MAX_SESSIONS:
            sessions.pop(next(iter(sessions)))  # drop the oldest
        sessions[sid] = main.new_session()
    reply = main.handle_turn(sessions[sid], body.message)
    return {"session_id": sid, "reply": reply, "lang": sessions[sid]["lang"]}


@app.get("/")
def demo_page():
    return FileResponse(os.path.join(WEB, "index.html"))


@app.get("/widget.js")
def widget():
    return FileResponse(os.path.join(WEB, "widget.js"), media_type="application/javascript")


# ── Admin ────────────────────────────────────────────────────────────────────

def admin(creds: HTTPBasicCredentials = Depends(HTTPBasic())):
    password = os.getenv("ADMIN_PASSWORD")
    if not password:
        raise HTTPException(503, "Admin is disabled: set ADMIN_PASSWORD in .env")
    ok = secrets.compare_digest(creds.username.encode(), b"admin") & \
        secrets.compare_digest(creds.password.encode(), password.encode())
    if not ok:
        raise HTTPException(401, "Wrong username or password", headers={"WWW-Authenticate": "Basic"})


def rule_files():
    """Editable rule files: name -> path."""
    files = {"motor": os.path.join(ROOT, "pricing", "rules.yaml"),
             "life": os.path.join(ROOT, "pricing", "life_rules.yaml")}
    files.update({p: os.path.join(generic.PRODUCTS_DIR, f"{p}.yaml") for p in generic.products()})
    return files


def clear_rule_caches():
    engine._rules = None
    life_engine._rules = None
    generic.clear_cache()


SAMPLES = {
    "motor": {"type": "motor", "car_value": 10000, "coverage_type": "comprehensive", "driver_age": 23,
              "experience_years": 2, "accidents_last_3_years": 1, "claim_free_years": 3,
              "addons": ["agency_repair", "gcc_extension", "roadside_assistance", "personal_accident",
                         "natural_perils"]},
    "life": {"type": "life", "coverage_amount": 50000, "policy_type": "term", "term_years": 20, "age": 35,
             "gender": "female", "smoker": True, "health_class": "average", "occupation_risk": "high_risk",
             "riders": ["accidental_death_benefit", "critical_illness", "disability_waiver", "child_term_rider"]},
}


@app.get("/admin", dependencies=[Depends(admin)])
def admin_page():
    return FileResponse(os.path.join(WEB, "admin.html"))


@app.get("/admin/api/rules", dependencies=[Depends(admin)])
def list_rules():
    return {name: open(path, encoding="utf-8").read() for name, path in rule_files().items()}


class RulesIn(BaseModel):
    text: str = Field(max_length=100_000)


@app.post("/admin/api/rules/{name}", dependencies=[Depends(admin)])
def save_rules(name: str, body: RulesIn):
    path = rule_files().get(name)
    if not path:
        raise HTTPException(404, "Unknown product")
    try:
        if not isinstance(yaml.safe_load(body.text), dict):
            raise ValueError("Rules must be a YAML mapping")
    except (yaml.YAMLError, ValueError) as e:
        raise HTTPException(400, f"Invalid YAML: {e}")

    old = open(path, encoding="utf-8", newline="").read()
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(body.text)
    clear_rule_caches()
    try:  # price a sample customer with the new rules; put the old file back if that fails
        premium = main.price(SAMPLES.get(name) or generic.sample(name))
    except Exception as e:
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(old)
        clear_rule_caches()
        raise HTTPException(400, f"Rules saved nothing: pricing a sample quote failed ({type(e).__name__}: {e})")
    return {"ok": True, "sample_premium": premium}


@app.get("/admin/api/history", dependencies=[Depends(admin)])
def history():
    return read_history()
