@echo off
REM Chay web phan khuc khach hang RFM - bam dup tep nay.
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8

where python >nul 2>nul
if errorlevel 1 (
  echo Khong tim thay Python. Cai Python 3.12+ tu python.org roi chay lai.
  pause
  exit /b 1
)

if not exist app.db (
  echo Chua co du lieu. Nap hai ky mau cho buoi demo...
  python tools\seed_demo.py
)

echo.
echo   U^&I Logistics - Phan khuc khach hang RFM
echo   Dia chi: http://127.0.0.1:8000
echo   Dung may chu: nhan Ctrl + C
echo.

REM Mo trinh duyet sau 4 giay, khi may chu da san sang
start "" /min powershell -WindowStyle Hidden -Command "Start-Sleep 4; Start-Process 'http://127.0.0.1:8000'"

python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
pause
