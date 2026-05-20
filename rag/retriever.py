from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from rag.loader import load_all_pdfs
import os

# Absolute path — works regardless of which directory the app is launched from
VECTORSTORE_PATH = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "vectorstore")
)

# Renamed: stores all insurance types, not just motor
COLLECTION_NAME = "insurance_policies"

# ── Singletons: load once, reuse forever ─────────────────────────────────────
_vectorstore = None
_embeddings = None


def get_embedding_model():
    """Load embedding model once and cache it."""
    global _embeddings
    if _embeddings is None:
        print("Loading embedding model...")
        _embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2"
        )
        print("Embedding model loaded!")
    return _embeddings


def build_vectorstore():
    print("Building vectorstore from PDFs...")
    chunks = load_all_pdfs()
    embeddings = get_embedding_model()
    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name=COLLECTION_NAME,
        persist_directory=VECTORSTORE_PATH
    )
    print(f"Vectorstore built! {len(chunks)} chunks stored.")
    return vectorstore


def load_vectorstore():
    embeddings = get_embedding_model()
    return Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=VECTORSTORE_PATH
    )


def get_vectorstore():
    """Return the singleton vectorstore, building it if needed."""
    global _vectorstore
    if _vectorstore is not None:
        return _vectorstore

    if os.path.exists(VECTORSTORE_PATH):
        print("Vectorstore found, loading...")
        _vectorstore = load_vectorstore()
    else:
        print("No vectorstore found, building from PDFs...")
        _vectorstore = build_vectorstore()

    return _vectorstore


def search(query, k=3):
    vectorstore = get_vectorstore()
    return vectorstore.similarity_search(query, k=k)


if __name__ == "__main__":
    query = "is theft covered?"
    print(f"\nSearching for: '{query}'")
    results = search(query)
    for i, result in enumerate(results):
        print(f"\n--- Result {i+1} ---")
        print(result.page_content)
        print(f"Page: {result.metadata.get('page')}")
