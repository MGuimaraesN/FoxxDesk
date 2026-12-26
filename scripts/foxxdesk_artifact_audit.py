#!/usr/bin/env python3
"""Inspect FoxxDesk packages without running their payloads."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import shutil
import struct
import subprocess
import tarfile
import tempfile
import zipfile

from foxxdesk_identity import read_profile


PASS = "APROVADO"
FAIL = "REPROVADO"
PENDING = "PENDENTE"
NA = "NÃO APLICÁVEL"
ELF_ARCH = {3: "x86", 40: "armv7", 62: "x86_64", 183: "aarch64", 243: "riscv64"}
PE_ARCH = {0x14C: "x86", 0x8664: "x86_64", 0xAA64: "aarch64"}
ABI_ARCH = {"armeabi-v7a": "armv7", "arm64-v8a": "aarch64", "x86_64": "x86_64"}
# Flutter's split-per-ABI Gradle outputs add the ABI ordinal times 1000.
APK_BUILD_OFFSETS = {"armv7": 1000, "aarch64": 2000, "x86_64": 4000, "universal": 0}
PKG_ARCH = {"amd64": "x86_64", "armhf": "armv7", "arm64": "aarch64"}
LEGITIMATE_MARKERS = {
    b"librustdesk": "Flutter/Rust ABI",
    b"rustdesk.com/docs": "upstream documentation",
    b"github.com/rustdesk/": "upstream source or update trust scope",
    b"RustDeskPrinterDriver": "signed third-party driver",
    b"RustDesk v4 Printer Driver": "registered model in the signed INF",
    b"rs-ny.rustdesk.com": "inherited rendezvous default",
}
BRAND_FAILURES = ("mgnsystems.xyz", "Powered by RustDesk", "RustDesk Remote Desktop")
SECRET_PATTERN = re.compile(rb"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----\r?\n[A-Za-z0-9+/=\r\n]{64,}-----END")
FORMATS = {
    ".exe": ("Windows", "EXE"), ".msi": ("Windows", "MSI"), ".apk": ("Android", "APK"),
    ".deb": ("Linux", "DEB"), ".rpm": ("Linux", "RPM"), ".appimage": ("Linux", "AppImage"),
    ".flatpak": ("Linux", "Flatpak"), ".dmg": ("macOS", "DMG"), ".a": ("iOS", "Static library"),
}


class InspectionError(ValueError):
    pass


def tool(*args: str, timeout: int = 120) -> bytes:
    result = subprocess.run(args, capture_output=True, timeout=timeout, check=False)
    if result.returncode:
        raise InspectionError(f"{args[0]} returned {result.returncode} while inspecting the package")
    return result.stdout


def elf_arch(data: bytes) -> str:
    if len(data) < 20 or not data.startswith(b"\x7fELF") or data[5] not in (1, 2):
        raise InspectionError("Native executable is not an ELF file")
    machine = int.from_bytes(data[18:20], "little" if data[5] == 1 else "big")
    if machine not in ELF_ARCH:
        raise InspectionError(f"Unrecognized ELF machine {machine}")
    return ELF_ARCH[machine]


def pe_arch(data: bytes) -> str:
    if len(data) < 64 or not data.startswith(b"MZ"):
        raise InspectionError("Executable missing the DOS header")
    pe = int.from_bytes(data[60:64], "little")
    if data[pe:pe + 4] != b"PE\0\0":
        raise InspectionError("Executable missing the PE header")
    machine = int.from_bytes(data[pe + 4:pe + 6], "little")
    if machine not in PE_ARCH:
        raise InspectionError(f"Unrecognized PE machine {machine:#x}")
    return PE_ARCH[machine]


def version_matches(observed: str, expected: str) -> bool:
    return bool(re.fullmatch(re.escape(expected) + r"(?:[.\-+][A-Za-z0-9.\-+]*)?", observed))


def claimed_architecture(name: str) -> str:
    if "universal" in name:
        return "universal"
    for arch in ("x86_64", "aarch64", "riscv64", "armv7", "x86"):
        if re.search(rf"(?<![A-Za-z0-9]){arch}(?![A-Za-z0-9])", name):
            return arch
    return ""


def check_fields(values: dict, expected: dict) -> None:
    for key, wanted in expected.items():
        if values.get(key) != wanted:
            raise InspectionError(f"{key}: expected {wanted}, found {values.get(key)!r}")


def scan(data: bytes, report: dict) -> None:
    for legacy, reason in LEGITIMATE_MARKERS.items():
        count = data.count(legacy)
        if count:
            entry = report["referencias_preservadas"].setdefault(legacy.decode(), {"motivo": reason, "ocorrencias": 0})
            entry["ocorrencias"] += count
    for marker in BRAND_FAILURES:
        if marker.encode() in data or marker.encode("utf-16-le") in data:
            raise InspectionError(f"Unexpected bundled identity marker: {marker}")
    if SECRET_PATTERN.search(data):
        raise InspectionError("A private-key-shaped block was detected")


def apk(path: Path, identity: dict, report: dict) -> tuple[str, str]:
    sdk = os.getenv("ANDROID_HOME") or os.getenv("ANDROID_SDK_ROOT")
    if not sdk:
        raise InspectionError("Android SDK is required for APK validation")
    tools = sorted((Path(sdk) / "build-tools").glob("*/aapt2"), key=lambda item: [
        int(piece) if piece.isdigit() else 0 for piece in item.parent.name.split(".")
    ])
    if not tools:
        raise InspectionError("aapt2 was not found")
    aapt = tools[-1]
    badging = tool(str(aapt), "dump", "badging", str(path)).decode(errors="replace")
    fields = dict(re.findall(r"([A-Za-z]+)='([^']*)'", next(line for line in badging.splitlines() if line.startswith("package:"))))
    check_fields(fields, {"name": identity["android_id"]})
    label = re.search(r"^application-label:'([^']*)'", badging, re.M)
    if not label or label[1] != identity["name"]:
        raise InspectionError("APK default application label differs from FoxxDesk")
    if f"launchable-activity: name='{identity['android_id']}.MainActivity'" not in badging:
        raise InspectionError("APK launcher activity is missing")
    if not re.search(r"^application-icon-[0-9]+:", badging, re.M):
        raise InspectionError("APK application icon is missing")
    with zipfile.ZipFile(path) as package:
        if corrupt := package.testzip():
            raise InspectionError(f"APK CRC failed for {corrupt}")
        arches = set()
        for member in package.namelist():
            match = re.fullmatch(r"lib/([^/]+)/librustdesk\.so", member)
            if match:
                binary = package.read(member)
                arch = elf_arch(binary)
                if ABI_ARCH.get(match[1]) != arch:
                    raise InspectionError(f"APK native library does not match {match[1]}")
                arches.add(arch)
                scan(binary, report)
            elif re.fullmatch(r"lib/[^/]+/libapp\.so", member):
                scan(package.read(member), report)
    if not arches:
        raise InspectionError("APK has no FoxxDesk native library")
    if len(arches) > 1 and arches != set(ABI_ARCH.values()):
        raise InspectionError("Universal APK ABI set is incomplete")
    arch = "universal" if len(arches) > 1 else arches.pop()
    expected_code = identity["android_build"] + APK_BUILD_OFFSETS[arch]
    check_fields(fields, {"versionCode": str(expected_code)})
    report["version_code"] = expected_code
    signer = tool(str(aapt.with_name("apksigner")), "verify", "--print-certs", str(path)).decode()
    report["assinatura"] = PENDING if re.search(r"CN=Android Debug", signer, re.I) else PASS
    report["certificados_sha256"] = re.findall(r"certificate SHA-256 digest: ([0-9a-fA-F]{64})\b", signer)
    if not report["certificados_sha256"]:
        raise InspectionError("Missing Android signing certificate fingerprint")
    return arch, fields.get("versionName", "")


def deb(path: Path, identity: dict, report: dict) -> tuple[str, str]:
    fields = {}
    for line in tool("dpkg-deb", "--field", str(path)).decode().splitlines():
        if ":" in line and not line[0].isspace():
            name, value = line.split(":", 1)
            fields[name] = value.strip()
    check_fields(fields, {"Package": identity["slug"]})
    if identity["developer"] not in fields.get("Maintainer", ""):
        raise InspectionError("Unexpected Debian maintainer")
    binary = desktop = b""
    with subprocess.Popen(["dpkg-deb", "--fsys-tarfile", str(path)], stdout=subprocess.PIPE) as process:
        with tarfile.open(fileobj=process.stdout, mode="r|*") as archive:
            for entry in archive:
                if not entry.isfile():
                    continue
                if entry.name.endswith(f"/share/{identity['slug']}/{identity['slug']}"):
                    binary = archive.extractfile(entry).read()
                elif entry.name.endswith(f"/applications/{identity['slug']}.desktop"):
                    desktop = archive.extractfile(entry).read()
                elif entry.name.endswith(("/lib/librustdesk.so", "/lib/libapp.so")):
                    scan(archive.extractfile(entry).read(), report)
        if process.wait():
            raise InspectionError("Unable to read Debian payload")
    if f"Name={identity['name']}".encode() not in desktop:
        raise InspectionError("Debian desktop entry has an unexpected name")
    arch = elf_arch(binary)
    if PKG_ARCH.get(fields.get("Architecture"), fields.get("Architecture")) != arch:
        raise InspectionError("Debian metadata and ELF architecture disagree")
    scan(binary, report)
    return arch, fields.get("Version", "")


def windows(path: Path, identity: dict, report: dict) -> tuple[str, str]:
    from foxxdesk_printer import DRIVER, SUFFIXES, check_catalog

    flutter = "sciter" not in path.stem
    experimental = identity["printer_mode"] == "custom" and flutter
    if experimental != path.stem.endswith("-experimental"):
        raise InspectionError("Windows package name does not match printer.mode")
    if experimental:
        report["nota"] = "Experimental x64 printer. Unsigned catalog, not for production."
    prefix = DRIVER if experimental else "RustDeskPrinterDriver"
    expected = {prefix + suffix for suffix in SUFFIXES} | {prefix.lower() + ".cat"}
    folder = f"drivers/{DRIVER}/"
    if path.suffix.lower() == ".exe":
        data = path.read_bytes()
        arch = pe_arch(data)
        # The portable packer stores the UTF-8 path before each compressed member.
        directory = (".\\" + folder.replace("/", "\\")).encode()
        if flutter or directory in data:
            if (data.count(directory) != len(expected) or b".\\drivers\\RustDeskPrinterDriver\\" in data
                    or b".\\printer_driver_adapter.dll" not in data
                    or any(directory + filename.encode() not in data for filename in expected)):
                raise InspectionError("Portable printer package is incomplete or mixed")
            report["printer_inf"] = folder + prefix + ".inf"
        props = json.loads(tool("exiftool", "-json", str(path)))[0]
        check_fields(props, {"ProductName": identity["name"], "CompanyName": identity["developer"]})
        if identity["name"] not in props.get("FileDescription", "") or props.get("OriginalFileName", "").lower() != identity["slug"] + ".exe":
            raise InspectionError("Unexpected executable description or original filename")
        if not version_matches(props.get("FileVersion", ""), identity["version"]):
            raise InspectionError("Unexpected executable FileVersion")
        scan(data, report)
        version = props.get("ProductVersion", "")
    else:
        rows = tool("msiinfo", "export", str(path), "Property").decode().splitlines()[3:]
        props = dict(row.split("\t", 1) for row in rows if "\t" in row)
        check_fields(props, {"ProductName": identity["name"], "Manufacturer": identity["developer"]})
        files = tool("msiinfo", "export", str(path), "File").decode()
        if not re.search(rf"(?i)(?:\t|\|){re.escape(identity['slug'])}\.exe\t", files):
            raise InspectionError("MSI File table lacks the FoxxDesk executable")
        if flutter or "printerdriver" in files.lower() or "printer_driver_adapter.dll" in files.lower():
            paths = tool("msiextract", "-l", str(path)).decode().replace("\\", "/").splitlines()
            members = [item for item in paths if "printerdriver" in item.lower()]
            if (len(members) != len(expected) or {Path(item).name for item in members} != expected
                    or any(not ("/" + item).endswith("/" + folder + Path(item).name) for item in members)
                    or not any(item.endswith("/printer_driver_adapter.dll") for item in paths)):
                raise InspectionError("MSI printer package is incomplete, mixed or misplaced")
            report["printer_inf"] = folder + prefix + ".inf"
            if experimental:
                with tempfile.TemporaryDirectory() as directory:
                    tool("msiextract", "-C", directory, str(path))
                    package = next(Path(directory).rglob(DRIVER))
                    check_catalog(package)
                    report["printer_catalog_sha256"] = hashlib.sha256(
                        (package / (prefix.lower() + ".cat")).read_bytes()).hexdigest()
        report["msi_tables"] = tool("msiinfo", "tables", str(path)).decode().splitlines()
        summary = tool("msiinfo", "suminfo", str(path)).decode()
        template = re.search(r"^Template:\s*(\w+)", summary, re.M)
        arch = {"Intel": "x86", "x64": "x86_64", "Arm64": "aarch64"}.get(template[1], "") if template else ""
        version = props.get("ProductVersion", "")
    if shutil.which("osslsigncode"):
        result = subprocess.run(["osslsigncode", "verify", "-in", str(path)], capture_output=True, timeout=120)
        report["assinatura"] = PASS if result.returncode == 0 else PENDING
    return arch, version


def dmg(path: Path, identity: dict, report: dict) -> tuple[str, str]:
    with tempfile.TemporaryDirectory(prefix="foxxdesk-dmg-") as mount:
        tool("hdiutil", "attach", "-readonly", "-nobrowse", "-noautoopen", "-mountpoint", mount, str(path))
        try:
            app = Path(mount) / f"{identity['name']}.app"
            bundle = plistlib.loads((app / "Contents/Info.plist").read_bytes())
            check_fields(bundle, {"CFBundleIdentifier": identity["apple_id"], "CFBundleName": identity["name"]})
            binary = app / "Contents/MacOS" / bundle["CFBundleExecutable"]
            arch = tool("lipo", "-archs", str(binary)).decode().strip().replace("arm64", "aarch64")
            service = app / "Contents/MacOS/service"
            if arch not in tool("lipo", "-archs", str(service)).decode().replace("arm64", "aarch64").split():
                raise InspectionError("macOS service and application architectures disagree")
            scan(binary.read_bytes(), report)
            tool("codesign", "--verify", "--deep", "--strict", str(app))
            # An ad-hoc seal also passes codesign. Check distribution separately.
            result = subprocess.run(["spctl", "--assess", "--type", "open", "--context",
                                     "context:primary-signature", str(path)], capture_output=True, timeout=120)
            report["assinatura"] = PASS if result.returncode == 0 else PENDING
            return arch, bundle.get("CFBundleShortVersionString", "")
        finally:
            tool("hdiutil", "detach", mount)


def rpm(path: Path, identity: dict, report: dict) -> tuple[str, str]:
    query = "%{NAME}\n%{VERSION}\n%{ARCH}\n%{VENDOR}\n%{LICENSE}\n"
    name, version, arch, vendor, license_name = tool("rpm", "-qp", "--qf", query, str(path)).decode().splitlines()
    if name != identity["slug"] or identity["developer"] not in vendor or license_name != "AGPL-3.0-only":
        raise InspectionError("Unexpected RPM name, vendor or license")
    data = tool("rpm2cpio", str(path))
    unpack = subprocess.run(
        ["cpio", "-i", "--quiet", "--to-stdout", f"*share/{identity['slug']}/{identity['slug']}"],
        input=data, capture_output=True, timeout=120, check=True,
    )
    if elf_arch(unpack.stdout) != arch:
        raise InspectionError("RPM metadata and executable architecture disagree")
    scan(unpack.stdout, report)
    return arch, version


def arch_package(path: Path, identity: dict, report: dict) -> tuple[str, str]:
    metadata = tool("tar", "--zstd", "-xOf", str(path), ".PKGINFO").decode()
    fields = dict(line.split(" = ", 1) for line in metadata.splitlines() if " = " in line)
    check_fields(fields, {"pkgname": identity["slug"]})
    binary = tool("tar", "--zstd", "-xOf", str(path), f"usr/share/{identity['slug']}/{identity['slug']}")
    if elf_arch(binary) != fields.get("arch"):
        raise InspectionError("Arch package metadata and ELF architecture disagree")
    scan(binary, report)
    return fields["arch"], fields.get("pkgver", "")


def appimage(path: Path, identity: dict, report: dict) -> tuple[str, str]:
    with path.open("rb") as file:
        header = file.read(64)
        if header[8:11] != b"AI\x02":
            raise InspectionError("File is not a type 2 AppImage")
        fmt = "<Q" if header[4] == 2 else "<I"
        offset = struct.unpack_from(fmt, header, 40 if header[4] == 2 else 32)[0]
        entry_size, count = struct.unpack_from("<HH", header, 58 if header[4] == 2 else 46)
        offset += entry_size * count
        file.seek(offset)
        if file.read(4) != b"hsqs":
            raise InspectionError("AppImage has no SquashFS payload at the expected offset")
    base = ["unsquashfs", "-offset", str(offset), "-cat", str(path)]
    desktop = tool(*base, f"{identity['slug']}.desktop")
    fields = dict(line.split("=", 1) for line in desktop.decode().splitlines() if "=" in line)
    check_fields(fields, {"Name": identity["name"], "Icon": identity["slug"]})
    binary = tool(*base, f"usr/share/{identity['slug']}/{identity['slug']}")
    scan(binary, report)
    arch = elf_arch(binary)
    if elf_arch(header) != arch:
        raise InspectionError("AppImage launcher and embedded binary architectures disagree")
    version = fields.get("X-AppImage-Version", "")
    library = tool(*base, f"usr/share/{identity['slug']}/lib/librustdesk.so")
    if elf_arch(library) != arch:
        raise InspectionError("AppImage native library and executable architectures disagree")
    scan(library, report)
    if not version or version.encode() not in library:
        raise InspectionError("AppImage version is absent from its description or native library")
    return arch, version


def flatpak(path: Path, identity: dict, report: dict) -> tuple[str, str]:
    with tempfile.TemporaryDirectory(prefix="foxxdesk-flatpak-") as repo:
        tool("ostree", f"--repo={repo}", "init", "--mode=archive")
        tool("flatpak", "build-import-bundle", repo, str(path))
        refs = tool("ostree", f"--repo={repo}", "refs").decode().splitlines()
        refs = [ref for ref in refs if ref.startswith(f"app/{identity['flatpak_id']}/")]
        if len(refs) != 1:
            raise InspectionError("Unexpected Flatpak app ID")
        binary = tool("ostree", f"--repo={repo}", "cat", refs[0], f"/files/share/{identity['slug']}/{identity['slug']}")
        arch = elf_arch(binary)
        if refs[0].split("/")[2] != arch:
            raise InspectionError("Flatpak ref and executable architecture disagree")
        scan(binary, report)
        version = identity["version"]
        if path.name.endswith("-sciter.flatpak"):
            version_binary = binary
        else:
            version_binary = tool("ostree", f"--repo={repo}", "cat", refs[0], f"/files/share/{identity['slug']}/lib/librustdesk.so")
            if elf_arch(version_binary) != arch:
                raise InspectionError("Flatpak native library and executable architectures disagree")
            scan(version_binary, report)
        if version.encode() not in version_binary:
            raise InspectionError("Expected release version was not found in the Flatpak client")
        return arch, version


INSPECTORS = {"APK": apk, "DEB": deb, "EXE": windows, "MSI": windows, "DMG": dmg,
              "RPM": rpm, "Arch": arch_package, "AppImage": appimage, "Flatpak": flatpak}


def audit(path: Path, identity: dict) -> dict:
    name = path.name
    platform, kind = ("Linux", "Arch") if name.endswith(".pkg.tar.zst") else FORMATS.get(path.suffix.lower(), ("Other", "Other"))
    with path.open("rb") as file:
        checksum = hashlib.file_digest(file, "sha256").hexdigest()
    report = {
        "arquivo": name, "plataforma": platform, "formato": kind, "arquitetura": "",
        "versao": "", "sha256": checksum, "compilacao": PASS, "instalacao": PENDING,
        "inicializacao": PENDING, "rebrand": PENDING, "assinatura": PENDING,
        "funcional": PENDING, "status": PENDING, "referencias_preservadas": {},
    }
    if kind == "Static library":
        report.update(arquitetura="aarch64", instalacao=NA, inicializacao=NA, funcional=NA,
                      nota="iOS build target produces a static library, not an installable IPA")
        with path.open("rb") as archive:
            if archive.read(8) != b"!<arch>\n":
                report.update(status=FAIL, nota="Invalid static archive header")
        return report
    if kind not in INSPECTORS:
        report.update(compilacao=NA, nota="Unsupported distributable format")
        return report
    if platform == "Linux":
        report["assinatura"] = NA
    try:
        expected = identity["version"]
        if not name.startswith(f"{identity['slug']}-{expected}-"):
            raise InspectionError(f"Filename does not identify FoxxDesk {expected}")
        arch, version = INSPECTORS[kind](path, identity, report)
        report.update(arquitetura=arch, versao=version)
        if arch != claimed_architecture(name):
            raise InspectionError("Filename and native architecture disagree")
        if not version_matches(version, expected):
            raise InspectionError(f"Unexpected package version {version!r}")
        report.update(rebrand=PASS, status=PASS)
    except FileNotFoundError as exc:
        report["nota"] = f"Required inspection tool or metadata missing: {exc.filename}"
    except (InspectionError, subprocess.SubprocessError, OSError, ValueError, KeyError, StopIteration, zipfile.BadZipFile) as exc:
        report.update(rebrand=FAIL, status=FAIL, nota=str(exc))
    return report


def required_packages(version: str) -> set[str]:
    """The complete distribution matrix: 26 packages."""
    return {
        *(f"foxxdesk-{version}-{arch}.{extension}" for arch in ("x86_64", "aarch64") for extension in ("exe", "msi", "dmg", "deb")),
        *(f"foxxdesk-{version}-0.{arch}{suffix}.rpm" for arch in ("x86_64", "aarch64") for suffix in ("", "-suse")),
        *(f"foxxdesk-{version}-{arch}.AppImage" for arch in ("x86_64", "aarch64")),
        *(f"foxxdesk-{version}-{arch}.flatpak" for arch in ("x86_64", "aarch64", "x86_64-sciter")),
        *(f"foxxdesk-{version}-{arch}.apk" for arch in ("aarch64", "armv7", "x86_64", "universal")),
        *(f"foxxdesk-{version}-{arch}-sciter.deb" for arch in ("x86_64", "armv7")),
        f"foxxdesk-{version}-0-x86_64.pkg.tar.zst",
        f"foxxdesk-{version}-riscv64.deb",
        f"foxxdesk-{version}-x86-sciter.exe",
    }


def build_packages(identity: dict) -> set[str]:
    version = identity["version"]
    names = required_packages(version)
    if identity["printer_mode"] == "custom":
        # Only the x64 test installers are built. Keep them out of the release allowlist.
        for extension in ("exe", "msi"):
            names.remove(f"foxxdesk-{version}-aarch64.{extension}")
            names.remove(f"foxxdesk-{version}-x86_64.{extension}")
            names.add(f"foxxdesk-{version}-x86_64-experimental.{extension}")
    return names


def render_markdown(reports: list[dict]) -> str:
    columns = ("arquivo", "plataforma", "arquitetura", "formato", "versao", "compilacao",
               "instalacao", "inicializacao", "rebrand", "assinatura", "funcional", "status", "status_final")
    lines = ["# Auditoria dos artefatos", "", "| " + " | ".join(columns) + " |",
             "| " + " | ".join("---" for _ in columns) + " |"]
    for report in reports:
        lines.append("| " + " | ".join(str(report[c]).replace("|", r"\|") for c in columns) + " |")
    for report in reports:
        lines.extend(["", f"## {report['arquivo']}", "", f"SHA-256 `{report['sha256']}`"])
        if "nota" in report:
            lines.extend(["", report["nota"]])
        for marker, match in report["referencias_preservadas"].items():
            lines.append(f"- `{marker}` · {match['motivo']} ({match['ocorrencias']})")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packages", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--platform", choices=("macOS", "other"))
    parser.add_argument("--full", action="store_true", help="Require the complete 1.5.5 distribution matrix")
    args = parser.parse_args()
    identity, _ = read_profile()
    names = set()
    reports = []
    for path in sorted(args.packages.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        if args.platform and (path.suffix.lower() == ".dmg") != (args.platform == "macOS"):
            continue
        report = audit(path, identity)
        if path.name in names:
            report.update(status=FAIL, nota="Duplicate package name")
        names.add(path.name)
        reports.append(report)
    if args.full:
        names_required = {
            name for name in build_packages(identity)
            if not args.platform or (name.endswith(".dmg")) == (args.platform == "macOS")
        }
        normalized = {name.removesuffix("-signed.apk") + ".apk" if name.endswith("-signed.apk") else name for name in names}
        for name in sorted(names_required - normalized):
            platform, kind = ("Linux", "Arch") if name.endswith(".pkg.tar.zst") else FORMATS[Path(name).suffix.lower()]
            reports.append({
                "arquivo": name, "plataforma": platform, "formato": kind,
                "arquitetura": claimed_architecture(name), "versao": "", "sha256": "",
                "compilacao": PENDING, "instalacao": PENDING, "inicializacao": PENDING,
                "rebrand": PENDING, "assinatura": PENDING, "funcional": PENDING,
                "status": PENDING, "nota": "Required package missing from the build",
                "referencias_preservadas": {},
            })
    for report in reports:
        report["status_final"] = FAIL if report["status"] == FAIL else PENDING
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "artifacts.json").write_text(json.dumps(reports, ensure_ascii=False, indent=2) + "\n")
    (args.output / "artifacts.md").write_text(render_markdown(reports))
    if not reports:
        print("No packages found for audit")
    for report in reports:
        print(f"{report['status']} {report['arquivo']} {report.get('nota', '')}")
    return 0 if reports and all(r["status"] == PASS for r in reports) else 1


if __name__ == "__main__":
    raise SystemExit(main())
