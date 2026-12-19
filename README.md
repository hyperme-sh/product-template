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

## Development

Use Python 3.13 and uv 0.11.26. The locked Git dependencies are in public
repositories; dependency access does not require an App token.

    uv sync --frozen
    bash scripts/check-package.sh

The suite runs from source, a normally installed wheel outside this checkout,
and a rebuilt source distribution. Wheel runtime bytes must match source.
HTTP tests disable database middleware and inject an event sink; they do not
establish PostgreSQL RLS, event delivery or deployment acceptance. A live process
requires `DATABASE_URL` for database middleware and the event publisher. The
neutral publisher writes the owner `service_outbox` table through the request's
existing transaction, using the sample record UUID as its operation identity.
Provision the owner outbox schema through deployment configuration; this template
neither creates tables at startup nor runs a relay. The store remains in-memory
and is still not rolled back if publication fails.

## Create a service

1. Copy this repository into the new service repository.
2. Rename `template_service`, the distribution name, imports and entry point.
3. Replace sample models and routes, preserving health and version endpoints.
4. Add authenticated tenant authorization before exposing domain operations.
5. Replace `template.sample.created.v1` with the domain event type, using
   `controlplane.events.v1` and shared event contracts.
6. Update wheel paths, tests, edge-routes.json, service configuration and README.
7. Update `uv.lock` and qualify the dependency changes in pull-request CI.
8. Validate a standalone container, edge registration, persistence and event
   delivery independently before deployment.

## CI qualification

Pull requests and main qualify the real locked dependencies in a fresh home and
cache without inherited tokens, credential helpers or Git configuration. The
`Anonymous package qualification` workflow uses GitHub-hosted Ubuntu. Its source,
installed-wheel and rebuilt-archive checks are unit/contract checks with the
substitutions described above. No shared-service checks run in this workflow.

The separate preparation workflow uses verified dependency fixtures and checks
source revisions, digests and transitive metadata. Fixture success alone does
not establish anonymous dependency access. Package version remains 0.1.0.

Package CI qualifies the source and installed distributions.

## Licensing

The template is Apache-2.0; see [LICENSE](LICENSE), [NOTICE](NOTICE) and
[dependency notices](licenses/README.md). Runtime images carry copied upstream
license texts and an exact installed-distribution index.

## Container preparation

Service distribution will use GHCR containers. There is no wheel, source archive
or prepared-snapshot publication workflow, and CI does not upload Actions
archives. Temporary package builds are internal qualification inputs only.

PR CI builds and inspects a non-root runtime image. Merged-main builds publish the qualified image to [GHCR](docs/ghcr-publication.md) as `runtime:sha-<revision>` and may move `runtime:latest` when the commit is still `main`'s tip.
Repository and package visibility remain unchanged. Neither a main merge nor
successful qualification authorizes a manual tag, stable release or production
promotion.

Downstream environments pin `runtime:sha-<revision>` or an authorized version tag;
there is no `:test` or `:prod` channel tag. Integration and end-to-end checks belong to the
scheduled central nightly batch. Do not dispatch those checks by hand.

The existing `product-template-installed` nightly adapter invokes the package
harness. It covers installed contracts with declared substitutions, not deployed
persistence, authentication or end-to-end readiness. The allowlisted source tree
created internally by `scripts/prepare_snapshot.py` is not a distribution product.

Event schema projection and source mapping are traced to the owning
`hyperme-sh/controlplane-events` repository at the revision recorded in
`tests/event_contract_sources.json`.

## Runtime distribution

Runtime builds do not download or bundle third-party source archives. Owner
LICENSE/NOTICE and dependency legal texts remain in the image. Source-bundle
records describe earlier builds only; no separate source container is introduced.
