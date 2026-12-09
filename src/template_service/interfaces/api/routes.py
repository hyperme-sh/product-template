"""One sample router. Replace /samples with the network's domain paths when copying."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Request, status

from api.infrastructure.messaging.tenant_event_publisher import get_tenant_event_publisher

from template_service.domain.models import SampleRecord, SampleRecordCreate
from template_service.events import SAMPLE_CREATED_V1
from template_service.tenant import require_tenant_id

router = APIRouter(prefix="/samples", tags=["samples"])


def _store(request: Request) -> dict[uuid.UUID, list[SampleRecord]]:
    store = getattr(request.app.state, "sample_store", None)
    if store is None:
        store = {}
        request.app.state.sample_store = store
    return store


@router.get("", response_model=list[SampleRecord])
async def list_samples(request: Request) -> list[SampleRecord]:
    tenant_id = require_tenant_id(request)
    return list(_store(request).get(tenant_id, []))


@router.post("", response_model=SampleRecord, status_code=status.HTTP_201_CREATED)
async def create_sample(request: Request, body: SampleRecordCreate) -> SampleRecord:
    tenant_id = require_tenant_id(request)
    record = SampleRecord(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        name=body.name,
        note=body.note,
        created_at=datetime.now(UTC),
    )
    store = _store(request)
    store.setdefault(tenant_id, []).append(record)
    await get_tenant_event_publisher().publish(
        tenant_id=tenant_id,
        event_type=SAMPLE_CREATED_V1,
        payload=record.to_event_payload(),
        correlation_id=str(record.id),
    )
    return record
