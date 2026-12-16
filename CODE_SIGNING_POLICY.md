# Code signing policy

[Português (Brasil)](CODE_SIGNING_POLICY.pt-BR.md) · [Public policy](https://desk.foxxs.site/code-signing/) · [Privacy policy](PRIVACY.md)

FoxxDesk is maintained by MGN Systems. The SignPath Foundation integration is prepared for validation and awaits eligibility review, approval and configuration. The published Windows 1.5.4 preview files were checked and are unsigned.

| Role | Assigned maintainer | Responsibility |
| --- | --- | --- |
| Authors | Matheus Guimarães ([MGuimaraesN](https://github.com/MGuimaraesN)) | Maintain the source, build definitions and dependency pins. |
| Reviewers | Matheus Guimarães | Review external changes, including upstream deltas and changes to CI, packaging and submodules. |
| Approvers | Matheus Guimarães | Review provenance and validation results before manually approving each signing request and separately approving a release. |

The assigned roles currently have one maintainer. MFA is required on both GitHub and SignPath. Evidence of enforcement, the review rules for the release ref and acceptance of this maintainer arrangement are pending.

## Builds and verification

1. Build the reviewed Git commit and the pinned submodule on GitHub-hosted runners. Use the recorded run, commit and tag. Build release candidates with the release cache disabled.
2. Review static package identity, dependency and license provenance, test results and installer behavior. Only submit the project artifacts allowed by the configured SignPath policy. Retain original third-party signatures and driver bytes.
3. The submitter sends the immutable, same-run Actions artifact to the approved SignPath policy. Each request needs approval in SignPath. For MSIs, the approved own executable is signed before the outer installer. Sign the unpacked own executables before building a portable package for distribution.
4. Verify Authenticode, certificate identity, trusted chain and timestamp on Windows. Verify the resulting metadata and calculate SHA-256 from the signed bytes. Bind reports and test evidence to the exact package digest.
5. Publish the exact Corresponding Source, audited assets, SBOM, SHA-256 manifest and release notes after human approval.

The parent Git tree pins the reviewed `hbb_common` source. The release audit records both the RustDesk base and the FoxxDesk fork revision. Review the submodule delta with the client and build definitions before approving signed artifacts. [Source verification](docs/REBRANDING.md)

On Windows, run `Get-AuthenticodeSignature -LiteralPath .\foxxdesk-package.exe` and check the reported publisher against the release notes. Compare the file hash with `Get-FileHash -Algorithm SHA256 -LiteralPath .\foxxdesk-package.exe`. An Authenticode signature helps establish provenance and integrity. Windows may still show reputation warnings.

## Incident response

Report suspected signature misuse, compromised build credentials or unsafe installers through [private vulnerability reporting](SECURITY.md). The maintainer reviews the associated runs and hashes, suspends affected signing and distribution, revokes affected tokens, and coordinates certificate revocation with the issuer or SignPath when applicable. Users receive affected versions, digests and recovery steps through a public security advisory when disclosure is appropriate.

The [integration guide](docs/signpath/INTEGRATION.md) records the attribution to activate after official approval and successful verification of the distribution flow.
