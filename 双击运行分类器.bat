@echo off
chcp 936 >nul
cd /d "%~dp0"
echo 正在启动网页版分类器...
"C:\Users\30214\AppData\Local\Programs\Python\Python312\python.exe" scripts\web_app.py
pause
