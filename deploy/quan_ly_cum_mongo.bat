@echo off
chcp 65001 >nul
title Quan ly Cum MongoDB Replica Set

cd /d "%~dp0\.."

if not exist ".\.venv\Scripts\python.exe" (
    echo [LOI] Khong tim thay moi truong Python ao .venv tren may nay!
    pause
    exit /b
)

.\.venv\Scripts\python.exe deploy\mongodb\manage_cluster.py
pause
