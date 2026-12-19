"""Apply and validate the FoxxDesk product identity in the source tree."""
from __future__ import annotations

import os
from pathlib import Path
import plistlib
import re
import subprocess
import tomllib

ROOT = Path(__file__).resolve().parents[1]
SUBMODULE = Path("libs/hbb_common")


def read_profile(root: Path = ROOT):
    with (root / "foxxdesk.toml").open("rb") as file:
        manifest = tomllib.load(file)
    return manifest["identity"], manifest


def source_errors(root: Path, identity: dict, changes: dict[str, bytes] | None = None) -> list[str]:
    version = identity["version"]
    name = identity["name"]
    slug = identity["slug"]
    android = identity["android_id"]
    apple = identity["apple_id"]
    homepage = identity["website"]
    changes = changes or {}
    required = {
        "Cargo.toml": [f'name = "{slug}"\nversion = "{version}"', 'license = "AGPL-3.0-only"',
                       f'repository = "{identity["repository"]}"', 'name = "librustdesk"'],
        "Cargo.lock": [f'name = "{slug}"\nversion = "{version}"',
                       f'name = "{slug}-portable-packer"\nversion = "{version}"'],
        "libs/portable/Cargo.toml": [f'name = "{slug}-portable-packer"', f'version = "{version}"'],
        "src/common.rs": ["const UPSTREAM_SOFTWARE_UPDATES: bool = false;",
                          "if !UPSTREAM_SOFTWARE_UPDATES || is_custom_client()", "if !UPSTREAM_SOFTWARE_UPDATES {"],
        "src/updater.rs": ["if !crate::common::UPSTREAM_SOFTWARE_UPDATES {"],
        f"flatpak/{slug}.json": [f'"id": "{identity["flatpak_id"]}"', f'"command": "{slug}"'],
        f'flatpak/{identity["flatpak_id"]}.metainfo.xml': [f'<id>{identity["flatpak_id"]}</id>'],
        f"res/{slug}.service": [f"ExecStart=/usr/bin/{slug} --service"],
        "flutter/lib/consts.dart": [f'{identity["repository"]}/releases', f'{homepage}/privacy/'],
        "flutter/pubspec.yaml": [f"version: {version}+{identity['android_build']}"],
        "flutter/android/app/build.gradle": [f'namespace "{android}"', f'applicationId "{android}"',
                                              f"flutterVersionCode = '{identity['android_build']}'",
                                              f"flutterVersionName = '{version}'"],
        "flutter/android/app/src/main/AndroidManifest.xml": [f'package="{android}"', f'android:label="{name}"'],
        "flutter/macos/Runner/Configs/AppInfo.xcconfig": [f"PRODUCT_NAME = {name}", f"PRODUCT_BUNDLE_IDENTIFIER = {apple}"],
        "flutter/ios/Runner.xcodeproj/project.pbxproj": [f"PRODUCT_BUNDLE_IDENTIFIER = {apple};"],
        "flutter/windows/runner/Runner.rc": [f'"ProductName", "{name}"', f'"CompanyName", "{identity["developer"]}"'],
        "libs/hbb_common/Cargo.toml": ['name = "hbb_common"', f'homepage = "{homepage}"',
                                      identity["developer"]],
        "libs/hbb_common/src/config.rs": [f'APP_NAME: RwLock<String> = RwLock::new("{name}".to_owned())',
                                          f'LINK_DOCS_HOME: &str = "{identity["documentation"]}"'],
        f"res/{slug}.desktop": [f"Name={name}", f"Exec={slug}"],
        "build.py": [f"Homepage: {homepage}"],
        ".github/workflows/flutter-build.yml": [f'\n  VERSION: "{version}"', f"{slug}-package-", "contents: read"],
    }
    errors = []
    for path, values in required.items():
        file = root / path
        if not file.is_file():
            errors.append(f"{path}: missing")
            continue
        data = changes[path] if path in changes else file.read_bytes()
        text = data.decode("utf-8").replace("\r\n", "\n")
        if re.search(r"^(?:<<<<<<< |>>>>>>> )", text, re.M):
            errors.append(f"{path}: unresolved merge markers")
        for value in values:
            if value not in text:
                errors.append(f"{path}: missing {value}")
        if "mgnsystems.xyz" in text:
            errors.append(f"{path}: previous FoxxDesk website")
    path = "flutter/ios/Runner/Info.plist"
    plist = root / path
    if not plist.is_file() or plistlib.loads(changes.get(path, plist.read_bytes()))["CFBundleDisplayName"] != name:
        errors.append("iOS Info.plist: unexpected display name")
    translations = sorted((root / "src/lang").glob("*.rs"))
    if not translations:
        errors.append("src/lang: missing translation tables")
    for path in translations:
        if path.stem == "template":
            continue
        text = path.read_text(encoding="utf-8")
        values = re.findall(r'^\s*\("powered_by_me", "([^"]*)"\)', text, re.M)
        if len(values) != 1 or name not in values[0] or "rustdesk" in values[0].lower():
            errors.append(f"{path.relative_to(root)}: unexpected institutional translation")
    return errors


def git(root: Path, *args: str) -> bytes:
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        env.pop(key, None)
    env["GIT_CEILING_DIRECTORIES"] = str(root.parent)
    return subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, env=env, check=True,
    ).stdout


def identity_rules(identity: dict) -> dict[str, list[tuple[str, str, str]]]:
    """Match a specific field and accept only its upstream or FoxxDesk value."""
    name, slug = identity["name"], identity["slug"]
    android, apple = identity["android_id"], identity["apple_id"]
    kotlin = "com.carriez.flutter_hbb"
    bundle = "com.carriez.rustdesk"
    package = (r'\A\[package\]\r?\nname = "([^"]+)"', "rustdesk", slug)
    packer = (r'^name = "((?:rustdesk|foxxdesk)-portable-packer)"\r?$', "rustdesk-portable-packer", f"{slug}-portable-packer")
    binary = (r'^set\(BINARY_NAME "([^"]+)"\)', "rustdesk", slug)
    manifest = (r'<manifest\b[^>]*?package="([^"]+)"', kotlin, android)
    return {
        "Cargo.toml": [package, (r'^default-run = "([^"]+)"', "rustdesk", slug),
                       (r'^ProductName = "([^"]+)"', "RustDesk", name),
                       (r'^OriginalFilename = "([^"]+)"', "rustdesk.exe", f"{slug}.exe"),
                       (r'^identifier = "([^"]+)"', bundle, apple)],
        "Cargo.lock": [(r'^name = "(rustdesk|foxxdesk)"\r?$', "rustdesk", slug), packer],
        "libs/portable/Cargo.toml": [packer],
        "libs/portable/Cargo.lock": [packer],
        "flutter/android/app/build.gradle": [
            (r'^\s*namespace "([^"]+)"', kotlin, android),
            (r'^\s*applicationId "([^"]+)"', kotlin, android),
        ],
        "flutter/android/app/src/main/AndroidManifest.xml": [
            manifest, (r'<application\b[^>]*?android:label="([^"]+)"', "RustDesk", name),
            (r'android:name="([^"]+)\.DEBUG_BOOT_COMPLETED"', kotlin, android),
            (r'android:label="([^"]+) Input"', "RustDesk", name),
            (r'<data android:scheme="(rustdesk|foxxdesk)"', "rustdesk", slug),
        ],
        "flutter/android/app/src/debug/AndroidManifest.xml": [manifest],
        "flutter/android/app/src/profile/AndroidManifest.xml": [manifest],
        "flutter/macos/Runner/Configs/AppInfo.xcconfig": [
            (r"^PRODUCT_NAME = ([^\r\n]+)", "RustDesk", name),
            (r"^PRODUCT_BUNDLE_IDENTIFIER = ([^\r\n]+)", "com.carriez.flutterHbb", apple),
        ],
        "flutter/macos/Runner.xcodeproj/project.pbxproj": [(r"PRODUCT_BUNDLE_IDENTIFIER = ([^;]+);", bundle, apple)],
        "flutter/ios/Runner.xcodeproj/project.pbxproj": [(r"PRODUCT_BUNDLE_IDENTIFIER = ([^;]+);", "com.carriez.flutterHbb", apple)],
        "flutter/ios/Runner/Info.plist": [
            (r"<key>CFBundle(?:Display)?Name</key>\s*<string>([^<]+)</string>", "RustDesk", name),
            (r"<key>CFBundleURLName</key>\s*<string>([^<]+)</string>", bundle, apple),
            (r"<key>CFBundleURLSchemes</key>\s*<array>\s*<string>([^<]+)</string>", "rustdesk", slug),
        ],
        "flutter/linux/CMakeLists.txt": [binary, (r'^set\(APPLICATION_ID "([^"]+)"\)', kotlin, android)],
        "flutter/windows/CMakeLists.txt": [binary],
        "flutter/windows/runner/Runner.rc": [
            (r'VALUE "ProductName", "([^"]+)"', "RustDesk", name),
            (r'VALUE "CompanyName", "([^"]+)"', "Purslane Tech Pte. Ltd.", identity["developer"]),
            (r'VALUE "FileDescription", "([^"]+) Remote Desktop"', "RustDesk", name),
            (r'VALUE "InternalName", "([^"]+)"', "rustdesk", slug),
            (r'VALUE "OriginalFilename", "([^"]+)"', "rustdesk.exe", f"{slug}.exe"),
        ],
        f"res/{slug}.desktop": [
            (r"\A\[Desktop Entry\]\r?\nName=([^\r\n]+)", "RustDesk", name),
            (r"^Exec=(\S+)", "rustdesk", slug),
            (r"^Icon=(\S+)", "rustdesk", slug),
            (r"^StartupWMClass=(\S+)", "rustdesk", slug),
        ],
        f"flatpak/{slug}.json": [(r'^  "id": "([^"]+)"', "com.rustdesk.RustDesk", identity["flatpak_id"]),
                                 (r'^  "command": "([^"]+)"', "rustdesk", slug)],
        "build.py": [(r"^Homepage: (\S+)", "https://rustdesk.com", identity["website"])],
    }


def identity_changes(root: Path, identity: dict) -> dict[str, bytes]:
    changes = {}
    for path, rules in identity_rules(identity).items():
        original = text = (root / path).read_bytes().decode("utf-8")
        for pattern, upstream, value in rules:
            matches = list(re.finditer(pattern, text, re.M))
            if not matches or any(m[1] not in (upstream, value) for m in matches):
                raise ValueError(f"{path}: missing or unexpected identity field ({pattern})")
            for match in reversed(matches):
                text = text[:match.start(1)] + value + text[match.end(1):]
        if text != original:
            changes[path] = text.encode("utf-8")
    return changes
