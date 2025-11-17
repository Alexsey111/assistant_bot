@echo off
echo ========================================
echo   Установка сертификатов Минцифры
echo ========================================
echo.

REM Получаем путь к сертификатам Python
for /f "tokens=*" %%i in ('python -m certifi') do set CERT_PATH=%%i

if "%CERT_PATH%"=="" (
    echo ❌ Ошибка: Не удалось определить путь к сертификатам
    pause
    exit /b 1
)

echo 📁 Путь к сертификатам: %CERT_PATH%

REM Скачиваем сертификат Минцифры
echo ⬇️  Скачиваю сертификат Минцифры...
curl -k "https://gu-st.ru/content/lending/russian_trusted_root_ca_pem.crt" -w "\n" >> "%CERT_PATH%"

if %errorlevel% equ 0 (
    echo ✅ Сертификат успешно установлен!
    echo 📋 Сертификаты обновлены в: %CERT_PATH%
) else (
    echo ❌ Ошибка при установке сертификата
    pause
    exit /b 1
)

echo.
echo 🎉 Установка завершена! Теперь можно использовать GigaChat.
pause