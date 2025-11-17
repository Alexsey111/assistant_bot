#!/bin/bash
# Скрипт установки сертификатов Минцифры для GigaChat

echo "========================================"
echo "  Установка сертификатов Минцифры"
echo "========================================"
echo

# Получаем путь к сертификатам Python
CERT_PATH=$(python -m certifi)

if [ -z "$CERT_PATH" ]; then
    echo "❌ Ошибка: Не удалось определить путь к сертификатам"
    exit 1
fi

echo "📁 Путь к сертификатам: $CERT_PATH"

# Скачиваем сертификат Минцифры
echo "⬇️  Скачиваю сертификат Минцифры..."
curl -k "https://gu-st.ru/content/lending/russian_trusted_root_ca_pem.crt" -w "\n" >> "$CERT_PATH"

if [ $? -eq 0 ]; then
    echo "✅ Сертификат успешно установлен!"
    echo "📋 Сертификаты обновлены в: $CERT_PATH"
else
    echo "❌ Ошибка при установке сертификата"
    exit 1
fi

echo
echo "🎉 Установка завершена! Теперь можно использовать GigaChat."