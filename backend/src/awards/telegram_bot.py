import logging

import httpx

from .settings import settings

# В адресах Bot API есть секрет, поэтому HTTP-журнал для этого процесса отключён.
logging.getLogger("httpx").disabled = True
logging.getLogger("httpcore").disabled = True


class BotUnavailable(Exception):
    pass


class TelegramBot:
    def __init__(self):
        self.client = httpx.Client(timeout=40)

    def call(self, method: str, **payload):
        token = settings.telegram_bot_token.get_secret_value()
        if not token:
            raise BotUnavailable()
        try:
            response = self.client.post(
                "https://api.telegram.org/bot" + token + "/" + method, json=payload
            )
            if response.status_code != 200:
                raise BotUnavailable()
            data = response.json()
            if not data.get("ok"):
                raise BotUnavailable()
            return data["result"]
        except (httpx.HTTPError, ValueError, KeyError):
            raise BotUnavailable() from None

    def close(self):
        self.client.close()
