from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional

class URLRequest(BaseModel):
    url: str = Field(min_length=3, max_length=4096)

class MessageRequest(BaseModel):
    text: str = Field(min_length=1, max_length=50000)

class FeedbackRequest(BaseModel):
    scan_id: str
    verified_label: str = Field(pattern="^(benign|suspicious|malicious)$")
    analyst: Optional[str] = None
    notes: Optional[str] = None

class IndicatorRequest(BaseModel):
    indicator_type: str
    value: str
    label: str = Field(pattern="^(benign|suspicious|malicious)$")
    confidence: float = Field(ge=0.0, le=1.0)
    source: str = "manual"
    verification_status: str = Field(default="unverified", pattern="^(unverified|verified)$")
    verified_by: Optional[str] = None
    expires_at: Optional[float] = None

class ScanResponse(BaseModel):
    scan_id: str
    artifact_type: str
    artifact_summary: str
    risk_score: float
    confidence: float
    classification: str
    modality_scores: Dict[str, float]
    context_scores: Dict[str, float]
    explanation: List[Dict[str, Any]]
    indicators: Dict[str, Any]
    model_mode: str
    analysis: Dict[str, Any] = Field(default_factory=dict)
