# Maintaining FoxxDesk

## Upstream sync

- Commit the official RustDesk source ZIP to `vendor/rustdesk`, then merge that branch into `upgrade/foxxdesk-<version>`. Record the ZIP's SHA-256 in the vendor commit, and both old and new `hbb_common` gitlinks in the pull request.
- Inspect the diff between the previous and the new vendor commit. Separate protocol or security updates from branding and distribution changes. Keep a running record in [AUTHORS.md](../AUTHORS.md) and [CHANGELOG.md](../CHANGELOG.md).
- Inspect the precise submodule commit range. Verify the gitlink can be checked out using the public URL in `.gitmodules`. Run Rust and Flutter tests, Android packaging checks and platform smoke tests on the resulting branch.
- Submit generally useful fixes against the relevant RustDesk upstream branch with its contribution workflow. Review upstream advisories and tracked dependency changes on each sync.
- Follow the [rebrand and submodule runbook](REBRANDING.md). Merge the upgrade pull request with a merge commit, never squash or rebase, so the next vendor merge finds its base.

## Release process

1. Update [CHANGELOG.md](../CHANGELOG.md). Align the application versions in Cargo, Flutter and the platform build workflow. Review the platform and signing matrix and verify that the [licenses and source](LICENSING.md) are ready for distribution.
2. Run **FoxxDesk Build** on the reviewed commit with `build_mode=full` and `publish_release=true`. The other parameters are optional:
   - `release_tag` empty: the workflow uses `foxxdesk-<version>`. When that tag already names another commit it takes the next free `foxxdesk-<version>-<n>`, so a release always holds the packages of one commit. A tag given explicitly must name the dispatched commit.
   - Publishing turns `smart_cache` off. Released packages are never built from a cache.
3. The workflow creates the tag and a prerelease, or reuses the release of that tag, and attaches the source archive with the submodule and the release documents. Each platform group then publishes on its own as soon as its build finishes. Every package goes through the static audit and the signing policy, and is uploaded only if both pass. A failure on one platform does not hold back the others.
   - Windows EXE and MSI need a valid, timestamped Authenticode signature from the certificate in `FOXXDESK_WINDOWS_CERT_SHA256`. APKs need a distribution certificate, the same for every ABI. A package that fails this stays a test artifact of the run, and the release lists the reason.
   - A name already on the release is never replaced. When a rebuild differs from the published file, the published file is kept and the run reports the difference.
4. When the run ends, `finalize-release` writes `SHA256SUMS`, attaches the SBOM and updates the **Packages** section of the release notes with the available and pending packages. A release with pending packages stays a prerelease.
5. To add pending packages, use **Re-run failed jobs** on the same run. Only the failed builds and their publication jobs run again, and the successful packages are reused. Alternatively, dispatch `build_mode=custom` with the missing groups on the same commit. Either way the packages join the same release. A source change gives a new commit and therefore a new tag and release.
6. Review the release: commit, asset set, hashes, licenses and signatures. Record tested OS and architecture combinations and known limits in the release notes. Promote it from prerelease to a stable release in the GitHub UI once it is complete and reviewed. Keep tags and release assets fixed once public.

`SHA256SUMS` uses GitHub's SHA-256 for every uploaded asset other than the checksum file itself. The manifest detects corruption and verifies a download against the list on the trusted release. Platform signatures and independently verifiable build attestations establish additional provenance. FoxxDesk 1.5.5 disables automatic upstream updates and links to FoxxDesk Releases. See the [signing runbook](signpath/INTEGRATION.md) for the Windows certificate verification and pilot.

The Syft job scans the source checkout, including the pinned submodule. The published SBOM describes the source and discovered dependencies. System libraries, resolved platform libraries, prebuilt inputs and final archives warrant a per-platform SBOM in a future release. The [GitHub artifact attestations guide](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations) describes verification for future signed provenance.

The [artifact audit](ARTIFACT-AUDIT.md) describes the release checks and the remaining runtime and signing evidence.
