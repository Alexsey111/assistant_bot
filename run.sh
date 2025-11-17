#!/bin/bash

echo "========================================"
echo "  GigaChat Assistant Bot Launcher"
echo "========================================"
echo

# Проверяем наличие Python
if ! command -v python3 &> /dev/null; then
    if ! command -v python &> /dev/null; then
        echo "Ошибка: Python не найден!"
        echo "Установите Python с https://python.org"
        exit 1
    else
        PYTHON_CMD="python"
    fi
else
    PYTHON_CMD="python3"
fi

echo "Установка зависимостей..."
$PYTHON_CMD -m pip install -r requirements.txt

echo
echo "Установка сертификатов Минцифры..."
chmod +x install_certs.sh
./install_certs.sh

echo
echo "Запуск GigaChat бота..."
echo

$PYTHON_CMD main.py