from __future__ import annotations

import uuid

import pytest

from template_service.domain.models import SampleRecord, SampleRecordCreate
from template_service.events import SAMPLE_CREATED_V1
from template_service.tenant import require_tenant_id


class _Req:
    def __init__(self, headers: dict, tenant_id=None):
        self.headers = headers
        self.state = type("S", (), {"tenant_id": tenant_id})()


def test_sample_models_round_trip():
    tid = uuid.UUID("aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee")
    body = SampleRecordCreate(name="ping", note="cookie-cutter")
    rec = SampleRecord(
        id=uuid.uuid4(),
        tenant_id=tid,
        name=body.name,
        note=body.note,
        created_at=__import__("datetime").datetime.now(
            __import__("datetime").UTC
        ),
    )
    payload = rec.to_event_payload()
    assert payload["name"] == "ping"
    assert payload["tenant_id"] == str(tid)


def test_require_tenant_id_missing():
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as exc:
        require_tenant_id(_Req({}))
    assert exc.value.status_code == 400


def test_require_tenant_id_invalid():
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as exc:
        require_tenant_id(_Req({"X-Tenant-ID": "not-a-uuid"}))
    assert exc.value.status_code == 400


@pytest.mark.asyncio
async def test_health(http_client):
    r = await http_client.get("/api/v1/health/")
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "Ok"


@pytest.mark.asyncio
async def test_version(http_client, monkeypatch):
    monkeypatch.setenv("SERVICE_NAME", "template-service")
    monkeypatch.setenv("GIT_SHA", "ab" * 20)
    monkeypatch.setenv("BUILT_AT", "2026-09-26T17:00:00Z")
    monkeypatch.delenv("SPANOPTICON_IMAGE_TAG", raising=False)
    monkeypatch.delenv("IMAGE_DIGEST", raising=False)
    monkeypatch.delenv("SPANOPTICON_IMAGE_DIGEST", raising=False)
    r = await http_client.get("/version")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["service"] == "template-service"
    assert body["git_sha"] == "ab" * 20
    assert body["built_at"] == "2026-09-26T17:00:00Z"
    assert "image_digest" not in body


@pytest.mark.asyncio
async def test_create_sample_requires_tenant(http_client):
    r = await http_client.post("/api/v1/samples", json={"name": "x"})
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_create_sample_rejects_invalid_tenant(http_client):
    r = await http_client.post(
        "/api/v1/samples",
        headers={"X-Tenant-ID": "nope"},
        json={"name": "x"},
    )
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_create_sample_emits_event(http_client, tenant_headers, tenant_a, event_sink):
    r = await http_client.post(
        "/api/v1/samples",
        headers=tenant_headers,
        json={"name": "alpha", "note": "first"},
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["name"] == "alpha"
    assert body["tenant_id"] == str(tenant_a)
    assert event_sink
    assert event_sink[0]["event_type"] == SAMPLE_CREATED_V1
    assert event_sink[0]["tenant_id"] == tenant_a
    assert event_sink[0]["payload"]["name"] == "alpha"


@pytest.mark.asyncio
async def test_list_samples_is_tenant_scoped(
    http_client, tenant_headers, tenant_a, tenant_b
):
    await http_client.post(
        "/api/v1/samples",
        headers=tenant_headers,
        json={"name": "only-a"},
    )
    await http_client.post(
        "/api/v1/samples",
        headers={"X-Tenant-ID": str(tenant_b)},
        json={"name": "only-b"},
    )
    listed = await http_client.get("/api/v1/samples", headers=tenant_headers)
    assert listed.status_code == 200
    names = {row["name"] for row in listed.json()}
    assert names == {"only-a"}


@pytest.mark.asyncio
async def test_openapi_includes_health_and_samples(http_client):
    r = await http_client.get("/openapi.json")
    assert r.status_code == 200
    paths = r.json()["paths"]
    assert "/api/v1/health/" in paths
    assert "/api/v1/samples" in paths
