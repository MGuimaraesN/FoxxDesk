#!/usr/bin/env python3
"""Build a Flutter APK with Maven Central served by its Google mirror; retry on confirmed HTTP 429."""
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

RATE_LIMIT=re.compile(r'Received status code 429|HTTP(?: Error| status)?[ :]+429|429 Too Many Requests',re.I)
MIRROR_INIT=Path(__file__).with_name('foxxdesk_maven_mirror.init.gradle')

def execute(command,env):
    hit=False
    with subprocess.Popen(command,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',bufsize=1) as p:
        for line in p.stdout:
            print(line,end='',flush=True);hit=hit or bool(RATE_LIMIT.search(line))
        return p.wait(),hit

def run(command, delays=(60,120)):
    env=os.environ.copy();home=Path(env.get('GRADLE_USER_HOME',str(Path.home()/'.gradle')))
    directory=home/'init.d';directory.mkdir(parents=True,exist_ok=True)
    init=directory/f'foxxdesk-maven-mirror-{os.getpid()}.gradle'
    shutil.copyfile(MIRROR_INIT,init)
    try:
        for attempt in range(len(delays)+1):
            status,limited=execute(command,env)
            if status==0 or not limited or attempt==len(delays):return status
            print(f'Maven HTTP 429: retry {attempt+1}/{len(delays)} after {delays[attempt]}s',flush=True)
            time.sleep(delays[attempt])
    finally:
        init.unlink(missing_ok=True)

if __name__=='__main__':
    if sys.argv[1:4]!=['flutter','build','apk']:raise SystemExit('Expected flutter build apk ...')
    raise SystemExit(run(sys.argv[1:]))
