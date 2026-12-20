import httpx
import pytest
from login_helpers import TOKEN, configure
from sqlalchemy import text

from awards.database import engine, sqlite
from awards.telegram_bot import BotUnavailable, TelegramBot


@pytest.mark.parametrize('status,delay', [(429, 17), (429, 90), (409, 5), (401, 5), (502, 5)])
def test_api_failures_are_sanitized_and_keep_retry_delay(monkeypatch, caplog, status, delay):
    configure(monkeypatch)
    bot = TelegramBot()
    bot.client.close()
    def respond(request):
        return httpx.Response(status, json={'ok': False, 'parameters': {'retry_after': delay}})
    bot.client = httpx.Client(transport=httpx.MockTransport(respond))
    try:
        with pytest.raises(BotUnavailable) as error:
            bot.call('getUpdates')
        assert error.value.status == status and error.value.retry_after == delay
        assert TOKEN not in str(error.value) and TOKEN not in caplog.text
    finally:
        bot.close()


def test_network_error_never_leaks_token(monkeypatch):
    configure(monkeypatch)
    bot = TelegramBot()
    bot.client.close()
    def respond(request):
        raise httpx.ConnectError('simulated', request=request)
    bot.client = httpx.Client(transport=httpx.MockTransport(respond))
    try:
        with pytest.raises(BotUnavailable) as error:
            bot.call('getUpdates')
        assert TOKEN not in str(error.value)
    finally:
        bot.close()


def test_unchanged_edit_is_successful(monkeypatch):
    configure(monkeypatch)
    bot = TelegramBot()
    bot.client.close()
    bot.client = httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(
        400, json={'ok': False, 'description': 'Bad Request: message is not modified'})))
    try:
        assert bot.call('editMessageText', text='Готово') is True
        with pytest.raises(ValueError):
            bot.call('sendPhoto')
    finally:
        bot.close()


@pytest.mark.skipif(sqlite, reason='Один процесс бота проверяется на Postgres')
def test_second_bot_cannot_start_polling(monkeypatch):
    from awards import bot

    class NoNetwork:
        closed = False
        def call(self, *args, **kwargs):
            pytest.fail('Второй процесс не должен обращаться к Telegram')
        def close(self):
            self.closed = True
    second = NoNetwork()
    monkeypatch.setattr(bot, 'TelegramBot', lambda: second)
    with engine.connect() as leader:
        assert leader.scalar(text('SELECT pg_try_advisory_lock(20261220)'))
        try:
            with pytest.raises(RuntimeError, match='уже запущен'):
                bot.run()
            assert second.closed
        finally:
            leader.execute(text('SELECT pg_advisory_unlock(20261220)'))
            leader.commit()
