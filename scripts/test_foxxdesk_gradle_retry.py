import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from foxxdesk_gradle_retry import MIRROR_INIT, run


class GradleRetry(unittest.TestCase):
    def test_retry_only_429(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{'GRADLE_USER_HOME':tmp}):
            with patch('foxxdesk_gradle_retry.execute',side_effect=[(1,True),(0,False)]) as exe, patch('foxxdesk_gradle_retry.time.sleep') as sleep:
                self.assertEqual(run(['flutter','build','apk']),0);self.assertEqual(exe.call_count,2);sleep.assert_called_once_with(60)
            with patch('foxxdesk_gradle_retry.execute',return_value=(1,False)) as exe:
                self.assertEqual(run(['flutter','build','apk']),1);exe.assert_called_once()
    def test_mirror_init_script_only_during_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            home=Path(tmp);seen=[]
            def execute(command,env):
                seen.extend(path.read_text() for path in (home/'init.d').glob('*.gradle'))
                return (0,False)
            with patch.dict(os.environ,{'GRADLE_USER_HOME':str(home)}),patch('foxxdesk_gradle_retry.execute',side_effect=execute):
                self.assertEqual(run(['flutter','build','apk']),0)
            self.assertEqual(seen,[MIRROR_INIT.read_text()]);self.assertEqual(list((home/'init.d').glob('*.gradle')),[])
            self.assertIn('https://maven-central.storage-download.googleapis.com/maven2/',seen[0])
if __name__=='__main__':unittest.main()
