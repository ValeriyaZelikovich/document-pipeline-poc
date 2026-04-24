from typing import Optional
from pydantic import BaseModel

class ProcessRequest(BaseModel):
    document_id: str
    text: Optional[str] = None
    document_url: Optional[str] = None

class ProcessResponse(BaseModel):
    document_id: str
    run_id: str
    status: str

class StatusResponse(BaseModel):
    document_id: str
    run_id: str
    status: str
    total_tokens: int
    classified_tokens: int
    failed_tokens: int
    progress: str
    nlp_duration_seconds: Optional[float] = None
    llm_duration_seconds: Optional[float] = None
