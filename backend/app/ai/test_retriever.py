from app.ai.retriever import Retriever

retriever = Retriever()

results = retriever.retrieve(
    query="What is Computer Vision?",
    top_k=3,
)

print(f"Retrieved {len(results)} chunks\n")

for index, result in enumerate(results, start=1):
    print("=" * 70)
    print(f"Result {index}")
    print(f"Score    : {result['score']}")
    print(f"Metadata : {result['metadata']}")
    print()
    print(result["content"][:500])
    print()