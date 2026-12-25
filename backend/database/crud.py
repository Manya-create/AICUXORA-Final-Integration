
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database.models import (
    User,
    ScanHistory,
    SecurityReport,
)


# ==========================================
# USER CRUD OPERATIONS
# ==========================================

def create_user(
    db: Session,
    name: str,
    email: str,
    hashed_password: str,
    role: str = "user"
):
    user = User(
        name=name.strip(),
        email=email.strip().lower(),
        hashed_password=hashed_password,
        role=role
    )

    try:
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    except Exception:
        db.rollback()
        raise


def get_user_by_id(db: Session, user_id: int):
    return db.get(User, user_id)


def get_user_by_email(db: Session, email: str):
    statement = select(User).where(
        User.email == email.strip().lower()
    )

    return db.execute(statement).scalar_one_or_none()


def update_user(
    db: Session,
    user_id: int,
    name: str | None = None,
    email: str | None = None
):
    user = get_user_by_id(db, user_id)

    if user is None:
        return None

    if name is not None:
        user.name = name.strip()

    if email is not None:
        user.email = email.strip().lower()

    try:
        db.commit()
        db.refresh(user)
        return user

    except Exception:
        db.rollback()
        raise


# ==========================================
# SCAN HISTORY CRUD OPERATIONS
# ==========================================

def create_scan(
    db: Session,
    user_id: int,
    input_text: str,
    context: str | None,
    decision: str,
    overall_risk_score: int
):
    scan = ScanHistory(
        user_id=user_id,
        input_text=input_text,
        context=context,
        decision=decision,
        overall_risk_score=overall_risk_score
    )

    try:
        db.add(scan)
        db.commit()
        db.refresh(scan)
        return scan

    except Exception:
        db.rollback()
        raise


def get_scan_by_id(
    db: Session,
    scan_id: int,
    user_id: int
):
    statement = select(ScanHistory).where(
        ScanHistory.id == scan_id,
        ScanHistory.user_id == user_id
    )

    return db.execute(statement).scalar_one_or_none()


def get_scans_by_user(
    db: Session,
    user_id: int,
    skip: int = 0,
    limit: int = 20
):
    statement = (
        select(ScanHistory)
        .where(ScanHistory.user_id == user_id)
        .order_by(ScanHistory.created_at.desc())
        .offset(skip)
        .limit(limit)
    )

    return list(db.execute(statement).scalars().all())


def delete_scan(
    db: Session,
    scan_id: int,
    user_id: int
):
    scan = get_scan_by_id(db, scan_id, user_id)

    if scan is None:
        return False

    try:
        db.delete(scan)
        db.commit()
        return True

    except Exception:
        db.rollback()
        raise


# ==========================================
# SECURITY REPORT CRUD OPERATIONS
# ==========================================

def create_security_report(
    db: Session,
    scan_id: int,
    risk_score: int,
    decision: str,
    reason: str | None = None,
    module_results: dict | list | None = None,
    details: dict | list | None = None,
    redacted_text: str | None = None
):
    report = SecurityReport(
        scan_id=scan_id,
        risk_score=risk_score,
        decision=decision,
        reason=reason,
        module_results=module_results,
        details=details,
        redacted_text=redacted_text
    )

    try:
        db.add(report)
        db.commit()
        db.refresh(report)
        return report

    except Exception:
        db.rollback()
        raise


def get_security_report(
    db: Session,
    report_id: int,
    user_id: int
):
    statement = (
        select(SecurityReport)
        .join(ScanHistory)
        .where(
            SecurityReport.id == report_id,
            ScanHistory.user_id == user_id
        )
    )

    return db.execute(statement).scalar_one_or_none()


def get_report_by_scan_id(
    db: Session,
    scan_id: int,
    user_id: int
):
    statement = (
        select(SecurityReport)
        .join(ScanHistory)
        .where(
            SecurityReport.scan_id == scan_id,
            ScanHistory.user_id == user_id
        )
    )

    return db.execute(statement).scalar_one_or_none()


def delete_security_report(
    db: Session,
    report_id: int,
    user_id: int
):
    report = get_security_report(db, report_id, user_id)

    if report is None:
        return False

    try:
        db.delete(report)
        db.commit()
        return True

    except Exception:
        db.rollback()
        raise
