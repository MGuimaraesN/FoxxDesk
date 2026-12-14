# Roadmap

## In the project today

- Remote control, file transfer and configurable ID and relay servers inherited from RustDesk.
- FoxxDesk-branded distribution and preview assets for Windows, macOS, Linux and Android.
- Brazilian Portuguese UI inherited from upstream, with FoxxDesk documentation in English and pt-BR.
- Selectable CI build groups, reusable build jobs and Android build recovery tools in the 1.5.4 upgrade branch.

## Next priorities

| Priority | Planned work | How to validate |
| --- | --- | --- |
| 1 | Verify the package and signing matrix, publish versioned checksums and hold a cross-platform install and uninstall review before each new release. | Record the exact tag, packages, signatures, platforms and results in the release notes. |
| 1 | Walk through self-hosted configuration in pt-BR, including public key verification and troubleshooting. | Two independently configured devices connect with both direct and relayed scenarios documented. |
| 2 | Review pt-BR terminology and remaining untranslated UI strings. | Validate against the English source, preserve interpolation tokens and submit generally useful translations upstream. |
| 2 | Add an opt-in connection diagnostic summary that shows server reachability and direct or relayed mode. | The user can preview and redact a local export before sharing it. |
| 3 | Document repeatable deployment on managed endpoints. | Prove install, server configuration and uninstall on a clean test system. |
| 3 | Capture release-specific screenshots and evaluate a bilingual GitHub Pages landing page. | Use real captures with sensitive session fields hidden and link downloads to GitHub Releases. |

Discuss major changes in [GitHub Discussions](https://github.com/MGuimaraesN/FoxxDesk/discussions). See [community and adoption](docs/COMMUNITY.md) for release announcements, contributor onboarding and impact tracking.
