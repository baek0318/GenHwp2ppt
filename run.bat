@echo off
REM 설교 PPT 변환기 실행 스크립트 (Windows)

echo 설교 PPT 변환기를 시작합니다...

REM 가상환경이 있으면 활성화
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

REM Python 실행
python main.py %*

pause
