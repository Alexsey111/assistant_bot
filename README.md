# GigaChat & YandexGPT Telegram Bot

🤖 **Мультимодальный Telegram бот с поддержкой российских AI моделей**

Telegram бот, который объединяет возможности двух мощных AI моделей:
- **🧠 GigaChat** - российская AI модель от Сбер
- **☁️ YandexGPT** - AI модель от Яндекс Cloud

## ✨ Возможности

- **🔄 Переключение между моделями** - выбирайте подходящую AI модель для каждой задачи
- **💬 Контекстные диалоги** - бот помнит историю разговора в рамках сессии
- **🎯 Интуитивный интерфейс** - удобная клавиатура для управления ботом
- **🛡️ Надёжная обработка ошибок** - автоматические повторы и восстановление соединения
- **🇷🇺 Поддержка российских сервисов** - работа с сертификатами Минцифры
- **⚡ Асинхронная архитектура** - быстрая обработка запросов

## 🏗️ Архитектура

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Telegram Bot  │────│  MultiModelAuth  │────│   AI Models     │
│                 │    │                  │    │                 │
│ • Интерфейс     │    │ • Управление     │    │ • GigaChat      │
│ • Клавиатура    │    │   сессиями       │    │ • YandexGPT     │
│ • Обработчик    │    │ • Переключение   │    │                 │
│   сообщений     │    │   моделей        │    │                 │
└─────────────────┘    └──────────────────┘    └─────────────────┘
```

## 📋 Требования

- **Python 3.8+**
- **Telegram Bot Token** - получить у [@BotFather](https://t.me/botfather)
- **GigaChat API** - регистрация в [Сбербанк API](https://developers.sberbank.ru/)
- **Yandex Cloud** - аккаунт в [Yandex Cloud](https://cloud.yandex.ru/)

## 🚀 Быстрый старт

### 1. Клонирование репозитория

```bash
git clone <repository-url>
cd <project-directory>
```

### 2. Безопасность и конфиденциальность

⚠️ **ВАЖНО**: Ознакомьтесь с файлом [`SECURITY.md`](SECURITY.md) для понимания того, какие файлы исключены из репозитория и почему это важно для безопасности.

### 3. Настройка переменных окружения

Создайте файл `.env` в корне проекта на основе шаблона:

```bash
# Скопируйте шаблон
cp .env.example .env

# Отредактируйте файл и заполните своими данными
nano .env  # или ваш любимый редактор
```

Шаблон `.env.example` содержит подробные инструкции по получению каждого параметра.

### 4. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 5. Установка сертификатов

```bash
# Linux/Mac
chmod +x install_certs.sh
./install_certs.sh

# Windows
install_certs.bat
```

### 6. Запуск

**Автоматический запуск:**
```bash
chmod +x run.sh
./run.sh
```

**Ручной запуск:**
```bash
python main.py
```

## 📖 Подробная настройка

1. Создайте сервисный аккаунт в Yandex Cloud
2. Скачайте JSON ключ сервисного аккаунта
3. Сохраните его как `authorized_key.json` в корне проекта
4. Получите `folder_id` из настроек облака

### 5. Настройка GigaChat

1. Зарегистрируйтесь в [Сбербанк API](https://developers.sberbank.ru/)
2. Получите `credentials` для GigaChat API
3. При необходимости настройте кастомный CA bundle

### 6. Установка сертификатов

```bash
# Linux/Mac
chmod +x install_certs.sh
./install_certs.sh

# Windows
install_certs.bat
```

### 7. Запуск

**Автоматический запуск:**
```bash
chmod +x run.sh
./run.sh
```

**Ручной запуск:**
```bash
python main.py
```

## 📖 Подробная настройка

### Получение Telegram Bot Token

1. Найдите [@BotFather](https://t.me/botfather) в Telegram
2. Отправьте `/newbot`
3. Следуйте инструкциям для создания бота
4. Скопируйте полученный токен в `.env`

### Настройка GigaChat

1. Перейдите на [портал разработчика Сбербанк](https://developers.sberbank.ru/)
2. Зарегистрируйтесь и войдите в кабинет
3. Создайте приложение для GigaChat API
4. Получите `credentials` (Client ID и Client Secret)
5. Укажите в `.env`: `GIGACHAT_CREDENTIALS=client_id:client_secret`

### Настройка YandexGPT

1. Войдите в [Yandex Cloud Console](https://console.cloud.yandex.ru/)
2. Создайте или выберите папку
3. Перейдите в **Сервисные аккаунты**
4. Создайте новый сервисный аккаунт с ролями:
   - `ai.languageModels.user`
5. Создайте ключ для сервисного аккаунта
6. Скачайте JSON файл ключа как `authorized_key.json`
7. Скопируйте `folder_id` из настроек папки

### Финальная настройка

После получения всех необходимых данных:
1. Заполните файл `.env` своими значениями
2. Установите сертификаты: `./install_certs.sh`
3. Запустите бота: `python main.py`

## 🎮 Использование

После запуска бота:

1. **Начните диалог** - отправьте `/start` или `/help`
2. **Выберите модель** - используйте кнопки:
   - 🧠 **GigaChat** - для сложных задач и программирования
   - ☁️ **YandexGPT** - для быстрых ответов и общения
3. **Общайтесь** - отправляйте сообщения как обычный чат
4. **Сбрасывайте контекст** - используйте кнопку 🔄 для очистки истории

### Примеры запросов

**Для GigaChat:**
```
"Напиши функцию для сортировки массива на Python"
"Объясни принципы ООП простыми словами"
```

**Для YandexGPT:**
```
"Привет! Как дела?"
"Расскажи интересный факт о космосе"
```

## ⚙️ Конфигурация

### Переменные окружения

| Переменная | Описание | Пример |
|------------|----------|---------|
| `TELEGRAM_BOT_TOKEN` | Токен Telegram бота | `123456789:ABCdef...` |
| `GIGACHAT_CREDENTIALS` | Учетные данные GigaChat | `client_id:client_secret` |
| `GIGACHAT_CA_BUNDLE` | Путь к CA сертификатам | `/path/to/cert.pem` |
| `GIGACHAT_MODEL` | Модель GigaChat | `GigaChat` |
| `GIGACHAT_TEMPERATURE` | Температура генерации | `0.7` |
| `GIGACHAT_MAX_TOKENS` | Максимум токенов | `1000` |
| `YANDEX_FOLDER_ID` | ID папки Yandex Cloud | `b1g123456789` |
| `YANDEX_KEY_PATH` | Путь к ключу сервиса | `authorized_key.json` |

### Настройка производительности

Для оптимизации можно настроить:

```env
# Увеличение количества воркеров для обработки
THREAD_POOL_SIZE=4

# Настройка таймаутов
REQUEST_TIMEOUT=30

# Лимиты контекста
MAX_CONTEXT_MESSAGES=10
```

## 🔧 Структура проекта

```
├── main.py                 # Основная логика бота
├── bot_telegram.py         # Альтернативная реализация бота
├── config.py              # Конфигурация и настройки
├── giga_auth.py           # Клиент для GigaChat API
├── yandex_gpt.py          # Клиент для YandexGPT API
├── requirements.txt       # Зависимости Python
├── .env.example           # Шаблон переменных окружения
├── .gitignore             # Исключения для Git
├── SECURITY.md            # Информация о безопасности
├── run.sh                 # Скрипт запуска (Linux/Mac)
├── run.bat                # Скрипт запуска (Windows)
├── install_certs.sh       # Установка сертификатов
├── install_certs.bat      # Установка сертификатов (Windows)
├── README.md              # Документация
│
├── [НЕ В Git] .env        # Переменные окружения (создайте)
├── [НЕ В Git] authorized_key.json  # Ключ Yandex Cloud
├── [НЕ В Git] russian_trusted_root_ca.pem  # Сертификаты
└── [НЕ В Git] __pycache__/        # Кэш Python
```

## 🐛 Устранение неполадок

### Частые ошибки

**1. "❌ Не заданы переменные в .env"**
```bash
# Создайте .env файл на основе шаблона
cp .env.example .env

# Проверьте наличие всех переменных в .env
# Убедитесь, что файл .env находится в корне проекта
```

**2. "GigaChat: ошибка авторизации"**
```bash
# Проверьте правильность GIGACHAT_CREDENTIALS
# Убедитесь, что сертификаты установлены
./install_certs.sh
```

**3. "YandexGPT: ошибка 401 Unauthorized"**
```bash
# Проверьте наличие authorized_key.json
ls -la authorized_key.json

# Если файла нет, скачайте из Yandex Cloud Console:
# 1. Перейдите в Сервисные аккаунты
# 2. Создайте ключ для сервисного аккаунта
# 3. Скачайте JSON файл как authorized_key.json

# Проверьте корректность authorized_key.json
# Убедитесь, что folder_id указан правильно
# Проверьте права сервисного аккаунта
```

**4. "ModuleNotFoundError: No module named 'gigachat'"**
```bash
# Переустановите зависимости
pip install -r requirements.txt --force-reinstall
```

### Логирование

Для включения подробного логирования:

```python
# В main.py измените:
logging.basicConfig(level=logging.DEBUG)
```

Логи сохраняются в консоль и содержат:
- Запросы к AI моделям
- Ошибки авторизации
- Статистику производительности

### Отладка

**Проверка подключения к сервисам:**

```python
# Тест GigaChat
from giga_auth import GigaChatAuth
auth = GigaChatAuth(credentials="your_credentials")
token = auth.get_access_token()
print("✅ GigaChat работает" if token else "❌ GigaChat не работает")

# Тест YandexGPT
from yandex_gpt import YandexGPTClient
client = YandexGPTClient(folder_id="your_folder_id")
response = client.send_message([{"role": "user", "content": "test"}])
print("✅ YandexGPT работает" if response else "❌ YandexGPT не работает")
```

## 🤝 Вклад в развитие

Мы приветствуем вклад в развитие проекта!

1. **Fork** репозитория
2. Создайте **feature branch** (`git checkout -b feature/AmazingFeature`)
3. **Commit** изменения (`git commit -m 'Add some AmazingFeature'`)
4. **Push** в branch (`git push origin feature/AmazingFeature`)
5. Откройте **Pull Request**

### Планы развития

- [ ] Поддержка дополнительных AI моделей
- [ ] Веб-интерфейс для управления ботом
- [ ] Статистика использования
- [ ] Плагины и расширения
- [ ] Docker контейнеризация
- [ ] Метрики и мониторинг

## 📄 Лицензия

Этот проект распространяется под лицензией MIT. См. файл `LICENSE` для подробностей.

## 📞 Поддержка

- **Issues**: [GitHub Issues](https://github.com/your-repo/issues)
- **Discussions**: [GitHub Discussions](https://github.com/your-repo/discussions)
- **Telegram**: [@your_username](https://t.me/your_username)

## 🙏 Благодарности

- **Сбер** - за предоставление GigaChat API
- **Yandex** - за YandexGPT и облачную платформу
- **aiogram** - за отличную библиотеку для Telegram Bot API
- **PyJWT** - за реализацию JWT токенов

---

⭐ **Если проект оказался полезным, поставьте звездочку на GitHub!**