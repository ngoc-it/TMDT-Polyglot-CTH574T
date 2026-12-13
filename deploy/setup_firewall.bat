@echo off
chcp 65001 >nul
title Cau hinh Tuong lua - Cum Phan tan E-Commerce

:: Kiem tra quyen Administrator
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo [THONG BAO] Dang yeu cau quyen Administrator...
    powershell -Command "Start-Process cmd -ArgumentList '/k \"\"%~f0\"\"' -Verb RunAs"
    exit /b
)

cls
echo ======================================================================
echo    DANG CAU HINH TUONG LUA CHO CUM PHAN TAN 5 MAY (LAN CLUSTER)       
echo ======================================================================
echo.

echo [1/5] Mo cong 3306 (MySQL SQL)...
netsh advfirewall firewall delete rule name="ECOM_MySQL_3306" >nul 2>&1
netsh advfirewall firewall add rule name="ECOM_MySQL_3306" dir=in action=allow protocol=TCP localport=3306 profile=any >nul
echo       -> [OK] Da mo cong 3306 (TCP)

echo [2/5] Mo cong 33061 (MySQL Group Replication)...
netsh advfirewall firewall delete rule name="ECOM_MySQL_33061" >nul 2>&1
netsh advfirewall firewall add rule name="ECOM_MySQL_33061" dir=in action=allow protocol=TCP localport=33061 profile=any >nul
echo       -> [OK] Da mo cong 33061 (TCP)

echo [3/5] Mo cong 27017 (MongoDB Replica Set)...
netsh advfirewall firewall delete rule name="ECOM_MongoDB_27017" >nul 2>&1
netsh advfirewall firewall add rule name="ECOM_MongoDB_27017" dir=in action=allow protocol=TCP localport=27017 profile=any >nul
echo       -> [OK] Da mo cong 27017 (TCP)

echo [4/5] Mo cong 5000 (Backend Flask Web API)...
netsh advfirewall firewall delete rule name="ECOM_Flask_5000" >nul 2>&1
netsh advfirewall firewall add rule name="ECOM_Flask_5000" dir=in action=allow protocol=TCP localport=5000 profile=any >nul
echo       -> [OK] Da mo cong 5000 (TCP)

echo [5/5] Cho phep Ping ICMP qua mang LAN...
netsh advfirewall firewall delete rule name="ECOM_Allow_Ping_ICMP" >nul 2>&1
netsh advfirewall firewall add rule name="ECOM_Allow_Ping_ICMP" dir=in action=allow protocol=icmpv4 profile=any >nul
echo       -> [OK] Da cho phep Ping (ICMPv4)

echo.
echo ----------------------------------------------------------------------
echo Dia chi IP mang LAN cua may nay:
powershell -NoProfile -Command "Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.InterfaceAlias -notmatch 'Loopback|vEthernet' -and $_.IPAddress -notlike '169.254*' } | ForEach-Object { Write-Host '  -> IP:' $_.IPAddress '(' $_.InterfaceAlias ')' -ForegroundColor Green }"
echo ----------------------------------------------------------------------
echo.
echo ======================================================================
echo    DA MO THANH CONG TOAN BO CAC CONG MANG!
echo ======================================================================
echo.
pause
