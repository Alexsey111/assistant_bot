@echo off
echo ========================================
echo   GigaChat Assistant Bot Launcher
echo ========================================
echo.

REM Проверяем наличие Python
python --version >nul 2>&1
if errorlevel 1 (
    echo Ошибка: Python не найден!
    echo Установите Python с https://python.org
    pause
    exit /b 1
)

echo Установка зависимостей...
pip install -r requirements.txt

echo.
echo Установка сертификатов Минцифры...
call install_certs.bat

echo.
echo Запуск GigaChat бота...
echo.

python main.py

pause