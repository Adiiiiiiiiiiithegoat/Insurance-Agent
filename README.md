# 🛡️ AI Insurance Assistant

An AI-powered insurance quote assistant that combines RAG (Retrieval-Augmented Generation), a deterministic pricing engine, and a conversational agent to deliver accurate, transparent insurance quotes.

---

## What It Does

- Collects user information conversationally, one question at a time
- Generates motor and life insurance quotes with full premium breakdowns
- Answers policy questions by searching real insurance documents
- Handles what-if scenarios — instantly shows how a change affects the premium
- Allows updating any value after a quote and instantly recalculates
- Gives premium ranges when the user is unsure of a specific value

---

## How It Works

```
User message
     ↓
Intent detection
     ↓                    ↓
Quote flow            Policy question
     ↓                    ↓
Data collection       RAG search
via conversation      (ChromaDB)
     ↓                    ↓
Pricing engine        AI answers from
calculates premium    real documents
     ↓
Transparent quote
with full breakdown
```

---

## Project Structure

```
insurance-assistant/
├── main.py                  # Main conversational agent
├── rag/
│   ├── loader.py            # PDF loading and chunking
│   └── retriever.py         # ChromaDB vector search
├── agent/
│   ├── schema.py            # Motor and life insurance schemas
│   └── collector.py         # Conversational data extraction
├── pricing/
│   ├── engine.py            # Motor insurance pricing engine
│   ├── rules.yaml           # Motor pricing rules (editable)
│   ├── life_engine.py       # Life insurance pricing engine
│   └── life_rules.yaml      # Life pricing rules (editable)
└── data/
    └── pdfs/                # Insurance policy PDFs for RAG
```

---

## Tech Stack

| Component | Technology |
|---|---|
| Language | Python 3.10+ |
| AI Model | Groq (llama-3.1-8b-instant) |
| Embeddings | sentence-transformers (all-MiniLM-L6-v2) |
| Vector Database | ChromaDB (local) |
| RAG Framework | LangChain |
| PDF Processing | PyPDF |

---

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/Adiiiiiiiiiiithegoat/insurance-assistant.git
cd insurance-assistant
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Add your API key

Create a `.env` file in the project root:

```
GROQ_API_KEY=your_groq_api_key_here
```

Get a free Groq API key at **https://console.groq.com**

### 4. Add insurance PDFs

Place motor or life insurance policy PDFs in `data/pdfs/`. The system includes pre-built pricing guides for both motor and life insurance.

### 5. Run

```bash
python main.py
```

---

## Pricing Engine

All pricing rules are defined in editable YAML config files — no AI involvement in the calculation.

**Motor insurance factors:** base rate, age loading, experience loading, accident history, no claims discount, add-ons, VAT

**Life insurance factors:** coverage amount, policy type, age, gender, smoker status, health class, occupation risk, riders, VAT
