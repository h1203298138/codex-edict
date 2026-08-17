$ErrorActionPreference = 'Stop'

function Assert-True {
    param([bool]$Condition, [string]$Message)
    if (-not $Condition) { throw $Message }
}

$root = 'E:\my_workspace\codex-edict'
$installer = Join-Path $root 'install.ps1'
$tempRoot = Join-Path ([IO.Path]::GetTempPath()) ('edict-install-' + [guid]::NewGuid().ToString('N'))
$normalRoot = Join-Path ([IO.Path]::GetTempPath()) ('edict-install-normal-' + [guid]::NewGuid().ToString('N'))

try {
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $installer -SourceRoot $root -DestinationRoot $tempRoot
    Assert-True ($LASTEXITCODE -eq 0) 'installer should succeed in a clean destination'
    $linkedPath = Join-Path $tempRoot 'sansheng-liubu'
    $linkedItem = Get-Item -LiteralPath $linkedPath
    Assert-True (($linkedItem.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) 'installer must create a junction'

    New-Item -ItemType Directory -Path (Join-Path $normalRoot 'sansheng-liubu') -Force | Out-Null
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $installer -SourceRoot $root -DestinationRoot $normalRoot
    Assert-True ($LASTEXITCODE -ne 0) 'installer must refuse a real destination directory'

    $installerText = Get-Content -LiteralPath $installer -Raw -Encoding UTF8
    foreach ($forbidden in @('openclaw', 'npm', 'pip', 'redis', 'mysql', 'Invoke-WebRequest', 'Start-Process')) {
        Assert-True (-not $installerText.Contains($forbidden)) "installer contains forbidden dependency behavior: $forbidden"
    }
    Write-Output 'INSTALLER_TEST=PASS'
}
finally {
    if (Test-Path -LiteralPath $tempRoot) { Remove-Item -LiteralPath $tempRoot -Recurse -Force }
    if (Test-Path -LiteralPath $normalRoot) { Remove-Item -LiteralPath $normalRoot -Recurse -Force }
}


