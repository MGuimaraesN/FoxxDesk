"""Validate and stage the configured printer package from the pinned upstream ZIP."""
from __future__ import annotations

import argparse
import hashlib
import io
from pathlib import Path
import subprocess
import tempfile
import urllib.request
import zipfile

from foxxdesk_cleanup import safe_path
from foxxdesk_identity import ROOT, read_profile

ARCHIVE = "rustdesk_printer_driver_v4-1.4"
SHA256 = "c4cf4d3b48c4d9079b243edc43bb1db03b076282bc259c9f49883e9db20fa8b5"
WDK_URL = ("https://api.nuget.org/v3-flatcontainer/microsoft.windows.wdk.x64/"
           "10.0.26100.6584/microsoft.windows.wdk.x64.10.0.26100.6584.nupkg")
WDK_SHA256 = "c393d03dfb640b5c92f546b32f6770ef68cd3aaf691956e7d66d8e2c28a1b55e"
DRIVER = "FoxxDeskPrinterDriver"
CATALOG = "foxxdeskprinterdriver.cat"
SUFFIXES = (".inf", "-manifest.ini", ".gpd", "RenderFilter-PipelineConfig.xml", "RenderFilter.dll")
# WinTrust hashes the PE image using the catalog algorithm, not the whole DLL.
FILTER_CATALOG_HASH = bytes.fromhex("dc6d8ee13bda58619772edcc595dc2311c83e32938a98fe7d8f3543d45ccb544")
FILTER_SHA256 = "43ede110ffb779ec6f28339a11945414696ce55253f7826d5dbb64e9633506cd"
# A different model must not advertise compatibility with the upstream printer's extensions.
PRINTER_ID = "{3BD2D8EE-4C8F-526A-8F9C-EC724BBB6342}"


def customize(suffix: str, data: bytes) -> bytes:
    if suffix == "RenderFilter.dll":
        return data
    encoding = "utf-16-le" if suffix == ".inf" else "ascii"
    text = data.decode(encoding)

    def replace(old, new, count=1):
        nonlocal text
        if text.count(old) != count:
            raise ValueError(f"{suffix}: unexpected driver reference {old!r}")
        text = text.replace(old, new, count)

    if suffix == ".inf":
        replace("; INF file for the RustDesk V4 print driver", "; FoxxDesk Printer - experimental v4 driver")
        replace("CatalogFile=RustDeskPrinterDriver.cat", f"CatalogFile={CATALOG}")
        replace("DriverVer = 07/26/2025,8.42.23.206", "DriverVer = 12/21/2026,1.5.5.0")
        replace("%ManufacturerName%=RustDesk,NTamd64", f"%ManufacturerName%={DRIVER},NTamd64")
        replace("[RustDesk.NTamd64]", f"[{DRIVER}.NTamd64]")
        replace('"RustDesk v4 Printer Driver"=DriverInstall, {1217A442-8AF3-472E-A347-161FC1B3DB22}',
                f'"FoxxDesk v4 Printer Driver"=DriverInstall, {PRINTER_ID}')
        # This virtual queue must not claim the vendor's USB and WSD hardware IDs.
        for bus in ("USBPRINT", "WSDPRINT"):
            replace(rf'"RustDesk v4 Printer Driver"=DriverInstall, {bus}\\RustDeskV4' + "\r\n", "")
        for member in SUFFIXES[1:]:
            replace("RustDeskPrinterDriver" + member, DRIVER + member, 2)
        replace('ManufacturerName="RustDesk"', 'ManufacturerName="MGN Systems"')
        replace('DiskName="RustDeskPrinterDriver Installation Disk"', 'DiskName="FoxxDesk Printer Installation Disk"')
    elif suffix == "-manifest.ini":
        replace("DataFile=RustDeskPrinterDriver.gpd", f"DataFile={DRIVER}.gpd")
        replace("PrinterDriverID={c185ec4f-16b1-4384-92fc-b8cc015b3424}", f"PrinterDriverID={PRINTER_ID}")
    elif suffix == ".gpd":
        replace('*GPDFileName: "RustDeskPrinterDriver.GPD"', f'*GPDFileName: "{DRIVER}.gpd"')
        replace('"Model name goes here"', '"FoxxDesk Printer"')
    elif suffix == "RenderFilter-PipelineConfig.xml":
        replace('"RustDeskPrinterDriverRenderFilter.dll"', f'"{DRIVER}RenderFilter.dll"')
        replace('"RustDeskPrinterDriverRenderFilter"', f'"{DRIVER}RenderFilter"')
    else:
        raise ValueError(f"Unknown driver member: {suffix}")
    return text.encode(encoding)


def driver_files(archive: Path, mode: str) -> dict[str, bytes]:
    data = archive.read_bytes()
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError(f"{archive}: printer driver SHA-256 mismatch")
    with zipfile.ZipFile(io.BytesIO(data)) as package:
        if mode == "original":
            names = ["RustDeskPrinterDriver" + suffix for suffix in SUFFIXES] + ["rustdeskprinterdriver.cat"]
            return {name: package.read(f"{ARCHIVE}/{name}") for name in names}
        return {DRIVER + suffix: customize(suffix, package.read(f"{ARCHIVE}/RustDeskPrinterDriver{suffix}"))
                for suffix in SUFFIXES}


def catalog(folder: Path, tools: Path) -> None:
    with urllib.request.urlopen(WDK_URL, timeout=120) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != WDK_SHA256:
        raise ValueError("WDK package SHA-256 mismatch")
    with zipfile.ZipFile(io.BytesIO(data)) as wdk:
        for member in wdk.namelist():
            if ((member.startswith("c/bin/10.0.26100.0/x86/") and not member.endswith("aitstatic.exe"))
                    or member.endswith("/x64/infverif.exe")):
                (tools / Path(member).name).write_bytes(wdk.read(member))
    subprocess.run([tools / "infverif.exe", "/h", "/v", folder / f"{DRIVER}.inf"], check=True)
    subprocess.run([tools / "Inf2Cat.exe", f"/driver:{folder}", "/os:10_X64,10_CO_X64,10_NI_X64,10_GE_X64",
                    "/verbose"], check=True)


def check_catalog(folder: Path) -> None:
    """Check generated content only. A production signature still requires SignTool."""
    data = (folder / CATALOG).read_bytes()
    for suffix in SUFFIXES:
        name = DRIVER + suffix
        digest = hashlib.sha256((folder / name).read_bytes()).digest()
        if suffix == "RenderFilter.dll":
            if digest.hex() != FILTER_SHA256:
                raise ValueError(f"{name}: unexpected filter binary")
            digest = FILTER_CATALOG_HASH
        if name.lower().encode("utf-16-le") not in data or digest not in data:
            raise ValueError(f"{name}: missing filename or digest in experimental catalog")


def prepare(archive: Path, destination: Path, mode: str) -> None:
    files = driver_files(archive, mode)
    if any(destination.parent.iterdir()):
        raise ValueError(f"{destination}: expected a fresh driver destination")
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        tools = Path(temp).resolve()
        folder = tools / DRIVER
        folder.mkdir()
        for name, data in files.items():
            (folder / name).write_bytes(data)
        expected = set(files)
        if mode == "custom":
            catalog(folder, tools)
            check_catalog(folder)
            expected.add(CATALOG)
        if (set(p.name for p in folder.iterdir()) != expected
                or any((folder / name).read_bytes() != data for name, data in files.items())):
            raise ValueError("Staged files differ from the expected printer package")
        folder.rename(destination)


def verify_signed(payload: Path) -> None:
    """Check the returned package on Windows before any future production integration."""
    folder = payload / "drivers" / DRIVER
    if {p.name for p in folder.iterdir()} != {DRIVER + s for s in SUFFIXES} | {CATALOG}:
        raise ValueError("Unexpected certified package layout")
    for name in ("foxxdesk.exe", "printer_driver_adapter.dll"):
        subprocess.run(["signtool.exe", "verify", "/pa", "/all", "/tw", payload / name], check=True)
    cat = folder / CATALOG
    subprocess.run(["signtool.exe", "verify", "/kp", "/tw", cat], check=True)
    subprocess.run(["signtool.exe", "verify", "/kp", "/c", cat,
                    *(folder / (DRIVER + suffix) for suffix in SUFFIXES)], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "check-signpath", "prepare", "verify-signed"))
    args = parser.parse_args()
    mode = read_profile()[0]["printer_mode"]
    if args.action == "check-signpath" and mode == "custom":
        parser.error("The experimental printer is not eligible for SignPath MSI signing")
    if args.action == "verify-signed" and mode != "custom":
        parser.error("verify-signed requires the custom printer profile")
    group = "experimental" if mode == "custom" else "package"
    workflow = (ROOT / ".github/workflows/flutter-build.yml").read_text(encoding="utf-8")
    if f"name: foxxdesk-{group}-windows-flutter-" not in workflow:
        parser.error("Printer mode mismatch. Apply the FoxxDesk rebrand before packaging.")
    prefix = "FoxxDesk" if mode == "custom" else "RustDesk"
    for path in ("libs/remote_printer/src/lib.rs", "res/msi/CustomActions/RemotePrinter.cpp"):
        text = (ROOT / path).read_text(encoding="utf-8").replace("\\\\", "/")
        if (f"drivers/{DRIVER}/{prefix}PrinterDriver.inf" not in text
                or f'"{prefix} v4 Printer Driver"' not in text):
            parser.error(f"{path}: apply the rebrand before packaging")
    if args.action == "prepare":
        prepare(safe_path(ROOT, f"{ARCHIVE}.zip"), safe_path(ROOT, f"foxxdesk/drivers/{DRIVER}"), mode)
    elif args.action == "verify-signed":
        verify_signed(safe_path(ROOT, "foxxdesk"))
