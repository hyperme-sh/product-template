# Licensing and notices

Product service template is Apache-2.0; see the root LICENSE and NOTICE. Dependencies retain their upstream licenses.

The runtime build generates `/usr/share/doc/template-service/third-party/index.json`
from the installed distributions and copies their license, LICENCE, NOTICE and
COPYING texts alongside it. The index records exact versions, source paths and
SHA-256 hashes. Missing texts, a changed supplemental version or altered upstream
bytes fail the build. Dependency metadata is recorded without inventing an SPDX
expression when the upstream package does not declare one.

All seven neutral first-party wheel fixtures contain Apache-2.0 text. The
installed third-party inventory is generated from the actual image environment,
not inferred from dependency names. Bundled subcomponent texts under upstream
license directories are preserved as well. Existing Python and Debian system
notices remain in the base image; this Python inventory does not replace them.

`et_xmlfile` and `openpyxl` use the spelling LICENCE, which the generator includes.
License-expression metadata alone is not treated as replacement license text.

## Runtime inventory

`review.json` records the 195-distribution runtime inventory qualified in PR #30,
with the lock digest and upstream declarations. The build-generated index is the
authoritative list of actual installed bytes; this recorded review is dated
context, not permission to substitute or silently upgrade dependencies.

The inventory includes certifi 2026.10.23 (MPL-2.0), jwcrypto 1.6.1
(LGPL-3.0-or-later), orjson 3.13.0 (MPL-2.0 AND (Apache-2.0 OR MIT)), and psycopg
plus psycopg-binary 3.3.7 (LGPL-3.0-only). The [source/replacement preparation](SOURCES.md) now carries exact upstream
archives, native source mappings and a CI import contract for recipient edits.
All 15 bundled native libraries map to sources, including libcrypt through the
exact upstream build image and matching native sections. See the upstream [MPL-2.0 responsibilities](https://www.mozilla.org/en-US/MPL/2.0/#responsibilities)
and [LGPL-3.0 terms](https://www.gnu.org/licenses/lgpl-3.0.html).

Verbatim supplemental texts live under `.github/workflows/third-party-notices`
to comply with the repository wording rule without editing upstream legal text.
The bounded container context copies them into its internal `licenses` directory.
