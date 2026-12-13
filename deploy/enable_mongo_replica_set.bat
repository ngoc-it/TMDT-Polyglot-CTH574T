@echo off
chcp 65001 >nul
title Bat che do MongoDB Replica Set (rs0)

:: Kiem tra quyen Administrator
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo [THONG BAO] Dang yeu cau quyen Administrator...
    powershell -Command "Start-Process cmd -ArgumentList '/k \"\"%~f0\"\"' -Verb RunAs"
    exit /b
)

cls
echo ======================================================================
echo    TU DONG CAU HINH MONGODB REPLICA SET (rs0) CHO MAY NAY
echo ======================================================================
echo.

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0mongodb\configure_mongod.ps1"

echo.
echo ======================================================================
echo    HOAN TAT! MONGODB DA DUOC CAU HINH REPLICA SET (rs0)
echo ======================================================================
echo.
pause
