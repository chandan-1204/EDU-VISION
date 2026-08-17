from app.ai.loader import load_pdfs
from app.ai.splitter import DocumentSplitter
from app.ai.embedder import Embedder
from app.ai.vector_store import VectorStore

if __name__ == "__main__":
    documents = load_pdfs("data")

    splitter = DocumentSplitter()

    chunks = splitter.split_documents(documents)

    texts = [chunk.page_content for chunk in chunks]

    embedder = Embedder()

    embeddings = embedder.embed_documents(texts)

    store = VectorStore()

    store.add_documents(
        chunks,
        embeddings,
    )

    print("Added chunks to vector store.")