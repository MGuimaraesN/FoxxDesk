import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from apply_foxxdesk_v36_ui import patch_locale
from foxxdesk_maven_fallback import BASE, MODULES, path_for, seed, verify
from foxxdesk_gradle_retry import run
from foxxdesk_v36_2 import patch_workflow

class Regressions(unittest.TestCase):
    def test_values_not_keys(self):
        old='("powered_by_me", "Desenvolvido por RustDesk"),\n("About RustDesk", "Sobre RustDesk"),\n("upgrade_rustdesk_server_pro", "RustDesk Server Pro"),'
        new=patch_locale(old)
        self.assertIn('("powered_by_me", "Desenvolvido por FoxxDesk")',new)
        self.assertIn('("About RustDesk", "Sobre FoxxDesk")',new)
        self.assertIn('("upgrade_rustdesk_server_pro", "RustDesk Server Pro")',new)
        self.assertEqual(patch_locale(new),new)
    def test_locale_without_brand_and_empty(self):
        self.assertEqual(patch_locale('("powered_by_me", ""),'), '("powered_by_me", ""),')
        self.assertIn('FoxxDesk',patch_locale('("powered_by_me", "מדע"),'))
    def test_workflow_idempotence_and_preserve_other_jobs(self):
        s='name: test\njobs:\n  other:\n    runs-on: ubuntu-latest\n'
        for name,n in [('build-rustdesk-android',4),('build-rustdesk-android-universal',1)]:
            s+=f'  {name}:\n    steps:\n      - name: Build rustdesk\n        shell: bash\n        env:\n          JAVA_HOME: /java\n        run: |\n          pushd flutter\n'+('          flutter build apk --release\n'*n)+'          popd\n'
        p=patch_workflow(s);self.assertEqual(patch_workflow(p),p);self.assertEqual(p.count('foxxdesk_gradle_retry.py flutter build apk'),5);self.assertEqual(p.count('Restore Gradle dependency cache'),2);self.assertIn('  other:\n    runs-on: ubuntu-latest\n',p)
    def test_workflow_rejects_missing_build(self):
        with self.assertRaises(ValueError):patch_workflow('name: x\njobs:\n  build-rustdesk-android:\n    steps: []\n')
    def test_seed_and_integrity(self):
        parent=('org.example','parent','1')
        data={path_for(c,'pom'):b'<project><parent><groupId>org.example</groupId><artifactId>parent</artifactId><version>1</version></parent></project>' for c in MODULES}
        data.update({path_for(c,'jar'):b'jar' for c in MODULES});data[path_for(parent,'pom')]=b'<project/>'
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/'repo'
            with patch('foxxdesk_maven_fallback.download',side_effect=data.__getitem__):seed(dest)
            self.assertEqual(len(verify(dest)['files']),5)
            (dest/path_for(MODULES[0],'jar')).write_bytes(b'corrupt')
            with self.assertRaises(ValueError):verify(dest)
    def test_retry_only_429(self):
        with tempfile.TemporaryDirectory() as tmp, patch('foxxdesk_gradle_retry.execute',side_effect=[(1,True),(0,False)]) as exe, patch('foxxdesk_gradle_retry.time.sleep') as sleep:
            self.assertEqual(run(['flutter','build','apk'],dest=Path(tmp)/'absent'),0);self.assertEqual(exe.call_count,2);sleep.assert_called_once_with(60)
        with patch('foxxdesk_gradle_retry.execute',return_value=(1,False)) as exe:
            self.assertEqual(run(['flutter','build','apk']),1);exe.assert_called_once()
    def test_local_init_removed_after_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);repo=root/'repo';repo.mkdir();home=root/'gradle';seen=[]
            def execute(command,env):
                seen.append(env.get('FOXXDESK_MAVEN_FALLBACK'))
                if len(seen)==2:self.assertEqual(len(list((home/'init.d').glob('*.gradle'))),1)
                return (1,True) if len(seen)==1 else (0,False)
            with patch.dict(os.environ,{'GRADLE_USER_HOME':str(home)}),patch('foxxdesk_gradle_retry.verify'),patch('foxxdesk_gradle_retry.execute',side_effect=execute),patch('foxxdesk_gradle_retry.time.sleep'):
                self.assertEqual(run(['flutter','build','apk'],dest=repo),0)
            self.assertEqual(seen,[None,str(repo.resolve())]);self.assertEqual(list((home/'init.d').glob('*.gradle')),[])
if __name__=='__main__':unittest.main()
