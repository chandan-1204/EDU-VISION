from app.ai.loader import load_pdfs

if __name__ == "__main__":
    documents = load_pdfs("data")
    print("=" * 60)
    print(f"Loaded {len(documents)} PDFs")
    print("=" * 60)
    for doc in documents:
        print(doc["filename"])
        print(doc["text"][:500])
        print("-" * 60)