@echo off
chcp 65001 >nul
title IBookStore Polyglot - He thong TMDT Phan tan (MySQL + MongoDB)

cd /d "%~dp0\IBookStore\BookStore"

echo ======================================================================
echo    KHOI DONG IBOOKSTORE POLYGLOT (ASP.NET CORE 8 + MYSQL + MONGODB)
echo ======================================================================
echo  - Truy cap may nay:   http://localhost:5000
echo  - Truy cap ZeroTier:  http://10.179.137.150:5000
echo  - API Health:         http://localhost:5000/api/health
echo  - API Dashboard:      http://localhost:5000/api/admin/dashboard
echo  - Tai khoan Admin:    admin / 123
echo  - Tai khoan User:     nguyenvana / 123
echo ======================================================================
echo.

:: Tu dong tat tien trinh BookStore cu neu dang chay ngam (tranh loi file locked)
taskkill /F /IM BookStore.exe >nul 2>&1

"C:\Program Files\dotnet\dotnet.exe" run --no-launch-profile
pause
