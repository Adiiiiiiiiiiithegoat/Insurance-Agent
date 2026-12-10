"""Where quote history and admin rule edits live.
Postgres when DATABASE_URL is set (Vercel + Neon), plain files otherwise (local runs)."""
import functools
import json
import os
import threading
import time
from datetime import datetime, timezone

import yaml

ROOT = os.path.dirname(os.path.abspath(__file__))
HISTORY_PATH = os.path.join(ROOT, "quote_history.jsonl")
_lock = threading.Lock()
_ready = False


def _db():
    url = os.getenv("DATABASE_URL")
    if not url:
        return None
    import psycopg  # only needed when a database is configured
    global _ready
    conn = psycopg.connect(url, autocommit=True, connect_timeout=10)
    if not _ready:
        conn.execute("""CREATE TABLE IF NOT EXISTS quotes (
            id BIGSERIAL PRIMARY KEY, time TIMESTAMPTZ NOT NULL DEFAULT now(), type TEXT,
            premium NUMERIC, premium_max NUMERIC, inputs JSONB)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS rules (
            name TEXT PRIMARY KEY, yaml TEXT NOT NULL, updated_at TIMESTAMPTZ NOT NULL DEFAULT now())""")
        _ready = True
    return conn


# ── Quote history ────────────────────────────────────────────────────────────

def add_quote(entry):
    conn = _db()
    if conn:
        with conn:
            conn.execute("INSERT INTO quotes (type, premium, premium_max, inputs) VALUES (%s, %s, %s, %s)",
                         (entry["type"], entry["premium"], entry["premium_max"], json.dumps(entry["inputs"])))
        return
    with _lock, open(HISTORY_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps({"time": datetime.now(timezone.utc).isoformat(timespec="seconds"), **entry},
                           ensure_ascii=False) + "\n")


def quotes(limit=500):
    """Newest first."""
    conn = _db()
    if conn:
        with conn:
            rows = conn.execute("SELECT time, type, premium, premium_max, inputs FROM quotes "
                                "ORDER BY id DESC LIMIT %s", (limit,)).fetchall()
        return [{"time": t.isoformat(timespec="seconds"), "type": ty, "premium": float(p),
                 "premium_max": float(pm) if pm is not None else None, "inputs": i}
                for t, ty, p, pm, i in rows]
    if not os.path.exists(HISTORY_PATH):
        return []
    with open(HISTORY_PATH, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()][::-1][:limit]


# ── Pricing rules: an admin edit overrides the YAML file shipped with the code ─

_rules_cache = {}  # name -> (text, fetched_at)
RULES_TTL = 60  # seconds; other instances pick up an admin edit within this (fewer DB wake-ups)


def rules_text(name, path):
    hit = _rules_cache.get(name)
    if hit and time.monotonic() - hit[1] < RULES_TTL:
        return hit[0]
    text = None
    conn = _db()
    if conn:
        with conn:
            row = conn.execute("SELECT yaml FROM rules WHERE name = %s", (name,)).fetchone()
        text = row[0] if row else None
    if text is None:
        with open(path, encoding="utf-8", newline="") as f:
            text = f.read()
    _rules_cache[name] = (text, time.monotonic())
    return text


def try_rules(name, text):
    """Use `text` for `name` in this process only (to test it before saving). Returns the previous cache entry."""
    previous = _rules_cache.get(name)
    _rules_cache[name] = (text, time.monotonic())
    return previous


def restore_rules(name, previous):
    if previous is None:
        _rules_cache.pop(name, None)
    else:
        _rules_cache[name] = previous


def save_rules(name, text, path):
    conn = _db()
    if conn:
        with conn:
            conn.execute("INSERT INTO rules (name, yaml) VALUES (%s, %s) ON CONFLICT (name) "
                         "DO UPDATE SET yaml = EXCLUDED.yaml, updated_at = now()", (name, text))
    else:
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
    _rules_cache[name] = (text, time.monotonic())


@functools.lru_cache(maxsize=64)
def _parse(text):
    return yaml.safe_load(text)


def rules(name, path):
    """Parsed pricing rules for one product (treat as read-only: the dict is shared)."""
    return _parse(rules_text(name, path))
