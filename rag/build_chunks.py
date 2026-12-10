"""Extract the policy PDFs in data/pdfs/ into rag/chunks.json (run after adding or changing a PDF):
    python -m rag.build_chunks
Done ahead of time so the deployed app needs no PDF or ML libraries."""
import json
import os

from pypdf import PdfReader

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF_DIR = os.path.join(ROOT, "data", "pdfs")
OUT = os.path.join(ROOT, "rag", "chunks.json")
SIZE, OVERLAP = 1000, 100


def chunk(text):
    """~1000-character pieces with 100 characters of overlap, cut at whitespace where possible."""
    text = " ".join(text.split())
    pieces, start = [], 0
    while start < len(text):
        end = min(start + SIZE, len(text))
        if end < len(text):
            end = text.rfind(" ", start + SIZE // 2, end) + 1 or end
        pieces.append(text[start:end].strip())
        if end >= len(text):
            break
        start = max(end - OVERLAP, start + 1)
    return [p for p in pieces if p]


def main():
    chunks = []
    for name in sorted(f for f in os.listdir(PDF_DIR) if f.lower().endswith(".pdf")):
        for page_no, page in enumerate(PdfReader(os.path.join(PDF_DIR, name)).pages):
            for piece in chunk(page.extract_text() or ""):
                chunks.append({"text": piece, "source": name, "page": page_no})
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False)
    print(f"{len(chunks)} chunks from {PDF_DIR} -> {OUT}")


if __name__ == "__main__":
    main()
