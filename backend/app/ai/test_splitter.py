from app.ai.loader import load_pdfs
from app.ai.splitter import DocumentSplitter

if __name__ == "__main__":
    documents = load_pdfs("data")
    print(f"Loaded Documents: {len(documents)}")
    splitter = DocumentSplitter()
    chunks = splitter.split_documents(documents)
    print(f"Chunks Created: {len(chunks)}")
    if chunks:
        print("\nFirst Chunk:")
        print(chunks[0].page_content[:300])
        print("\nMetadata:")
        print(chunks[0].metadata) 