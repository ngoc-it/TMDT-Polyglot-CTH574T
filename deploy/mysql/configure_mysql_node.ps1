# ==============================================================================
# SCRIPT CAU HINH MYSQL GROUP REPLICATION DONG (HO TRO 2 DEN 5 MAY LAN)
# Mon hoc: Co so du lieu nang cao (CTH574T) - Cao hoc K33
# ==============================================================================

$iniPath = "C:\ProgramData\MySQL\MySQL Server 8.0\my.ini"

if (-not (Test-Path $iniPath)) {
    Write-Host "[LOI] Khong tim thay file my.ini tai: $iniPath" -ForegroundColor Red
    Write-Host "Vui long dam bao da cai dat MySQL Server 8.0 tren may nay." -ForegroundColor Yellow
    exit 1
}

# 1. Tu dong phat hien IP (uu tien IP ZeroTier truoc, sau do moi den Wi-Fi/LAN)
$allIps = Get-NetIPAddress -AddressFamily IPv4 |
    Where-Object { $_.InterfaceAlias -notmatch "Loopback|vEthernet" -and $_.IPAddress -notlike "169.254*" }

$ztIp = ($allIps | Where-Object { $_.InterfaceAlias -match "ZeroTier" } | Select-Object -First 1 -ExpandProperty IPAddress)
$lanIp = ($allIps | Select-Object -First 1 -ExpandProperty IPAddress)
$detectedIp = if ($ztIp) { $ztIp } elseif ($lanIp) { $lanIp } else { "127.0.0.1" }

Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host "   CAU HINH MYSQL GROUP REPLICATION (LINH HOAT 2 - 5 MAY LAN)" -ForegroundColor Cyan
Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host "File cau hinh: $iniPath"
Write-Host "Cac IP hien co tren may nay:" -ForegroundColor Yellow
foreach ($item in $allIps) {
    Write-Host "  - $($item.IPAddress) ($($item.InterfaceAlias))"
}
Write-Host "IP mac dinh duoc chon (uu tien ZeroTier): $detectedIp" -ForegroundColor Green
Write-Host ""

# 2. Nhap thong tin Node
$nodeNumInput = Read-Host "Nhap so thu tu Node cua may nay (1 = Primary, 2..5 = Secondary) [Mac dinh: 1]"
if ([string]::IsNullOrWhiteSpace($nodeNumInput)) { $nodeNum = 1 } else { $nodeNum = [int]$nodeNumInput }

if ($nodeNum -lt 1 -or $nodeNum -gt 9) {
    Write-Host "[LOI] So thu tu Node phai tu 1 den 9." -ForegroundColor Red
    exit 1
}

$localIpInput = Read-Host "Nhap IP LAN cua may nay [Mac dinh: $detectedIp]"
if ([string]::IsNullOrWhiteSpace($localIpInput)) { $localIp = $detectedIp } else { $localIp = $localIpInput.Trim() }
if ($localIp -match ",") {
    Write-Host "[LOI] O nay CHI nhap 1 IP duy nhat cua may nay (vi du: $detectedIp), KHONG dan danh sach nhieu IP!" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "Nhap danh sach IP cua TAT CA cac may MySQL trong cum (cach nhau boi dau phay)." -ForegroundColor Yellow
Write-Host "Vi du cum 3 may ZeroTier: 10.179.137.150,10.179.137.151,10.179.137.152" -ForegroundColor Gray
$seedsRaw = Read-Host "Danh sach IP cac may MySQL [Mac dinh: $localIp]"
if ([string]::IsNullOrWhiteSpace($seedsRaw)) { $seedsRaw = $localIp }

# Chuan hoa danh sach group_seeds (tu dong gan :33061 neu chua co port)
$seedItems = @()
foreach ($raw in $seedsRaw.Split(",")) {
    $item = $raw.Trim()
    if (-not [string]::IsNullOrWhiteSpace($item)) {
        if ($item -notmatch ":\d+$") {
            $item = "${item}:33061"
        }
        $seedItems += $item
    }
}
$groupSeeds = ($seedItems -join ",")

# Tinh trong so bau chon Primary (Node 1 cao nhat)
switch ($nodeNum) {
    1 { $memberWeight = 100 }
    2 { $memberWeight = 80 }
    3 { $memberWeight = 60 }
    default { $memberWeight = 50 }
}

Write-Host ""
Write-Host "----------------------------------------------------------------------" -ForegroundColor Cyan
Write-Host "Thong so se ap dung cho may nay:" -ForegroundColor Cyan
Write-Host "  - server_id         : $nodeNum"
Write-Host "  - local_address     : ${localIp}:33061"
Write-Host "  - group_seeds       : $groupSeeds"
Write-Host "  - member_weight     : $memberWeight"
Write-Host "----------------------------------------------------------------------" -ForegroundColor Cyan
$confirm = Read-Host "Xac nhan ghi vao my.ini va khoi dong lai MySQL80? (Y/n)"
if ($confirm -eq "n" -or $confirm -eq "N") {
    Write-Host "[HUY] Khong co thay doi nao duoc ghi." -ForegroundColor Yellow
    exit 0
}

# 3. Sao luu my.ini goc
if (-not (Test-Path "$iniPath.bak")) {
    Copy-Item $iniPath "$iniPath.bak"
    Write-Host "[1/3] Da tao file sao luu goc: $iniPath.bak" -ForegroundColor Green
}

$content = Get-Content -Path $iniPath -Raw

# Cap nhat server-id co san trong my.ini (neu co)
if ($content -match '(?m)^\s*server[-_]id\s*=\s*\d+') {
    $content = [regex]::Replace($content, '(?m)^\s*server[-_]id\s*=\s*\d+', "server-id=$nodeNum")
}

# Go bo block cau hinh TMDT cu (neu da chay truoc do) de dam bao idempotent
$markerStart = "# >>> TMDT GROUP REPLICATION START >>>"
$markerEnd   = "# <<< TMDT GROUP REPLICATION END <<<"
$patternBlock = "(?s)\r?\n?$([regex]::Escape($markerStart)).*?$([regex]::Escape($markerEnd))\r?\n?"
$content = [regex]::Replace($content, $patternBlock, "")

# Go bo block cu theo dinh dang phien ban truoc (neu co)
$legacyPattern = "(?s)\r?\n?# =+\r?\n# TMDT GROUP REPLICATION CONFIG.*?(?=\z)"
$content = [regex]::Replace($content, $legacyPattern, "")

$grConfig = @"

$markerStart
bind-address = 0.0.0.0
report_host = "${localIp}"
binlog_format = ROW
gtid_mode = ON
enforce_gtid_consistency = ON
log_bin = binlog
log_replica_updates = ON
binlog_checksum = NONE
master_info_repository = TABLE
relay_log_info_repository = TABLE
transaction_write_set_extraction = XXHASH64
plugin_load_add = 'group_replication.dll'
loose-group_replication_group_name = "c1e13306-9999-4000-8000-000000000001"
loose-group_replication_start_on_boot = OFF
loose-group_replication_bootstrap_group = OFF
loose-group_replication_single_primary_mode = ON
loose-group_replication_enforce_update_everywhere_checks = OFF
loose-group_replication_local_address = "${localIp}:33061"
loose-group_replication_group_seeds = "$groupSeeds"
loose-group_replication_ip_allowlist = "10.0.0.0/8,172.16.0.0/12,192.168.0.0/16,127.0.0.1/8"
loose-group_replication_member_weight = $memberWeight
$markerEnd
"@

$content = $content.TrimEnd() + "`r`n" + $grConfig

# Ghi file UTF-8 khong BOM (tranh loi MySQL doc BOM o dau file my.ini)
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText($iniPath, $content, $utf8NoBom)
Write-Host "[2/3] Da cap nhat file my.ini thanh cong!" -ForegroundColor Green

# 4. Khoi dong lai dich vu MySQL80
Write-Host "[3/4] Dang khoi dong lai dich vu MySQL80..." -ForegroundColor Yellow
try {
    Restart-Service -Name MySQL80 -Force -ErrorAction Stop
    Write-Host "[OK] Dich vu MySQL80 da khoi dong lai thanh cong!" -ForegroundColor Green
} catch {
    Write-Host "[LOI] Khong the khoi dong lai dich vu MySQL80: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "Hay kiem tra log loi tai: C:\ProgramData\MySQL\MySQL Server 8.0\Data\*.err" -ForegroundColor Yellow
    exit 1
}

# 5. Cap quyen ket noi tu xa cho root@'%' va repl@'%' de PC1 quan tri & dong bo duoc
$mysqlExe = "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe"
if (Test-Path $mysqlExe) {
    Write-Host "[4/4] Dang cap quyen truy cap mang LAN/ZeroTier cho root@'%' va repl@'%'..." -ForegroundColor Yellow
    $sql = @"
SET SQL_LOG_BIN=0;
CREATE USER IF NOT EXISTS 'root'@'%' IDENTIFIED BY 'Abc@123456';
GRANT ALL PRIVILEGES ON *.* TO 'root'@'%' WITH GRANT OPTION;
CREATE USER IF NOT EXISTS 'repl'@'%' IDENTIFIED BY 'Abc@123456';
GRANT REPLICATION SLAVE, BACKUP_ADMIN, CLONE_ADMIN, SYSTEM_VARIABLES_ADMIN ON *.* TO 'repl'@'%';
FLUSH PRIVILEGES;
SET SQL_LOG_BIN=1;
"@
    $sql | & $mysqlExe -u root -p"Abc@123456" 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[OK] Da cap quyen ket noi tu xa cho root@'%' va repl@'%' thanh cong!" -ForegroundColor Green
    } else {
        Write-Host "[CANH BAO] Khong tu dong cap quyen duoc (co the mat khau root khac 'Abc@123456'). Hay chay init_replication_user.sql thu cong." -ForegroundColor Yellow
    }
}
