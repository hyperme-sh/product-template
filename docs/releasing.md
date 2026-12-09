# Releasing product-template

Releases for this service are container images, tagged with channel or version tags only. There is no Python package, wheel, or prepared-snapshot distribution.

- TEST uses the `:test` channel tag.
- Production uses a version tag for each release and `:prod` as the moving channel alias.


Pull-request and `main` checks still build and test the source, including any clean-source or secret scan already in those jobs, and then discard temporary distribution files. They do not retain or publish package artifacts.

The owner version policy also runs on tag pushes. The former package release-channel workflow has been removed.

The checked-in publication template covers the moving TEST channel. Stable
publication uses an owner-local admission check for the exact version.
