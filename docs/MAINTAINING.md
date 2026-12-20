# Maintaining FoxxDesk

## Upstream sync

- Fetch the official tags from the RustDesk Git repository. Compare the previous tag with the next one, including both submodule revisions. Document the reviewed delta and the exact gitlinks.
- Use the [integration runbook](REBRANDING.md) to establish the previous tag as an ancestor once, then merge each new release with its history. Preserve both merge parents and inspect additions, deletions and conflicts.
- Confirm that the fork contains the required upstream revision and is publicly fetchable. Run the rebrand preview, application and idempotence checks, then run Rust, Flutter, localization, packaging and platform tests.

## Release process

1. Update [CHANGELOG.md](../CHANGELOG.md). Align the application versions in Cargo, Flutter and the platform build workflow. Review the platform and signing matrix and verify that the [licenses and source](LICENSING.md) are ready for distribution.
2. First run **FoxxDesk Build** with `build_mode=full`, `smart_cache=false` and publication off. After acceptance testing, dispatch the same reviewed commit with `build_mode=full` and `publish_release=true`. The other parameters are optional:
   - `release_tag` empty: the workflow uses `foxxdesk-<version>`. When that tag already names another commit it takes the next free `foxxdesk-<version>-<n>`, so a release always holds the packages of one commit. A tag given explicitly must name the dispatched commit.
   - Publishing turns `smart_cache` off. Released packages are never built from a cache.
3. The workflow creates the tag and a prerelease, or reuses the release of that tag, and attaches the source archive with the submodule and the release documents. When the build matrix finishes, the publication workflow processes the available groups independently. Every package goes through the static audit and the signing policy, and is uploaded only if both pass. A failure on one platform does not hold back the others.
   - Windows EXE and MSI need a valid, timestamped Authenticode signature from the certificate in `FOXXDESK_WINDOWS_CERT_SHA256`. APKs need the same distribution certificate across all ABIs and the universal package. For DMGs, the app must pass strict signature verification and the disk image must pass the macOS distribution assessment. An ad-hoc seal alone is for testing. A package that fails this stays a test artifact of the run, and the release lists the reason.
   - A name already on the release is never replaced. When a rebuild differs from the published file, the published file is kept and the run reports the difference.
4. When the run ends, `finalize-release` writes `SHA256SUMS`, attaches the SBOM and updates the **Packages** section of the release notes with the available and pending packages. A release with pending packages stays a prerelease.
5. To add pending packages, use **Re-run failed jobs** on the same run. Check the publication records after the retry and confirm that each missing group was processed. Alternatively, dispatch `build_mode=custom` with the missing groups on the same commit. Either way the packages join the same release. A source change gives a new commit and therefore a new tag and release.
6. Review the release: commit, asset set, hashes, licenses and signatures. Record tested OS and architecture combinations and known limits in the release notes. Promote it from prerelease to a stable release in the GitHub UI once it is complete and reviewed. Keep tags and release assets fixed once public.

`SHA256SUMS` uses GitHub's SHA-256 for every uploaded asset other than the checksum file itself. The manifest detects corruption and verifies a download against the list on the trusted release. Platform signatures and independently verifiable build attestations establish additional provenance. FoxxDesk 1.5.5 disables automatic upstream updates and links to FoxxDesk Releases. See the [signing runbook](signpath/INTEGRATION.md) for the Windows certificate verification and pilot.

The Syft job scans the source checkout, including the pinned submodule. The published SBOM describes the source and discovered dependencies. System libraries, resolved platform libraries, prebuilt inputs and final archives warrant a per-platform SBOM in a future release. The [GitHub artifact attestations guide](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations) describes verification for future signed provenance.

The [artifact audit](ARTIFACT-AUDIT.md) describes the release checks and the remaining runtime and signing evidence.
