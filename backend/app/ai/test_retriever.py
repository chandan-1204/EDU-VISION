from uuid import UUID

from app.ai.retriever import Retriever


DOCUMENT_ID = UUID(
    "0f7d5201-dc18-44cf-8da9-544e2ec3a005"
)


retriever = Retriever()

results = retriever.retrieve(
    query="What is Computer Vision?",
    top_k=3,
    document_id=DOCUMENT_ID,
)

print(f"Retrieved {len(results)} chunks\n")

for i, result in enumerate(results, start=1):
    print(f"--- Result {i} ---")
    print("Score:", result["score"])
    print("Metadata:", result["metadata"])
    print("Content:", result["content"][:300])
    print()