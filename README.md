# Insurance Agent

**Try it live → [insurance-agent-lemon-kappa.vercel.app](https://insurance-agent-lemon-kappa.vercel.app)**

An AI insurance assistant for Oman that gives quotes for **motor, life, home, health and travel** insurance and answers policy questions from real policy documents. It works in **English and Arabic**. You can use it as a full-page chat website, as a chat bubble embedded on any site, or from the terminal. An admin panel handles price edits and quote history.

Prices are never guessed by the AI. Every premium comes from a deterministic pricing engine driven by editable YAML rules, and the breakdown is shown exactly as calculated.

![Welcome screen: pick motor, life, home, health or travel, or ask a policy question](docs/welcome.png)

<table><tr>
<td width="62%"><img src="docs/quote.png" alt="Motor quote card with the total, the price breakdown and what-if actions"></td>
<td><img src="docs/arabic-mobile.png" alt="Travel quote in Arabic on a phone, right-to-left"></td>
</tr></table>

## What it does

- **Conversational quoting.** It asks one question at a time, with tap-to-answer options and a progress bar. Plain answers ("10000", "villa", "yes", "لا", "٣٥") are read by rules; free text ("I'm 30 with 8 years driving") goes to the model.
- **Quote card.** The total up front, then how it was priced line by line, your details, and one-tap what-if and new-quote actions.
- **Policy Q&A (RAG).** It keyword-searches (BM25) the motor policy and pricing PDFs in `data/pdfs/` and the home, health and travel guides in `data/guides/`, and answers from the excerpts it finds. Arabic questions are translated to English for the search.
- **What-if.** "What if I had 1 accident?" gives the new premium and the difference.
- **Updates.** "Change my car value to 15000" re-quotes.
- **Range quotes.** If you're unsure of your claim-free years, it gives a price range.
- **Arabic.** Switch with one tap, or just write in Arabic. The whole interface flips right-to-left, quote cards included. Arabic digits and common Gulf answers are understood.
- **Works everywhere.** Light and dark mode follow the device, it works on phones, and it respects reduced motion.
- **Quote history.** Every quote is logged (Postgres when deployed, `quote_history.jsonl` locally) and shown in the admin dashboard.

## Run it

```bash
pip install -r requirements-dev.txt
cp .env.example .env            # add GROQ_API_KEY (or OPENROUTER_API_KEY), and ADMIN_PASSWORD
python main.py                  # terminal chat
uvicorn server:app --port 8000  # website at http://localhost:8000
```

- **Full-page chat:** `/`. **Bubble demo:** `/embed.html`. **Admin panel:** `/admin` (user `admin`, password `ADMIN_PASSWORD`).
- **Embed the bubble on any site:**
  ```html
  <script src="https://insurance-agent-lemon-kappa.vercel.app/widget.js" defer></script>
  ```
  Then list that site in `ALLOWED_ORIGINS`.
- **Changed a policy PDF or guide?** Run `python -m rag.build_chunks` and commit `rag/chunks.json`.
- **Locally**, history and rule edits go to files. Set `DATABASE_URL` to use Postgres instead.

## Deploy (Vercel)

It's set up as a Vercel project with a Neon Postgres database from the Vercel Marketplace.

```bash
vercel deploy --prod
```

- `pyproject.toml` lists the runtime dependencies and points Vercel at `server:app`.
- `public/` (chat page and widget) is served from Vercel's CDN.
- **Environment variables on Vercel:** `GROQ_API_KEY`, `ADMIN_PASSWORD`, `SESSION_SECRET` (signs chat state; must stay the same across deploys) and `DATABASE_URL` (set by the Neon integration).
- The server keeps nothing in memory. Each chat's state travels with the browser, signed and compressed.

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
| Health | `pricing/products/health.yaml` | OMR 300 per member (standard plan, age 31–40); plan level (basic x0.45, premium x2.5), age band, smoker, pre-existing conditions; add-ons |
| Travel | `pricing/products/travel.yaml` | trip days, destination, oldest traveller's age; per traveller; add-ons |

All products add 5% VAT and have a minimum premium. **Adding a new insurance type** takes no code: copy `pricing/products/travel.yaml`, rename it and edit the fields, questions and factors. It shows up in the chat and the admin panel automatically.

When you save rules in the admin panel, it prices a sample customer first, and only saves if that works. Saved edits live in the database and override the YAML files. Other server instances pick them up within a minute.

## Project structure

```
main.py              conversation logic + terminal chat
server.py            FastAPI: /api/chat (signed state), admin API
storage.py           quote history + rule edits: Postgres or local files
llm.py               one OpenAI-compatible client (Groq or OpenRouter), with fallback model
agent/schema.py      what each quote needs; value clean-up
agent/collector.py   questions, rule-based answer parsing, LLM extraction
pricing/engine.py    motor pricing       pricing/life_engine.py   life pricing
pricing/generic.py   YAML-driven pricing for home / health / travel (and any new type)
rag/                 build_chunks.py (PDFs + guides -> chunks.json) + BM25 search
utils/logger.py      quote history
public/              full-page chat, widget.js, embed demo (CDN)
web/admin.html       admin panel (behind the password)
test_agent.py        self-check
```

## Tech

Python 3.12, FastAPI, Postgres (Neon) via psycopg, BM25 keyword search for RAG, and any OpenAI-compatible LLM: Qwen 3.8 27B on Groq by default (reasoning off, ~0.4s per call), which you can change with `LLM_MODEL`. If that model is rate-limited, each call retries once on `openai/gpt-oss-20b` (`LLM_FALLBACK_MODEL`), which has its own allowance on Groq.

**Limits to know about**

- **Groq free tier:** about 1,000 output tokens a minute per model, which is enough for testing and a demo. For real traffic, move to Groq's paid Developer tier.
- **Chat rate limit:** each visitor IP gets `CHAT_RATE_LIMIT` messages a minute (default 15). On Vercel this is counted per instance. For a hard global cap, add a Vercel Firewall rate-limit rule on `/api/chat`.
- **Neon free tier** sleeps when idle, so the first quote after a quiet spell takes a few extra seconds.

## Not included yet

- Reloading the page starts a new chat.
- Prices are calibrated to published Oman market ranges (Dec 2026), not to one insurer's rate card. Check them with an insurer before quoting for real.
- The home, health and travel guides describe this assistant's own products. Replace them with an insurer's policy wording if you sell a real policy.
- The guides state the current prices, so update them if you change prices in the admin panel.

MIT License.
