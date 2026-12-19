# Releasing product-template

Releases for this service are container images, tagged with immutable revision or version tags only. There is no Python package, wheel, or prepared-snapshot distribution.

- Merged `main` publishes `runtime:sha-<git-revision>` and may move `runtime:latest` when the build commit is still `main`'s tip.
- Stable releases use an immutable `0.1.x` version image tag (`--channel release`); there is no `:prod` or `:test` channel tag.

Pull-request and `main` checks still build and test the source, including any clean-source or secret scan already in those jobs, and then discard temporary distribution files. They do not retain or publish package artifacts.

The owner version policy also runs on tag pushes. The former package release-channel workflow has been removed.

The checked-in publication workflow covers main-line GHCR publication. Stable publication uses an owner-local admission check for the exact version.