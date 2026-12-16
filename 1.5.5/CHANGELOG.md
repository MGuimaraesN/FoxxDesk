# Changelog

## 1.5.5 · in validation

- Integrated the RustDesk 1.5.5 changes for input, clipboard, desktop sessions and portable Windows service authentication.
- Updated product metadata, Android build number 73 and the official website at `desk.foxxs.site`.
- Verified the existing FoxxDesk submodule branding against the upstream 1.5.5 gitlink.
- Fixed Windows Flutter SDK extraction on hosted runners and reduced duplicated work in the Linux ARMv7 CMake and vcpkg bootstrap.
- Added versioned rebranding, package inspection with JSON and Markdown evidence, and a bilingual website preview.

## Open source preparation carried forward from 1.5.4

- Added current English and Brazilian Portuguese project documentation, installation and self-hosting guides, contributor information and private security reporting instructions.
- Updated FoxxDesk distribution metadata and restored upstream copyright notices alongside the fork attribution.
- Updated the locked crossbeam-channel dependency to 0.5.15.
- Added repository checks for CI files, Python build tooling and documentation, plus a single draft release with SHA-256 checksums, a source archive and a source SBOM.

## 1.5.4 preview · 2026-12-09

The [published 1.5.4 preview](https://github.com/MGuimaraesN/FoxxDesk/releases/tag/foxxdesk-1.5.4) provides Windows, macOS, Linux and Android assets. Use the release's asset list for the available formats and architectures.

The [1.5.4 upgrade branch](https://github.com/MGuimaraesN/FoxxDesk/tree/upgrade/foxxdesk-1.5.4) tracks the RustDesk 1.5.4 source baseline and adds the FoxxDesk build and Android packaging work listed in [AUTHORS.md](AUTHORS.md).
