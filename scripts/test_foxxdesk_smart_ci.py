#!/usr/bin/env python3
"""Offline tests; no registry access or actual Docker builds."""
import json
from pathlib import Path
import tempfile
import unittest
from foxxdesk_ci_builder import make_context, missing_manifest, context_digest
from enable_foxxdesk_smart_ci import optimize, MARK, job_blocks, WRAPPER, gate_master_cache, validate_expression_quotes, MASTER_CACHE, SMART, BAD_MASTER_REF
from foxxdesk_ci_hotfix import fix_workflow, fix_msi_cpp, fix_opus, update_actions, NODE24


class BuilderKeys(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name); self.src=self.root/'src'; self.src.mkdir()
        (self.src/'res/ports').mkdir(parents=True)
        (self.src/'res/ports/portfile.cmake').write_text('port one')
        self.write_manifest(['aom','opus'])
        self.n=0
    def write_manifest(self, deps):
        (self.src/'vcpkg.json').write_text(json.dumps({'dependencies':deps,'vcpkg-configuration':{'default-registry':{'kind':'builtin','baseline':'a'*40},'overlay-ports':['./res/ports']}}))
    def key(self, install='echo install', epoch='2026-12-0', base='ubuntu@sha256:'+'a'*64, platform='linux/amd64', triplet='x64-linux', deps='echo deps'):
        self.n+=1; ctx=self.root/str(self.n); ctx.mkdir()
        return make_context(ctx,self.src,'sciter',install,base,platform,triplet,epoch,deps)
    def test_stable_and_source_excluded(self):
        k=self.key(); (self.src/'app.rs').write_text('brand changed'); self.assertEqual(k,self.key())
    def test_add_remove_and_restore_dependency(self):
        k=self.key(); self.write_manifest(['aom','opus','libvpx']); self.assertNotEqual(k,self.key())
        self.write_manifest(['aom']); self.assertNotEqual(k,self.key()); self.write_manifest(['aom','opus']); self.assertEqual(k,self.key())
    def test_overlay_update_and_removal(self):
        k=self.key(); f=self.src/'res/ports/portfile.cmake'; f.write_text('port two'); self.assertNotEqual(k,self.key()); f.unlink(); self.assertNotEqual(k,self.key())
    def test_arch_base_epoch_recipe(self):
        k=self.key()
        for kw in ({'install':'echo updated'},{'deps':'echo new deps'},{'epoch':'2027-01-0'},{'base':'ubuntu@sha256:'+'b'*64},{'platform':'linux/arm/v7','triplet':'arm-linux'}): self.assertNotEqual(k,self.key(**kw))
    def test_no_unresolved_expression(self):
        with self.assertRaises(ValueError): self.key(install='${{ secrets.TOKEN }}')
    def test_symlink_rejected(self):
        (self.src/'res/ports/link').symlink_to('/etc/passwd')
        with self.assertRaises(ValueError): self.key()
    def test_flutter_patch_changes_key(self):
        patch=self.src/'.github/patches/sdk.diff'; patch.parent.mkdir(parents=True); patch.write_text('original')
        def build(i):
            c=self.root/f'flutter{i}'; c.mkdir()
            return make_context(c,self.src,'flutter','git apply /workspace/.github/patches/sdk.diff','ubuntu@sha256:'+'a'*64,'linux/amd64','x64-linux','2026-12-0')
        one=build(1); self.assertEqual(one,build(2)); patch.write_text('new'); self.assertNotEqual(one,build(3))
    def test_registry_failure_distinction(self):
        for msg in ('manifest unknown','manifest foo not found','Error: example: not found','no such manifest'): self.assertTrue(missing_manifest(msg))
        for msg in ('unauthorized: manifest unknown','denied','timeout','connection refused','too many requests'): self.assertFalse(missing_manifest(msg))
    def test_unknown_workflow_fails(self):
        with self.assertRaises((ValueError,KeyError)): optimize('name: unknown\njobs:\n  other:\n    runs-on: ubuntu-latest\n')
    def test_marker_idempotence(self):
        self.assertEqual(optimize(MARK+'\nexample'),MARK+'\nexample')
    def test_master_cache_expression_no_escaped_quotes(self):
        raw = "        if: ${{ " + MASTER_CACHE + " }}\n"
        expected = "        if: ${{ ((" + MASTER_CACHE + ") || (" + SMART + ")) }}\n"
        self.assertEqual(gate_master_cache(raw), expected)
        self.assertNotIn(BAD_MASTER_REF, expected)
        self.assertEqual(validate_expression_quotes(expected), expected)
    def test_master_cache_preserves_trailing_arch_gate(self):
        suffix = " && (matrix.job.arch == 'x86_64' || env.UPLOAD_ARTIFACT == 'true') }}\n"
        raw = "        if: ${{ " + MASTER_CACHE + suffix
        self.assertEqual(gate_master_cache(raw), "        if: ${{ ((" + MASTER_CACHE + ") || (" + SMART + "))" + suffix)
    def test_existing_workflow_repairs_all_five_and_is_idempotent(self):
        good = gate_master_cache("        if: ${{ " + MASTER_CACHE + " }}\n")
        bad = good.replace("'refs/heads/master'", BAD_MASTER_REF)
        old = MARK + "\n" + bad * 5
        expected = MARK + "\n" + good * 5
        self.assertEqual(optimize(old), expected)
        self.assertEqual(optimize(expected), expected)
    def test_invalid_expression_quotes_fail_closed(self):
        with self.assertRaisesRegex(ValueError, 'Invalid backslash-escaped quote'):
            validate_expression_quotes("        if: ${{ github.ref == " + BAD_MASTER_REF + " }}\n")
        # Shell escaping outside an Actions expression must remain untouched.
        raw = "run: echo " + BAD_MASTER_REF + "\n"
        self.assertEqual(validate_expression_quotes(raw), raw)
    def test_wrapper_release_guard(self):
        self.assertIn("mode!='full' or os.environ['SMART']=='true'",WRAPPER)
        self.assertIn('packages: write',WRAPPER)



class BuildHotfix(unittest.TestCase):
    def test_sbom_internal_only_and_idempotent(self):
        raw = """name: example
jobs:
  generate-sbom:
    if: ${{ inputs.publish-release }}
    permissions:
      contents: write
    steps:
      - name: Generate SBOM
        run: syft dir:. -o cyclonedx-json=rustdesk.sbom.json
      - name: Publish Release
        uses: softprops/action-gh-release@de2c0eb89ae2a093876385947365aca7b0e5f844 # v1
        with:
          files: rustdesk.sbom.json

  build:
    steps:
      - uses: actions/upload-artifact@043fb46d1a93c77aae656e7c1c64a875d1fc6a0a
        with:
          name: rustdesk-unsigned-windows-x86_64
      - uses: actions/download-artifact@3e5f45b2cfb9172054b4087a40e8e0b5a5461e7c
        with:
          name: rustdesk-unsigned-windows-x86_64
"""
        new=fix_workflow(raw)
        self.assertNotIn('rustdesk.sbom.json',new)
        self.assertNotIn('softprops/action-gh-release',new)
        self.assertIn('path: foxxdesk.sbom.json',new)
        self.assertIn('contents: read',new)
        self.assertEqual(new.count('name: foxxdesk-unsigned-windows-x86_64'),2)
        self.assertEqual(fix_workflow(new),new)
    def test_missing_sbom_fails(self):
        with self.assertRaises(ValueError): fix_workflow('jobs:\n  other:\n')
    def test_pinned_node24_updates(self):
        for action,(old,new,version) in NODE24.items():
            raw=f'      - uses: {action}@{old} # legacy\n'
            fixed=update_actions(raw)
            self.assertIn(f'{action}@{new} # {version}',fixed)
            self.assertEqual(update_actions(fixed),fixed)
    def test_msi_pointer_and_indices(self):
        raw='void TryCreateStartServiceByShell() {\n    int i = 0;\n    int j = 0;\n    if ((int)hi <= 32) {\n        WcaLog(LOGMSG_STANDARD, "Failed : %d, last error: %d", (int)hi, GetLastError());\n    }\n    result = RegSetValueExW(hKey, valueName, 0, valueType, reinterpret_cast<const BYTE*>(valueData), valueDataSize);\n}\nvoid TryStopDeleteServiceByShell() {}\n'
        new=fix_msi_cpp(raw)
        self.assertNotIn('(int)hi',new)
        self.assertIn('reinterpret_cast<INT_PTR>(hi) <= 32',new)
        self.assertIn('Failed : %lld, last error: %d',new)
        self.assertIn('reinterpret_cast<const BYTE*>(&valueData)',new)
        self.assertIn('size_t i = 0;',new)
        self.assertIn('size_t j = 0;',new)
        self.assertEqual(fix_msi_cpp(new),new)
    def test_opus_crt_is_triplet_specific(self):
        raw='vcpkg_cmake_configure(\n    SOURCE_PATH "${SOURCE_PATH}"\n)\n'
        new=fix_opus(raw)
        self.assertIn('VCPKG_TARGET_IS_WINDOWS AND NOT VCPKG_TARGET_IS_MINGW',new)
        self.assertIn('VCPKG_CRT_LINKAGE STREQUAL "static"',new)
        self.assertIn('-DOPUS_STATIC_RUNTIME=ON',new)
        self.assertIn('-DOPUS_STATIC_RUNTIME=OFF',new)
        self.assertNotIn('SKIP_CRT_LINKAGE_CHECK',new)
        self.assertEqual(fix_opus(new),new)

if __name__=='__main__': unittest.main(verbosity=2)
