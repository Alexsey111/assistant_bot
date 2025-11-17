#config.py

import os
from dotenv import load_dotenv

# Загружаем переменные из .env файла
load_dotenv()

# API настройки
GIGACHAT_API_URL = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
GIGACHAT_API_SCOPE = "GIGACHAT_API_PERS"

# Заголовки для запроса
RQ_UID = "9a2a49b1-ba09-4e41-b611-3ea977a5c6d0"

# Время жизни токена в секундах (30 минут)
TOKEN_LIFETIME = 30 * 60  # 1800 секунд

# URL для запросов к GigaChat API
GIGACHAT_API_ENDPOINT = "https://gigachat.devices.sberbank.ru/api/v1/chat/completions"

# Настройки из .env файла
GIGACHAT_CREDENTIALS = os.getenv('GIGACHAT_CREDENTIALS', '')
GIGACHAT_CA_BUNDLE = os.getenv('GIGACHAT_CA_BUNDLE', '')
GIGACHAT_MODEL = os.getenv('GIGACHAT_MODEL', 'GigaChat')
GIGACHAT_TEMPERATURE = float(os.getenv('GIGACHAT_TEMPERATURE', '0.7'))
GIGACHAT_MAX_TOKENS = int(os.getenv('GIGACHAT_MAX_TOKENS', '1000'))