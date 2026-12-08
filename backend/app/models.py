"""Database models derived from the SRS (users, reports, claims, feedback, notifications, audit)."""
import enum
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, Index, String, Text, UniqueConstraint, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class Role(str, enum.Enum):
    student = "student"
    staff = "staff"
    admin = "admin"


class ReportType(str, enum.Enum):
    lost = "lost"
    found = "found"


class ReportStatus(str, enum.Enum):
    open = "open"
    claimed = "claimed"
    returned = "returned"
    closed = "closed"
    hidden = "hidden"  # admin moderation (FR-21)
    duplicate = "duplicate"
    removed = "removed"


class ClaimStatus(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"


# One shared Enum object so the same Postgres type is used by every column that needs it.
ReportStatusType = Enum(ReportStatus, name="report_status_t")


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    # Required for students (FR-01); NULL for staff/admin accounts. UNIQUE allows many NULLs.
    registration_number: Mapped[str | None] = mapped_column(String(30), unique=True, index=True, nullable=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[Role] = mapped_column(Enum(Role, name="role_t"), default=Role.student)
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    reports: Mapped[list["Report"]] = relationship(back_populates="owner")


class Report(Base):
    __tablename__ = "reports"
    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    type: Mapped[ReportType] = mapped_column(Enum(ReportType, name="report_type_t"), index=True)
    title: Mapped[str] = mapped_column(String(150))
    description: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(60), index=True)
    location: Mapped[str] = mapped_column(String(150))
    date_event: Mapped[datetime] = mapped_column(DateTime)
    status: Mapped[ReportStatus] = mapped_column(ReportStatusType, default=ReportStatus.open, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    owner: Mapped[User] = relationship(back_populates="reports")
    images: Mapped[list["ReportImage"]] = relationship(back_populates="report", cascade="all, delete-orphan")
    claims: Mapped[list["Claim"]] = relationship(back_populates="report")


class ReportStatusHistory(Base):
    """Every status change with the actor responsible (FR-20)."""
    __tablename__ = "report_status_history"
    id: Mapped[int] = mapped_column(primary_key=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("reports.id"), index=True)
    old_status: Mapped[ReportStatus | None] = mapped_column(ReportStatusType, nullable=True)
    new_status: Mapped[ReportStatus] = mapped_column(ReportStatusType)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    note: Mapped[str] = mapped_column(String(255), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class ReportImage(Base):
    __tablename__ = "report_images"
    id: Mapped[int] = mapped_column(primary_key=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("reports.id"))
    file_path: Mapped[str] = mapped_column(String(255))

    report: Mapped[Report] = relationship(back_populates="images")


class Claim(Base):
    __tablename__ = "claims"
    # FR-33: one PENDING claim per student per report, enforced by the database itself.
    __table_args__ = (
        Index("uq_one_pending_claim", "report_id", "claimant_id", unique=True,
              postgresql_where=text("status = 'pending'"), sqlite_where=text("status = 'pending'")),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("reports.id"), index=True)
    claimant_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    proof_text: Mapped[str] = mapped_column(Text)  # the claimant's explanation (FR-32)
    identifying_details: Mapped[str] = mapped_column(Text, default="")  # optional extra proof (FR-32)
    status: Mapped[ClaimStatus] = mapped_column(Enum(ClaimStatus, name="claim_status_t"), default=ClaimStatus.pending)
    reviewed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    decision_note: Mapped[str] = mapped_column(String(500), default="")  # FR-38, FR-39
    decided_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)  # FR-39
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    report: Mapped[Report] = relationship(back_populates="claims")
    # Two columns point at users (claimant and reviewer), so say which one this relationship uses.
    claimant: Mapped[User] = relationship(foreign_keys=[claimant_id])


class Feedback(Base):
    """A student's rating of a completed recovery, i.e. an approved claim (FR-54 to FR-59)."""
    __tablename__ = "feedback"
    __table_args__ = (
        UniqueConstraint("user_id", "claim_id", name="uq_feedback_user_claim"),  # FR-56: no duplicates
        CheckConstraint("rating >= 1", name="ck_feedback_rating_positive"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    claim_id: Mapped[int] = mapped_column(ForeignKey("claims.id", ondelete="CASCADE"), index=True)
    rating: Mapped[int]
    comment: Mapped[str] = mapped_column(Text, default="")
    reopened: Mapped[bool] = mapped_column(default=False)  # an admin allowed the author to correct it (FR-56)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    author: Mapped[User] = relationship(foreign_keys=[user_id])
    claim: Mapped[Claim] = relationship(foreign_keys=[claim_id])


class Notification(Base):
    __tablename__ = "notifications"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    message: Mapped[str] = mapped_column(String(255))
    report_id: Mapped[int | None] = mapped_column(ForeignKey("reports.id", ondelete="CASCADE"), nullable=True)
    is_read: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    action: Mapped[str] = mapped_column(String(100))
    detail: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    actor: Mapped[User | None] = relationship(foreign_keys=[actor_id])
