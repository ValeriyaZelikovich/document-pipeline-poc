import uuid
from datetime import datetime
from sqlalchemy.orm import Session
from app.models import CurrentDocumentRun, DocumentRun, DocumentStatus


def create_run(db: Session, document_id: str, text: str | None, document_url: str | None) -> DocumentRun:
    run_id = f"run-{uuid.uuid4()}"
    doc = DocumentRun(
        document_id=document_id,
        run_id=run_id,
        text=text,
        document_url=document_url,
        status=DocumentStatus.pending,
    )
    db.add(doc)

    current = db.get(CurrentDocumentRun, document_id)
    if current:
        current.run_id = run_id
        current.updated_at = datetime.utcnow()
    else:
        db.add(CurrentDocumentRun(document_id=document_id, run_id=run_id))

    db.commit()
    db.refresh(doc)
    return doc


def get_current_run_id(db: Session, document_id: str) -> str | None:
    current = db.get(CurrentDocumentRun, document_id)
    return current.run_id if current else None
