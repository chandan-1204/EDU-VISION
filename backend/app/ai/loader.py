from pathlib import Path
import fitz

PDF_FOLDER = Path("app/data/pdfs")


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
        for i, page in enumerate(document):
            page_text = page.get_text()

            print(f"Page {i+1}: {len(page_text)} characters")

            text += page_text

        print(f"Total characters: {len(text)}")

        documents.append({
            "filename": pdf.name,
            "text": text,
        })

    return documents