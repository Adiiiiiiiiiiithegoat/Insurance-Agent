"""Quote history: one JSON object per line in quote_history.jsonl (git-ignored: holds customer data)."""
import json
import os
import threading
from datetime import datetime, timezone

HISTORY_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "quote_history.jsonl")
_lock = threading.Lock()


def log_quote(schema, premium, premium_max=None):
    entry = {
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "type": schema.get("type"),
        "premium": premium,
        "premium_max": premium_max,  # set only for range quotes
        "inputs": {k: v for k, v in schema.items() if k != "type" and not k.startswith("_")},
    }
    try:
        with _lock, open(HISTORY_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError as e:  # never lose the customer's quote because logging failed
        print(f"[quote log] {e}")


def read_history(limit=500):
    """Newest first."""
    if not os.path.exists(HISTORY_PATH):
        return []
    with open(HISTORY_PATH, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    return rows[::-1][:limit]
