# Contributor guidance

The sample service lives in `src/template_service`. Preserve tenant scoping and typed events. Use an injected event sink for unit tests.

See [README.md](README.md) for development instructions. Run unit and contract checks in CI.

A version tag identifies a release. Verify downloadable artifacts by their complete digest. Keep per-file checksum manifests out of release contracts.
