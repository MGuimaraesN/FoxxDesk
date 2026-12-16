import re
import runpy
import shutil
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class MsiLicense(unittest.TestCase):
    def test_installer_embeds_the_repository_agpl(self):
        with tempfile.TemporaryDirectory() as directory:
            checkout = Path(directory)
            msi = checkout / "res/msi"
            (msi / "Package/Resources").mkdir(parents=True)
            shutil.copy(ROOT / "LICENCE", checkout)
            script = msi / "preprocess.py"
            shutil.copy(ROOT / "res/msi/preprocess.py", script)
            runpy.run_path(str(script))["write_agpl_license"]()

            package = ET.parse(ROOT / "res/msi/Package/Package.wxs")
            license_path = next(
                node.attrib["Value"] for node in package.iter()
                if node.tag.endswith("WixVariable") and node.get("Id") == "WixUILicenseRtf"
            )
            rtf = (msi / "Package" / license_path.replace("\\", "/")).read_text(encoding="ascii")
            text = [
                re.sub(r"\\([{}\\])", r"\1", line.removesuffix(r"\par"))
                for line in rtf.splitlines()[1:-1]
            ]
            self.assertEqual(text, (ROOT / "LICENCE").read_text(encoding="ascii").splitlines())
