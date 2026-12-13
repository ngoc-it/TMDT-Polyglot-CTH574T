# ==============================================================================
# SCRIPT CAP NHAT CAU HINH MONGOD.CFG BAT REPLICA SET (rs0)
# ==============================================================================

$cfgPaths = @(
    "C:\Program Files\MongoDB\Server\9.0\bin\mongod.cfg",
    "C:\Program Files\MongoDB\Server\8.0\bin\mongod.cfg",
    "C:\Program Files\MongoDB\Server\7.0\bin\mongod.cfg"
)

$targetPath = $null
foreach ($p in $cfgPaths) {
    if (Test-Path $p) {
        $targetPath = $p
        break
    }
}

if (-not $targetPath) {
    Write-Host "[LOI] Khong tim thay file mongod.cfg!" -ForegroundColor Red
    exit 1
}

Write-Host "[1] Tim thay file cau hinh: $targetPath" -ForegroundColor Cyan

# Sao luu file truoc khi sua
if (-not (Test-Path "$targetPath.bak")) {
    Copy-Item $targetPath "$targetPath.bak"
    Write-Host "[2] Da tao file sao luu: $targetPath.bak" -ForegroundColor Green
}

# Doc noi dung
$content = Get-Content -Path $targetPath -Raw

# 1. Mo rong bindIp thanh 0.0.0.0
$content = $content -replace 'bindIp:\s*127\.0\.0\.1', 'bindIp: 0.0.0.0'

# 2. Bat replSetName: rs0
if ($content -notmatch 'replSetName:\s*rs0') {
    if ($content -match '#replication:') {
        $content = $content -replace '#replication:', "replication:`r`n  replSetName: rs0"
    } else {
        $content += "`r`nreplication:`r`n  replSetName: rs0`r`n"
    }
}

# Ghi lai file UTF-8 khong BOM (tranh loi YAML parser cua MongoDB)
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText($targetPath, $content, $utf8NoBom)

Write-Host "[3] Da cap nhat mongod.cfg: bindIp = 0.0.0.0 va replSetName = rs0" -ForegroundColor Green

# Khoi dong lai dich vu
Write-Host "[4] Dang khoi dong lai dich vu MongoDB..." -ForegroundColor Yellow
Restart-Service -Name MongoDB -Force
Write-Host "[5] Dich vu MongoDB da duoc khoi dong lai thanh cong!" -ForegroundColor Green
