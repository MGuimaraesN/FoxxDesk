# Building FoxxDesk

Clone the repository with `git clone --recurse-submodules https://github.com/MGuimaraesN/FoxxDesk.git`. For the 1.5.5 upgrade work, check out `upgrade/foxxdesk-1.5.5`. In an existing checkout, run `git submodule update --init --recursive` after switching commits.

## Native builds

The workflow files record the compiler, native library, SDK and runner combinations. Read the relevant platform job before building.

| Path | Source of build requirements |
| --- | --- |
| Linux Rust workspace and feature tests | [CI](../.github/workflows/ci.yml), Rust stable and the pinned vcpkg revision |
| Flutter desktop and mobile | [Platform build](../.github/workflows/foxxdesk-flutter-build.yml), Flutter 3.24.5 by default, Flutter 3.44.9 for eligible ARM/RISC-V jobs, and a separate Linux ARM Flutter SDK |
| Legacy Sciter | [Platform build](../.github/workflows/foxxdesk-flutter-build.yml), pinned Rust and platform-specific Sciter libraries |
| Rust–Dart bridge | [Bridge workflow](../.github/workflows/bridge.yml), the pinned generator and Flutter variants |
| Android Gradle dependencies | CI resolves Maven Central through Google's official mirror ([init script](../scripts/foxxdesk_maven_mirror.init.gradle)), with retries in [`gradle.properties`](../flutter/android/gradle.properties); [Android checker](../scripts/foxxdesk_android_check.py) |

For Linux Rust development, install the native prerequisite packages listed in `ci.yml`. Use a full vcpkg checkout for the pinned port trees. Set `VCPKG_ROOT` to the checkout at the workflow's `VCPKG_COMMIT_ID` and use vcpkg in manifest mode from the repository root.

```sh
"$VCPKG_ROOT/vcpkg" install --x-install-root="$VCPKG_ROOT/installed"
cargo build --locked
cargo test --locked --workspace --no-fail-fast
```

For the legacy GUI, use the Sciter library and Rust version for your target from the platform workflow. For Flutter builds and tests, take matching bridge outputs from the project CI build for your source revision. The local development instructions in [AGENTS.md](../AGENTS.md#flutter-rust-bridge) cover gitignored bridge files.

```sh
cd flutter
flutter pub get --enforce-lockfile
flutter test
```

With the Flutter SDK on your path, the bridge artifacts in place and Linux dependencies installed, run `python3 build.py --flutter --hwcodec --unix-file-copy-paste` from the repository root to build and package the desktop client. Use the [Linux build job](../.github/workflows/foxxdesk-flutter-build.yml) for the exact SDK patches and packaging tools.

The full workflow builds iOS for the Apple toolchain. Check Releases for distributable assets. The Web UI requires the separate `flutter/web/js` runtime, which the Git checkout does not include. The project repository can be cloned and built for native targets separately from that runtime.

## CI and local tooling

The **FoxxDesk Build** workflow accepts `fast`, `custom` and `full` builds. Use `custom` with one or more comma-separated groups for platform-specific testing. For example, use `windows`, `linux` or `android` on a repository branch that contains the workflow. The test cache is available for manual development builds. See the [release process](MAINTAINING.md#release-process) for a clean full run.

```sh
python3 -m unittest discover -s scripts -p 'test_*.py'
python3 scripts/foxxdesk_android_check.py --target . --require-tracked
python3.12 -m pip install --only-binary=:all: --require-hashes -r res/update/update_metadata_requirements.txt
python3.12 -m unittest discover -s res/update -p 'test_*.py'
```

Install the signing test dependencies in a Python 3.12 virtual environment. The pinned wheels apply to Linux x86-64. CI also validates workflow syntax and internal links in the current project guides.

## Versioned rebrand

The project identity is in [foxxdesk.toml](../foxxdesk.toml). Run `python3 scripts/apply_foxxdesk_rebrand.py --in-place` on a FoxxDesk checkout to apply the identity and the patches in `patches/`, check the FoxxDesk-only paths and validate the institutional string in every locale. A checkout that is up to date shows no diff afterwards. It needs Python 3.11 or newer, the Pillow version in `scripts/rebrand_requirements.txt`, the initialized submodule and the `vendor/rustdesk` branch. The platform build runs `foxxdesk-flutter-build.yml`, generated from the unmodified `flutter-build.yml` and `patches/flutter-build-foxxdesk.patch`: edit the generated file, then record the change with `--update-patches`. For an upstream update, follow the [rebrand runbook](REBRANDING.md).

To apply 1.5.5 to a separate upstream checkout or ZIP extraction, run the script from a committed FoxxDesk 1.5.5 checkout and pass the upstream directory in `--target`. First use `--dry-run`. Then use `--apply --yes` after reviewing the listed files. The patch is computed from the exact upstream commit to the reviewed FoxxDesk commit. The script checks the entire patch before applying it and brings in the pinned FoxxDesk submodule contents. For a Git target, include the updated gitlink when committing the changes. The legacy 1.5.4 installer remains available for that version.

See the [1.5.5 compatibility matrix](COMPATIBILITY-1.5.5.md) and the [post-build audit](ARTIFACT-AUDIT.md).
