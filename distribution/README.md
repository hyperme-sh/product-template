# Product service template

A copyable FastAPI sample service with in-memory tenant-scoped records, health
and version endpoints, OpenAPI, and typed events on `controlplane.events.v1`.
Package `template-service` version 0.1.0; application factory
`template_service.app.create_app`; entry point `python -m template_service.main`.

`GET/POST /api/v1/samples` uses `X-Tenant-ID` to scope the sample store. The
header selects a tenant; it is not authentication or authorization. Add verified
identity and tenant membership checks before using the template for real data.
Records are process-local and disappear on restart. Publishing failures do not
roll back the sample store. Production persistence and transactional events need
separate design and validation.

## Building

Use Python 3.13 and the public dependency revisions in the lockfile. Hatchling builds the wheel and source archive with `uv build`.

## Create a service

1. Start from the prepared source snapshot after dependency and license review.
2. Rename `template_service`, the distribution name, imports and entry point.
3. Replace sample models and routes, preserving health and version endpoints.
4. Add authenticated tenant authorization before exposing domain operations.
5. Replace `template.sample.created.v1` with the domain event type, using
   `controlplane.events.v1` and shared event contracts.
6. Add owner tests, edge routing and service configuration for the new service.
7. Run `uv lock` and register package checks with scoped CI dependency access.
8. Register container, edge, persistence and event delivery checks in nightly CI.

## License

The template is licensed under Apache-2.0. See LICENSE and NOTICE. Dependencies retain their upstream licenses.
