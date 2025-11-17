# main.py
import os
import asyncio
import logging
import time
from giga_auth import GigaChatAuth
from config import GIGACHAT_CREDENTIALS, GIGACHAT_CA_BUNDLE
from concurrent.futures import ThreadPoolExecutor
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from dotenv import load_dotenv

# --- Настройка логгера ---
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --- Загрузка .env ---
load_dotenv()

# --- Проверка обязательных переменных ---
REQUIRED_VARS = [
    "TELEGRAM_BOT_TOKEN",
    "GIGACHAT_CREDENTIALS",
    "YANDEX_FOLDER_ID",
    "YANDEX_KEY_PATH"
]
missing = [v for v in REQUIRED_VARS if not os.getenv(v)]
if missing:
    raise RuntimeError(f"❌ Не заданы переменные в .env: {', '.join(missing)}")

# --- Импорты моделей ---
from giga_auth import GigaChatAuth  # ваш исправленный класс
from yandex_gpt import YandexGPTClient  # ваш исправленный класс

# ----------------- MultiModelAuth (встроен в main для простоты) -----------------
class MultiModelAuth:
    def __init__(self, gigachat_credentials: str, yandex_folder_id: str, yandex_key_path: str):
        self.gigachat = GigaChatAuth(credentials=gigachat_credentials)
        self.yandex = YandexGPTClient(
            folder_id=yandex_folder_id,
            service_account_key_path=yandex_key_path,
            model_uri="yandexgpt-lite/latest"
        )
        self.sessions = {}  # user_id → { "gigachat": [...], "yandex": [...] }
        self.user_models = {}  # user_id → "gigachat" | "yandex"

    def get_model(self, user_id: int) -> str:
        return self.user_models.get(user_id, "gigachat")

    def set_model(self, user_id: int, model: str):
        if model in ("gigachat", "yandex"):
            self.user_models[user_id] = model

    def get_session(self, user_id: int, model: str):
        if user_id not in self.sessions:
            self.sessions[user_id] = {"gigachat": [], "yandex": []}
        session = self.sessions[user_id][model]
        if not session:
            session.append({"role": "assistant", "content": "Привет! Чем могу помочь?"})
        return session

    async def send_message(self, user_id: int, text: str, executor) -> str:
        model = self.get_model(user_id)
        session = self.get_session(user_id, model)
        session.append({"role": "user", "content": text})

        # Обрезаем контекст (макс. 8 сообщений + приветствие)
        if len(session) > 9:
            session = [session[0]] + session[-8:]
            self.sessions[user_id][model] = session

        try:
            if model == "gigachat":
                loop = asyncio.get_running_loop()
                # Обновляем токен при необходимости
                if self.gigachat.remaining_seconds() < 10:
                    await loop.run_in_executor(executor, self.gigachat.get_access_token)
                reply = await loop.run_in_executor(executor, self.gigachat.send_message, text)
                self.sessions[user_id]["gigachat"] = self.gigachat.chat_context["messages"]
                return f"🧠 *GigaChat:*\n{reply}"

            elif model == "yandex":
                loop = asyncio.get_running_loop()
                reply = await loop.run_in_executor(executor, self.yandex.send_message, session)
                session.append({"role": "assistant", "content": reply})
                return f"☁️ *YandexGPT:*\n{reply}"

        except Exception as e:
            logger.exception("Ошибка в MultiModelAuth")
            return f"❌ Ошибка: {e}"

    def reset_session(self, user_id: int):
        model = self.get_model(user_id)
        self.sessions[user_id][model] = []

# ----------------- Инициализация -----------------
TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
GIGACHAT_CREDENTIALS = os.getenv("GIGACHAT_CREDENTIALS")
YANDEX_FOLDER_ID = os.getenv("YANDEX_FOLDER_ID")
YANDEX_KEY_PATH = os.getenv("YANDEX_KEY_PATH")

# Создаём мульти-модельный клиент
auth = MultiModelAuth(
    gigachat_credentials=GIGACHAT_CREDENTIALS,
    yandex_folder_id=YANDEX_FOLDER_ID,
    yandex_key_path=YANDEX_KEY_PATH
)
executor = ThreadPoolExecutor(max_workers=4)

# Telegram
bot = Bot(token=TELEGRAM_TOKEN)
dp = Dispatcher()

# Клавиатура
def get_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="🧠 GigaChat"),
                KeyboardButton(text="☁️ YandexGPT"),
                KeyboardButton(text="🔄 Сброс")
            ]
        ],
        resize_keyboard=True,
        one_time_keyboard=False
    )

# ----------------- Обработчики -----------------
@dp.message(Command(commands=["start", "help"]))
async def cmd_start(message: types.Message):
    await message.answer(
        "👋 Привет! Я ассистент с поддержкой *GigaChat* и *YandexGPT*.\n"
        "Выберите модель ниже 👇",
        reply_markup=get_keyboard(),
        parse_mode="Markdown"
    )

@dp.message(lambda m: m.text == "🧠 GigaChat")
async def set_gigachat(message: types.Message):
    auth.set_model(message.from_user.id, "gigachat")
    await message.answer("✅ Выбран: *GigaChat*", parse_mode="Markdown", reply_markup=get_keyboard())

@dp.message(lambda m: m.text == "☁️ YandexGPT")
async def set_yandex(message: types.Message):
    auth.set_model(message.from_user.id, "yandex")
    await message.answer("✅ Выбран: *YandexGPT*", parse_mode="Markdown", reply_markup=get_keyboard())

@dp.message(lambda m: m.text == "🔄 Сброс")
async def reset_context(message: types.Message):
    auth.reset_session(message.from_user.id)
    await message.answer("🧹 Контекст сброшен. Чем могу помочь?", reply_markup=get_keyboard())

@dp.message()
async def handle_message(message: types.Message):
    if not message.text or message.text.startswith("/"):
        return

    user_text = message.text.strip()
    await message.reply("Думаю... ⏳")

    try:
        response = await auth.send_message(message.from_user.id, user_text, executor)
        await message.reply(response, parse_mode="Markdown")
    except Exception as e:
        logger.exception("Ошибка обработки сообщения")
        await message.reply("❌ Произошла ошибка. Попробуйте позже.")

# ----------------- Запуск -----------------
async def main():
    logger.info("🚀 Бот запущен. Нажмите Ctrl+C для остановки.")
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("🛑 Бот остановлен.")



