@echo off
chcp 65001 > nul
echo =====================================================
echo   종가 베팅 모니터링 웹 서버
echo =====================================================
echo.

cd /d "%~dp0"

:: Python 확인
python --version > nul 2>&1
if errorlevel 1 (
    echo [오류] Python을 찾을 수 없습니다.
    pause
    exit /b 1
)

:: uvicorn 확인
python -c "import uvicorn" > nul 2>&1
if errorlevel 1 (
    echo [설치] uvicorn 설치 중...
    pip install "uvicorn[standard]" fastapi python-multipart
    echo.
)

:: 웹 서버 실행
echo  서버 시작: http://localhost:8000
echo  종료: Ctrl+C
echo.
python run_web.py %*

pause
