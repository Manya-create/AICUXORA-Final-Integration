
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class ReportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    scan_id: int
    risk_score: int
    decision: str
    reason: str | None
    module_results: dict[str, Any] | list[Any] | None
    details: dict[str, Any] | list[Any] | None
    redacted_text: str | None
    created_at: datetime


class ReportListResponse(BaseModel):
    total: int
    reports: list[ReportResponse]
