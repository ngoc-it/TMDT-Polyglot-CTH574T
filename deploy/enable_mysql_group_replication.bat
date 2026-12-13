@echo off
chcp 65001 >nul
title Cau hinh MySQL Group Replication (2 - 5 May LAN)

:: Kiem tra quyen Administrator
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo [THONG BAO] Dang yeu cau quyen Administrator...
    powershell -Command "Start-Process cmd -ArgumentList '/k \"\"%~f0\"\"' -Verb RunAs"
    exit /b
)

cls
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0mysql\configure_mysql_node.ps1"

echo.
pause
