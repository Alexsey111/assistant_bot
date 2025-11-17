# yandex_gpt.py
"""
YandexGPT client helper for Yandex Cloud Foundation Models (LLM).

Поддерживает:
 - аутентификацию через service account JSON (authorized_key.json) с генерацией IAM-токена через JWT (PS256)
 - опционально: использование Api-Key (если у вас есть готовый Api-Key вместо JWT->IAM)

Пример:
    client = YandexGPTClient(
        folder_id="b1gXXXXXXXXXXXX",
        service_account_key_path="authorized_key.json",
        model_uri="yandexgpt-lite/latest"
    )
    resp = client.send_message([{"role":"user","content":"Привет"}])
    print(resp)
"""

from __future__ import annotations

import json
import logging
import time
import uuid
import re
from typing import Optional, List, Dict, Any

import requests
import jwt  # PyJWT
import threading

logger = logging.getLogger(__name__)
logger.addHandler(logging.NullHandler())


class YandexGPTClient:
    def __init__(
        self,
        folder_id: str,
        service_account_key_path: Optional[str] = None,
        model_uri: str = "yandexgpt-lite/latest",
        use_api_key: Optional[str] = None,
        request_timeout: int = 30,
        max_retries: int = 3,
    ):
        """
        :param folder_id: ID папки в Yandex Cloud (например b1g...)
        :param service_account_key_path: путь к authorized_key.json (если используем service account JWT -> IAM)
        :param model_uri: кусок modelUri после folder_id, например "yandexgpt-lite/latest"
        :param use_api_key: если указано, будет использован Api-Key вместо IAM-токена (строка Api-Key)
        :param request_timeout: таймаут для запросов в секундах
        :param max_retries: максимальное число попыток для LLM-запроса при сетевых ошибках
        """
        self.folder_id = folder_id
        self.service_account_key_path = service_account_key_path
        self.model_uri = model_uri
        self._iam_token: Optional[str] = None
        self._iam_token_obtained_at: float = 0.0
        self._iam_token_expires_in: int = 0
        self._lock = threading.Lock()
        self.request_timeout = request_timeout
        self.max_retries = max_retries
        self.use_api_key = use_api_key  # если задан, используется Api-Key вместо IAM
        self.SYSTEM_PROMPT = (
            "Ты — профессиональный ассистент. Отвечай вежливо, кратко, по делу. "
            "Не выдумывай факты. При неясном запросе — попроси уточнить."
        )

        if not (self.service_account_key_path or self.use_api_key):
            logger.warning(
                "Neither service_account_key_path nor use_api_key provided. "
                "Вы должны указать хотя бы один способ аутентификации."
            )

    # -------------------------
    # Работа с ключом / JWT -> IAM
    # -------------------------
    def _load_key(self) -> dict:
        """Загружает JSON-ключ сервисного аккаунта"""
        if not self.service_account_key_path:
            raise RuntimeError("service_account_key_path не указан")
        try:
            with open(self.service_account_key_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data
        except FileNotFoundError as e:
            raise RuntimeError(f"❌ Файл ключа не найден: {self.service_account_key_path}") from e
        except json.JSONDecodeError as e:
            raise RuntimeError("❌ Некорректный JSON в файле ключа") from e
        except Exception as e:
            raise RuntimeError("❌ Ошибка чтения файла ключа") from e

    def _extract_kid_from_private_key_comment(self, private_key_str: str) -> Optional[str]:
        """
        Иногда Yandex добавляет в комментарий private_key метку с kid вида <abcd1234>.
        Попробуем извлечь.
        """
        try:
            m = re.search(r"<([a-z0-9A-Z\-]+)>", private_key_str)
            if m:
                return m.group(1)
        except Exception:
            pass
        return None

    def _get_iam_token(self) -> str:
        """
        Генерирует JWT по private_key и вызывает IAM API для получения IAM-токена.
        Возвращает строку iamToken.
        """
        if self.use_api_key:
            raise RuntimeError("use_api_key задан: не нужно запрашивать IAM через JWT")

        key_data = self._load_key()
        private_key = key_data.get("private_key")
        service_account_id = key_data.get("service_account_id") or key_data.get("serviceAccountId") or key_data.get("service_account_id")
        key_id = key_data.get("id") or key_data.get("kid")

        if not private_key or not service_account_id:
            raise RuntimeError("В JSON ключа отсутствуют обязательные поля private_key или service_account_id")

        # Попробуем извлечь kid из комментария private_key, если есть
        kid_from_comment = self._extract_kid_from_private_key_comment(private_key)
        if kid_from_comment:
            key_id = kid_from_comment

        now = int(time.time())
        payload = {
            "aud": "https://iam.api.cloud.yandex.net/iam/v1/tokens",
            "iss": service_account_id,
            "iat": now,
            "exp": now + 3600
        }

        headers = {}
        if key_id:
            headers["kid"] = key_id

        # Подпишем JWT (PS256)
        try:
            encoded_jwt = jwt.encode(payload, private_key, algorithm="PS256", headers=headers)
            # PyJWT >= 2 возвращает str, в старых версиях - bytes
            if isinstance(encoded_jwt, bytes):
                encoded_jwt = encoded_jwt.decode("utf-8")
        except Exception as e:
            logger.exception("Ошибка при создании JWT (подпись). Проверьте private_key.")
            raise RuntimeError("❌ Ошибка подписи JWT. Проверьте private_key в JSON.") from e

        # Запрос IAM
        iam_url = "https://iam.api.cloud.yandex.net/iam/v1/tokens"
        resp = None
        try:
            resp = requests.post(iam_url, json={"jwt": encoded_jwt}, timeout=self.request_timeout)
            resp.raise_for_status()
            body = resp.json()
            token = body.get("iamToken")
            if not token:
                raise RuntimeError(f"❌ IAM API вернул неожиданный ответ: {body}")
            # Опционально: IAM может вернуть expiresAt, но гарантируем 3600s
            self._iam_token_expires_in = 3600
            logger.info("✅ IAM-токен Yandex получен")
            return token
        except requests.RequestException as e:
            text = ""
            try:
                text = resp.text[:500] if resp is not None else ""
            except Exception:
                pass
            logger.exception("Ошибка запроса к IAM API")
            raise RuntimeError(f"❌ Ошибка IAM API: {e} — {text}") from e

    def _ensure_token(self) -> None:
        """
        Гарантирует наличие свежего IAM-токена (если используется API-key, ничего не делает).
        Потокобезопасно.
        """
        if self.use_api_key:
            return

        with self._lock:
            # Если токена нет или он скоро истечёт (через 60 секунд), обновим
            now = time.time()
            if (not self._iam_token) or (now - self._iam_token_obtained_at > (self._iam_token_expires_in - 60)):
                self._iam_token = self._get_iam_token()
                self._iam_token_obtained_at = now

    # -------------------------
    # Вызов LLM
    # -------------------------
    def _build_headers(self) -> Dict[str, str]:
        """Построить заголовки авторизации для вызова LLM API"""
        if self.use_api_key:
            return {"Authorization": f"Api-Key {self.use_api_key}"}
        else:
            if not self._iam_token:
                raise RuntimeError("IAM token not available")
            return {"Authorization": f"Bearer {self._iam_token}"}

    def _call_completion(self, payload: Dict[str, Any]) -> requests.Response:
        url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
        headers = self._build_headers()
        headers["Content-Type"] = "application/json"
        # Добавим x-client-request-id для трассировки (опционально)
        headers.setdefault("x-client-request-id", str(uuid.uuid4()))

        return requests.post(url, headers=headers, json=payload, timeout=self.request_timeout)

    def send_message(
        self,
        messages: List[Dict[str, Any]],
        temperature: float = 0.3,
        max_tokens: int = 1500
    ) -> str:
        """
        Отправляет запрос к YandexGPT Foundation Models и возвращает текст ответа.
        :param messages: список сообщений вида [{"role":"user","content":"..."}, ...]
        :return: строка с ответом или описание ошибки (в виде строки)
        """
        try:
            # Убедимся, что у нас есть токен (если используется)
            self._ensure_token()

            # Сформируем payload
            payload_messages = [{"role": "system", "text": self.SYSTEM_PROMPT}]
            for msg in messages:
                text = msg.get("content") or msg.get("text") or ""
                if not isinstance(text, str):
                    text = str(text)
                payload_messages.append({"role": msg["role"], "text": text})

            model_uri_full = f"gpt://{self.folder_id}/{self.model_uri}"

            payload = {
                "modelUri": model_uri_full,
                "completionOptions": {
                    "stream": False,
                    "temperature": temperature,
                    "maxTokens": max_tokens
                },
                "messages": payload_messages
            }

            logger.debug(
                "📤 YandexGPT запрос: %d сообщений, model=%s, temp=%s",
                len(payload_messages),
                model_uri_full,
                temperature
            )

            # Попытки с экспоненциальным бэкоффом
            attempt = 0
            last_exc = None
            while attempt < self.max_retries:
                try:
                    resp = self._call_completion(payload)
                except requests.RequestException as e:
                    last_exc = e
                    attempt += 1
                    sleep_for = 2 ** attempt
                    logger.warning("Сетевая ошибка при вызове LLM (попытка %d/%d): %s. Повтор через %d s",
                                   attempt, self.max_retries, e, sleep_for)
                    time.sleep(sleep_for)
                    continue

                # Разбор ответа
                if resp.ok:
                    try:
                        data = resp.json()
                    except ValueError:
                        logger.error("YandexGPT: ответ не в формате JSON: %s", resp.text[:500])
                        return "❌ YandexGPT: неожиданный ответ (не JSON)"

                    # Обычная структура: data["result"]["alternatives"][0]["message"]["text"]
                    res_text = ""
                    try:
                        if "result" in data and data["result"].get("alternatives"):
                            res_text = data["result"]["alternatives"][0]["message"]["text"].strip()
                        else:
                            # Попытка найти более очевидный текст (вдруг структура другая)
                            res_text = str(data)
                    except Exception:
                        logger.exception("Ошибка обработки ответа YandexGPT")
                        return "❌ YandexGPT: ошибка при разборе ответа"

                    logger.debug("✅ YandexGPT ответ получен (%d симв.)", len(res_text))
                    return res_text

                else:
                    # Ошибочный статус — попробуем понять причину и вернуть читаемое сообщение
                    try:
                        err_obj = resp.json()
                        # если есть "error" -> "message"
                        err_msg = ""
                        if isinstance(err_obj, dict):
                            err_msg = err_obj.get("error", {}).get("message") or err_obj.get("message") or str(err_obj)
                        else:
                            err_msg = str(err_obj)
                    except Exception:
                        err_msg = resp.text[:500]

                    logger.error("❌ YandexGPT error %s: %s", resp.status_code, err_msg)

                    # 401 Unauthorized — вернём понятное сообщение (и если IAM — попробовать обновить токен один раз)
                    if resp.status_code == 401 and not self.use_api_key:
                        # возможно токен устарел/некорректен — сбросим и попытаемся обновить один раз
                        logger.info("401 Unauthorized — пробуем обновить IAM-токен и повторить один раз")
                        with self._lock:
                            # вынудим обновление в _ensure_token
                            self._iam_token = None
                        # увеличим попытки, чтобы повторить после обновления
                        attempt += 1
                        continue

                    # для других кодов вернём сообщение ошибки
                    return f"❌ YandexGPT: {err_msg} (HTTP {resp.status_code})"

            # если дошли сюда — не удалось выполнить запрос из-за сетевых проблем
            logger.exception("Не удалось выполнить запрос к YandexGPT после %d попыток", self.max_retries)
            if last_exc:
                return f"❌ YandexGPT: сетевые ошибки: {last_exc}"
            return "❌ YandexGPT: не удалось получить ответ"

        except Exception as e:
            logger.exception("YandexGPT: критическая ошибка")
            return f"❌ YandexGPT: внутренняя ошибка: {e}"


# -------------------------
# Простой пример использования
# -------------------------
if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)

    # Пример: если хотите использовать API-Key, установите use_api_key="AQ...".
    # Если хотите использовать authorized_key.json (service account) — укажите путь в service_account_key_path.
    client = YandexGPTClient(
        folder_id="b1gXXXXXXXXXXXXXXXXX",
        service_account_key_path="authorized_key.json",
        model_uri="yandexgpt-lite/latest",
        use_api_key=None,   # либо строка с Api-Key
    )

    # Тестовый запрос
    resp = client.send_message([{"role": "user", "content": "Привет, скажи одно предложение о Python."}])
    print("Ответ:", resp)
