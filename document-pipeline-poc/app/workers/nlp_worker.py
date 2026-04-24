import requests
import uuid
from datetime import datetime
from sqlalchemy import update
from app.db import SessionLocal
from app.models import DocumentRun, DocumentStatus, Token
from app.queues import classification_queue
from app.services.document_service import get_current_run_id
from app.services.nlp_service import extract_entities


def run_extraction(document_id: str, run_id: str):
    db = SessionLocal()
    try:
        current_run_id = get_current_run_id(db, document_id)
        if current_run_id != run_id:
            return {"status": "stale", "reason": "run_id is not current"}

        doc = db.query(DocumentRun).filter_by(document_id=document_id, run_id=run_id).one()
        doc.status = DocumentStatus.extracting
        doc.nlp_started_at = datetime.utcnow()
        db.commit()

        text = doc.text
        if not text and doc.document_url:
            text = requests.get(doc.document_url, timeout=20).text
        if not text:
            raise ValueError("Either text or document_url must be provided")

        entities = extract_entities(text)
        tokens = []
        for ent in entities:
            token = Token(
                token_id=f"token-{uuid.uuid4()}",
                document_id=document_id,
                run_id=run_id,
                text=ent["text"],
                nlp_label=ent["nlp_label"],
                page_number=ent.get("page_number", 1),
                sentence_number=ent.get("sentence_number"),
                start_char=ent.get("start_char"),
                end_char=ent.get("end_char"),
            )
            db.add(token)
            tokens.append(token)

        doc.total_tokens = len(tokens)
        doc.nlp_completed_at = datetime.utcnow()
        doc.status = DocumentStatus.classifying if tokens else DocumentStatus.completed
        if not tokens:
            doc.llm_started_at = doc.nlp_completed_at
            doc.llm_completed_at = doc.nlp_completed_at
        db.commit()

        for token in tokens:
            classification_queue.enqueue(
                "app.workers.llm_worker.run_classification",
                document_id,
                run_id,
                token.token_id,
                job_timeout=120,
            )

        return {"status": "ok", "tokens": len(tokens)}
    except Exception as exc:
        db.rollback()
        db.execute(
            update(DocumentRun)
            .where(DocumentRun.document_id == document_id, DocumentRun.run_id == run_id)
            .values(status=DocumentStatus.failed, updated_at=datetime.utcnow())
        )
        db.commit()
        raise exc
    finally:
        db.close()
