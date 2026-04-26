import argparse
import asyncio

from app.database import SessionLocal
from app.ingestion.govuk.importer import GovUkImporter


async def main():
    parser = argparse.ArgumentParser(description="Import cleaned GOV.UK immigration JSONL data.")
    parser.add_argument("--file", required=True, help="Path to cleaned GOV.UK JSONL file.")
    parser.add_argument("--corpus-version", default="govuk_immigration_current")
    parser.add_argument("--no-vectorize", action="store_true")
    parser.add_argument(
        "--replace-existing-url",
        action="store_true",
        help="Update existing documents with the same URL instead of creating duplicate URL records.",
    )
    args = parser.parse_args()

    db = SessionLocal()
    try:
        importer = GovUkImporter()
        run = await importer.import_jsonl(
            db=db,
            file_path=args.file,
            corpus_version=args.corpus_version,
            vectorize=not args.no_vectorize,
            replace_existing_url=args.replace_existing_url,
        )
        print(
            f"Import {run.status}: documents={run.document_count}, "
            f"chunks={run.chunk_count}, skipped={run.skipped_count}"
        )
    finally:
        db.close()


if __name__ == "__main__":
    asyncio.run(main())
