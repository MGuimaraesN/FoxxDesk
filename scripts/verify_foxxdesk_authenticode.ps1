[CmdletBinding()]
param(
    [Parameter(Mandatory)] [string] $Packages,
    [Parameter(Mandatory)] [ValidatePattern('^[0-9]+\.[0-9]+\.[0-9]+$')] [string] $Version,
    [string] $Report = 'authenticode.json',
    [switch] $MsiOnly,
    [switch] $Unsigned,
    # Accept any non-empty part of the expected set, for per-package publication.
    [switch] $Subset
)

$ErrorActionPreference = 'Stop'

$expected = @("foxxdesk-$Version-aarch64.msi", "foxxdesk-$Version-x86_64.msi")
if (!$MsiOnly) {
    $expected += "foxxdesk-$Version-aarch64.exe", "foxxdesk-$Version-x86_64.exe", "foxxdesk-$Version-x86-sciter.exe"
}
$files = @(Get-ChildItem -LiteralPath $Packages -Recurse -File -Force)
if ($Subset -and $files.Count -gt 0) {
    $expected = @($expected | Where-Object { $_ -cin @($files.Name) })
}
if ($files.Count -ne $expected.Count -or
    (Compare-Object -ReferenceObject $expected -DifferenceObject @($files.Name) -CaseSensitive) -or
    ($files | Where-Object { $_.Attributes -band [IO.FileAttributes]::ReparsePoint })) {
    throw 'The package directory differs from the expected Windows package set'
}

if ($Unsigned) {
    foreach ($file in $files) {
        $signature = Get-AuthenticodeSignature -LiteralPath $file.FullName
        if ($signature.Status -ne 'NotSigned') {
            throw "Expected an unsigned input: $($file.Name) ($($signature.Status))"
        }
    }
    return
}

if ($env:FOX_SIGNER_SHA256 -notmatch '^[0-9A-Fa-f]{64}$') {
    throw 'Set FOXXDESK_WINDOWS_CERT_SHA256 to the approved distribution certificate hash'
}
$sdk = Join-Path ${env:ProgramFiles(x86)} 'Windows Kits/10/bin'
$signtool = Get-ChildItem -Path "$sdk/10.*/x64/signtool.exe" -File |
    Sort-Object { [version] $_.Directory.Parent.Name } -Descending |
    Select-Object -First 1
if (!$signtool) {
    throw 'SignTool from the Windows SDK is required'
}

$records = foreach ($file in $files | Sort-Object Name) {
    $signature = Get-AuthenticodeSignature -LiteralPath $file.FullName
    if ($signature.Status -ne 'Valid' -or $signature.SignatureType -ne 'Authenticode' -or
        !$signature.SignerCertificate -or !$signature.TimeStamperCertificate) {
        throw "Valid, timestamped Authenticode signature required: $($file.Name) ($($signature.Status))"
    }
    if ($signature.SignerCertificate.Subject -eq $signature.SignerCertificate.Issuer) {
        throw "A distribution certificate needs a trusted issuer: $($file.Name)"
    }
    $certificateHash = $signature.SignerCertificate.GetCertHashString([System.Security.Cryptography.HashAlgorithmName]::SHA256)
    if ($certificateHash -ne $env:FOX_SIGNER_SHA256) {
        throw "Unexpected signing certificate: $($file.Name)"
    }
    if ($MsiOnly -and
        $signature.SignerCertificate.GetNameInfo([System.Security.Cryptography.X509Certificates.X509NameType]::SimpleName, $false) -cne 'SignPath Foundation') {
        throw "Expected a SignPath Foundation certificate: $($file.Name)"
    }

    & $signtool.FullName verify /pa /all /tw /v $file.FullName | Out-Host
    if ($LASTEXITCODE -ne 0) {
        throw "SignTool failed for $($file.Name) with exit code $LASTEXITCODE"
    }

    [ordered] @{
        name = $file.Name
        sha256 = (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
        status = 'Valid'
        signer = $signature.SignerCertificate.Subject
        certificate_sha256 = $certificateHash.ToLowerInvariant()
        timestamp_authority = $signature.TimeStamperCertificate.Subject
    }
}
[ordered] @{
    repository = $env:GITHUB_REPOSITORY
    commit = $env:GITHUB_SHA
    run_id = $env:GITHUB_RUN_ID
    run_attempt = $env:GITHUB_RUN_ATTEMPT
    signing_request_id = $env:FOX_SIGNING_REQUEST_ID
    version = $Version
    files = @($records)
} | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $Report -Encoding utf8NoBOM
