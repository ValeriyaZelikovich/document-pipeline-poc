from datetime import datetime
from sqlalchemy import update
from app.db import SessionLocal
from app.models import CurrentDocumentRun, DocumentRun, DocumentStatus, Token, TokenStatus
from app.services.llm_service import classify_entity


def run_classification(document_id: str, run_id: str, token_id: str):
    db = SessionLocal()
    try:
        current = db.get(CurrentDocumentRun, document_id)
        if not current or current.run_id != run_id:
            token = db.get(Token, token_id)
            if token:
                token.status = TokenStatus.stale
                db.commit()
            return {"status": "stale", "token_id": token_id}

        token = db.get(Token, token_id)
        if not token or token.run_id != run_id:
            return {"status": "ignored", "reason": "token not found for run"}
        if token.status == TokenStatus.classified:
            return {"status": "already_classified", "token_id": token_id}

        doc = db.query(DocumentRun).filter_by(document_id=document_id, run_id=run_id).one()
        if doc.llm_started_at is None:
            doc.llm_started_at = datetime.utcnow()

        token.status = TokenStatus.processing
        token.attempt_count += 1
        db.commit()

        result = classify_entity(token.text, context=None)

        token.llm_classification = result.get("classification", "OTHER")
        token.confidence = result.get("confidence", "unknown")
        token.reasoning = result.get("reasoning", "")
        token.status = TokenStatus.classified
        token.error_message = None
        token.updated_at = datetime.utcnow()

        doc.classified_tokens += 1
        if doc.classified_tokens + doc.failed_tokens >= doc.total_tokens:
            doc.status = DocumentStatus.completed
            doc.llm_completed_at = datetime.utcnow()
        db.commit()
        return {"status": "classified", "token_id": token_id}

    except Exception as exc:
        db.rollback()
        db.execute(
            update(Token)
            .where(Token.token_id == token_id, Token.run_id == run_id)
            .values(status=TokenStatus.failed, error_message=str(exc), updated_at=datetime.utcnow())
        )
        doc = db.query(DocumentRun).filter_by(document_id=document_id, run_id=run_id).one_or_none()
        if doc:
            doc.failed_tokens += 1
            if doc.classified_tokens + doc.failed_tokens >= doc.total_tokens:
                doc.status = DocumentStatus.completed
                doc.llm_completed_at = datetime.utcnow()
        db.commit()
        raise exc
    finally:
        db.close()
