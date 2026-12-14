#!/usr/bin/env python3
"""Apply the V35.2 CI extension after the version-specific FoxxDesk rebrand.
Applies targeted build/source fixes with backups; Git state is not modified.
"""
import argparse
from pathlib import Path
import re
import shutil
import tempfile
from foxxdesk_ci_hotfix import fix_workflow, fix_msi_cpp, fix_opus, update_actions
from foxxdesk_android_check import fix_ignore, android_plan

MARK='# FoxxDesk Smart CI V35.2'
QEMU='docker/setup-qemu-action@99012661954931238ded8c8b007157a8430204e1 # v4.4.0'
SMART='inputs.smart-cache && !inputs.publish-release && !inputs.publish-update-metadata && github.event_name == \'workflow_dispatch\''
WRAPPER='''name: FoxxDesk Build

on:
  workflow_dispatch:
    inputs:
      build_mode:
        description: "fast = Windows, Linux, Android; custom = selected groups; full = all existing targets"
        type: choice
        options: [fast, custom, full]
        default: fast
      targets:
        description: "Custom groups, comma-separated: windows,linux,linux-sciter,android,macos,ios,riscv64,appimage,flatpak"
        type: string
        default: "linux-sciter"
      smart_cache:
        description: "Reuse GHCR Linux builders and native dependency caches (test only)"
        type: boolean
        default: true
      publish_release:
        description: "Publish prerelease (full, clean build only)"
        type: boolean
        default: false
      upload_artifact:
        description: "Generate and upload platform artifacts"
        type: boolean
        default: true
      upload_tag:
        description: "Release tag (used only when publishing)"
        type: string
        default: "foxxdesk-nightly"

permissions:
  contents: write
  actions: read
  packages: write

jobs:
  check:
    runs-on: ubuntu-22.04
    permissions:
      contents: read
    env:
      MODE: ${{ inputs.build_mode }}
      TARGETS: ${{ inputs.targets }}
      SMART: ${{ inputs.smart_cache }}
      RELEASE: ${{ inputs.publish_release }}
      UPLOAD: ${{ inputs.upload_artifact }}
    steps:
      - name: Validate requested mode
        shell: bash
        run: |
          python3 - <<'PYVALID'
          import os
          mode=os.environ['MODE']; targets=os.environ['TARGETS'].split(',')
          allowed={'windows','linux','linux-sciter','android','macos','ios','riscv64','appimage','flatpak'}
          if mode == 'custom' and (not targets or not set(targets)<=allowed or len(targets)!=len(set(targets))):
              raise SystemExit('Use exact comma-separated groups, without spaces or duplicates')
          if os.environ['UPLOAD'] != 'true':
              raise SystemExit('This manual workflow requires upload_artifact=true; use upstream CI for no-artifact checks')
          if os.environ['RELEASE']=='true' and (mode!='full' or os.environ['SMART']=='true'):
              raise SystemExit('Release requires full mode and smart_cache=false')
          PYVALID
  build:
    needs: [check]
    name: FoxxDesk reusable Flutter build
    uses: ./.github/workflows/flutter-build.yml
    secrets: inherit
    with:
      upload-artifact: ${{ inputs.upload_artifact }}
      upload-tag: ${{ inputs.upload_tag }}
      publish-update-metadata: false
      build-mode: ${{ inputs.build_mode }}
      targets: ${{ inputs.targets }}
      smart-cache: ${{ inputs.smart_cache }}
      publish-release: ${{ inputs.publish_release }}
'''


def require_replace(s, old, new, count=1):
    if s.count(old)!=count: raise ValueError(f'Expected {count} occurrence(s) of {old[:100]!r}, got {s.count(old)}')
    return s.replace(old,new)


def literal(name, body):
    return '          '+name+': |\n'+''.join('            '+line+'\n' for line in body.rstrip('\n').split('\n'))


def job_blocks(s):
    start=s.index('\njobs:\n')+len('\njobs:\n')
    matches=list(re.finditer(r'^  ([\w-]+):\s*\n',s[start:],re.M))
    return s[:start], [(m[1],s[start+m.start():start+(matches[i+1].start() if i+1<len(matches) else len(s)-start)]) for i,m in enumerate(matches)]


def select(*groups):
    tests=["contains(format(',{0},', inputs.targets), ',"+g+",')" for g in groups]
    fast=bool(set(groups)&{'windows','linux','android'})
    return "inputs.build-mode == 'full'"+(" || inputs.build-mode == 'fast'" if fast else '')+" || (inputs.build-mode == 'custom' && ("+' || '.join(tests)+"))"


def gate_job(block, cond):
    match=re.search(r'^    if: (.*)$',block,re.M)
    if match:
        old=match[1].strip(); old=old[3:-2].strip() if old.startswith('${{') else old
        return block[:match.start()]+f'    if: ${{{{ ({old}) && ({cond}) }}}}'+block[match.end():]
    n=block.index('\n')+1
    return block[:n]+f'    if: ${{{{ {cond} }}}}\n'+block[n:]


def managed_step(block, kind):
    if kind=='sciter':
        block=re.sub(r'^      - name: (?:Setup QEMU for ARMv7|Validate ARMv7 emulation)\n.*?(?=^      - |\Z)', '', block, flags=re.M|re.S)
    # Match from action to next step or top-level step comment (comments inside run are 12+ spaces).
    start=re.search(r'^      - uses: rustdesk-org/run-on-arch-action@[^\n]+\n',block,re.M)
    if not start: raise ValueError('missing run-on-arch step '+kind)
    end=re.search(r'^      (?:- |# )',block[start.end():],re.M)
    stop=start.end()+end.start() if end else len(block)
    old=block[start.start():stop]
    m=re.search(r'^          install: \|\n(.*?)^          run: \|\n(.*)\Z',old,re.M|re.S)
    if not m: raise ValueError('unexpected install/run blocks '+kind)
    def dedent(s):
        if any(x and not x.startswith('            ') for x in s.splitlines()): raise ValueError('unknown indentation')
        return '\n'.join(x[12:] for x in s.splitlines()).rstrip()+'\n'
    install, run=map(dedent,m.groups())
    deps=''
    if kind=='flutter':
        install=require_replace(install,'tree -L 3 /opt/artifacts/vcpkg/installed\n','')
        # Rust install belongs to the environment, not app compilation.
        begin=run.index('# rust\n'); finish=run.index('# edit config\n',begin)
        rust=run[begin:finish]
        rust=require_replace(rust,'cd rust-${{env.RUST_TOOLCHAIN_VERSION}}-${{ matrix.job.target }} && ./install.sh\n','pushd rust-${{env.RUST_TOOLCHAIN_VERSION}}-${{ matrix.job.target }}\n./install.sh\npopd\n')
        install+=rust+'popd\n'; run=run[:begin]+run[finish:]
        # Move the pinned Flutter SDK download and patch into the image. Keep
        # workspace-specific build.py mutations in the app build script.
        begin=run.index('pushd /opt\nwget https://storage.googleapis.com/flutter_infra_release/')
        finish=run.index('# build flutter\n',begin)
        sdk=run[begin:finish].replace('${{ github.workspace }}/.github/patches/','/workspace/.github/patches/')
        sdk=require_replace(sdk,'tar xf flutter_linux_${{ env.FLUTTER_VERSION }}-stable.tar.xz\n','tar xf flutter_linux_${{ env.FLUTTER_VERSION }}-stable.tar.xz\nrm -f flutter_linux_${{ env.FLUTTER_VERSION }}-stable.tar.xz\n')
        install+='case ${{ matrix.job.arch }} in\n  aarch64) export PATH=/opt/flutter-elinux/bin:$PATH ;;\n  x86_64) export PATH=/opt/flutter/bin:$PATH ;;\nesac\n'+sdk+'popd\n'
        run=run[:begin]+run[finish:]
    else:
        deps=run[:run.index('# build rustdesk\n')]
        # Preserve ARMv7 memory safeguards, only parallelize native x64 conservatively.
        run=require_replace(run,'cargo build --locked --features inline${{ matrix.job.extra_features }} --release --bins --jobs 1','JOBS=1\nif [ "${{ matrix.job.arch }}" = "x86_64" ]; then JOBS=$(nproc); [ "$JOBS" -le 3 ] || JOBS=3; fi\ncargo build --locked --features inline${{ matrix.job.extra_features }} --release --bins --jobs "$JOBS"')
        # Accept the runner fix from the earlier manual troubleshooting as well.
        if 'on: ubuntu-22.04-arm,' in block:
            block=require_replace(block,'on: ubuntu-22.04-arm,','on: ubuntu-22.04,')
        elif block.count('on: ubuntu-22.04,')!=2:
            raise ValueError('Unexpected ARMv7 runner layout')
        # Recompute position after runner replacement.
        start_pos=block.index(old); stop=start_pos+len(old)
    if kind=='flutter': start_pos=start.start()
    condition="matrix.job.arch == 'x86_64' || env.UPLOAD_ARTIFACT == 'true'" if kind=='flutter' else 'true'
    steps=''
    if kind=='sciter':
        steps+=f'''      - name: Set up QEMU for ARMv7
        if: matrix.job.arch == 'armv7'
        uses: {QEMU}
        with:
          platforms: arm
      - name: Validate ARMv7 emulation
        if: matrix.job.arch == 'armv7'
        shell: bash
        run: docker run --rm --platform linux/arm/v7 kingtous/rustdesk-build-env-arm:latest uname -m

'''
    steps+=f'''      - name: Authenticate GHCR for FoxxDesk builders
        if: ${{{{ ({condition}) && ({SMART}) }}}}
        shell: bash
        env:
          GHCR_TOKEN: ${{{{ github.token }}}}
        run: printf '%s' "$GHCR_TOKEN" | docker login ghcr.io -u "$GITHUB_ACTOR" --password-stdin

      - name: FoxxDesk managed Linux {kind} builder
        if: ${{{{ {condition} }}}}
        id: vcpkg
        shell: bash
        env:
          FOX_KIND: {kind}
          FOX_ARCH: ${{{{ matrix.job.arch }}}}
          FOX_DISTRO: ${{{{ matrix.job.distro }}}}
          FOX_TRIPLET: ${{{{ matrix.job.vcpkg-triplet }}}}
          FOX_SMART: ${{{{ {SMART} }}}}
          FOX_PUBLISH: ${{{{ inputs.publish-release || inputs.publish-update-metadata }}}}
          FOX_EPOCH: ${{{{ vars.FOXXDESK_BUILDER_EPOCH || '0' }}}}
'''+literal('FOX_INSTALL',install)+ (literal('FOX_DEPS',deps) if deps else '') +literal('FOX_RUN',run)+'''        run: python3 scripts/foxxdesk_ci_builder.py

'''
    block=block[:start_pos]+steps+block[stop:]
    # Serialize by kind/architecture for the repository. No simultaneous same-image writers.
    n=block.index('\n')+1
    block=block[:n]+f'''    concurrency:
      group: foxxdesk-builder-{kind}-${{{{ matrix.job.arch }}}}
      cancel-in-progress: false
'''+block[n:]
    return block


def gate_releases(block):
    parts=re.split(r'(?=^      - (?:name:|uses:|id:|run:))',block,flags=re.M)
    for i,p in enumerate(parts):
        if not re.search(r'^        uses: softprops/action-gh-release@',p,re.M): continue
        m=re.search(r'^        if: (.*)$',p,re.M)
        if m:
            expr=m[1].strip(); expr=expr[3:-2].strip() if expr.startswith('${{') else expr
            p=p[:m.start()]+f'        if: ${{{{ inputs.publish-release && ({expr}) }}}}'+p[m.end():]
        else:
            j=p.index('\n')+1; p=p[:j]+'        if: ${{ inputs.publish-release }}\n'+p[j:]
        parts[i]=p
    return ''.join(parts)


# GitHub Actions expression strings escape quotes by doubling them, not with
# backslashes. A raw re.sub replacement previously emitted literal backslashes.
MASTER_CACHE = "!inputs.upload-artifact && github.ref == 'refs/heads/master'"
BAD_MASTER_REF = r"\'refs/heads/master\'"


def gate_master_cache(block):
    pattern = r"(^        if: \$\{\{ )" + re.escape(MASTER_CACHE)
    return re.sub(pattern, lambda m: m[1] + "((" + MASTER_CACHE + ") || (" + SMART + "))", block, flags=re.M)


def validate_expression_quotes(s):
    # This targeted check complements YAML validation, which cannot parse Actions expressions.
    for m in re.finditer(r"\$\{\{.*?\}\}", s, re.S):
        if r"\'" in m[0]:
            line = s.count("\n", 0, m.start()) + 1
            raise ValueError(f"Invalid backslash-escaped quote in GitHub Actions expression at line {line}")
    return s


def repair_existing_expressions(s):
    # Repair only the exact malformed ref in the injected if expressions.
    def repair(m):
        return m[0].replace(BAD_MASTER_REF, "'refs/heads/master'")
    s = re.sub(r"(?m)^        if: [^\n]*", repair, s)
    return validate_expression_quotes(s)


def optimize(s):
    if MARK in s: return repair_existing_expressions(s)
    header, blocks=job_blocks(s)
    header=require_replace(header,'      publish-update-metadata:\n', '''      build-mode:
        type: string
        default: "full"
      targets:
        type: string
        default: ""
      smart-cache:
        type: boolean
        default: false
      publish-release:
        type: boolean
        default: true
      publish-update-metadata:
''')
    header=MARK+'\n'+header
    groups={'build-RustDeskTempTopMostWindow':('windows',),'build-for-windows-flutter':('windows',),'build-for-windows-sciter':('windows',),'build-rustdesk-ios':('ios',),'build-for-macOS':('macos',),'build-rustdesk-android':('android',),'build-rustdesk-android-universal':('android',),'build-rustdesk-linux':('linux','appimage','flatpak'),'build-rustdesk-linux-riscv64':('riscv64',),'build-rustdesk-linux-sciter':('linux-sciter','flatpak'),'build-appimage':('appimage',),'build-flatpak':('flatpak',)}
    ids={k for k,_ in blocks}
    known=set(groups)|{'validate-update-metadata-keys','generate-sbom','generate-bridge','publish-signed-update-metadata','publish_unsigned','build-rustdesk-web'}
    if ids!=known: raise ValueError('Unknown job layout: '+str(sorted(ids^known)))
    out=[]
    for name,block in blocks:
        if name in groups: block=gate_job(block,select(*groups[name]))
        if name=='generate-bridge': block=gate_job(block,select('windows','linux','android','macos','ios','riscv64','appimage','flatpak'))
        if name=='publish_unsigned': block=gate_job(block,"inputs.build-mode == 'full' && inputs.publish-release")
        if name=='generate-sbom': block=gate_job(block,"inputs.build-mode == 'full' && inputs.publish-release")
        if name=='publish-signed-update-metadata': block=gate_job(block,"inputs.build-mode == 'full' && inputs.publish-release")
        if name=='build-rustdesk-linux-sciter': block=managed_step(block,'sciter')
        if name=='build-rustdesk-linux': block=managed_step(block,'flutter')
        # Existing ABI-keyed vcpkg caches: allow only non-publishing test mode, preserve upstream CI.
        block=block.replace('doNotCache: ${{ inputs.upload-artifact }}','doNotCache: ${{ inputs.upload-artifact && !('+SMART+') }}')
        block=gate_master_cache(block)
        # Limit restore change to the actual cache restore step, not export/cache tokens or runtime build scripts.
        parts=re.split(r'(?=^      - (?:name:|uses:|id:|run:))',block,flags=re.M)
        for i,p in enumerate(parts):
            if 'uses: ./.github/actions/vcpkg-cache-restore' in p:
                p=p.replace('!inputs.upload-artifact','(!inputs.upload-artifact || ('+SMART+'))',1)
            if re.search(r'^        uses: subosito/flutter-action@',p,re.M) and not re.search(r'^          cache:',p,re.M):
                p=require_replace(p,'        with:\n','        with:\n          cache: ${{ '+SMART+' }}\n')
            parts[i]=p
        block=''.join(parts)
        # Cache writes with exact upstream ABI keys; save step must have restored cache first.
        if name=='generate-bridge': block=block.replace('use-cache: ${{ !inputs.upload-artifact }}','use-cache: ${{ !inputs.upload-artifact || ('+SMART+') }}')
        block=gate_releases(block)
        if name in ('build-appimage','build-flatpak'):
            if name=='build-appimage':
                artifact='foxxdesk-appimage-${{ matrix.job.arch }}'
                path='./appimage/foxxdesk-${{ env.VERSION }}-*.AppImage'
            else:
                artifact='foxxdesk-flatpak-${{ matrix.job.arch }}${{ matrix.job.suffix }}'
                path='flatpak/foxxdesk-${{ env.VERSION }}-${{ matrix.job.arch }}${{ matrix.job.suffix }}.flatpak'
            block=block.rstrip()+f"\n\n      - name: Upload test package\n        if: ${{{{ inputs.upload-artifact && !inputs.publish-release }}}}\n        uses: actions/upload-artifact@043fb46d1a93c77aae656e7c1c64a875d1fc6a0a\n        with:\n          name: {artifact}\n          path: {path}\n          if-no-files-found: error\n\n"
        out.append(block)
    return validate_expression_quotes(header+''.join(out))


def fix_android_workflow(s):
    header, blocks = job_blocks(s)
    found = set()
    for index, (name, block) in enumerate(blocks):
        if name not in ('build-rustdesk-android', 'build-rustdesk-android-universal'):
            continue
        found.add(name)
        if '      - name: Verify FoxxDesk Android sources\n' not in block:
            checkout = re.search(r'^      - name: Checkout source code\n.*?(?=^      - |\Z)', block, re.M | re.S)
            if not checkout or 'actions/checkout@' not in checkout[0]:
                raise ValueError('Android checkout step not found: '+name)
            guard = ('      - name: Verify FoxxDesk Android sources\n'
                     '        shell: bash\n'
                     '        run: python3 scripts/foxxdesk_android_check.py --target . --require-tracked\n\n')
            block = block[:checkout.end()] + guard + block[checkout.end():]
        if name == 'build-rustdesk-android':
            # Disable only lukka's bootstrap-cache path on manual artifact builds;
            # the separate vcpkg ABI binary cache still uses its modern restore/save actions.
            block = block.replace('doNotCache: ${{ inputs.upload-artifact && !('+SMART+') }}',
                                  'doNotCache: ${{ inputs.upload-artifact }}')
        blocks[index] = (name, block)
    if found != {'build-rustdesk-android', 'build-rustdesk-android-universal'}:
        raise ValueError('Expected both Android build jobs')
    return header + ''.join(block for _, block in blocks)


def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--target',default='.'); mode=ap.add_mutually_exclusive_group(); mode.add_argument('--apply',action='store_true'); mode.add_argument('--dry-run',action='store_true'); args=ap.parse_args()
    root=Path(args.target).resolve(); source=Path(__file__).resolve().parent
    wf=root/'.github/workflows/flutter-build.yml'; wrapper=root/'.github/workflows/foxxdesk-build.yml'
    old=wf.read_text(); new=validate_expression_quotes(fix_android_workflow(fix_workflow(optimize(old))))
    changes={wf:new}
    if not wrapper.is_file() or "draft-release: ${{ inputs.publish_release }}" not in wrapper.read_text():
        changes[wrapper]=WRAPPER
    ignore=root/'.gitignore'
    changes[ignore]=fix_ignore(ignore.read_text(encoding='utf-8'))
    changes.update(android_plan(root, source/'android_recovery_1_5_4'))
    gestures=root/'flutter/lib/mobile/widgets/gesture_help.dart'
    changes[gestures]=gestures.read_text(encoding='utf-8').replace("static const String _family = 'gestureicons';", "static const String _family = 'GestureIcons';")
    # Only touch exact source files from the tested RustDesk 1.5.4 layout.
    cpp=root/'res/msi/CustomActions/CustomActions.cpp'
    opus=root/'res/vcpkg/opus/portfile.cmake'
    changes[cpp]=fix_msi_cpp(cpp.read_text(encoding='utf-8'))
    changes[opus]=fix_opus(opus.read_text(encoding='utf-8'))
    for name in ('bridge.yml','third-party-RustDeskTempTopMostWindow.yml'):
        p=root/'.github/workflows'/name
        if p.is_file(): changes[p]=update_actions(p.read_text(encoding='utf-8'))
    # Copy runtime helper if running from external package, not needed when extracted into target.
    for name in ('foxxdesk_ci_builder.py','foxxdesk_ci_hotfix.py','foxxdesk_android_check.py'):
        helper=root/'scripts'/name; changes[helper]=(source/name).read_text()
    changes={p:s for p,s in changes.items() if not p.exists() or p.read_text()!=s}
    for p in changes: print(('UPDATE' if p.exists() else 'CREATE'),p.relative_to(root))
    if not args.apply: print('Dry run: no files written'); return 0
    if not changes: print('Already applied; no changes'); return 0
    backup=Path(tempfile.mkdtemp(prefix='smart-ci-',dir=root/'.rebrand_backup' if (root/'.rebrand_backup').is_dir() else None))
    for p,s in changes.items():
        if p.exists(): dest=backup/p.relative_to(root); dest.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(p,dest)
    for p,s in changes.items(): p.parent.mkdir(parents=True,exist_ok=True); p.write_text(s)
    print('Backup:',backup,'; changed:',len(changes)); return 0

if __name__=='__main__': raise SystemExit(main())
