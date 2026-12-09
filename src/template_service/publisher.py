"""Adapt the synchronous owner outbox to the request's async database session."""
from controlplane_tenancy.db_session import get_db_session


class RequestSessionPublisher:
    def __init__(self, owner):
        self.owner = owner

    async def publish(self, *, tenant_id, event_type, payload, correlation_id=None):
        session = get_db_session()
        await session.run_sync(lambda business_session: self.owner.publish_in_session(
            business_session, tenant_id=tenant_id, event_type=event_type,
            payload=payload, correlation_id=correlation_id,
        ))

    async def stop(self):
        await self.owner.stop()
