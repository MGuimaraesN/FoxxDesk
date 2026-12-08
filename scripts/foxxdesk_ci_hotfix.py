#!/usr/bin/env python3
"""V35.2 hotfix: targeted, idempotent changes to the 1.5.4 CI and MSI sources."""
import re

# Verified upstream releases, pinned to full commits. No moving version tags.
NODE24 = {
    'actions/checkout': ('34e114876b0b11c390a56381ad16ebd13914f8d5','08c6903cd8c0fde910a37f88322edcfb5dd907a8','v5.0.0'),
    'actions/github-script': ('d7906e4ad0b1822421a7e6a35d5ca353c962f410','ed597411d8f924073f98dfc5c65a23a2325f34cd','v8.0.0'),
    'microsoft/setup-msbuild': ('6fb02220983dee41ce7ae257b6f4d8f9bf5ed4ce','30375c66a4eea26614e0d39710365f22f8b0af57','v3.0.0'),
    'softprops/action-gh-release': ('de2c0eb89ae2a093876385947365aca7b0e5f844','efb35369e0ad2afab669f228072c1b0d510eae64','v3.0.3'),
}


def update_actions(s):
    for action,(old,new,version) in NODE24.items():
        s=re.sub(r'(?m)(^\s*(?:- )?uses:\s*'+re.escape(action)+'@)'+old+r'(?:[ \t]+#[^\n]*)?$',lambda m:m[1]+new+' # '+version,s)
    return s


def fix_workflow(s):
    # Change producers AND consumers together, including all unsigned template variants.
    s=s.replace('rustdesk-unsigned-', 'foxxdesk-unsigned-')
    m=re.search(r'(?ms)^  generate-sbom:\n.*?(?=^  [\w-]+:\s*\n|\Z)',s)
    if not m: raise ValueError('Expected generate-sbom job')
    b=m[0].replace('rustdesk.sbom.json','foxxdesk.sbom.json')
    b=re.sub(r'(?m)^    if: .*\n','',b)
    b=b.replace('  generate-sbom:\n','  generate-sbom:\n    if: ${{ inputs.build-mode == \'full\' && inputs.upload-artifact }}\n',1)
    b=b.replace('      contents: write','      contents: read')
    # Preserve the pinned Syft install and inventory generation. Never publish SBOM to a release.
    upload='''      - name: Upload internal SBOM
        uses: actions/upload-artifact@043fb46d1a93c77aae656e7c1c64a875d1fc6a0a # v7.0.1
        with:
          name: foxxdesk-sbom
          path: foxxdesk.sbom.json
          if-no-files-found: error
          retention-days: 30

'''
    if '      - name: Upload internal SBOM\n' not in b:
        p=re.search(r'(?m)^      - name: Publish Release\n',b)
        if not p or 'softprops/action-gh-release@' not in b[p.start():]: raise ValueError('Unknown SBOM publisher layout')
        b=b[:p.start()]+upload
    if 'softprops/action-gh-release@' in b or 'foxxdesk.sbom.json' not in b: raise ValueError('Invalid SBOM migration')
    s=s[:m.start()]+b+s[m.end():]
    # The pinned 2.12.0 action calls actions/cache@v3 internally. Do not activate it.
    s=re.sub(r'(?m)(^        uses: subosito/flutter-action@2783a3f08e1baf891508463f8c6653c258246225[^\n]*\n        with:\n)          cache: [^\n]+\n',r'\1          cache: false # legacy SDK action uses cache v3\n',s)
    return update_actions(s)


def fix_msi_cpp(s):
    # Microsoft documents ShellExecuteW as an INT_PTR comparison, not an int cast.
    s=s.replace('if ((int)hi <= 32)', 'if (reinterpret_cast<INT_PTR>(hi) <= 32)')
    lines=[]
    for line in s.splitlines(keepends=True):
        if '(int)hi' in line:
            if 'WcaLog(' not in line or line.count('(int)hi')!=1: raise ValueError('Unknown ShellExecute logging expression')
            # The corresponding %d is the first numeric format in each observed message.
            line=line.replace('%d','%lld',1).replace('(int)hi','static_cast<long long>(reinterpret_cast<INT_PTR>(hi))')
        lines.append(line)
    s=''.join(lines)
    # RegSetValueExW needs the address of the DWORD, not the DWORD interpreted as an address.
    s=s.replace('reinterpret_cast<const BYTE*>(valueData)', 'reinterpret_cast<const BYTE*>(&valueData)')
    s=s.replace('    // Why RegSetValueExW always return 998?\n    //\n','    // Pass the address of the DWORD to RegSetValueExW.\n')
    # Restrict unsigned index change to the function with the unsigned capacity.
    m=re.search(r'(?ms)^void TryCreateStartServiceByShell\(.*?(?=^void TryStopDeleteServiceByShell\()',s)
    if not m: raise ValueError('Expected service helper layout')
    b=m[0].replace('    int i = 0;\n    int j = 0;', '    size_t i = 0;\n    size_t j = 0;')
    return s[:m.start()]+b+s[m.end():]


def fix_opus(s):
    marker='# FoxxDesk: match the MSVC runtime to the vcpkg triplet.'
    if marker in s: return s
    anchor='vcpkg_cmake_configure(\n'
    if s.count(anchor)!=1: raise ValueError('Unknown Opus configure layout')
    return s.replace(anchor,'''# FoxxDesk: match the MSVC runtime to the vcpkg triplet.
if(VCPKG_TARGET_IS_WINDOWS AND NOT VCPKG_TARGET_IS_MINGW)
    if(VCPKG_CRT_LINKAGE STREQUAL "static")
        list(APPEND ADDITIONAL_OPUS_OPTIONS "-DOPUS_STATIC_RUNTIME=ON")
    else()
        list(APPEND ADDITIONAL_OPUS_OPTIONS "-DOPUS_STATIC_RUNTIME=OFF")
    endif()
endif()

'''+anchor)
