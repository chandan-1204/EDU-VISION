from pathlib import Path
from langchain_core.documents import Document
import fitz

PDF_FOLDER = Path(r"C:\Users\chand\OneDrive\Desktop\5th sem CSE\BAI151A")


def load_pdfs():
    documents = []

    print("Searching in:", PDF_FOLDER.resolve())

    pdf_files = list(PDF_FOLDER.glob("*.pdf"))

    for pdf in pdf_files:

        print(f"\nLoading: {pdf.name}")

        # Open the PDF
        document = fitz.open(pdf)

        print(f"Pages: {len(document)}")

        text = ""

        # Read each page
        for page_number, page in enumerate(document, start=1):
            page_text = page.get_text()

            print(f"Page {page_number}: {len(page_text)} characters")

            documents.append(
                Document(
                    page_content=page_text,
                    metadata={
                        "source": pdf.name,
                        "page": page_number,
                    },
                 )
            )

        print(f"Total characters: {len(text)}")

    return documents