"""
scripts/reindex_diagrams.py
-----------------------------

Safe diagram re-indexing script for EDU VISION — Phase 14.

PURPOSE:
  Extracts textbook figures from existing uploaded PDFs that haven't
  been diagram-indexed yet, and stores their metadata in the diagrams table.

SAFETY GUARANTEES:
  - Does NOT delete any existing ChromaDB data.
  - Does NOT delete any document records.
  - Does NOT re-process documents that already have diagrams indexed.
  - Supports --dry-run mode to preview without writing anything.
  - Supports --document-id to process a single document.
  - Supports --force to re-process even already-indexed documents.

USAGE:
  # From the backend/ directory:

  # Dry run (see what would be processed):
  python scripts/reindex_diagrams.py --dry-run

  # Process all unindexed documents:
  python scripts/reindex_diagrams.py

  # Force re-process a specific document:
  python scripts/reindex_diagrams.py --document-id <UUID> --force

  # Process all documents (including already indexed):
  python scripts/reindex_diagrams.py --force

REQUIREMENTS:
  - PostgreSQL connection (configured via .env)
  - PyMuPDF installed (pip install pymupdf)
  - PDF files must exist at the paths stored in document.file_path
"""

from __future__ import annotations

import argparse
import logging
import sys
import uuid
from pathlib import Path

# Add backend/ to path if running directly
_backend_dir = Path(__file__).resolve().parent.parent
if str(_backend_dir) not in sys.path:
    sys.path.insert(0, str(_backend_dir))

# Load .env before importing app modules
from dotenv import load_dotenv
load_dotenv(_backend_dir / ".env")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("reindex_diagrams")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Re-index textbook diagrams for EDU VISION Phase 14."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview what would be processed without writing to the database.",
    )
    parser.add_argument(
        "--document-id",
        type=str,
        default=None,
        help="Process only this specific document UUID.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-process documents even if they already have diagrams indexed.",
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Wipe all existing diagram DB records and files in uploads/diagrams before re-indexing.",
    )
    args = parser.parse_args()

    import shutil
    from app.database.database import SessionLocal
    from app.database.models.document import Document
    from app.database.models.diagram import Diagram
    from app.database.repositories.diagram_repository import get_document_diagram_count
    from app.ai.diagram_extractor import DiagramExtractor

    db = SessionLocal()
    extractor = DiagramExtractor()

    if args.clean and not args.dry_run:
        logger.info("CLEAN: Purging all existing diagram DB records and files...")
        deleted_count = db.query(Diagram).delete()
        db.commit()
        uploads_diagrams = Path("uploads/diagrams")
        if uploads_diagrams.exists():
            for child in uploads_diagrams.glob("*"):
                if child.is_dir():
                    shutil.rmtree(child)
        logger.info("CLEAN: Removed %d DB records and cleared uploads/diagrams.", deleted_count)

    try:
        # Build query for documents
        query = db.query(Document)

        if args.document_id:
            try:
                doc_uuid = uuid.UUID(args.document_id)
            except ValueError:
                logger.error("Invalid document UUID: %s", args.document_id)
                sys.exit(1)
            query = query.filter(Document.id == doc_uuid)

        documents = query.order_by(Document.uploaded_at).all()

        if not documents:
            logger.info("No documents found matching the criteria.")
            return

        logger.info(
            "Found %d document(s) to evaluate.", len(documents)
        )

        processed = 0
        skipped = 0
        errors = 0
        total_diagrams = 0

        for doc in documents:
            doc_id_str = str(doc.id)

            # Check if already indexed
            if not args.force:
                existing_count = get_document_diagram_count(db, doc.id)
                if existing_count > 0:
                    logger.info(
                        "SKIP '%s' (id=%s): already has %d diagram(s) indexed.",
                        doc.original_name,
                        doc_id_str,
                        existing_count,
                    )
                    skipped += 1
                    continue

            # Check that PDF exists
            pdf_path = Path(doc.file_path)
            if not pdf_path.exists():
                logger.warning(
                    "SKIP '%s' (id=%s): PDF not found at %s",
                    doc.original_name,
                    doc_id_str,
                    doc.file_path,
                )
                skipped += 1
                continue

            if args.dry_run:
                logger.info(
                    "[DRY RUN] Would process '%s' (id=%s, %d bytes) at %s",
                    doc.original_name,
                    doc_id_str,
                    doc.file_size,
                    doc.file_path,
                )
                processed += 1
                continue

            # Process the document
            logger.info(
                "Processing '%s' (id=%s)...",
                doc.original_name,
                doc_id_str,
            )

            try:
                extracted = extractor.extract_and_store(
                    pdf_path=pdf_path,
                    document_id=doc.id,
                    db=db,
                    source_filename=doc.original_name,
                    topic_hint=doc.subject,
                )
                count = len(extracted)
                total_diagrams += count
                logger.info(
                    "  → Extracted %d diagram(s) from '%s'.",
                    count,
                    doc.original_name,
                )
                processed += 1
            except Exception as exc:
                logger.error(
                    "  ERROR processing '%s': %s",
                    doc.original_name,
                    exc,
                )
                errors += 1

        # Summary
        print()
        print("=" * 60)
        print("DIAGRAM RE-INDEXING SUMMARY")
        print("=" * 60)
        print(f"  Total documents evaluated : {len(documents)}")
        print(f"  Processed                 : {processed}")
        print(f"  Skipped (already indexed) : {skipped}")
        print(f"  Errors                    : {errors}")
        if not args.dry_run:
            print(f"  Total diagrams extracted  : {total_diagrams}")
        if args.dry_run:
            print()
            print("  [DRY RUN] No changes were made.")
        print("=" * 60)

    finally:
        db.close()


if __name__ == "__main__":
    main()
