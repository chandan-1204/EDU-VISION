from app.ai.loader import load_pdfs
from app.ai.splitter import DocumentSplitter
from app.ai.embedder import Embedder
from app.ai.vector_store import VectorStore

documents = load_pdfs()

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

print("Stored Chunks:", store.count())