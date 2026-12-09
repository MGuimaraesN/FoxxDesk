#!/usr/bin/env python3
import subprocess
import tempfile
import unittest
from pathlib import Path
from foxxdesk_android_check import (android_plan, check, expected_paths, fix_ignore, KOTLIN)
from enable_foxxdesk_smart_ci import fix_android_workflow, SMART

RECOVERY=Path(__file__).resolve().parent/'android_recovery_1_5_4'

class AndroidRegression(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        subprocess.run(['git','init','-q',str(self.root)],check=True)
    def git(self,*args):
        return subprocess.run(['git','-C',str(self.root),*args],capture_output=True,text=True)
    def restore(self):
        for p,s in android_plan(self.root,RECOVERY).items():
            p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s)
    def test_gitignore_real_git(self):
        self.restore(); p=self.root/'.gitignore'; p.write_text('foxxdesk\n')
        file=expected_paths()[1].as_posix()
        self.assertEqual(self.git('check-ignore',file).returncode,0)
        p.write_text(fix_ignore(p.read_text()))
        self.assertEqual(self.git('check-ignore',file).returncode,1)
        self.assertEqual(self.git('check-ignore','foxxdesk').returncode,0)
        self.assertEqual(fix_ignore(p.read_text()),p.read_text())
    def test_restore_and_preserve_existing(self):
        self.restore(); p=self.root/expected_paths()[1];p.write_text(p.read_text()+'\n// local customization\n')
        self.assertEqual(android_plan(self.root,RECOVERY),{})
        self.assertIn('local customization',p.read_text())
        victim=self.root/expected_paths()[-1];victim.unlink()
        self.assertEqual(list(android_plan(self.root,RECOVERY)),[victim])
    def test_ffi_import_only(self):
        self.restore();p=self.root/KOTLIN/'ffi.kt';s=p.read_text();p.write_text(s.replace('import com.foxxdesk.','import com.carriez.flutter_hbb.'))
        self.assertEqual(android_plan(self.root,RECOVERY),{p:s})
        self.assertIn('System.loadLibrary("rustdesk")',s)
    def test_preflight_rejects_untracked(self):
        self.restore();check(self.root)
        with self.assertRaisesRegex(ValueError,'not tracked'):check(self.root,True)
        self.assertEqual(self.git('add','--',KOTLIN.as_posix()).returncode,0)
        check(self.root,True)
    def test_preflight_rejects_missing_and_bad_package(self):
        self.restore();p=self.root/expected_paths()[1];p.unlink()
        with self.assertRaisesRegex(ValueError,'Missing Android source'):check(self.root)
        self.restore();p.write_text('package other\n')
        with self.assertRaisesRegex(ValueError,'unexpected Kotlin package'):check(self.root)
    def test_workflow_guard_and_bootstrap_cache(self):
        raw='name: test\njobs:\n'
        for n in ('build-rustdesk-android','build-rustdesk-android-universal'):
            raw+=f'  {n}:\n    steps:\n      - name: Checkout source code\n        uses: actions/checkout@abc\n        with:\n          submodules: recursive\n\n      - uses: lukka/run-vcpkg@abc\n        with:\n          doNotCache: ${{{{ inputs.upload-artifact && !({SMART}) }}}}\n      - name: Restore vcpkg binary cache\n        uses: ./.github/actions/vcpkg-cache-restore\n\n'
        result=fix_android_workflow(raw)
        self.assertEqual(result.count('Verify FoxxDesk Android sources'),2)
        self.assertEqual(result.count('uses: ./.github/actions/vcpkg-cache-restore'),2)
        self.assertEqual(result.count('doNotCache: ${{ inputs.upload-artifact }}'),1)
        self.assertEqual(fix_android_workflow(result),result)

if __name__=='__main__':unittest.main()
