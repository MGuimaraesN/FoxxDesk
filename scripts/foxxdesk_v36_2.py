#!/usr/bin/env python3
"""V36.2 scoped update, safe to run on an already rebranded tree."""
import argparse
import re
import shutil
from pathlib import Path
from datetime import datetime, timezone
from apply_foxxdesk_v36_ui import plan

CACHE='''      - name: Restore Gradle dependency cache (FoxxDesk V36.2)
        uses: actions/cache@caa296126883cff596d87d8935842f9db880ef25
        with:
          path: |
            ~/.gradle/caches/modules-2
            ~/.gradle/wrapper/dists
          key: foxxdesk-gradle-v1-${{ runner.os }}-${{ runner.arch }}-${{ env.ANDROID_FLUTTER_VERSION }}-${{ hashFiles('flutter/pubspec.lock', 'flutter/android/**/*.gradle', 'flutter/android/**/*.gradle.kts', 'flutter/android/gradle/wrapper/gradle-wrapper.properties', 'flutter/android/gradle.properties') }}

'''


def patch_workflow(s):
    from enable_foxxdesk_smart_ci import job_blocks, validate_expression_quotes
    header,blocks=job_blocks(s);seen=set();out=[]
    for name,b in blocks:
        if name in ('build-rustdesk-android','build-rustdesk-android-universal'):
            seen.add(name)
            expected=4 if name=='build-rustdesk-android' else 1
            old=r'(?m)^(\s*)flutter build apk(?=\s)'
            new=r'(?m)^\s*python3 \.\./scripts/foxxdesk_gradle_retry\.py flutter build apk(?=\s)'
            if len(re.findall(old,b))+len(re.findall(new,b))!=expected: raise ValueError('Unexpected APK commands in '+name)
            if CACHE.strip() not in b and '      - name: Restore Gradle dependencies\n' not in b:
                marker=re.search(r'^      - name: Build (?:rustdesk|foxxdesk(?: APK)?)\s*\n(?=        shell: bash\n        env:\n)',b,re.M|re.I)
                if not marker: raise ValueError('Android build step not found: '+name)
                b=b[:marker.start()]+CACHE+b[marker.start():]
            b=re.sub(old,lambda m:m[1]+'python3 ../scripts/foxxdesk_gradle_retry.py flutter build apk',b)
        out.append(b)
    if len(seen)!=2:raise ValueError('Android jobs missing')
    return validate_expression_quotes(header+''.join(out))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--target',default='.')
    m=p.add_mutually_exclusive_group(required=True);m.add_argument('--apply',action='store_true');m.add_argument('--dry-run',action='store_true');a=p.parse_args();root=Path(a.target).resolve()
    changes,count=plan(root);wf=root/'.github/workflows/flutter-build.yml';old=wf.read_text();new=patch_workflow(old)
    if old!=new:changes[wf]=new
    for path in changes:print(('PATCH ' if a.apply else 'WOULD PATCH ')+str(path.relative_to(root)))
    if a.apply and changes:
        backup=root/'.rebrand_backup'/('v36.2-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
        for path in changes:
            dest=backup/path.relative_to(root);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,dest)
        for path,s in changes.items():path.write_bytes(s.encode('utf-8'))
        print('Backup:',backup)
    print(f'V36.2: {count} powered_by_me entries; {len(changes)} changed/planned files.')
    return 0

if __name__=='__main__':raise SystemExit(main())
