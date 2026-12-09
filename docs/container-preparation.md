# Container preparation

CI builds temporary dependency wheels from the public Git revisions in `uv.lock`. The runtime packages the service wheel and its dependencies with their license notices.

- PR CI builds a bounded, non-root image named
  `ghcr.io/hyperme-sh/product-template/runtime:preparation-<run>-<attempt>`.
  This is a local CI tag only, not a registry push. It inspects all saved runtime
  image layers for hosted modules and secrets, compares installed owner bytes
  with source and emits dependency license metadata to the job log. Neutral
  payment event schemas remain allowed; hosted implementations do not.
- Apache-2.0 owner LICENSE and NOTICE are included in internal packages and the
  runtime image. [Dependency notices](../licenses/README.md) preserve installed
  upstream texts and supplements for locked dependencies. CI refuses
  missing texts and changed supplement versions/hashes. The
  [source/replacement bundle](../licenses/SOURCES.md) covers the five recorded
  LGPL/MPL distributions, including verified bundled libcrypt source provenance.
- [GHCR publication preparation](ghcr-publication.md) activates merged-main TEST publication
  and retains an inactive release template. It publishes the already-qualified local image,
  retains release admission and confines registry login to the final push step.
  Release activation and package writer settings remain separate authorized changes;
  GHCR has no ACR-style per-tag lock. Do not add human approval prerequisites.
- Record exact source and image identifiers for diagnosis. Deploy TEST through
  its moving channel; keep deployed integration and end-to-end validation in
  the scheduled nightly batch.

The anonymous CI job checks the neutral graph without repository credentials;
it does not waive the hosted-code, licensing, history or image checks above.
The fixture job retains its narrower offline contract purpose.
