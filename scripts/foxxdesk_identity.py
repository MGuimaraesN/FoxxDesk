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
CONFLICT = re.compile(r"^[ \t]*(?:<<<<<<<|>>>>>>>|[|]{7})(?:\s|$)", re.M)
POWERED_BY = re.compile(r'^[ \t]*\("powered_by_me", "((?:[^"\\\n]|\\.)*)"\),', re.M)


def read_profile(root: Path = ROOT):
    with (root / "foxxdesk.toml").open("rb") as file:
        manifest = tomllib.load(file)
    printer = manifest.get("printer", {"mode": "original"})
    if not isinstance(printer, dict) or printer.get("mode") not in ("original", "custom"):
        raise ValueError("foxxdesk.toml: printer.mode must be original or custom")
    return manifest["identity"] | {"printer_mode": printer["mode"]}, manifest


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
        ".github/workflows/flutter-build.yml": [
            f'\n  VERSION: "{version}"', f"{slug}-package-", "contents: read",
            "collect-packages:", "skip-legacy-signing:", "steps.sign-payload.outcome",
            "steps.sign-dmg.outcome", "FALLBACK_KEYSTORE:",
        ],
    }
    errors = []
    for path, values in required.items():
        file = root / path
        if path not in changes and not file.is_file():
            errors.append(f"{path}: missing")
            continue
        data = changes[path] if path in changes else file.read_bytes()
        text = data.decode("utf-8").replace("\r\n", "\n")
        if CONFLICT.search(text):
            errors.append(f"{path}: unresolved merge markers")
        for value in values:
            if value not in text:
                errors.append(f"{path}: missing {value}")
        if path == ".github/workflows/flutter-build.yml":
            groups = "(?:package-|experimental-(?=windows-flutter-))" if identity["printer_mode"] == "custom" else "package-"
            packages = re.findall(rf"^          name: {re.escape(slug)}-{groups}(.+)$", text, re.M)
            if len(set(packages)) < 11 or len(set(packages)) != len(packages):
                errors.append(f"{path}: missing or duplicate package uploads")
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
        relative = path.relative_to(root).as_posix()
        text = (changes[relative] if relative in changes else path.read_bytes()).decode("utf-8")
        if CONFLICT.search(text):
            errors.append(f"{relative}: unresolved merge markers")
        values = POWERED_BY.findall(text)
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
    driver, other = ("FoxxDesk", "RustDesk") if identity["printer_mode"] == "custom" else ("RustDesk", "FoxxDesk")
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
                       (r'^\[package\.metadata\.bundle\]\r?\nname = "([^"]+)"', "RustDesk", name),
                       (r'^identifier = "([^"]+)"', bundle, apple)],
        "Cargo.lock": [(r'^name = "(rustdesk|foxxdesk)"\r?$', "rustdesk", slug), packer],
        "libs/portable/Cargo.toml": [
            packer, (r'^ProductName = "([^"]+)"', "RustDesk", name),
            (r'^OriginalFilename = "([^"]+)"', "rustdesk.exe", f"{slug}.exe"),
        ],
        "libs/portable/Cargo.lock": [packer],
        "libs/remote_printer/src/lib.rs": [
            (r'^const RD_DRIVER_INF_PATH: &str = "drivers/[^/]+/([^"]+)";', f"{other}PrinterDriver.inf", f"{driver}PrinterDriver.inf"),
            (r'^    "([^"]+ v4 Printer Driver)"', f"{other} v4 Printer Driver", f"{driver} v4 Printer Driver"),
        ],
        "res/msi/CustomActions/RemotePrinter.cpp": [
            (r'^    LPCWCH RD_DRIVER_INF_PATH = L"drivers\\\\\w+\\\\([^"]+)";', f"{other}PrinterDriver.inf", f"{driver}PrinterDriver.inf"),
            (r'^    LPCWCH RD_PRINTER_DRIVER_NAME = L"([^"]+)";', f"{other} v4 Printer Driver", f"{driver} v4 Printer Driver"),
        ],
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
        f"res/{slug}-link.desktop": [
            (r"^Name=([^\r\n]+)", "RustDesk", name),
            (r"^MimeType=x-scheme-handler/([^;]+);", "rustdesk", slug),
            (r"^(?:TryExec|Exec|Icon|StartupWMClass)=(\S+)", "rustdesk", slug),
        ],
        f"flatpak/{slug}.json": [(r'^  "id": "([^"]+)"', "com.rustdesk.RustDesk", identity["flatpak_id"]),
                                 (r'^  "command": "([^"]+)"', "rustdesk", slug)],
        "build.py": [(r"^Homepage: (\S+)", "https://rustdesk.com", identity["website"])],
    }


def identity_changes(root: Path, identity: dict, sources=None) -> dict[str, bytes]:
    changes = dict(sources or {})
    for path, rules in identity_rules(identity).items():
        data = changes[path] if path in changes else (root / path).read_bytes()
        original = text = data.decode("utf-8")
        for pattern, upstream, value in rules:
            matches = list(re.finditer(pattern, text, re.M))
            if not matches or any(m[1] not in (upstream, value) for m in matches):
                raise ValueError(f"{path}: missing or unexpected identity field ({pattern})")
            for match in reversed(matches):
                text = text[:match.start(1)] + value + text[match.end(1):]
        if text != original:
            changes[path] = text.encode("utf-8")
    return changes


def unique(text, pattern, path):
    matches = list(re.finditer(pattern, text, re.M))
    if len(matches) != 1:
        raise ValueError(f"{path}: expected one match for {pattern}")
    return matches[0]


def cargo_metadata(text, identity):
    package = tomllib.loads(text)["package"]
    fields = {"repository": identity["repository"], "license": "AGPL-3.0-only"}
    if "license-file" in package:
        raise ValueError("Cargo.toml: review existing license-file")
    for field, value in fields.items():
        if field not in package:
            anchor = unique(text, r'^default-run = ', "Cargo.toml").start()
            text = text[:anchor] + f'{field} = "{value}"\n' + text[anchor:]
        elif package[field] != value:
            if field != "repository" or package[field] not in (
                "https://github.com/rustdesk/rustdesk", "https://github.com/rustdesk/rustdesk.git"
            ):
                raise ValueError(f"Cargo.toml: unexpected package.{field}")
            match = unique(text, r'^repository = "([^"]+)"', "Cargo.toml")
            text = text[:match.start(1)] + value + text[match.end(1):]
    return text


def locked_dependencies(text):
    # Keep the fork's fix only when the exact upstream lock entry is present.
    old = ('name = "crossbeam-channel"\nversion = "0.5.13"\n'
           'source = "registry+https://github.com/rust-lang/crates.io-index"\n'
           'checksum = "33480d6946193aa8033910124896ca395333cae7e2d1113d1fef6c3272217df2"')
    if 'name = "crossbeam-channel"\nversion = "0.5.13"' not in text:
        return text
    if text.count(old) != 1 or '"crossbeam-channel 0.5.13"' in text:
        raise ValueError("Cargo.lock: review the crossbeam-channel 0.5.13 entry")
    new = ('name = "crossbeam-channel"\nversion = "0.5.15"\n'
           'source = "registry+https://github.com/rust-lang/crates.io-index"\n'
           'checksum = "82b8f8f868b36967f9606790d1903570de9ceaf870a7bf9fbbd3016d636a2cb2"')
    return text.replace(old, new, 1)


def windows_metadata(text, path, identity):
    fields = tomllib.loads(text)["package"]["metadata"]["winres"]
    description = "remote desktop and support client" if path == "Cargo.toml" else "Remote Desktop"
    text = re.sub(r'^description = "RustDesk Remote Desktop"$',
                  f'description = "{identity["name"]} {description}"', text, count=1, flags=re.M)
    for key, upstream, value in [
        ("FileDescription", "RustDesk Remote Desktop", identity["name"] + " Remote Desktop"),
        ("CompanyName", "Purslane Tech Pte. Ltd.", identity["developer"]),
        ("InternalName", "rustdesk", identity["slug"]),
    ]:
        if key not in fields:
            anchor = unique(text, r"^\[package\.metadata\.winres\]\n", path).end()
            text = text[:anchor] + f'{key} = "{value}"\n' + text[anchor:]
        elif fields[key] != value:
            field = unique(text, rf'^{key} = "({re.escape(upstream)})"', path)
            text = text[:field.start(1)] + value + text[field.end(1):]
    return text


def update_policy(text, path):
    flag = "UPSTREAM_SOFTWARE_UPDATES"
    if path == "src/common.rs":
        declaration = f"pub(crate) const {flag}: bool = false;"
        start = unique(text, r"^pub fn check_software_update\(\) \{\n", path)
        declarations = re.findall(rf"\bconst\s+{flag}\b", text)
        if len(declarations) > 1:
            raise ValueError(f"{path}: duplicate {flag}")
        if not declarations:
            text = text[:start.start()] + declaration + "\n\n" + text[start.start():]
        else:
            field = unique(text, rf"^pub\(crate\) const {flag}: bool = (true|false);$", path)
            text = text[:field.start()] + declaration + text[field.end():]
        unique(text, r"^fn clear_software_update_url\(\) \{", path)
        original = "    if is_custom_client() {\n        return;\n    }"
        first = original.replace("if ", f"if !{flag} || ")
        checks = {
            "pub fn check_software_update()": (original, first),
            "pub async fn do_check_software_update() -> hbb_common::ResultType<()>": (
                "", f"    if !{flag} {{\n        clear_software_update_url();\n        return Ok(());\n    }}"),
        }
    else:
        checks = {
            "pub fn " + signature: ("", f"    if !crate::common::{flag} {{\n        return{value};\n    }}")
            for signature, value in [
                ("start_auto_update()", ""), ("manually_check_update() -> ResultType<()>", " Ok(())"),
                ("stop_auto_update()", ""), ("start_auto_update_macos()", ""),
                ("check_update_as_root() -> ResultType<bool>", " Ok(false)"),
            ]
        }
    for signature, (original, guard) in checks.items():
        body = unique(text, "^" + re.escape(signature + " {") + r"\n((?s:.*?))^\}", path)
        if body[1].startswith(guard + "\n") and body[1].count(flag) == 1:
            continue
        if flag in body[1] or not body[1].startswith(original):
            raise ValueError(f"{path}: unexpected guard in {signature}")
        pos = body.start(1)
        text = text[:pos] + guard + ("" if original else "\n") + text[pos + len(original):]
    return text


def dart_urls(text, identity):
    path = "flutter/lib/consts.dart"
    insert = []
    for key, upstream, url in [
        ("kFoxxDeskPrivacyUrl", "https://rustdesk.com/privacy.html", identity["website"] + "/privacy/"),
        ("kFoxxDeskReleasesUrl", "https://github.com/rustdesk/rustdesk/releases", identity["repository"] + "/releases"),
    ]:
        if not re.search(rf"\b{key}\b", text):
            insert.append(f"const {key} = '{url}';")
            continue
        field = unique(text, rf"^const {key} = '([^']+)';$", path)
        if field[1] not in (url, upstream):
            raise ValueError(f"{path}: unexpected {key}")
        text = text[:field.start(1)] + url + text[field.end(1):]
    if insert:
        anchor = unique(text, r"^const kCheckSoftwareUpdateFinish = 'check_software_update_finish';$", path)
        text = text[:anchor.end()] + "\n" + "\n".join(insert) + text[anchor.end():]
    return text


def gradle_defaults(text, identity):
    for field, value, pattern in [
        ("flutterVersionCode", identity["android_build"], r"\d+"),
        ("flutterVersionName", identity["version"], r"\d+\.\d+(?:\.\d+)?"),
    ]:
        match = unique(text, rf"^if \({field} == null\) \{{\n    {field} = '({pattern})'\n\}}",
                       "flutter/android/app/build.gradle")
        text = text[:match.start(1)] + str(value) + text[match.end(1):]
    return text


def institutional_translation(text, path, name):
    row = unique(text, POWERED_BY.pattern, path)
    value = row[1]
    if name not in value:
        if "RustDesk" in value:
            value = value.replace("RustDesk", name)
        elif value:
            value += f" — {name}"
        else:
            value = f"Powered by {name}"
    return text[:row.start(1)] + value + text[row.end(1):]


def read_edits(filename):
    patch = Path(__file__).with_name(filename).read_text(encoding="utf-8")
    edits = {}
    for block in re.split(r"(?m)^@@ ", patch)[1:]:
        name, hunk = block.split(" @@\n", 1)
        lines = hunk.splitlines(keepends=True)
        if not lines or any(line[0] not in " +-\n" for line in lines):
            raise ValueError(f"{filename}: invalid edit for {name}")
        before, after = [
            "".join(line[1:] if line != "\n" else line for line in lines if not line.startswith(sign))
            for sign in "+-"
        ]
        if not before.strip() or not after.strip() or before == after:
            raise ValueError(f"{filename}: empty edit for {name}")
        edits.setdefault(name, []).append((before, after))
    if not edits:
        raise ValueError(f"{filename}: missing rebrand edits")
    return edits


def apply_edits(text, path, edits):
    # Match complete lines, including indentation. A hunk may already be applied.
    text = "\n" + text
    for before, after in edits:
        old, new = "\n" + before, "\n" + after
        if text.count(new) == 1 and old not in text:
            continue
        if text.count(old) != 1 or new in text:
            raise ValueError(f"{path}: unexpected block near {before.strip().splitlines()[0]}")
        text = text.replace(old, new, 1)
    return text[1:]


def platform_workflow(text, printer_mode):
    path = ".github/workflows/flutter-build.yml"
    text = re.sub(r"(?m)^          sha256sum \.\./\.\./SignOutput/rustdesk-\*\.msi$",
                  "          sha256sum ../../SignOutput/foxxdesk-*.msi", text, count=1)
    sections = re.split(r"(?m)(?=^  [\w-]+:$|^env:$)", text)
    edits = read_edits("foxxdesk_workflow.patch")
    custom = edits.pop("custom-printer")
    seen = set()
    for i, section in enumerate(sections):
        name = section.split(":", 1)[0].strip() if i else "workflow"
        if name in seen:
            raise ValueError(f"{path}: duplicate section {name}")
        seen.add(name)
        if name in edits:
            rules = edits.pop(name)
            windows = name == "build-for-windows-flutter"
            # Undo only the exact experimental hunks before matching upstream edits.
            if windows and "name: foxxdesk-experimental-windows-flutter-" in section:
                section = apply_edits(section, path, [(new, old) for old, new in reversed(custom)])
            section = re.sub(r"(?m)^(          name: )rustdesk-package-", r"\1foxxdesk-package-", section)
            sections[i] = apply_edits(section, f"{path}: {name}", rules)
            if windows and printer_mode == "custom":
                sections[i] = apply_edits(sections[i], path, custom)
    if edits:
        raise ValueError(f"{path}: missing sections {', '.join(edits)}")
    return "".join(sections)


def package_paths(text, slug, path):
    if path == "build.py":
        start = unique(text, r"^def stage_libdrmtap_into_deb\(", path).start()
        end = len(text)
    else:
        start, end = 0, len(text)
    paths = re.compile(
        r"((?:usr/(?:share|lib|bin|local)|root/\.config)/)rustdesk(?![\w.-])"
        r"|((?:systemctl(?: --machine=\S+ --user)? (?:start|stop|enable|disable)|service) )rustdesk\b"
        r"|(?<=target/release/)rustdesk\b|(?<=/rustdesk/)rustdesk\b|(?<=/foxxdesk/)rustdesk\b"
        r"|(?<=grep -E ')rustdesk(?= \+--server)"
        r"|\brustdesk(?=(?:-link)?\.(?:desktop|service|svg|png|deb|exe|dmg)\b|-(?:%s|\{version\}|\{1\})|\*\.deb)"
    )
    updated = "".join(
        line if line.lstrip().startswith("#") else paths.sub(r"\1\2" + slug, line)
        for line in text[start:end].splitlines(keepends=True)
    )
    if path == "build.py":
        updated = re.sub(r"\bRustDesk(?=\.(?:app|exe)\b| %s\.dmg)", "FoxxDesk", updated)
        updated = updated.replace("Contents/MacOS/rustdesk'", "Contents/MacOS/foxxdesk'")
    return text[:start] + updated + text[end:]


def sciter_icon(text):
    import hashlib

    icon = unique(text, r"^pub fn get_icon\(\) -> String \{\n(?s:.*?)^\}", "src/ui.rs")
    branded = '''pub fn get_icon() -> String {
    #[cfg(target_os = "macos")]
    let icon = include_bytes!("../res/mac-icon.png");
    #[cfg(not(target_os = "macos"))]
    let icon = include_bytes!("../res/128x128.png");
    format!("data:image/png;base64,{}", hbb_common::base64::encode(icon))
}'''
    if icon[0] == branded:
        return text
    # Recognize the two embedded upstream PNGs without duplicating them in the kit.
    if hashlib.sha256(icon[0].encode()).hexdigest() != "00aff18fc2a4671d60189717622805eb43315f024d95d797bf67dee0092d51f7":
        raise ValueError("src/ui.rs: unexpected get_icon implementation")
    return text[:icon.start()] + branded + text[icon.end():]


def gradle_checksum(text):
    url = r"distributionUrl=https\://services.gradle.org/distributions/gradle-8.11.1-all.zip"
    checksum = "distributionSha256Sum=89d4e70e4e84e2d2dfbb63e4daa53e21b25017cc70c37e4eea31ee51fb15098a"
    if url not in text.splitlines():
        return text
    if "distributionSha256Sum=" in text:
        if checksum not in text.splitlines():
            raise ValueError("Unexpected Gradle 8.11.1 checksum")
        return text
    return text.replace(url, url + "\n" + checksum, 1)


def installation_notice(text, path):
    key = "windows-install-privacy-tip"
    if f'("{key}",' in text:
        return text
    notice = {
        "en": "Setup adds system entries and may install a service and firewall rules. When started, FoxxDesk can contact the configured or default connection servers.",
        "pt_BR": "A instalação adiciona registros ao sistema e pode instalar um serviço e regras de firewall. Ao iniciar, o FoxxDesk pode contatar os servidores de conexão configurados ou padrão.",
        "pt_PT": "A instalação adiciona registos ao sistema e pode instalar um serviço e regras de firewall. Ao iniciar, o FoxxDesk pode contactar os servidores de ligação configurados ou predefinidos.",
    }.get(Path(path).stem, "")
    end = unique(text, r"^[ \t]*\]\.iter\(\)\.cloned\(\)\.collect\(\);", path).start()
    return text[:end] + f'        ("{key}", "{notice}"),\n' + text[end:]


def product_changes(root: Path, identity: dict, sources=None) -> dict[str, bytes]:
    changes = identity_changes(root, identity, sources)

    def edit(path, transform, *args):
        data = changes[path] if path in changes else (root / path).read_bytes()
        newline = "\r\n" if b"\r\n" in data else "\n"
        text = data.decode("utf-8").replace("\r\n", "\n")
        if CONFLICT.search(text):
            raise ValueError(f"{path}: unresolved merge markers")
        updated = transform(text, *args)
        if updated != text:
            if newline == "\r\n" and b"\n" in data.replace(b"\r\n", b""):
                raise ValueError(f"{path}: mixed line endings")
            changes[path] = updated.replace("\n", newline).encode("utf-8")

    edit(".gitmodules", lambda text: re.sub(
        r'(?m)^([ \t]*path = libs/hbb_common\n[ \t]*url = )https://github.com/rustdesk/hbb_common(?:\.git)?$',
        r'\1https://github.com/MGuimaraesN/hbb_common.git', text, count=1))
    edit("Cargo.toml", cargo_metadata, identity)
    edit("Cargo.lock", locked_dependencies)
    edit("src/ui.rs", sciter_icon)
    edit("src/ui/index.tis", lambda text: re.sub(
        r'(?m)^ +\{disable_installation \? "" : <li #allow-auto-update>.*?</li>\} *\n', "", text, count=1))
    edit("flutter/android/gradle/wrapper/gradle-wrapper.properties", gradle_checksum)
    for path in ("Cargo.toml", "libs/portable/Cargo.toml"):
        edit(path, windows_metadata, path, identity)
    for path in ("src/common.rs", "src/updater.rs"):
        edit(path, update_policy, path)
    edit("flutter/lib/consts.dart", dart_urls, identity)
    edit("flutter/android/app/build.gradle", gradle_defaults, identity)
    kotlin = root / "flutter/android/app/src/main/kotlin" / identity["android_id"].replace(".", "/")
    from foxxdesk_android_check import CLASSES
    classes = {(kotlin / f"{name}.kt").relative_to(root).as_posix() for name in CLASSES
               if (kotlin / f"{name}.kt").is_file()}
    classes.update(path for path in changes if (root / path).parent == kotlin and path.endswith(".kt"))
    for path in sorted(classes):
        edit(path, lambda text: re.sub(
            r'(?m)^(package |const val DEBUG_BOOT_COMPLETED = ")com\.carriez\.flutter_hbb(?=;?$|\.DEBUG_BOOT_COMPLETED")',
            rf'\g<1>{identity["android_id"]}', text))
        if Path(path).name == "MainService.kt":
            for old, new in [
                ('const val DEFAULT_NOTIFY_TITLE = "RustDesk"', 'const val DEFAULT_NOTIFY_TITLE = "FoxxDesk"'),
                ('"rustdesk:wakelock"', '"foxxdesk:wakelock"'),
                ('val channelId = "RustDesk"', 'val channelId = "FoxxDesk"'),
                ('val channelName = "RustDesk Service"', 'val channelName = "FoxxDesk Service"'),
                ('description = "RustDesk Service Channel"', 'description = "FoxxDesk Service Channel"'),
            ]:
                edit(path, str.replace, old, new, 1)
        if Path(path).name == "BootReceiver.kt":
            edit(path, str.replace, '"RustDesk is Open"', '"FoxxDesk is Open"', 1)
    for option in ("--tray", "--server"):
        edit("res/foxxdesk.service", str.replace, f'#ExecStop=pkill -f "rustdesk {option}"',
             f'#ExecStop=pkill -f "foxxdesk {option}"', 1)
    # Accept the previous fork's mixed paths as well as the upstream patch inputs.
    workflow = ".github/workflows/flutter-build.yml"
    edit(workflow, str.replace, "./foxxdesk/drivers/RustDeskPrinterDriver", "./foxxdesk/drivers/FoxxDeskPrinterDriver", 1)
    for path in (workflow, ".github/workflows/playground.yml"):
        edit(path, lambda text: re.sub(
            r'(?m)^( +rcodesign notary-submit --api-key-path "?\${{ github.workspace }}/)rustdesk\.json(?="? +--staple foxxdesk-)',
            r'\1foxxdesk.json', text, count=1))
    edit(workflow, platform_workflow, identity["printer_mode"])
    driver = "FoxxDesk" if identity["printer_mode"] == "custom" else "RustDesk"
    label = "Install FoxxDesk Printer"
    experimental = label + " (experimental, not certified)"
    language = "res/msi/Package/Language/Package.en-us.wxl"
    selected, previous = (experimental, label) if identity["printer_mode"] == "custom" else (label, experimental)
    edit(language, str.replace, f'Id="MyInstallDirDlgPrinter" Value="{previous}"',
         f'Id="MyInstallDirDlgPrinter" Value="{selected}"', 1)
    website = identity["website"]
    for path, edits in read_edits("foxxdesk_packages.patch").items():
        edits = [(before.replace("@driver@", driver),
                  after.replace("@driver@", driver).replace("@printer_label@", selected)
                       .replace("@website@", website).replace("@domain@", website.split("://")[-1])
                       .replace("@repository@", identity["repository"]))
                 for before, after in edits]
        edit(path, apply_edits, path, edits)
    for path in (
        "build.py", "res/rpm.spec", "res/rpm-suse.spec", "res/rpm-flutter.spec", "res/rpm-flutter-suse.spec", "res/PKGBUILD",
        "res/pacman_install", "res/DEBIAN/postinst", "res/DEBIAN/prerm", "res/DEBIAN/preinst",
        "res/DEBIAN/postrm", "appimage/AppImageBuilder-aarch64.yml", "appimage/AppImageBuilder-x86_64.yml",
    ):
        edit(path, package_paths, identity["slug"], path)
    for file in sorted((root / "src/lang").glob("*.rs")):
        path = file.relative_to(root).as_posix()
        edit(path, installation_notice, path)
        if file.stem != "template":
            edit(path, institutional_translation, path, identity["name"])
    return changes
