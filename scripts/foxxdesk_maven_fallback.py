#!/usr/bin/env python3
"""Prepare a small, versioned Maven repository for two known failing modules.
Download only from canonical Maven Central over HTTPS. Review SHA256 manifest
and upstream licenses before committing. No network access in verify mode.
"""
import argparse
import hashlib
import json
import re
import tempfile
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET
from pathlib import Path
import shutil

BASE='https://repo.maven.apache.org/maven2/'
MODULES=(('com.squareup','javawriter','2.5.0'),('org.ow2.asm','asm','9.1'))
PART=re.compile(r'[A-Za-z0-9_][A-Za-z0-9_.-]*\Z')
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'vendor/maven-fallback'

def path_for(coord,ext):
    if len(coord)!=3 or not all(PART.fullmatch(x) and '..' not in x for x in coord): raise ValueError('Invalid Maven coordinates')
    g,a,v=coord
    return f'{g.replace(".","/")}/{a}/{v}/{a}-{v}.{ext}'

def fetch(path):
    with urllib.request.urlopen(BASE+path,timeout=60) as r:
        if not r.geturl().startswith(BASE): raise ValueError('Unexpected Maven redirect')
        return r.read()

def download(path):
    data=fetch(path)
    try: checksum=fetch(path+'.sha256').decode('ascii').strip().split()[0]; alg='sha256'
    except urllib.error.HTTPError as e:
        if e.code!=404: raise
        checksum=fetch(path+'.sha1').decode('ascii').strip().split()[0];alg='sha1'
    if hashlib.new(alg,data).hexdigest()!=checksum.lower(): raise ValueError('Upstream checksum mismatch: '+path)
    return data

def parent_of(data):
    p=ET.fromstring(data).find('{*}parent')
    if p is None:return None
    return tuple(p.findtext('{*}'+x, '') for x in ('groupId','artifactId','version'))

def seed(dest):
    if dest.exists(): raise ValueError('Fallback already exists; verify/review it before replacing')
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
        repo=Path(temp)/'repo';repo.mkdir();files={};coords=set()
        def add(coord,jar=False):
            if len(coords)>30: raise ValueError('Too many Maven parent POMs')
            for ext in ('pom','jar') if jar else ('pom',):
                rel=path_for(coord,ext)
                if rel in files: continue
                data=download(rel);p=repo/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
                files[rel]=hashlib.sha256(data).hexdigest();coords.add(coord)
                if ext=='pom':
                    parent=parent_of(data)
                    if parent:add(parent)
        for module in MODULES:add(module,True)
        (repo/'manifest.json').write_text(json.dumps({'source':BASE,'coordinates':sorted(coords),'files':files},indent=2,sort_keys=True)+'\n')
        verify(repo);shutil.move(str(repo),str(dest))

def verify(dest):
    manifest=dest/'manifest.json';data=json.loads(manifest.read_text());coords={tuple(c) for c in data['coordinates']}
    if data['source']!=BASE or not set(MODULES)<=coords or len(coords)>30: raise ValueError('Unexpected Maven manifest')
    allowed={path_for(c,'pom') for c in coords}|{path_for(c,'jar') for c in MODULES}
    if set(data['files'])!=allowed: raise ValueError('Manifest missing or unexpected artifacts')
    for rel,digest in data['files'].items():
        p=dest/rel
        if p.resolve()!=dest.resolve()/rel or not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=digest: raise ValueError('Invalid fallback file: '+rel)
    for c in coords:
        parent=parent_of((dest/path_for(c,'pom')).read_bytes())
        if parent and parent not in coords: raise ValueError('Missing parent POM')
    return data

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['seed','verify']);p.add_argument('--dest',type=Path,default=DEST);a=p.parse_args()
    if a.action=='seed':seed(a.dest)
    data=verify(a.dest);print(f"Maven fallback: {len(data['files'])} verified files; review before git add.")

if __name__=='__main__':main()
