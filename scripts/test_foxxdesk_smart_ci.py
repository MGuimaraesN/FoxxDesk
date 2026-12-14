#!/usr/bin/env python3
"""Offline tests; no registry access or actual Docker builds."""
import json
from pathlib import Path
import tempfile
import unittest
from foxxdesk_ci_builder import make_context, missing_manifest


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


if __name__ == "__main__":
    unittest.main(verbosity=2)
