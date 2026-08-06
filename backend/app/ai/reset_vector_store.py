from app.ai.vector_store import VectorStore

store = VectorStore()

store.delete_collection()

print("✅ ChromaDB collection deleted.")