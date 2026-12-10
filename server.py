"""Web backend: chat API, admin panel. Runs on Vercel (serverless) or locally:
    uvicorn server:app --port 8000   (then open http://localhost:8000)
Pages in public/ are served by Vercel's CDN; locally this app serves them itself."""
import base64
import hashlib
import hmac
import json
import os
import secrets
import time
import zlib
from collections import defaultdict, deque
from typing import Literal

import yaml
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel, Field

import main
import storage
from pricing import engine, generic, life_engine
from utils.logger import read_history

ROOT = os.path.dirname(os.path.abspath(__file__))

app = FastAPI(title="Insurance Agent")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("ALLOWED_ORIGINS", "*").split(","),
                   allow_methods=["GET", "POST"], allow_headers=["Content-Type"])


# ── Conversation state lives in the browser, signed so it can't be edited ────
# Serverless instances share no memory, so the server keeps nothing between messages.

SECRET = (os.getenv("SESSION_SECRET") or secrets.token_hex(32)).encode()
if not os.getenv("SESSION_SECRET") and os.getenv("VERCEL"):
    print("[warn] SESSION_SECRET is not set: conversations will reset between instances")


def pack(state):
    body = base64.urlsafe_b64encode(zlib.compress(json.dumps(state, ensure_ascii=False).encode())).decode()
    return body + "." + hmac.new(SECRET, body.encode(), hashlib.sha256).hexdigest()


def unpack(token):
    """The state, or a fresh session if the token is missing, tampered with, or unreadable."""
    try:
        body, sig = token.rsplit(".", 1)
        if hmac.compare_digest(sig, hmac.new(SECRET, body.encode(), hashlib.sha256).hexdigest()):
            return json.loads(zlib.decompress(base64.urlsafe_b64decode(body)))
    except (AttributeError, ValueError, zlib.error):
        pass
    return main.new_session()


# Every message costs LLM tokens, so cap messages per visitor IP per minute.
# ponytail: per instance only; for a hard global cap add a Vercel Firewall rate-limit rule on /api/chat
RATE_LIMIT = int(os.getenv("CHAT_RATE_LIMIT", "15"))
_hits = defaultdict(deque)


def rate_limit(request: Request):
    now = time.monotonic()
    if len(_hits) > 10_000:
        _hits.clear()
    ip = (request.headers.get("x-forwarded-for") or (request.client.host if request.client else "?")).split(",")[0]
    q = _hits[ip.strip()]
    while q and now - q[0] > 60:
        q.popleft()
    if len(q) >= RATE_LIMIT:
        raise HTTPException(429, "Too many messages. Please wait a minute and try again.")
    q.append(now)


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    state: str | None = Field(default=None, max_length=300_000)
    lang: Literal["en", "ar"] | None = None  # sent with tapped options and the language toggle


@app.post("/api/chat", dependencies=[Depends(rate_limit)])
def chat(body: ChatIn):
    state = unpack(body.state)
    reply = main.handle_turn(state, body.message, body.lang)
    return {"reply": reply, "lang": state["lang"], "state": pack(state),
            "quote": main.LAST_QUOTE.get(), **main.ui_hints(state)}


# ── Admin ────────────────────────────────────────────────────────────────────

def admin(creds: HTTPBasicCredentials = Depends(HTTPBasic())):
    password = os.getenv("ADMIN_PASSWORD")
    if not password:
        raise HTTPException(503, "Admin is disabled: set ADMIN_PASSWORD")
    ok = secrets.compare_digest(creds.username.encode(), b"admin") & \
        secrets.compare_digest(creds.password.encode(), password.encode())
    if not ok:
        raise HTTPException(401, "Wrong username or password", headers={"WWW-Authenticate": "Basic"})


def rule_files():
    """Editable products: name -> YAML file shipped with the code."""
    files = {"motor": engine.RULES_PATH, "life": life_engine.RULES_PATH}
    files.update({p: generic.path(p) for p in generic.products()})
    return files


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
    return FileResponse(os.path.join(ROOT, "web", "admin.html"))


@app.get("/admin/api/rules", dependencies=[Depends(admin)])
def list_rules():
    return {name: storage.rules_text(name, path) for name, path in rule_files().items()}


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

    previous = storage.try_rules(name, body.text)
    try:  # price a sample customer with the new rules before saving anything
        premium = main.price(SAMPLES.get(name) or generic.sample(name))
    except Exception as e:
        storage.restore_rules(name, previous)
        raise HTTPException(400, f"Nothing saved: pricing a sample quote failed ({type(e).__name__}: {e})")
    storage.save_rules(name, body.text, path)
    return {"ok": True, "sample_premium": premium}


@app.get("/admin/api/history", dependencies=[Depends(admin)])
def history():
    return read_history()


# Locally, serve the website too (on Vercel the CDN serves public/ and this is skipped).
if not os.getenv("VERCEL"):
    from fastapi.staticfiles import StaticFiles
    app.mount("/", StaticFiles(directory=os.path.join(ROOT, "public"), html=True), name="public")
