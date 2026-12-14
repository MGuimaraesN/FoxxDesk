#!/usr/bin/env python3
"""Content-addressed Linux build environments; never copies application source or secrets."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tempfile
import time

SCHEMA = 'foxxdesk-builder-v1'
BASES = {('x86_64','ubuntu18.04'): ('linux/amd64','amd64/ubuntu:18.04'),
         ('aarch64','ubuntu18.04'): ('linux/arm64','arm64v8/ubuntu:18.04'),
         ('armv7','ubuntu18.04-rustdesk'): ('linux/arm/v7','kingtous/rustdesk-build-env-arm@sha256:01f9eae4383c109e3645c7afd670380bb964c26620868306ba2d68813b1a50bc')}


def call(*args, capture=False, check=True, env=None):
    return subprocess.run(args, check=check, text=True, capture_output=capture, env=env)


def context_digest(root):
    h = hashlib.sha256()
    for f in sorted(root.rglob('*')):
        if f.is_symlink():
            raise ValueError(f'Symlink not permitted in builder context: {f}')
        if f.is_file():
            name = f.relative_to(root).as_posix().encode()
            h.update(len(name).to_bytes(8,'big') + name)
            data = f.read_bytes()
            h.update(stat.S_IMODE(f.stat().st_mode).to_bytes(4,'big'))
            h.update(len(data).to_bytes(8,'big') + data)
    return h.hexdigest()


def make_context(ctx, workspace, kind, install, base, platform, triplet, epoch, deps=""):
    if kind not in ('sciter', 'flutter'):
        raise ValueError('unknown builder kind')
    if not re.fullmatch(r'[a-z0-9-]+',triplet):
        raise ValueError('invalid triplet')
    if '${{' in install or '${{' in deps:
        raise ValueError('unresolved workflow expression in install')
    (ctx/'install.sh').write_text('#!/bin/bash\nset -eo pipefail\nexport DEBIAN_FRONTEND=noninteractive\n'+install+'\n')
    dockerfile = f'FROM {base}\nUSER root\nSHELL ["/bin/bash", "-c"]\nWORKDIR /root\n'
    if kind == 'flutter':
        # Only patches actually referenced by the resolved SDK installer go into the image.
        for name in sorted(set(re.findall(r'/workspace/(\.github/patches/[a-zA-Z0-9_.-]+)', install))):
            src=workspace/name
            if src.is_symlink() or not src.is_file(): raise ValueError(f'Missing/unsafe SDK patch: {name}')
            dst=ctx/name; dst.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(src,dst)
            dockerfile += f'COPY {name} /workspace/{name}\n'
    dockerfile += 'COPY install.sh /tmp/foxxdesk-install.sh\nRUN bash /tmp/foxxdesk-install.sh && rm /tmp/foxxdesk-install.sh\n'
    if kind == 'sciter':
        # Only dependency declarations/overlays are admitted, not source or .git.
        # Manifest is the effective one after the upstream ARMv7 baseline adjustment.
        for name in ('vcpkg.json','vcpkg-configuration.json'):
            if (workspace/name).is_file(): shutil.copyfile(workspace/name,ctx/name)
        manifest = json.loads((ctx/'vcpkg.json').read_text())
        config = manifest.get('vcpkg-configuration',{})
        if (ctx/'vcpkg-configuration.json').is_file():
            config = json.loads((ctx/'vcpkg-configuration.json').read_text())
        if any(r.get('kind') in ('filesystem','git') for r in config.get('registries',[])) or config.get('default-registry',{}).get('kind') not in ('builtin',None):
            raise ValueError('Unsupported vcpkg registry; review builder inputs')
        paths = config.get('overlay-ports',[]) + config.get('overlay-triplets',[])
        for item in paths:
            rel = Path(item)
            if rel.is_absolute() or '..' in rel.parts or not rel.parts or rel.parts[0] != 'res':
                raise ValueError(f'Unsupported overlay path: {item}')
            src = workspace/rel
            if src.is_symlink() or any(p.is_symlink() for p in src.rglob('*')):
                raise ValueError(f'Symlink in overlay: {item}')
            dst = ctx/rel; dst.parent.mkdir(parents=True,exist_ok=True)
            shutil.copytree(src,dst,dirs_exist_ok=True)
        dockerfile += 'COPY vcpkg.json /workspace/vcpkg.json\n'
        if (ctx/'vcpkg-configuration.json').is_file(): dockerfile += 'COPY vcpkg-configuration.json /workspace/vcpkg-configuration.json\n'
        if (ctx/'res').exists(): dockerfile += 'COPY res /workspace/res\n'
        dockerfile += 'WORKDIR /workspace\n'
        if not deps: raise ValueError('Missing Sciter dependency setup')
        (ctx/'deps.sh').write_text('#!/bin/bash\nset -eo pipefail\nexport DEBIAN_FRONTEND=noninteractive VCPKG_BINARY_SOURCES=clear\n'+deps+'\n')
        dockerfile += 'COPY deps.sh /tmp/foxxdesk-deps.sh\nRUN bash /tmp/foxxdesk-deps.sh && rm /tmp/foxxdesk-deps.sh && rm -rf /opt/artifacts/vcpkg/buildtrees /opt/artifacts/vcpkg/packages\n'
    dockerfile += 'WORKDIR /workspace\n'
    (ctx/'Dockerfile').write_text(dockerfile)
    # Include code version, architecture, base digest, rendered recipe and manual/monthly epoch.
    (ctx/'builder-inputs.json').write_text(json.dumps({'schema':SCHEMA,'platform':platform,'triplet':triplet,'kind':kind,'epoch':epoch,'manager':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},sort_keys=True))
    return context_digest(ctx)


def resolve_base(base):
    s = call('docker','buildx','imagetools','inspect',base,capture=True).stdout
    m = re.search(r'^Digest:\s*(sha256:[0-9a-f]{64})\s*$',s,re.M)
    if not m: raise RuntimeError('Cannot resolve base image digest')
    return base.rsplit('@',1)[0]+'@'+m[1]


def missing_manifest(stderr):
    return bool(re.search(r'manifest unknown|manifest_unknown|no such manifest|manifest .* not found|not found: manifest|: not found\s*$', stderr, re.I)) and not bool(re.search(r'unauthorized|denied|forbidden|timeout|too many requests',stderr,re.I))


def image_digest(ref):
    out=call('docker','image','inspect','--format','{{json .RepoDigests}}',ref,capture=True).stdout
    name=ref.rsplit(':',1)[0]
    return next((d for d in json.loads(out) if d.startswith(name+'@sha256:')),None)


def validate(ref, platform, key, kind):
    label=call('docker','image','inspect','--format','{{index .Config.Labels "org.foxxdesk.builder.key"}}',ref,capture=True).stdout.strip()
    if label!=key: raise RuntimeError('Builder label mismatch; bump FOXXDESK_BUILDER_EPOCH after review')
    smoke='rustc --version && cargo --version && command -v clang'
    if platform=='linux/arm/v7': smoke+=' && export PATH="$(find /opt -maxdepth 1 -type d -name \"cmake-*-linux-armhf\" -print -quit)/bin:$PATH"'
    if kind=='flutter' or platform=='linux/arm/v7': smoke+=' && command -v cmake'
    if kind=='flutter': smoke+=' && test -x /opt/flutter/bin/flutter || test -x /opt/flutter-elinux/bin/flutter-elinux'
    # Group SDK alternatives so failure of the Rust checks cannot be masked.
    smoke=smoke.replace('&& test -x /opt/flutter/bin/flutter || test -x /opt/flutter-elinux/bin/flutter-elinux','&& (test -x /opt/flutter/bin/flutter || test -x /opt/flutter-elinux/bin/flutter-elinux)')
    if kind=='sciter': smoke+=' && test -s /opt/artifacts/vcpkg/installed/vcpkg/status'
    call('docker','run','--rm','--platform',platform,'--network','none',ref,'/bin/bash','-ec',smoke)


def main():
    started=time.monotonic()
    e=os.environ; kind=e['FOX_KIND']; arch=e['FOX_ARCH']; distro=e['FOX_DISTRO']; triplet=e['FOX_TRIPLET']
    platform,base=BASES[(arch,distro)]
    workspace=Path.cwd().resolve(); smart=e.get('FOX_SMART')=='true'
    if smart and e.get('GITHUB_EVENT_NAME')!='workflow_dispatch': raise RuntimeError('GHCR builders require trusted manual dispatch')
    if smart and e.get('FOX_PUBLISH')=='true': raise RuntimeError('Cached builders not permitted for releases')
    epoch=time.strftime('%Y-%m',time.gmtime())+'-'+e.get('FOX_EPOCH','0')
    owner=e['GITHUB_REPOSITORY'].lower(); repo='ghcr.io/'+owner+'-builder-'+kind+'-'+arch
    base=resolve_base(base)
    runtime=e['FOX_RUN']
    if '${{' in runtime: raise RuntimeError('Unresolved workflow expression in run block')
    with tempfile.TemporaryDirectory(prefix='foxx-builder-',dir=e.get('RUNNER_TEMP')) as tmp:
        tmp=Path(tmp); ctx=tmp/'context'; ctx.mkdir()
        key=make_context(ctx,workspace,kind,e['FOX_INSTALL'],base,platform,triplet,epoch,e.get('FOX_DEPS',''))
        ref=repo+':sha-'+key; local='foxxdesk-builder:'+key
        hit=False
        if smart:
            def try_pull(candidate):
                result=call('docker','pull','--platform',platform,candidate,capture=True,check=False)
                if result.returncode==0: return True
                if missing_manifest(result.stderr): return False
                raise RuntimeError('GHCR lookup failed (not a confirmed missing manifest): '+result.stderr[-1500:])
            if try_pull(ref):
                try:
                    validate(ref,platform,key,kind)
                    hit=True; local=ref
                except (RuntimeError, subprocess.CalledProcessError):
                    # Never overwrite the canonical tag. The deterministic repair tag
                    # is checked on subsequent runs when the canonical image is bad.
                    print('::warning::Cached builder invalid; attempting isolated repair tag',flush=True)
                    ref+='-repair'
                    if try_pull(ref):
                        validate(ref,platform,key,kind)
                        hit=True; local=ref
        if not hit:
            call('docker','buildx','build','--load','--platform',platform,'--no-cache','--progress=plain','--label','org.foxxdesk.builder.key='+key,'--label','org.opencontainers.image.source=https://github.com/'+e['GITHUB_REPOSITORY'],'--tag',local,str(ctx))
            validate(local,platform,key,kind)
            if smart:
                call('docker','tag',local,ref); call('docker','push',ref); local=ref
        if smart:
            digest=image_digest(local)
            if not digest:
                # After push Docker may not update local RepoDigests; fetch exact tag again.
                call('docker','pull','--platform',platform,ref); digest=image_digest(ref)
            if not digest: raise RuntimeError('Unable to obtain published digest')
            local=digest
        prep=time.monotonic()-started
        print(f'::notice::Builder {kind}/{arch} cache={"HIT" if hit else "MISS"} key={key} prepare_seconds={prep:.1f}',flush=True)
        script=tmp/'run.sh'; script.write_text('#!/bin/bash\nset -eo pipefail\n'+runtime+'\n'); script.chmod(0o644)
        mounts=['--volume',f'{workspace}:/workspace','--volume',f'{workspace}:{workspace}','--volume',f'{script}:/tmp/foxxdesk-run.sh:ro']
        if kind=='flutter': mounts+=['--volume','/opt/artifacts:/opt/artifacts']
        begin=time.monotonic()
        result=call('docker','run','--rm','--platform',platform,*mounts,'--workdir','/workspace',local,'/bin/bash','/tmp/foxxdesk-run.sh',check=False)
        # Runner needs access to files created by root in the container. Preserve build failure.
        call('sudo','chown','-R',f'{os.getuid()}:{os.getgid()}',str(workspace))
        summary=e.get('GITHUB_STEP_SUMMARY')
        if summary:
            with open(summary,'a') as f: f.write(f'### Linux {kind}/{arch}\n- Builder: {local}\n- Cache: {"HIT" if hit else "MISS"}\n- Preparation: {prep:.1f}s\n- Build: {time.monotonic()-begin:.1f}s\n- Exit: {result.returncode}\n')
        return result.returncode

if __name__=='__main__': raise SystemExit(main())
