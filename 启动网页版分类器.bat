@echo off
chcp 936 >nul
cd /d "%~dp0"
title Classifier Web Server
echo ==================================================
echo   Starting Classifier Web Server...
echo   Browser will open automatically.
echo   Keep this window open; close it to stop.
echo ==================================================
"C:\Users\30214\AppData\Local\Programs\Python\Python312\python.exe" scripts\web_app.py
echo.
echo Server stopped.
pause
