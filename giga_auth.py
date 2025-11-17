import os
import time
import logging
from typing import Optional
from gigachat import GigaChat

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


class GigaChatAuth:
    def __init__(self, credentials, ca_bundle=None, token_lifetime: int = 30 * 60):
        self.credentials = credentials
        self.ca_bundle = ca_bundle
        self.client = None
        self.token_obtained_at = None
        self.token_lifetime = token_lifetime
        # Контекст теперь — список сообщений с поддержкой role/content
        self.chat_context = {"messages": []}
        self.SYSTEM_PROMPT = (
            "Ты — профессиональный ассистент. Всегда отвечай вежливо, кратко и по делу. "
            "Не выдумывай факты. Если вопрос неясен — попроси уточнить. "
            "Если пользователь просто здоровается — ответь приветствием и спроси, чем можешь помочь."
        )
        self._init_client()

    def _init_client(self):
        from gigachat import GigaChat
        kwargs = {
            "credentials": self.credentials,
            "scope": "GIGACHAT_API_PERS",
            "verify_ssl_certs": self.ca_bundle is not None,
        }
        if self.ca_bundle:
            kwargs["ca_bundle_file"] = self.ca_bundle
        self.client = GigaChat(**kwargs)
        # Сброс контекста: заполняем инструкцией как первое сообщение от assistant
        self.reset_session()

    def reset_session(self):
        """Сбрасывает сессию и устанавливает инструкцию как первое сообщение от ассистента"""
        self.chat_context = {"messages": []}
        # Вставляем инструкцию в виде приветственного сообщения от ассистента
        self.chat_context["messages"].append({
            "role": "assistant",
            "content": (
                "Я — профессиональный ассистент. Готов помочь кратко и по делу. "
                "Чем могу помочь?"
            )
        })
        self._mark_token_ok()

    def send_message(self, message: str) -> str:
        try:
            if not self.client:
                self._init_client()

            # Обновляем токен при необходимости
            if self.remaining_seconds() < 10:
                if not self.get_access_token():
                    raise Exception("Не удалось обновить токен")

            MAX_CONTEXT_LENGTH = 10  # max число сообщений (не считая первого assistant)

            # Добавляем новое сообщение от пользователя
            self.chat_context["messages"].append({
                "role": "user",
                "content": message.strip()
            })

            # Обрезаем контекст, оставляя первое сообщение (assistant) + последние N-1
            if len(self.chat_context["messages"]) > MAX_CONTEXT_LENGTH:
                # Сохраняем первое сообщение (инструкция/приветствие от assistant)
                first = [self.chat_context["messages"][0]]
                # Берём последние (MAX_CONTEXT_LENGTH - 1) сообщений
                recent = self.chat_context["messages"][-(MAX_CONTEXT_LENGTH - 1):]
                self.chat_context["messages"] = first + recent

            # Отправляем запрос
            resp = self.client.chat(self.chat_context)

            # Извлекаем ответ
            assistant_msg = self._extract_assistant_message(resp)
            if not assistant_msg or "ошибка" in assistant_msg.lower():
                raise ValueError(f"Некорректный ответ: {assistant_msg}")

            # Добавляем ответ в контекст
            self.chat_context["messages"].append({
                "role": "assistant",
                "content": assistant_msg
            })

            return assistant_msg

        except Exception as e:
            logger.error(f"Ошибка при отправке сообщения: {e}", exc_info=True)

            # Повторная попытка с чистой сессией
            self.reset_session()
            try:
                self.chat_context["messages"].append({
                    "role": "user",
                    "content": message.strip()
                })
                resp = self.client.chat(self.chat_context)
                assistant_msg = self._extract_assistant_message(resp)
                self.chat_context["messages"].append({
                    "role": "assistant",
                    "content": assistant_msg
                })
                return assistant_msg
            except Exception as e2:
                logger.error(f"Повторная попытка не удалась: {e2}", exc_info=True)
                return "❌ Произошла ошибка. Попробуйте позже или уточните запрос."

    def get_access_token(self) -> bool:
        """Обновляет токен через пинг-запрос"""
        if not self.client:
            self._init_client()
        if not self.token_obtained_at or self.remaining_seconds() < 10:
            try:
                # Пингуем через chat (можно использовать get_token(), но так надёжнее)
                ping_resp = self.client.chat(
                    messages=[{"role": "user", "content": "Привет"}]
                )
                if ping_resp and ping_resp.choices:
                    self._mark_token_ok()
                    return True
                else:
                    logger.warning("Пустой ответ при обновлении токена")
                    return False
            except Exception as e:
                logger.warning(f"Не удалось обновить токен: {e}")
                return False
        return True

    def _mark_token_ok(self):
        self.token_obtained_at = time.time()

    def remaining_seconds(self) -> int:
        if not self.token_obtained_at:
            return 0
        rem = int(self.token_lifetime - (time.time() - self.token_obtained_at))
        return max(rem, 0)

    def remaining_time_str(self) -> str:
        rem = self.remaining_seconds()
        if rem <= 0:
            return "истёк"
        h, m = divmod(rem // 60, 60)
        if h:
            return f"{h}ч {m}м"
        return f"{m}м"

    def _extract_assistant_message(self, resp) -> str:
        """Извлекает content из ответа. Работает с gigachat>=1.0.0."""
        try:
            if not resp.choices:
                return "Ошибка: пустой ответ от API"
            choice = resp.choices[0]
            msg = getattr(choice, 'message', None)
            if not msg:
                return "Ошибка: отсутствует message в ответе"
            content = getattr(msg, 'content', None)
            if not content or not isinstance(content, str):
                return "Ошибка: пустой или некорректный content"
            return content.strip()
        except Exception as e:
            logger.exception("Ошибка в _extract_assistant_message")
            return f"Ошибка извлечения: {e}"

