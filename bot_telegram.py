# bot_telegram.py
import os
import asyncio
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from dotenv import load_dotenv

# ------------------- Настройка -------------------
load_dotenv()
TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
GIGACHAT_CREDENTIALS = os.getenv("GIGACHAT_CREDENTIALS")
YANDEX_FOLDER_ID = os.getenv("YANDEX_FOLDER_ID")
YANDEX_KEY_PATH = os.getenv("YANDEX_KEY_PATH")

# Проверка обязательных переменных
required = ["TELEGRAM_BOT_TOKEN", "GIGACHAT_CREDENTIALS", "YANDEX_FOLDER_ID", "YANDEX_KEY_PATH"]
missing = [v for v in required if not os.getenv(v)]
if missing:
    print(f"❌ Не заданы переменные в .env: {', '.join(missing)}")
    exit(1)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

bot = Bot(token=TELEGRAM_TOKEN)
dp = Dispatcher()
executor = ThreadPoolExecutor(max_workers=4)

# ------------------- Импорты моделей -------------------
from giga_auth import GigaChatAuth  # ваш текущий класс
from yandex_gpt import YandexGPTClient  # ваш исправленный класс

# ------------------- MultiModelAuth (встроен для простоты) -------------------
class MultiModelAuth:
    def __init__(self, gigachat_credentials: str, yandex_folder_id: str, yandex_key_path: str):
        self.giga = GigaChatAuth(gigachat_credentials)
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

    def send_message_sync(self, user_id: int, text: str) -> str:
        """Синхронная отправка — для ThreadPoolExecutor"""
        model = self.get_model(user_id)
        session = self.get_session(user_id, model)
        session.append({"role": "user", "content": text})

        # Обрезаем контекст
        if len(session) > 9:
            session = [session[0]] + session[-8:]
            self.sessions[user_id][model] = session

        try:
            if model == "gigachat":
                # Обновляем токен при необходимости
                if self.giga.remaining_seconds() < 10:
                    self.giga.get_access_token()
                reply = self.giga.send_message(text)
                self.sessions[user_id]["gigachat"] = self.giga.chat_context["messages"]
                return f"🧠 *GigaChat:*\n{reply}"

            elif model == "yandex":
                reply = self.yandex.send_message(session)
                session.append({"role": "assistant", "content": reply})
                return f"☁️ *YandexGPT:*\n{reply}"

        except Exception as e:
            logger.exception("Ошибка в send_message_sync")
            return f"❌ Ошибка: {e}"

    def reset_session(self, user_id: int):
        model = self.get_model(user_id)
        self.sessions[user_id][model] = []

# ------------------- Инициализация -------------------
auth = MultiModelAuth(GIGACHAT_CREDENTIALS, YANDEX_FOLDER_ID, YANDEX_KEY_PATH)

# ------------------- Клавиатура -------------------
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

# Универсальная обёртка для отправки сообщения с persistent keyboard
async def send_with_kb(chat_id: int, text: str, parse_mode: str | None = None, reply_to_message_id: int | None = None):
    return await bot.send_message(chat_id, text, reply_markup=get_keyboard(), parse_mode=parse_mode, reply_to_message_id=reply_to_message_id)

# ------------------- Хэндлеры -------------------
@dp.message(Command(commands=["start"]))
async def cmd_start(message: types.Message):
    rem_time = auth.giga.remaining_time_str()
    await message.answer(
        f"👋 Привет! Я ассистент с поддержкой *GigaChat* и *YandexGPT*.\n"
        f"⏳ Токен GigaChat: {rem_time}\n"
        f"Выберите модель ниже 👇",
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


# Обновлённый handle_message — редактируем временное сообщение и всегда передаём клавиатуру
@dp.message()
async def handle_message(message: types.Message):
    if not message.text or message.text.startswith("/"):
        return

    user_text = message.text.strip()
    # Отправляем временное сообщение "Думаю..." И НЕ будем удалять его, а потом редактируем.
    thinking = await message.answer("Думаю... ⏳", reply_markup=get_keyboard())

    try:
        # Выполняем синхронный вызов в пуле потоков
        loop = asyncio.get_running_loop()
        reply = await loop.run_in_executor(executor, auth.send_message_sync, message.from_user.id, user_text)

        # Редактируем то же сообщение, подставляем ответ и прикрепляем клавиатуру
        try:
            await bot.edit_message_text(
                chat_id=thinking.chat.id,
                message_id=thinking.message_id,
                text=reply,
                parse_mode="Markdown",
                reply_markup=get_keyboard()
            )
        except Exception as e:
            # Если редактирование по какой-то причине не удалось — отправляем новое сообщение с клавиатурой
            logger.warning("Не удалось отредактировать 'Думаю...' — отправим новое сообщение: %s", e)
            try:
                # Попробуем удалить временное сообщение (опционально)
                await bot.delete_message(chat_id=thinking.chat.id, message_id=thinking.message_id)
            except Exception:
                pass
            await send_with_kb(message.chat.id, reply, parse_mode="Markdown")

    except Exception as e:
        logger.exception("Ошибка обработки сообщения")
        # Пытаемся обновить временное сообщение текстом об ошибке, с клавиатурой
        try:
            await bot.edit_message_text(
                chat_id=thinking.chat.id,
                message_id=thinking.message_id,
                text="❌ Произошла ошибка. Попробуйте позже.",
                reply_markup=get_keyboard()
            )
        except Exception:
            # если редактировать не получилось — отправим новое
            try:
                await bot.delete_message(chat_id=thinking.chat.id, message_id=thinking.message_id)
            except Exception:
                pass
            await send_with_kb(message.chat.id, "❌ Произошла ошибка. Попробуйте позже.")

# ------------------- Запуск -------------------
async def main():
    # Получаем токен GigaChat
    if not auth.giga.get_access_token():
        print("❌ Не удалось получить токен GigaChat")
        return

    logger.info("🚀 Бот запущен")
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("🛑 Бот остановлен")

