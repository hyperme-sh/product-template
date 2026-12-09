"""Real owner publisher with declared SQL/session doubles, no deployed database."""
import uuid
from types import SimpleNamespace

import pytest
from fastapi import Request
from api.infrastructure.messaging.tenant_event_publisher import (
    TransactionalTenantEventPublisher,
)
from controlplane_tenancy.db_session import set_db_session, reset_db_session
from template_service.app import create_app
from template_service.domain.models import SampleRecordCreate
from template_service.interfaces.api.routes import create_sample
from template_service.publisher import RequestSessionPublisher


class SqlSessionDouble:
    def __init__(self, fail=False):
        self.calls = []
        self.fail = fail

    def in_transaction(self):
        return True

    def execute(self, statement, parameters):
        self.calls.append((str(statement), parameters))
        if self.fail:
            raise RuntimeError('declared database refusal')
        return SimpleNamespace(scalar_one_or_none=lambda: parameters['id'])


class AsyncSessionDouble:
    def __init__(self, sync):
        self.sync = sync
        self.calls = 0

    async def run_sync(self, callback):
        self.calls += 1
        return callback(self.sync)


@pytest.mark.asyncio
@pytest.mark.parametrize('fail', [False, True])
async def test_real_publisher_uses_request_transaction_and_record_identity(fail):
    app = create_app(enable_db_middleware=False)
    tenant = uuid.uuid4()
    request = Request({'type': 'http', 'app': app, 'headers': [(b'x-tenant-id', str(tenant).encode())], 'state': {'tenant_id': tenant}})
    sync = SqlSessionDouble(fail)
    session = AsyncSessionDouble(sync)
    token = set_db_session(session)
    # Use production wiring: install the owner publisher, then adapt its session.
    async with app.router.lifespan_context(app):
        try:
            if fail:
                with pytest.raises(RuntimeError, match='declared database refusal'):
                    await create_sample(request, SampleRecordCreate(name='example'))
            else:
                await create_sample(request, SampleRecordCreate(name='example'))
            record, = app.state.sample_store[tenant]
            assert session.calls == 1
            statement, parameters = sync.calls[0]
            assert 'INSERT INTO service_outbox' in statement
            assert parameters['tenant'] == tenant
            assert parameters['envelope']['correlation_id'] == str(record.id)
            assert parameters['envelope']['payload'] == record.to_event_payload()
        finally:
            reset_db_session(token)


@pytest.mark.asyncio
async def test_real_publisher_refuses_missing_request_session():
    owner = TransactionalTenantEventPublisher(None, 'contract-test')
    adapter = RequestSessionPublisher(owner)
    with pytest.raises(RuntimeError, match='No database session'):
        await adapter.publish(tenant_id=uuid.uuid4(), event_type='template.sample.created.v1', payload={})
