@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
set "TARGET=D:\CHATBOT ĐBSCL"
if not "%~1"=="" set "TARGET=%~1"
echo =========================================================
echo CAI LOGIN MEKONG DONG - KHONG CAN PYTHON
echo =========================================================
echo Hay tat chatbot dang chay bang Ctrl+C truoc khi tiep tuc.
echo Thu muc du an: %TARGET%
echo.
if not exist "%TARGET%\app.py" goto wrong_target
if not exist "%TARGET%\user_manager.py" goto wrong_target
if not exist "%~dp0payload\login_view.py" goto missing_payload
if not exist "%~dp0payload\login_view_legacy.py" goto missing_payload
if not exist "%~dp0payload\mekong_login\frontend\index.html" goto missing_payload
set "BACKUP=%TARGET%\SAO_LUU_LOGIN_%RANDOM%_%RANDOM%"
mkdir "%BACKUP%" >nul 2>nul
if errorlevel 1 goto backup_error
if exist "%TARGET%\login_view.py" (
 copy /b /y "%TARGET%\login_view.py" "%BACKUP%\login_view.py" >nul
 if errorlevel 1 goto backup_error
)
if exist "%TARGET%\login_view_legacy.py" (
 copy /b /y "%TARGET%\login_view_legacy.py" "%BACKUP%\login_view_legacy.py" >nul
 if errorlevel 1 goto backup_error
)
if exist "%TARGET%\mekong_login" (
 xcopy "%TARGET%\mekong_login\*" "%BACKUP%\mekong_login\" /e /i /h /y >nul
 if errorlevel 2 goto backup_error
)
copy /b /y "%~dp0KHOI_PHUC_LOGIN_CU.bat" "%BACKUP%\KHOI_PHUC_LOGIN_CU.bat" >nul
if errorlevel 1 goto backup_error
copy /b /y "%~dp0payload\login_view.py" "%TARGET%\login_view.py" >nul
if errorlevel 1 goto rollback
copy /b /y "%~dp0payload\login_view_legacy.py" "%TARGET%\login_view_legacy.py" >nul
if errorlevel 1 goto rollback
xcopy "%~dp0payload\mekong_login\*" "%TARGET%\mekong_login\" /e /i /h /y >nul
if errorlevel 1 goto rollback
fc /b "%~dp0payload\login_view.py" "%TARGET%\login_view.py" >nul
if errorlevel 1 goto rollback
fc /b "%~dp0payload\login_view_legacy.py" "%TARGET%\login_view_legacy.py" >nul
if errorlevel 1 goto rollback
fc /b "%~dp0payload\mekong_login\frontend\index.html" "%TARGET%\mekong_login\frontend\index.html" >nul
if errorlevel 1 goto rollback
echo DA CAI LOGIN DONG THANH CONG.
echo Da kiem tra noi dung file sao chep.
echo Giao dien cu da sao luu tai:
echo %BACKUP%
echo Database va ma chatbot duoc giu nguyen.
echo.
echo Chay lai chay_chatbot.bat trong thu muc du an.
echo Tren trinh duyet nhan Ctrl+F5.
goto done
:rollback
echo Co loi khi chep file. Dang khoi phuc giao dien cu...
if exist "%BACKUP%\login_view.py" copy /b /y "%BACKUP%\login_view.py" "%TARGET%\login_view.py" >nul
if exist "%BACKUP%\login_view_legacy.py" copy /b /y "%BACKUP%\login_view_legacy.py" "%TARGET%\login_view_legacy.py" >nul
if exist "%BACKUP%\mekong_login" xcopy "%BACKUP%\mekong_login\*" "%TARGET%\mekong_login\" /e /i /h /y >nul
echo CHUA CAI THANH CONG. Hay gui anh cua so nay.
echo Ban sao luu: %BACKUP%
goto done
:wrong_target
echo Khong tim thay app.py va user_manager.py trong:
echo %TARGET%
echo Hay gui anh thu muc du an, khong can cai lai Python.
goto done
:missing_payload
echo Hay giai nen TOAN BO ZIP, gom thu muc payload, roi chay lai.
goto done
:backup_error
echo Khong tao duoc ban sao luu. Chua thay doi giao dien.
echo Hay gui anh cua so nay.
:done
echo.
pause
endlocal
