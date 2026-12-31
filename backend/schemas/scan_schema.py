
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ScanCreate(BaseModel):
    """Input submitted for a security scan."""

    input_text: str = Field(min_length=1, max_length=50000)
    context: str | None = Field(default=None, max_length=100000)

    # Optional trusted reference for Module 4 verification.
    reference_text: str | None = Field(
        default=None,
        max_length=100000,
    )


class ScanResponse(BaseModel):
    """Scan history information returned to the frontend."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    input_text: str
    context: str | None
    decision: str

    # Preserve decimal risk scores.
    overall_risk_score: float

    created_at: datetime


class ScanListResponse(BaseModel):
    """Paginated scan history."""

    total: int
    scans: list[ScanResponse]


class ScanExecutionResponse(BaseModel):
    """Complete result returned after executing a security scan."""

    scan_id: int
    report_id: int

    decision: str
    risk_score: float
    reason: str

    response: str | None = None
    provider: str | None = None
    model: str | None = None

    redaction_applied: bool
    verification_performed: bool

    module_results: list[dict[str, Any]]
