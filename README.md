# Insurance Agent

An AI insurance assistant for Oman that gives quotes for **motor, life, home, health and travel** insurance and answers policy questions from real policy documents. It works in **English and Arabic**. You can use it from the terminal, as a chat widget you embed on any website, or through an admin panel for editing prices and viewing quote history.

Prices are never guessed by the AI. Every premium comes from a deterministic pricing engine driven by editable YAML rules, and the breakdown is shown exactly as calculated.

## What it does

- **Conversational quoting.** It asks one question at a time. Plain answers ("10000", "villa", "yes", "لا", "٣٥") are read by rules; free text ("I'm 30 with 8 years driving") goes to the model.
- **Policy Q&A (RAG).** It searches the PDFs in `data/pdfs/` and answers from the excerpts it finds.
- **What-if.** "What if I had 1 accident?" gives the new premium and the difference.
- **Updates.** "Change my car value to 15000" re-quotes.
- **Range quotes.** If you're unsure of your claim-free years, it gives a price range.
- **Arabic.** Write in Arabic and the replies come in Arabic. Arabic digits and common Gulf answers are understood.
- **Quote history.** Every quote is logged to `quote_history.jsonl` and shown in the admin dashboard.

## Run it

```bash
pip install -r requirements.txt
cp .env.example .env            # add GROQ_API_KEY (or OPENROUTER_API_KEY), and ADMIN_PASSWORD
python main.py                  # terminal chat
uvicorn server:app --port 8000  # web: demo page + widget at http://localhost:8000
```

- **Admin panel:** `http://localhost:8000/admin`. Log in as user `admin` with your `ADMIN_PASSWORD`.
- **Embed the widget on any site:**
  ```html
  <script src="https://YOUR-SERVER/widget.js" defer></script>
  ```
  Then list that site in `ALLOWED_ORIGINS`.
- **First run:** builds the vector store from `data/pdfs/` (about a minute).

## Checks

```bash
python test_agent.py   # pricing maths + full quote conversations with the LLM switched off
```

## Pricing

| Product | Rules file | Main factors |
|---|---|---|
| Motor | `pricing/rules.yaml` | 2.5% of car value (comprehensive) or OMR 100 flat (third party); age, experience and accident loadings; no-claims discount up to 20%; add-ons |
| Life | `pricing/life_rules.yaml` | OMR 1.20 per 1,000 cover; policy type, term, age, gender, smoker (2.5x), health, occupation; riders |
| Home | `pricing/products/home.yaml` | building + contents value; property type, alarm discount, past claims; add-ons |
| Health | `pricing/products/health.yaml` | plan level, age band, smoker, pre-existing conditions; per member; add-ons |
| Travel | `pricing/products/travel.yaml` | trip days, destination, oldest traveller's age; per traveller; add-ons |

All products add 5% VAT and have a minimum premium. **Adding a new insurance type** takes no code: copy `pricing/products/travel.yaml`, rename it and edit the fields, questions and factors. It shows up in the chat and the admin panel automatically.

When you save rules in the admin panel, it prices a sample customer first. If the new rules break pricing, the file is left unchanged.

## Project structure

```
main.py              conversation logic + terminal chat
server.py            FastAPI: /api/chat, widget, admin API
llm.py               one OpenAI-compatible client (OpenRouter or Groq)
agent/schema.py      what each quote needs; value clean-up
agent/collector.py   questions, rule-based answer parsing, LLM extraction
pricing/engine.py    motor pricing       pricing/life_engine.py   life pricing
pricing/generic.py   YAML-driven pricing for home / health / travel (and any new type)
rag/                 PDF loading + ChromaDB search
utils/logger.py      quote history
web/                 widget.js, demo page, admin page
test_agent.py        self-check
```

## Tech

Python 3.10+, FastAPI, LangChain + ChromaDB + sentence-transformers (all-MiniLM-L6-v2) for RAG, and any OpenAI-compatible LLM: Qwen 3.8 27B on Groq by default (reasoning off, ~0.4s per call), which you can change with `LLM_MODEL`. If that model is rate-limited, each call retries once on `openai/gpt-oss-20b` (`LLM_FALLBACK_MODEL`), which has its own allowance on Groq.

**Limits to know about**

- **Groq free tier:** about 1,000 output tokens a minute per model, which is enough for testing and a demo. For real traffic, move to Groq's paid Developer tier.
- **Chat rate limit:** each visitor IP gets `CHAT_RATE_LIMIT` messages a minute (default 15).

## Not included yet

- Sessions are in memory, so a server restart clears open chats. Move them to Redis if you run several servers.
- The rate limit is per process and keyed on the direct client IP. Behind a proxy or load balancer, key it on `X-Forwarded-For` instead.
- Policy Q&A only knows the motor and life PDFs. Add home, health and travel policy PDFs to `data/pdfs/` and delete `vectorstore/` to rebuild.

MIT License.
