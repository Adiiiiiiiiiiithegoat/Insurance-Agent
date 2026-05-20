from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
import os


def load_and_chunk_pdf(pdf_path, chunk_size=1000, chunk_overlap=100):
    print(f"Loading PDF: {pdf_path}")
    loader = PyPDFLoader(pdf_path)
    pages = loader.load()
    print(f"Loaded {len(pages)} pages")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap
    )
    chunks = splitter.split_documents(pages)
    print(f"Split into {len(chunks)} chunks")
    return chunks


def load_all_pdfs(pdf_folder=None):
    if pdf_folder is None:
        # Absolute path so it works from any working directory
        pdf_folder = os.path.normpath(
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "pdfs")
        )

    all_chunks = []

    # sorted() ensures deterministic chunk ordering across machines/OS
    for filename in sorted(os.listdir(pdf_folder)):
        if filename.endswith(".pdf"):
            pdf_path = os.path.join(pdf_folder, filename)
            chunks = load_and_chunk_pdf(pdf_path)
            all_chunks.extend(chunks)

    print(f"\nTotal chunks from all PDFs: {len(all_chunks)}")
    return all_chunks


if __name__ == "__main__":
    chunks = load_all_pdfs()
    for i, chunk in enumerate(chunks[:3]):
        print(f"\n--- Chunk {i+1} ---")
        print(chunk.page_content)
        print(f"Source: {chunk.metadata}")
