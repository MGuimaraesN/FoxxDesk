#!/usr/bin/env python3
"""Targeted FoxxDesk 1.5.4 UI correction; no CI, server or license changes."""
import argparse
import re
import tomllib
from pathlib import Path

SITE = 'https://desk.foxxs.site'
TRANSLATION = re.compile(r'(\(\s*"(?:powered_by_me|About RustDesk)"\s*,\s*")((?:[^"\\]|\\.)*)("\s*\))')
PATHS = ('flutter/lib/common.dart', 'flutter/lib/desktop/pages/desktop_setting_page.dart', 'flutter/lib/mobile/pages/settings_page.dart', 'src/ui/index.tis')


def patch_locale(text):
    def replace(m):
        value = re.sub('rustdesk', 'FoxxDesk', m[2], flags=re.I)
        if '"powered_by_me"' in m[1] and value and 'FoxxDesk' not in value:
            value += ' — FoxxDesk'
        return m[1]+value+m[3]
    return TRANSLATION.sub(replace, text)


def patch_ui(rel, s):
    if rel == PATHS[0]:
        s = re.sub(r'(Widget loadPowered\(BuildContext context\).*?launchUrl\(Uri\.parse\(\x27)https://(?:rustdesk\.com|mgnsystems\.xyz)/?(\x27\)\))', lambda m:m[1]+SITE+m[2], s, flags=re.S)
    elif rel == PATHS[1]:
        s = s.replace("launchUrlString('https://rustdesk.com');", f"launchUrlString('{SITE}');")
        s = re.sub(r'(Copyright © \$\{DateTime\.now\(\)\.toString\(\)\.substring\(0, 4\)\} )Purslane(?: Tech Pte\.)? Ltd\.', r'\1MGN Systems (FoxxDesk modifications)', s)
    elif rel == PATHS[2]:
        s = s.replace("const url = 'https://rustdesk.com/';", f"const url = '{SITE}/';").replace("Text('rustdesk.com',", "Text('desk.foxxs.site',")
    elif rel == PATHS[3]:
        s = s.replace("url='https://rustdesk.com'>", f"url='{SITE}'>")
        s = re.sub(r'(event click \$\(#powered-by\)\s*\{\s*handler\.open_url\(")https://rustdesk\.com/?("\);)', lambda m:m[1]+SITE+m[2], s)
        s = re.sub(r'(Copyright &copy; \d{4} )Purslane(?: Tech Pte\.)? Ltd\.', r'\1MGN Systems (FoxxDesk modifications)', s)
    return s


def plan(root):
    package = tomllib.loads((root/'Cargo.toml').read_text(encoding='utf-8'))['package']
    if package['version'] != '1.5.4' or package['name'] not in ('foxxdesk', 'rustdesk'):
        raise ValueError('Expected FoxxDesk/RustDesk 1.5.4')
    changes = {}
    for rel in PATHS:
        p = root/rel; old = p.read_bytes().decode('utf-8'); new = patch_ui(rel, old)
        if new != old: changes[p] = new
    locales = sorted((root/'src/lang').glob('*.rs'))
    if not locales: raise ValueError('No translations found')
    count = 0
    for p in locales:
        old = p.read_bytes().decode('utf-8'); new = patch_locale(old)
        for m in TRANSLATION.finditer(new):
            if '"powered_by_me"' in m[1]:
                count += 1
                if m[2] and ('FoxxDesk' not in m[2] or 'rustdesk' in m[2].lower()): raise ValueError(f'Brand still incorrect: {p}')
        if new != old: changes[p] = new
    if count < 40: raise ValueError('Unexpected translation layout')
    for rel, needle in [(PATHS[0],f"launchUrl(Uri.parse('{SITE}'))"),(PATHS[1],'MGN Systems'),(PATHS[1],f"launchUrlString('{SITE}')"),('src/lang/pt_BR.rs','Desenvolvido por FoxxDesk')]:
        p=root/rel
        if needle not in changes.get(p,p.read_bytes().decode('utf-8')): raise ValueError(f'Expected UI pattern missing: {rel}: {needle}')
    return changes, count


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--target',default='.')
    m=p.add_mutually_exclusive_group(required=True);m.add_argument('--dry-run',action='store_true');m.add_argument('--apply',action='store_true');m.add_argument('--check',action='store_true')
    a=p.parse_args(); root=Path(a.target).resolve(); changes,count=plan(root)
    for f,s in changes.items():
        print(('PATCH ' if a.apply else 'WOULD PATCH ')+str(f.relative_to(root)))
        if a.apply: f.write_bytes(s.encode('utf-8'))
    print(f'{count} powered_by_me entries checked; {len(changes)} file(s) to change.')
    return int(a.check and bool(changes))

if __name__=='__main__': raise SystemExit(main())
