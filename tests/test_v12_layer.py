from pathlib import Path
import hashlib, json, re

ROOT = Path(__file__).resolve().parents[1]

def test_config_v12():
    cfg=json.loads((ROOT/'.foxxdesk/foxxdesk.config.json').read_text())
    assert cfg['version']==12
    assert cfg['upstream']['hbb_common_policy']=='exact-version'
    assert cfg['upstream']['allow_main_fallback'] is False
    assert cfg['upstream']['hbb_common_pins']['1.4.9']=='7e1c392c62d39c364127307cd408421dd5f8cfb0'

def test_master_icon_present():
    p=ROOT/'.foxxdesk/assets/icon.png'
    assert p.is_file() and p.stat().st_size>0
    assert p.read_bytes()[:8]==b'\x89PNG\r\n\x1a\n'

def test_ci_action_read_only():
    s=(ROOT/'.github/actions/prepare-foxxdesk/action.yml').read_text()
    assert 'foxxdesk_validate.py' in s
    assert 'foxxdesk_prepare.py' not in s

def test_manual_workflow():
    s=(ROOT/'.github/workflows/foxxdesk-build.yml').read_text()
    assert 'workflow_dispatch' in s
    assert not re.search(r'^\s*(push|pull_request|schedule):',s,re.M)

def test_no_root_protected_files_in_layer():
    assert not (ROOT/'.gitignore').exists()
    assert not (ROOT/'.gitattributes').exists()
