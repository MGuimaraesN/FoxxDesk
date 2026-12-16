#!/usr/bin/env python3
"""Retry Flutter APK only for confirmed rate limiting; optional verified local Maven repository."""
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from foxxdesk_maven_fallback import DEST, verify

RATE_LIMIT=re.compile(r'Received status code 429|HTTP(?: Error| status)?[ :]+429|429 Too Many Requests',re.I)

def execute(command,env):
    hit=False
    with subprocess.Popen(command,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',bufsize=1) as p:
        for line in p.stdout:
            print(line,end='',flush=True);hit=hit or bool(RATE_LIMIT.search(line))
        return p.wait(),hit

def run(command, delays=(60,120), dest=DEST):
    env=os.environ.copy();home=Path(env.get('GRADLE_USER_HOME',str(Path.home()/'.gradle')))
    init=None

    def configure_local_repository():
        verify(dest)
        directory=home/'init.d';directory.mkdir(parents=True,exist_ok=True)
        init_script=directory/f'foxxdesk-fallback-{os.getpid()}.gradle'
        shutil.copyfile(Path(__file__).with_name('foxxdesk_maven_fallback.init.gradle'),init_script)
        env['FOXXDESK_MAVEN_FALLBACK']=str(dest.resolve())
        print('Verified local Maven fallback enabled.',flush=True)
        return init_script

    try:
        if env.get('FOXXDESK_USE_LOCAL_MAVEN') == '1':
            init=configure_local_repository()
        for attempt in range(len(delays)+1):
            status,limited=execute(command,env)
            if status==0 or not limited or attempt==len(delays):return status
            if init is None and dest.exists():
                init=configure_local_repository()
            print(f'Maven HTTP 429: retry {attempt+1}/{len(delays)} after {delays[attempt]}s',flush=True)
            time.sleep(delays[attempt])
    finally:
        if init is not None:init.unlink(missing_ok=True)

if __name__=='__main__':
    if sys.argv[1:4]!=['flutter','build','apk']:raise SystemExit('Expected flutter build apk ...')
    raise SystemExit(run(sys.argv[1:]))
