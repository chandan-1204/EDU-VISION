from app.ai.loader import load_pdfs
from app.ai.splitter import DocumentSplitter
from app.ai.embedder import Embedder

if __name__ == "__main__":
    documents = load_pdfs("data")
    splitter = DocumentSplitter()
    chunks = splitter.split_documents(documents)
    texts = [chunk.page_content for chunk in chunks]
    embedder = Embedder()
    embeddings = embedder.embed_documents(texts[:5])
    print(f"Chunks: {len(texts)}")
    print(f"Embeddings: {len(embeddings)}")
    print(f"Vector Dimension: {len(embeddings[0])}")