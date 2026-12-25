
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.core.dependencies import get_current_user
from backend.database.connection import get_db
from backend.database import crud
from backend.database.models import User, SecurityReport, ScanHistory
from backend.schemas.report_schema import (
    ReportResponse,
    ReportListResponse,
)


router = APIRouter(prefix="/reports", tags=["Security Reports"])


@router.get("/", response_model=ReportListResponse)
def list_reports(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List only the authenticated user's security reports."""

    reports = db.scalars(
        select(SecurityReport)
        .join(ScanHistory)
        .where(ScanHistory.user_id == current_user.id)
        .order_by(SecurityReport.created_at.desc())
        .offset(skip)
        .limit(limit)
    ).all()

    total = db.scalar(
        select(func.count())
        .select_from(SecurityReport)
        .join(ScanHistory)
        .where(ScanHistory.user_id == current_user.id)
    ) or 0

    return {
        "total": total,
        "reports": reports,
    }


@router.get("/scan/{scan_id}", response_model=ReportResponse)
def get_report_for_scan(
    scan_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve the report associated with one of the user's scans."""

    report = crud.get_report_by_scan_id(
        db=db,
        scan_id=scan_id,
        user_id=current_user.id,
    )

    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Security report not found.",
        )

    return report


@router.get("/{report_id}", response_model=ReportResponse)
def get_report(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve one report belonging to the authenticated user."""

    report = crud.get_security_report(
        db=db,
        report_id=report_id,
        user_id=current_user.id,
    )

    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Security report not found.",
        )

    return report


@router.delete("/{report_id}")
def delete_report(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete one report belonging to the authenticated user."""

    deleted = crud.delete_security_report(
        db=db,
        report_id=report_id,
        user_id=current_user.id,
    )

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Security report not found.",
        )

    return {
        "message": "Security report deleted successfully.",
        "report_id": report_id,
    }
