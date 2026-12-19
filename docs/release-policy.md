# Release compatibility

This component's declared release line is **0.1**. Owner CI checks
the tracked version policy on pull requests, main updates and tag pushes.
Patch versions advance independently and preserve the accepted package contract.

Select stable releases by immutable version tag. Verify downloadable artifacts by their whole-artifact digest. See [Releasing](releasing.md) for GHCR tags on `main` and stable releases.

Do not add required reviewers, branch protections, approval rulesets, environment
approvals, CODEOWNERS approval requirements, or release/deployment approval gates
unless the user explicitly requests that specific change. This includes production
releases. Automated tests and advisory reviews are welcome; human approval
prerequisites are not. GitHub plan upgrades are not release-adoption prerequisites.

Development snapshots are recorded by CI.
