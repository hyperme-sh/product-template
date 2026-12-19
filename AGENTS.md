# Contributor guidance

Organization-wide rules, release policy, and feature documentation standards live in [FyberLabs/infra/AGENTS.md](https://github.com/FyberLabs/infra/blob/main/AGENTS.md) (including R56: per-service feature docs under `docs/features/<slug>.md`). Public architecture and roadmap: [hyperme-sh/docs](https://github.com/hyperme-sh/docs).

## Service layout

The sample service lives in `src/template_service`. Preserve tenant scoping and typed events. Use an injected event sink for unit tests.

## Build and test

```bash
uv sync --frozen
bash scripts/check-package.sh          # unit + contract tests (includes tests_tools)
bash scripts/check-container.sh      # runtime image qualification (needs Docker)
```

See [README.md](README.md) for fork steps and CI overview.

## Releases

Stable releases use immutable version tags. Verify downloadable artifacts by their complete digest. Keep per-file checksum manifests out of release contracts.