@echo off
chcp 65001 >nul
cd /d "%~dp0.."
if exist "%~dp0login_view.py" copy /b /y "%~dp0login_view.py" "login_view.py"
if exist "%~dp0login_view_legacy.py" copy /b /y "%~dp0login_view_legacy.py" "login_view_legacy.py"
if exist "%~dp0mekong_login" xcopy "%~dp0mekong_login\*" "mekong_login\" /e /i /h /y
echo Da chep lai giao dien cu. Hay chay lai chatbot va nhan Ctrl+F5.
pause
