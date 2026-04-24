from fastapi import Depends, FastAPI, HTTPException, Query
from sqlalchemy.orm import Session
from app.db import get_db, init_db
from app.models import DocumentRun, Token
from app.queues import extraction_queue
from app.schemas import ProcessRequest, ProcessResponse, StatusResponse
from app.services.document_service import create_run, get_current_run_id

app = FastAPI(title="Document Processing Pipeline POC")

@app.on_event("startup")
def startup():
    init_db()

@app.post("/process", response_model=ProcessResponse)
def process_document(req: ProcessRequest, db: Session = Depends(get_db)):
    if not req.text and not req.document_url:
        raise HTTPException(status_code=400, detail="Either text or document_url is required")
    doc = create_run(db, req.document_id, req.text, req.document_url)
    extraction_queue.enqueue(
        "app.workers.nlp_worker.run_extraction",
        doc.document_id,
        doc.run_id,
        job_timeout=180,
    )
    return ProcessResponse(document_id=doc.document_id, run_id=doc.run_id, status=doc.status.value)

@app.get("/documents/{document_id}/status", response_model=StatusResponse)
def get_status(document_id: str, db: Session = Depends(get_db)):
    run_id = get_current_run_id(db, document_id)
    if not run_id:
        raise HTTPException(status_code=404, detail="Document not found")
    doc = db.query(DocumentRun).filter_by(document_id=document_id, run_id=run_id).one()

    nlp_duration = None
    if doc.nlp_started_at and doc.nlp_completed_at:
        nlp_duration = (doc.nlp_completed_at - doc.nlp_started_at).total_seconds()
    llm_duration = None
    if doc.llm_started_at and doc.llm_completed_at:
        llm_duration = (doc.llm_completed_at - doc.llm_started_at).total_seconds()

    return StatusResponse(
        document_id=doc.document_id,
        run_id=doc.run_id,
        status=doc.status.value,
        total_tokens=doc.total_tokens,
        classified_tokens=doc.classified_tokens,
        failed_tokens=doc.failed_tokens,
        progress=f"{doc.classified_tokens + doc.failed_tokens}/{doc.total_tokens}",
        nlp_duration_seconds=nlp_duration,
        llm_duration_seconds=llm_duration,
    )

@app.get("/documents/{document_id}/tokens")
def list_tokens(
    document_id: str,
    classification: str | None = None,
    page_number: int | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    run_id = get_current_run_id(db, document_id)
    if not run_id:
        raise HTTPException(status_code=404, detail="Document not found")

    q = db.query(Token).filter(Token.document_id == document_id, Token.run_id == run_id)
    if classification:
        q = q.filter(Token.llm_classification == classification)
    if page_number is not None:
        q = q.filter(Token.page_number == page_number)

    rows = q.order_by(Token.created_at.asc()).offset(offset).limit(limit).all()
    return [
        {
            "token_id": t.token_id,
            "text": t.text,
            "nlp_label": t.nlp_label,
            "llm_classification": t.llm_classification,
            "confidence": t.confidence,
            "reasoning": t.reasoning,
            "status": t.status.value,
            "page_number": t.page_number,
            "sentence_number": t.sentence_number,
            "attempt_count": t.attempt_count,
        }
        for t in rows
    ]
