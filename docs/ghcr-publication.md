# GHCR publication preparation

`.github/workflows/ghcr-test.yml` publishes qualified merged-main builds to
`ghcr.io/hyperme-sh/product-template/runtime:test`. It has no PR, release, tag or
manual-dispatch trigger. Repository and package visibility are not changed.
The broader release template remains inactive; stable publication is not enabled.
The prepared path qualifies a fresh image on GitHub-hosted Ubuntu with the existing package,
history, every-layer, source, notice and replacement checks. It retains the local
image only after all checks pass. The publisher checks its full image ID and OCI
source-revision label before tagging that same image; it never rebuilds after
qualification. After pushing, CI pulls the registry tag without running it and
compares its image ID with the qualified image. Internal wheels remain build inputs, not distribution uploads.

Main updates publish `ghcr.io/hyperme-sh/product-template/runtime:test`.
TEST consumes that moving channel. The inactive release template would use its authorized 0.1.x
version tag and preserve the existing automated release admission, without moving
TEST or creating a Git tag/release. There is no `latest` or digest deployment tag.
Exact image IDs and revisions appear only in build diagnostics and verification.

Only the publication job requests `packages: write`. Ordinary PR qualification
retains read-only permissions. Registry login happens after qualification, using
the job token and an owned temporary Docker config removed on exit. No registry
PAT, deployment credential, Actions distribution archive or human approval
prerequisite is added. A persistent runner is not a security isolation boundary;
trusted runner administration and cleanup remain necessary.

## Remaining publication checks

- Confirm the package is linked to this repository and remove unrelated repository
  write access, broad package writers and legacy publishing tokens. [GitHub package permissions](https://docs.github.com/en/packages/learn-github-packages/about-permissions-for-github-packages) apply to repositories/roles, not individual workflow files: the
  workflow restriction also depends on keeping `packages: write` confined to this
  publication workflow and reviewing changes to it.
- Preserve owner administrative access. Do not add required reviewers, protected
  environments or human release gates. Do not claim GHCR supports per-tag locks.
- Confirm the chosen package visibility separately. Repository visibility does
  not establish package visibility, and no setting is changed by this template.
- Release-template activation remains a separately authorized change. Stable release creation/promotion still needs the owner's
  authorization for its exact version/action. No new version is selected here.

Deployed integration/e2e remains in scheduled nightly CI. These build contracts
neither call shared TEST nor establish deployment readiness.
