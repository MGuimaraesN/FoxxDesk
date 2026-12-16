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


def source_errors(root: Path, identity: dict) -> list[str]:
    version = identity["version"]
    name = identity["name"]
    slug = identity["slug"]
    android = identity["android_id"]
    apple = identity["apple_id"]
    homepage = identity["website"]
    required = {
        "Cargo.toml": [f'name = "{slug}"', f'version = "{version}"', 'license = "AGPL-3.0-only"'],
        "flutter/pubspec.yaml": [f"version: {version}+{identity['android_build']}"],
        "flutter/android/app/build.gradle": [f'namespace "{android}"', f'applicationId "{android}"'],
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
        ".github/workflows/flutter-build.yml": [f'VERSION: "{version}"'],
    }
    errors = []
    for path, values in required.items():
        file = root / path
        if not file.is_file():
            errors.append(f"{path}: missing")
            continue
        text = file.read_text(encoding="utf-8")
        for value in values:
            if value not in text:
                errors.append(f"{path}: missing {value}")
        if "mgnsystems.xyz" in text:
            errors.append(f"{path}: previous FoxxDesk website")
    plist = root / "flutter/ios/Runner/Info.plist"
    if not plist.is_file() or plistlib.loads(plist.read_bytes())["CFBundleDisplayName"] != name:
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


def git(root: Path, *args: str, data: bytes | None = None, capture=True) -> bytes:
    env = os.environ.copy()
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        env.pop(key, None)
    env["GIT_CEILING_DIRECTORIES"] = str(root.parent)
    return subprocess.run(
        ["git", "-C", str(root), *args], input=data,
        stdout=subprocess.PIPE if capture else None, stderr=subprocess.PIPE, env=env, check=True,
    ).stdout


def identity_rules(identity: dict) -> dict[str, list[tuple[str, str, int]]]:
    """Each rule is (pattern, value, count): the named group v of the first count matches, or of all when 0, becomes value."""
    name = identity["name"]
    slug = identity["slug"]
    version = identity["version"]
    return {
        "Cargo.toml": [
            (r'\A\[package\]\nname = "(?P<v>[^"]*)"', slug, 1),
            (r'\A\[package\]\nname = "[^"]*"\nversion = "(?P<v>[^"]*)"', version, 1),
        ],
        "Cargo.lock": [(rf'^name = "{re.escape(slug)}"\nversion = "(?P<v>[^"]*)"', version, 1)],
        "flutter/pubspec.yaml": [(r"^version: (?P<v>\S+)$", f"{version}+{identity['android_build']}", 1)],
        "flutter/android/app/build.gradle": [
            (r'namespace "(?P<v>[^"]*)"', identity["android_id"], 1),
            (r'applicationId "(?P<v>[^"]*)"', identity["android_id"], 1),
        ],
        "flutter/android/app/src/main/AndroidManifest.xml": [
            (r'<manifest\b[^>]*?package="(?P<v>[^"]*)"', identity["android_id"], 1),
            (r'<application\b[^>]*?android:label="(?P<v>[^"]*)"', name, 1),
        ],
        "flutter/macos/Runner/Configs/AppInfo.xcconfig": [
            (r"^PRODUCT_NAME = (?P<v>.*)$", name, 1),
            (r"^PRODUCT_BUNDLE_IDENTIFIER = (?P<v>.*)$", identity["apple_id"], 1),
        ],
        "flutter/ios/Runner.xcodeproj/project.pbxproj": [
            (r"PRODUCT_BUNDLE_IDENTIFIER = (?P<v>[^;]*);", identity["apple_id"], 0),
        ],
        "flutter/ios/Runner/Info.plist": [
            (r"<key>CFBundleDisplayName</key>\s*<string>(?P<v>[^<]*)</string>", name, 1),
        ],
        "flutter/windows/runner/Runner.rc": [
            (r'VALUE "ProductName", "(?P<v>[^"]*)"', name, 1),
            (r'VALUE "CompanyName", "(?P<v>[^"]*)"', identity["developer"], 1),
        ],
        f"res/{slug}.desktop": [
            (r"\A\[Desktop Entry\]\nName=(?P<v>.*)$", name, 1),
            (r"^Exec=(?P<v>\S+)", slug, 0),
        ],
        "build.py": [(r"Homepage: (?P<v>\S+)", identity["website"], 0)],
    }


def apply_identity(root: Path, identity: dict) -> list[str]:
    changed = []
    for path, rules in identity_rules(identity).items():
        file = root / path
        original = text = file.read_bytes().decode("utf-8")
        for pattern, value, count in rules:
            matches = list(re.finditer(pattern, text, re.M))
            if not matches:
                raise ValueError(f"{path}: identity field not found ({pattern}). Review the merged file.")
            for match in reversed(matches[:count] if count else matches):
                text = text[:match.start("v")] + value + text[match.end("v"):]
        if text != original:
            file.write_bytes(text.encode("utf-8"))
            changed.append(path)
    return changed

