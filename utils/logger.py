"""Quote history (holds customer data: Postgres on Vercel, git-ignored quote_history.jsonl locally)."""
import storage


def log_quote(schema, premium, premium_max=None):
    entry = {
        "type": schema.get("type"),
        "premium": premium,
        "premium_max": premium_max,  # set only for range quotes
        "inputs": {k: v for k, v in schema.items() if k != "type" and not k.startswith("_")},
    }
    try:
        storage.add_quote(entry)
    except Exception as e:  # never lose the customer's quote because logging failed
        print(f"[quote log] {e}")


def read_history(limit=500):
    return storage.quotes(limit)
