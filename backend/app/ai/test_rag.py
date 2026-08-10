from app.ai.rag_pipeline import RAGPipeline

pipeline = RAGPipeline()

response = pipeline.ask(
    "What is Computer Vision?"
)

print("\nAnswer:\n")
print(response["answer"])

print("\nSources:\n")
for source in response["sources"]:
    print(source)