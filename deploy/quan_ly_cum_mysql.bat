@echo off
chcp 65001 >nul
title Quan ly Cum MySQL Group Replication

cd /d "%~dp0\.."

if not exist ".\.venv\Scripts\python.exe" (
    echo [LOI] Khong tim thay moi truong Python ao .venv!
    pause
    exit /b
)

.\.venv\Scripts\python.exe deploy\mysql\manage_mysql_cluster.py
pause
