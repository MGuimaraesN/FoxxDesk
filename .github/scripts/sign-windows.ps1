param([Parameter(Mandatory)] [string] $Directory, [switch] $Payload)

$ErrorActionPreference = 'Stop'
# The signing service replaces files in place and may fail halfway through a directory.
$staged = Join-Path $env:RUNNER_TEMP "sign-$Directory"
try {
    if (!$env:SECRET_KEY) { throw 'Missing signing service key' }
    if ($Payload) {
        python -m pip install --only-binary=:all: --require-hashes -r .github/requirements/sign-files.txt
        if ($LASTEXITCODE) { throw 'Cannot install signing dependencies' }
    }
    Copy-Item -LiteralPath $Directory -Destination $staged -Recurse
    $env:BASE_URL = $env:SIGN_BASE_URL
    python res/job.py sign_files $staged
    if ($LASTEXITCODE) { throw 'Signing service failed' }
    Get-ChildItem $staged -Recurse -File |
        Where-Object { $_.FullName -notmatch '(FoxxDesk|RustDesk)PrinterDriver' -and
            ($_.Extension -in '.exe','.msi' -or ($_.Extension -eq '.dll' -and $_.FullName -notmatch 'usbmmidd_v2')) } |
        ForEach-Object {
            $signature = Get-AuthenticodeSignature -LiteralPath $_.FullName
            if ($signature.Status -ne 'Valid') { throw "Invalid signature: $($_.Name) ($($signature.Status))" }
        }
} catch {
    Write-Output "::warning::Signing $Directory failed. Keeping the original files. $_"
    exit 1
}
Copy-Item "$staged/*" -Destination $Directory -Recurse -Force
