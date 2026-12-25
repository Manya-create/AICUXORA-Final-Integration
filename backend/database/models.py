
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    JSON,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database.connection import Base


# ==========================================
# USER MODEL
# ==========================================

class User(Base):

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False
    )

    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    role: Mapped[str] = mapped_column(
        String(30),
        default="user",
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    # One user can have multiple scans.
    scans: Mapped[list["ScanHistory"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan"
    )


# ==========================================
# SCAN HISTORY MODEL
# ==========================================

class ScanHistory(Base):

    __tablename__ = "scan_history"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    input_text: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    context: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    decision: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    overall_risk_score: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    # Each scan belongs to one user.
    user: Mapped["User"] = relationship(
        back_populates="scans"
    )

    # Each scan has one security report.
    report: Mapped["SecurityReport | None"] = relationship(
        back_populates="scan",
        cascade="all, delete-orphan",
        uselist=False
    )


# ==========================================
# SECURITY REPORT MODEL
# ==========================================

class SecurityReport(Base):

    __tablename__ = "security_reports"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    scan_id: Mapped[int] = mapped_column(
        ForeignKey("scan_history.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True
    )

    risk_score: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    decision: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    reason: Mapped[str] = mapped_column(
        Text,
        nullable=True
    )

    module_results: Mapped[dict | list | None] = mapped_column(
        JSON,
        nullable=True
    )

    details: Mapped[dict | list | None] = mapped_column(
        JSON,
        nullable=True
    )

    redacted_text: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    # Each report belongs to one scan.
    scan: Mapped["ScanHistory"] = relationship(
        back_populates="report"
    )
