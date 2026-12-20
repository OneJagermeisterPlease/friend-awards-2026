import logging

import httpx

from .settings import settings

# В адресах Bot API есть секрет, HTTP-журнал отключён.
logging.getLogger("httpx").disabled = True
logging.getLogger("httpcore").disabled = True


class BotUnavailable(Exception):
    def __init__(self, status=0, retry_after=5):
        self.status = status
        self.retry_after = max(1, retry_after)
        super().__init__("Telegram недоступен")


class TelegramBot:
    def __init__(self):
        self.client = httpx.Client(timeout=8)

    def call(self, method: str, **payload):
        if method not in {"getUpdates", "getMe", "sendMessage", "editMessageText", "answerCallbackQuery"}:
            raise ValueError("Метод Telegram отключён")
        token = settings.telegram_bot_token.get_secret_value()
        if not token:
            raise BotUnavailable()
        try:
            response = self.client.post(
                "https://api.telegram.org/bot" + token + "/" + method, json=payload
            )
            data = response.json()
            if (method == "editMessageText" and response.status_code == 400
                    and "message is not modified" in data.get("description", "")):
                return True
            if response.status_code != 200 or not data.get("ok"):
                raise BotUnavailable(response.status_code,
                                     data.get("parameters", {}).get("retry_after", 5))
            return data["result"]
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            raise BotUnavailable() from None

    def close(self):
        self.client.close()
