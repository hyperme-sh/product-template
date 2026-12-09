"""Placeholder domain models. Copy this service and replace these with 1–2 real types."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class SampleRecordCreate(BaseModel):
    """POST body for the sample collection."""

    name: str = Field(..., min_length=1, max_length=128)
    note: str = Field(default="", max_length=2048)


class SampleRecord(BaseModel):
    """Tenant-scoped sample row returned by the template router."""

    id: uuid.UUID
    tenant_id: uuid.UUID
    name: str
    note: str
    created_at: datetime

    def to_event_payload(self) -> dict[str, object]:
        return self.model_dump(mode="json")
