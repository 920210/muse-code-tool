@echo off
chcp 65001 >nul
cd /d "%~dp0"
where python >nul 2>nul && (start "" /min python relay.py & goto :eof)
if exist "E:\py\python.exe" (start "" /min "E:\py\python.exe" relay.py & goto :eof)
echo ??? python???? Python ??????????
pause
