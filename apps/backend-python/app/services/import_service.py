from datetime import datetime

from sqlalchemy.orm import Session

from app.models.import_run import ImportRun


class ImportRunService:
    def list(self, db: Session, skip: int = 0, limit: int = 20) -> tuple[list[ImportRun], int]:
        query = db.query(ImportRun)
        total = query.count()
        items = query.order_by(ImportRun.started_at.desc()).offset(skip).limit(limit).all()
        return items, total

    def start(
        self,
        db: Session,
        knowledge_base_id: str,
        source_file: str,
        corpus_version: str,
    ) -> ImportRun:
        run = ImportRun(
            knowledge_base_id=knowledge_base_id,
            source_file=source_file,
            corpus_version=corpus_version,
            status="running",
        )
        db.add(run)
        db.commit()
        db.refresh(run)
        return run

    def complete(
        self,
        db: Session,
        run: ImportRun,
        document_count: int,
        chunk_count: int,
        skipped_count: int,
    ) -> ImportRun:
        run.status = "completed"
        run.document_count = document_count
        run.chunk_count = chunk_count
        run.skipped_count = skipped_count
        run.finished_at = datetime.utcnow()
        db.commit()
        db.refresh(run)
        return run

    def fail(self, db: Session, run: ImportRun, error_message: str) -> ImportRun:
        run.status = "failed"
        run.error_message = error_message
        run.finished_at = datetime.utcnow()
        db.commit()
        db.refresh(run)
        return run

