"""Pydantic schemas = the shape of data going IN and OUT of the API.

LESSON 3 - FastAPI reads these classes and automatically:
  * validates incoming JSON (wrong email or short password -> HTTP 422, no code from you)
  * filters outgoing data (UserOut has no password_hash, so it can never leak)
  * writes the /docs page
"""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, computed_field, field_validator

from .models import ClaimStatus, ReportStatus, ReportType, Role


class UserCreate(BaseModel):  # what the client sends to register
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    # FR-01. The exact format is still open (SRS TBD-02), so we only check it is a sensible code.
    registration_number: str = Field(min_length=3, max_length=30, pattern=r"^[A-Za-z0-9][A-Za-z0-9\-/]*$")
    password: str = Field(min_length=8, max_length=72)

    @field_validator("registration_number", mode="before")
    @classmethod
    def normalise_registration_number(cls, value):
        # "before" validators run first: trim spaces and upper-case so "f24-001" == "F24-001".
        return value.strip().upper() if isinstance(value, str) else value


class UserOut(BaseModel):  # what we send back
    id: int
    full_name: str
    email: EmailStr
    registration_number: str | None = None
    role: Role
    is_active: bool

    model_config = ConfigDict(from_attributes=True)  # lets Pydantic read a database User object


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------------------------------------------------------------- reports
class ReportCreate(BaseModel):
    """FR-11, FR-12: type, item name, category, description, date and location are all required."""
    # str_strip_whitespace trims spaces BEFORE the length checks, so "   " counts as empty.
    model_config = ConfigDict(str_strip_whitespace=True)

    type: ReportType
    title: str = Field(min_length=3, max_length=150)
    description: str = Field(min_length=10, max_length=2000)
    category: str = Field(min_length=2, max_length=60)
    location: str = Field(min_length=2, max_length=150)
    date_event: datetime


class ReportUpdate(BaseModel):
    """PATCH body: send only the fields you want to change."""
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str | None = Field(default=None, min_length=3, max_length=150)
    description: str | None = Field(default=None, min_length=10, max_length=2000)
    category: str | None = Field(default=None, min_length=2, max_length=60)
    location: str | None = Field(default=None, min_length=2, max_length=150)
    date_event: datetime | None = None


class ReportStatusChange(BaseModel):
    status: ReportStatus
    note: str = Field(default="", max_length=255)


class ImageOut(BaseModel):
    id: int

    @computed_field  # derived value: not stored, always built from the id
    @property
    def url(self) -> str:
        return f"/images/{self.id}"

    model_config = ConfigDict(from_attributes=True)


class UploadRules(BaseModel):
    """Shown to the user before uploading (FR-13)."""
    allowed_types: list[str]
    max_bytes: int
    max_images_per_report: int


class ReportOut(BaseModel):
    """FR-27 fields. No owner email or name here (FR-22); only admins also get owner_name."""
    id: int
    type: ReportType
    title: str
    description: str
    category: str
    location: str
    date_event: datetime
    status: ReportStatus
    created_at: datetime
    is_mine: bool = False
    owner_name: str | None = None
    images: list[ImageOut] = []

    model_config = ConfigDict(from_attributes=True)


class ReportPage(BaseModel):
    """FR-30: results come in pages, never all at once."""
    items: list[ReportOut]
    total: int
    page: int
    page_size: int
    pages: int


class StatusHistoryOut(BaseModel):
    old_status: ReportStatus | None
    new_status: ReportStatus
    actor_id: int | None
    note: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------- claims
HANDOVER_NOTICE = (
    "Approval in the portal does not complete the handover. Verify the item and follow the "
    "university's agreed handover procedure."  # NFR-S02
)


class ClaimCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    explanation: str = Field(min_length=10, max_length=2000)  # FR-32: required
    identifying_details: str = Field(default="", max_length=1000)  # FR-32: optional


class ClaimDecision(BaseModel):
    decision: Literal["approved", "rejected"]
    note: str = Field(default="", max_length=500)


class ClaimOut(BaseModel):
    """What the claimant sees about their own claim (FR-35)."""
    id: int
    report_id: int
    report_title: str
    status: ClaimStatus
    explanation: str
    identifying_details: str
    created_at: datetime
    decided_at: datetime | None = None
    decision_note: str = ""
    notice: str | None = None  # shown on approved claims (NFR-S02)


class AdminClaimOut(ClaimOut):
    """Extra context an administrator needs to review a claim (FR-37)."""
    claimant_id: int
    claimant_name: str
    claimant_registration_number: str | None = None
    report_status: ReportStatus
    report_description: str
    report_location: str


class ClaimPage(BaseModel):
    items: list[ClaimOut]
    total: int
    page: int
    page_size: int
    pages: int


class AdminClaimPage(BaseModel):
    items: list[AdminClaimOut]
    total: int
    page: int
    page_size: int
    pages: int


# ---------------------------------------------------------------- notifications
class NotificationOut(BaseModel):
    id: int
    message: str
    report_id: int | None = None
    is_read: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class NotificationPage(BaseModel):
    items: list[NotificationOut]
    total: int
    unread: int
    page: int
    page_size: int
    pages: int


# ---------------------------------------------------------------- feedback
class FeedbackRules(BaseModel):
    """The scale shown to the student BEFORE they submit (FR-55)."""
    min_rating: int
    max_rating: int
    max_comment_length: int


class FeedbackCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    rating: int = Field(ge=1)  # the upper limit comes from the configured scale (FR-57)
    comment: str = Field(default="", max_length=2000)  # the configured limit is checked in the endpoint


class FeedbackOut(BaseModel):
    id: int
    claim_id: int
    report_id: int
    report_title: str
    rating: int
    comment: str
    created_at: datetime
    reopened: bool


class AdminFeedbackOut(FeedbackOut):
    author_id: int
    author_name: str


class FeedbackPage(BaseModel):
    items: list[FeedbackOut]
    total: int
    page: int
    page_size: int
    pages: int


class AdminFeedbackPage(BaseModel):
    items: list[AdminFeedbackOut]
    total: int
    average_rating: float | None = None
    page: int
    page_size: int
    pages: int


class EligibleRecovery(BaseModel):
    claim_id: int
    report_id: int
    report_title: str
    feedback_submitted: bool


# ---------------------------------------------------------------- admin tools and dashboards
class UserPage(BaseModel):
    items: list[UserOut]
    total: int
    page: int
    page_size: int
    pages: int


class UserStatusChange(BaseModel):
    is_active: bool
    reason: str = Field(default="", max_length=255)


class ActivityOut(BaseModel):
    id: int
    actor_id: int | None
    actor_name: str | None
    action: str
    detail: str
    created_at: datetime


class ActivityPage(BaseModel):
    items: list[ActivityOut]
    total: int
    page: int
    page_size: int
    pages: int


class AdminDashboard(BaseModel):
    """FR-43, FR-44, FR-62."""
    active_lost_reports: int
    active_found_reports: int
    pending_claims: int
    claimed_reports: int
    returned_reports: int
    hidden_reports: int
    users_total: int
    users_active: int
    feedback_count: int
    recent_reports: list[ReportOut]
    recent_activity: list[ActivityOut]


class StudentDashboard(BaseModel):
    """FR-61: my reports, my claims and their current statuses."""
    reports_by_status: dict[str, int]
    claims_by_status: dict[str, int]
    unread_notifications: int
    recent_reports: list[ReportOut]
    recent_claims: list[ClaimOut]
