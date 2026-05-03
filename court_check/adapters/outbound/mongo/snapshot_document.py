"""Pydantic model for documents in the ``cause_list_snapshots`` collection."""

from datetime import datetime, timezone

from pydantic import BaseModel, Field

from court_check.domain.models import CaseRow, SindhCaseRow


class CauseListSnapshotDocument(BaseModel):
    """One stored snapshot: domain rows plus ``created_at`` (MongoDB adds ``_id``)."""

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="UTC time when this snapshot was written.",
    )
    lahore_high_court: list[CaseRow]
    sindh_high_court: list[SindhCaseRow]
