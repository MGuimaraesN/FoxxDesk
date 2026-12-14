# Maintaining FoxxDesk

## Upstream sync

- Start on an integration branch. Record the previous FoxxDesk commit, the exact RustDesk tag or SHA, and both old and new `hbb_common` gitlinks.
- Inspect `git log --left-right` and the diff against the selected RustDesk revision. Separate protocol or security updates from branding and distribution changes. Keep a running record in [AUTHORS.md](../AUTHORS.md) and [CHANGELOG.md](../CHANGELOG.md).
- Inspect the precise submodule commit range. Verify the gitlink can be checked out using the public URL in `.gitmodules`. Run Rust and Flutter tests, Android packaging checks and platform smoke tests on the resulting branch.
- Submit generally useful fixes against the relevant RustDesk upstream branch with its contribution workflow. Review upstream advisories and tracked dependency changes on each sync.
- For the 1.5.5 rebrand, dry-run with `python3 scripts/apply_foxxdesk_rebrand.py --target /path/to/rustdesk-1.5.5 --dry-run`. The default delta comes from the reviewed commit in [foxxdesk.toml](../foxxdesk.toml). To reproduce a different reviewed FoxxDesk commit, supply its full SHA with `--source-revision`. Use the fixed submodule gitlink from that commit when building. The branch hint in `.gitmodules` is historical and does not set the revision used by `git submodule update --init --recursive`.

## Release process

1. Update [CHANGELOG.md](../CHANGELOG.md). Align the application versions in Cargo, Flutter and the platform build workflow. Review the platform and signing matrix and verify that the [licenses and source](LICENSING.md) are ready for distribution.
2. From the reviewed commit, create a new tag of the form `foxxdesk-<version>` or `foxxdesk-<version>-<build>`. A tag must identify the source used by the release.
3. Run **FoxxDesk Build** on that tag with `build_mode=full`, `smart_cache=false`, `upload_artifact=true`, `publish_release=true` and `upload_tag` equal to the tag. The workflow prepares a draft and collects the platform packages as workflow artifacts. It attaches packages, source with the submodule, a CycloneDX source SBOM, package reports, Authenticode evidence and `SHA256SUMS` after the static audit, signature checks and digest comparison pass.
4. Review the completed run and draft before publishing. Verify the exact commit, asset set, hashes, licenses and platform signatures where applicable. Record tested OS and architecture combinations, signing status and known limits in the release notes. An incomplete run can leave a draft to inspect. Review it before retrying failed jobs or removing it. Use a fresh tag for a different build commit.
5. Publish the reviewed draft in the GitHub release UI with the appropriate prerelease or stable status. Keep tags and release assets fixed once public.

`SHA256SUMS` uses GitHub's SHA-256 for every uploaded asset other than the checksum file itself. The manifest detects corruption and verifies a download against the list on the trusted release. Platform signatures and independently verifiable build attestations establish additional provenance. FoxxDesk 1.5.5 disables automatic upstream updates and links to FoxxDesk Releases. See the [signing runbook](signpath/INTEGRATION.md) for the Windows certificate verification and pilot.

The Syft job scans the source checkout, including the pinned submodule. The published SBOM describes the source and discovered dependencies. System libraries, resolved platform libraries, prebuilt inputs and final archives warrant a per-platform SBOM in a future release. The [GitHub artifact attestations guide](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations) describes verification for future signed provenance.

The [artifact audit](ARTIFACT-AUDIT.md) describes the release checks and the remaining runtime and signing evidence.
