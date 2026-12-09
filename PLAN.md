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
- [ ] Live LLM smoke test: needs a working key (OpenRouter credit or new Groq key)
- [ ] Look over the widget and admin page in a browser

## Before going public
- [ ] Rate-limit /api/chat
- [ ] Home, health and travel policy PDFs for Q&A
