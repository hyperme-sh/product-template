# GHCR publication preparation

`.github/workflows/ghcr-main.yml` publishes qualified merged-main builds to
`ghcr.io/hyperme-sh/product-template/runtime`. It has no PR, release, tag or
manual-dispatch trigger. Repository and package visibility are not changed.
The inactive workflow template under `.github/workflows/templates/` remains
uninstalled until separately authorized.

Main pushes publish:

- `ghcr.io/hyperme-sh/product-template/runtime:sha-<git-revision>` (immutable)
- `ghcr.io/hyperme-sh/product-template/runtime:latest` only when the push commit
  is still the tip of `main` after `git fetch origin main`

There are no `:test`, `:prod`, or automatically created `vX.Y.Z` git tags on
main pushes. The inactive release template would use an authorized `0.1.x`
version image tag through `--channel release` without moving `latest`.

The prepared path qualifies a fresh image on GitHub-hosted Ubuntu with the existing package,
history, every-layer, source, notice and replacement checks. It retains the local
image only after all checks pass. The publisher verifies the qualified image ID
and OCI source-revision label, preflights any existing immutable `sha-<revision>`
tag in GHCR (config digest vs local image ID) before moving `:latest`, and never
rebuilds after qualification. After pushing, CI pulls the registry tag without
running it and compares its image ID with the qualified image. Internal wheels
remain build inputs, not distribution uploads.

Only the publication job requests `packages: write`. Ordinary PR qualification
retains read-only permissions. Registry login happens after qualification, using
the job token and an owned temporary Docker config removed on exit. No registry
PAT, deployment credential, Actions distribution archive or human approval
prerequisite is added.

## Remaining publication checks

- Confirm the package is linked to this repository and remove unrelated repository
  write access, broad package writers and legacy publishing tokens. [GitHub package permissions](https://docs.github.com/en/packages/learn-github-packages/about-permissions-for-github-packages) apply to repositories/roles, not individual workflow files: the
  workflow restriction also depends on keeping `packages: write` confined to this
  publication workflow and reviewing changes to it.
- Confirm the chosen package visibility separately. Repository visibility does
  not establish package visibility, and no setting is changed by this template.
- Release-template activation remains a separately authorized change.

Deployed integration/e2e remains in scheduled nightly CI. These build contracts
neither pin peer services nor establish deployment readiness.