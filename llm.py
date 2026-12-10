"""One LLM client for the whole app. OpenAI-compatible: OpenRouter or Groq."""
import contextvars
import json
import os

import requests
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

if os.getenv("GROQ_API_KEY"):
    URL = "https://api.groq.com/openai/v1/chat/completions"
    KEY = os.getenv("GROQ_API_KEY")
    MODEL = os.getenv("LLM_MODEL") or "qwen/qwen3.8-27b"
    # Used once when MODEL is rate-limited (429). Each Groq model has its own per-minute allowance.
    FALLBACK_MODEL = os.getenv("LLM_FALLBACK_MODEL", "openai/gpt-oss-20b")
else:
    URL = "https://openrouter.ai/api/v1/chat/completions"
    KEY = os.getenv("OPENROUTER_API_KEY")
    MODEL = os.getenv("LLM_MODEL") or "meta-llama/llama-3.1-8b-instruct"
    FALLBACK_MODEL = os.getenv("LLM_FALLBACK_MODEL", "")


def _params(model, max_tokens):
    """Reasoning models think before answering; keep that off/short so tiny budgets still get an answer."""
    if "qwen3" in model and "groq" in URL:
        return {"reasoning_effort": "none"}, max_tokens
    if "gpt-oss" in model:
        return {"reasoning_effort": "low", "include_reasoning": False}, max_tokens + 300
    return {}, max_tokens


# Language of the current conversation turn ("en" or "ar"), set per request.
LANG = contextvars.ContextVar("lang", default="en")


def ask(messages, max_tokens=100, temperature=0, reply=False):
    """Call the model. Returns non-empty text or None.
    reply=True marks customer-facing text: it gets answered in the user's language."""
    if reply and LANG.get() == "ar":
        messages = messages + [{"role": "system", "content":
                                "Reply in Arabic (Modern Standard Arabic). Keep numbers and OMR amounts as digits."}]
    for model in [MODEL] + ([FALLBACK_MODEL] if FALLBACK_MODEL else []):
        extra, budget = _params(model, max_tokens)
        try:
            r = requests.post(URL, headers={"Authorization": f"Bearer {KEY}"},
                              json={"model": model, "messages": messages,
                                    "max_tokens": budget, "temperature": temperature, **extra},
                              timeout=60)
            if r.status_code == 429:
                print(f"[LLM] {model} rate-limited, trying fallback")
                continue
            if r.status_code != 200:
                print(f"[LLM error] HTTP {r.status_code}: {r.text[:200]}")
                return None
            content = r.json()["choices"][0]["message"]["content"]
            return content if content and content.strip() else None
        except (requests.exceptions.RequestException, ValueError, KeyError, IndexError) as e:
            print(f"[LLM error] {e}")
            return None
    return None


def ask_json(messages, max_tokens=150, context=""):
    """Call the model and parse a JSON object out of its answer. Returns dict/list or None."""
    raw = ask(messages, max_tokens=max_tokens)
    if not raw:
        return None
    starts = [i for i in (raw.find("{"), raw.find("[")) if i != -1]
    if not starts:
        return None
    try:
        # raw_decode ignores trailing prose / closing ``` fences
        return json.JSONDecoder().raw_decode(raw[min(starts):])[0]
    except json.JSONDecodeError:
        if context:
            print(f"[{context}] JSON parse failed. Raw: {raw[:200]!r}")
        return None
