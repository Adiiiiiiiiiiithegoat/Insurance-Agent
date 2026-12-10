# Insurance Agent — Plan

## Done before (May 2026)
- [x] Conversational motor + life quotes
- [x] RAG policy Q&A over PDFs (ChromaDB)
- [x] What-if, quote updates, range quotes

## Repo hygiene
- [x] Add requirements.txt and .env.example
- [x] Stop git corrupting PDFs (.gitattributes)
- [x] One LLM client, OpenRouter or Groq (Groq key is dead)
- [x] Fix crash when quote type is unclear
- [x] README in markdown, drop stale README.pdf

## Roadmap
- [x] Quote history logging (utils/logger.py)
- [x] Home, health and travel insurance (YAML-driven engine)
- [x] Arabic language support
- [x] FastAPI backend
- [x] Embeddable chat widget
- [x] Admin panel for editing pricing rules
- [x] Quote history dashboard

## Reliability fixes (found in live test)
- [x] Fixed questions instead of LLM-written ones (model asked wrong fields)
- [x] Rule-based answer parsing; model misread "100000" as a question
- [x] Quote shown exactly as calculated (model misquoted totals)
- [x] Re-ask instead of skipping when an answer isn't understood

## Verify
- [x] Self-check passes: pricing + full conversations offline (test_agent.py)
- [x] Server checks: admin auth, rule save + rollback, history, chat API
- [x] Live LLM smoke test on Groq: all five products, what-if, update, policy Q&A, Arabic
- [x] Look over the site in a browser (headless Edge screenshots)

## Second pass (live test on Groq, Dec 10)
- [x] Switch to Qwen 3.8 27B: Groq retired the Llama models
- [x] Fall back to gpt-oss-20b when the main model is rate-limited
- [x] Fix: "no" during the age question saved age 0
- [x] Parse answers against the question actually asked
- [x] Read one number in a short sentence; occupation risk words
- [x] Shorter customer answers (free tier is 1,000 output tokens/min)

## Vercel deploy
- [x] Full-page chat website (public/, served by Vercel's CDN)
- [x] Stateless sessions: signed state round-trips through the browser
- [x] Quote history + rule edits in Postgres (files when run locally)
- [x] Lightweight policy search (BM25 over pre-extracted text; drop torch/Chroma)
- [x] pyproject.toml + vercel.json for the FastAPI entrypoint
- [x] Provision Neon Postgres, set env vars, deploy
- [x] Live check on the deployed URL

## Redesign (Dec 10)
- [x] API returns quick-reply options, progress and a structured quote
- [x] Welcome screen with product cards; EN/عربي toggle with full RTL
- [x] Quote card: big total, aligned breakdown, details, what-if actions
- [x] Tap-to-answer chips, progress bar, typing dots, new-quote button
- [x] Dark mode, refined palette and type, mobile polish
- [x] Arabic quote cards: labels and values translated
- [x] Fix: digit-only answers flipped an Arabic chat to English
- [x] README with screenshot + live link; GitHub About section

## Answer checks (Dec 10)
- [x] Check each answer as it arrives; ask again with the reason
- [x] Negative numbers read as negative ("-5" was read as 5)
- [x] Drivers 18+, experience <= age - 18, claim-free years <= experience
- [x] Unique start of an option counts ("co" -> comprehensive)
- [x] Updates with impossible values are refused; quote unchanged
- [x] "change my ..." / "what if ..." detected without a model call

## Visual identity (Dec 10)
- [x] Sand, navy and gold palette; deep-ink dark mode
- [x] Fraunces + Manrope type, IBM Plex Sans Arabic
- [x] Omani star pattern; navy quote ticket; rewritten copy (EN + AR)

## Before going public
- [x] Rate-limit /api/chat
- [x] Review home, health and travel prices against Oman market (health raised)
- [x] Home, health and travel guides for Q&A (data/guides, indexed)
- [ ] Groq paid tier for real traffic
