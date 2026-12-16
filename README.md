<p align="center">
  <img src="res/icon.png" width="128" height="128" alt="FoxxDesk logo">
</p>

<h1 align="center">FoxxDesk</h1>

<p align="center">Open-source remote desktop and support client maintained by MGN Systems.</p>

[Português (Brasil)](README.pt-BR.md) · [Official website](https://desk.foxxs.site) · [Downloads](https://github.com/MGuimaraesN/FoxxDesk/releases) · [Quick start](docs/QUICKSTART.md) · [Support](SUPPORT.md)

[Documentation](https://desk.foxxs.site/docs/) · [Privacy policy](PRIVACY.md) · [Terms of use](TERMS.md) · [Code signing policy](CODE_SIGNING_POLICY.md) · [Download page](https://desk.foxxs.site/download/)

[![Version, including previews](https://img.shields.io/github/v/release/MGuimaraesN/FoxxDesk?include_prereleases&sort=date)](https://github.com/MGuimaraesN/FoxxDesk/releases)
[![License](https://img.shields.io/github/license/MGuimaraesN/FoxxDesk)](LICENCE)
[![Release asset downloads](https://img.shields.io/github/downloads/MGuimaraesN/FoxxDesk/total)](https://github.com/MGuimaraesN/FoxxDesk/releases)
[![CI](https://github.com/MGuimaraesN/FoxxDesk/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/MGuimaraesN/FoxxDesk/actions/workflows/ci.yml)
[![Platform builds](https://github.com/MGuimaraesN/FoxxDesk/actions/workflows/foxxdesk-build.yml/badge.svg)](https://github.com/MGuimaraesN/FoxxDesk/actions/workflows/foxxdesk-build.yml)

FoxxDesk is a RustDesk-derived client for viewing and controlling computers you have permission to access. It supports file transfer, clipboard sharing and configurable ID and relay servers. Availability depends on the device, operating system and session permissions.

The fork adds FoxxDesk branding and distribution, a build workflow with selectable platform groups and development caches, and Android packaging recovery tooling. The remote desktop protocol, session capabilities and Brazilian Portuguese UI are based on RustDesk. See the [upstream base and FoxxDesk changes](AUTHORS.md) and the [roadmap](ROADMAP.md).

## Download and install

The 1.5.5 source upgrade is under validation. The release page contains the published previews.

The [FoxxDesk releases page](https://github.com/MGuimaraesN/FoxxDesk/releases) lists the available previews. Open a release's **Assets** and choose the package for your operating system and CPU.

| Platform | Packages distributed in the 1.5.4 preview |
| --- | --- |
| Windows | Portable `.exe` and installer `.msi` for x86-64 and ARM64. Legacy x86 Sciter executable. |
| macOS | `.dmg` for Apple silicon and Intel. Grant Screen Recording and Accessibility as needed. |
| Linux | `.deb`, `.rpm`, `.AppImage` and Arch package where listed. Match your distribution and architecture. |
| Android | APK for ARM64, ARMv7 or x86-64, or the universal APK if available for the release. |

The source tree includes an iOS build target. The Web runtime depends on a separate client source tree. Check the [build guide](docs/BUILDING.md) for the scope of both targets.

Use the [quick start](docs/QUICKSTART.md) for installation, package verification and your first session.

## Screenshot

![FoxxDesk 1.5.5 candidate settings on Linux](docs/screenshots/foxxdesk-1.5.5-linux-settings.png)

Settings screen from the 1.5.5 Linux x86-64 Flutter build candidate.

![FoxxDesk 1.5.5 · Linux x86-64 Sciter](docs/screenshots/foxxdesk-1.5.5-linux-sciter.png)

Local FoxxDesk 1.5.5 build using the legacy Sciter desktop UI on Linux x86-64.

## Use your own server

FoxxDesk can use a self-hosted RustDesk Server OSS deployment for device discovery and relaying. Configure the **ID Server** and its public **Key** on both clients in **Settings → Network**. Set **Relay Server** explicitly if your deployment needs it. The [self-hosting guide](docs/SELF-HOSTING.md) covers server setup, trust and connection checks.

## Build and contribute

```sh
git clone --recurse-submodules https://github.com/MGuimaraesN/FoxxDesk.git
cd FoxxDesk
```

Follow the [build guide](docs/BUILDING.md) for native dependencies, toolchain versions and test commands. Start with the [contribution guide](CONTRIBUTING.md) or the [good first issues](https://github.com/MGuimaraesN/FoxxDesk/labels/good%20first%20issue).

## License and credits

FoxxDesk is distributed under the [GNU Affero General Public License v3.0](LICENCE). The original RustDesk code and contributions retain their copyright and attribution. See [Authors and upstream](AUTHORS.md), [licensing and distribution](docs/LICENSING.md) and [private security reporting](SECURITY.md).
