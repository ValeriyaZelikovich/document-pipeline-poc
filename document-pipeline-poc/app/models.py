import enum
from datetime import datetime
from sqlalchemy import Column, DateTime, Enum, Integer, String, Text, Index, UniqueConstraint
from app.db import Base

class DocumentStatus(str, enum.Enum):
    pending = "pending"
    extracting = "extracting"
    classifying = "classifying"
    completed = "completed"
    failed = "failed"

class TokenStatus(str, enum.Enum):
    pending = "pending"
    processing = "processing"
    classified = "classified"
    failed = "failed"
    stale = "stale"

class DocumentRun(Base):
    __tablename__ = "document_runs"

    id = Column(Integer, primary_key=True)
    document_id = Column(String, nullable=False, index=True)
    run_id = Column(String, nullable=False, index=True)
    document_url = Column(Text, nullable=True)
    text = Column(Text, nullable=True)
    status = Column(Enum(DocumentStatus), nullable=False, default=DocumentStatus.pending)

    total_tokens = Column(Integer, nullable=False, default=0)
    classified_tokens = Column(Integer, nullable=False, default=0)
    failed_tokens = Column(Integer, nullable=False, default=0)

    nlp_started_at = Column(DateTime, nullable=True)
    nlp_completed_at = Column(DateTime, nullable=True)
    llm_started_at = Column(DateTime, nullable=True)
    llm_completed_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (UniqueConstraint("document_id", "run_id", name="uq_document_run"),)

class CurrentDocumentRun(Base):
    __tablename__ = "current_document_runs"
    document_id = Column(String, primary_key=True)
    run_id = Column(String, nullable=False)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

class Token(Base):
    __tablename__ = "tokens"

    token_id = Column(String, primary_key=True)
    document_id = Column(String, nullable=False, index=True)
    run_id = Column(String, nullable=False, index=True)

    text = Column(Text, nullable=False)
    nlp_label = Column(String, nullable=True)
    llm_classification = Column(String, nullable=True)
    confidence = Column(String, nullable=True)
    reasoning = Column(Text, nullable=True)

    page_number = Column(Integer, nullable=True, default=1)
    sentence_number = Column(Integer, nullable=True)
    start_char = Column(Integer, nullable=True)
    end_char = Column(Integer, nullable=True)

    status = Column(Enum(TokenStatus), nullable=False, default=TokenStatus.pending)
    attempt_count = Column(Integer, nullable=False, default=0)
    error_message = Column(Text, nullable=True)

    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

Index("idx_tokens_document_run", Token.document_id, Token.run_id)
Index("idx_tokens_classification", Token.document_id, Token.run_id, Token.llm_classification)
Index("idx_tokens_page", Token.document_id, Token.run_id, Token.page_number)
Index("idx_tokens_status", Token.document_id, Token.run_id, Token.status)
