param(
    [string]$SourceRoot = (Split-Path -Parent $MyInvocation.MyCommand.Path),
    [string]$DestinationRoot = ''
)

$ErrorActionPreference = 'Stop'

$sourcePath = Join-Path $SourceRoot 'skills\sansheng-liubu'
if (-not (Test-Path -LiteralPath $sourcePath -PathType Container)) {
    throw "Skill source directory not found: $sourcePath"
}

if ([string]::IsNullOrWhiteSpace($DestinationRoot)) {
    $codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE '.codex' }
    $DestinationRoot = Join-Path $codexHome 'skills'
}

New-Item -ItemType Directory -Path $DestinationRoot -Force | Out-Null
$destinationPath = Join-Path $DestinationRoot 'sansheng-liubu'

if (Test-Path -LiteralPath $destinationPath) {
    $existing = Get-Item -LiteralPath $destinationPath -Force
    if (($existing.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
        Write-Output "Skill link already exists: $destinationPath"
        exit 0
    }
    throw "Refusing to overwrite an existing real directory or file: $destinationPath"
}

Write-Output "Source: $sourcePath"
Write-Output "Destination: $destinationPath"
New-Item -ItemType Junction -Path $destinationPath -Target $sourcePath | Out-Null
Write-Output "Skill link created: $destinationPath"

