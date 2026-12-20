import pytest
from conftest import make_client
from login_helpers import FakeBot, callback, configure, create, sender, start_message
from sqlalchemy import select

from awards.bot_confirm import DONE, confirm, edit_replies
from awards.bot_login import start
from awards.crypto import digest
from awards.database import SessionFactory, as_utc, now
from awards.login_codes import LOGIN_COOKIE
from awards.models_access import TelegramAccess
from awards.models_login import TelegramLoginCode


@pytest.fixture(autouse=True)
def configured(monkeypatch):
    configure(monkeypatch)


def test_creation_hashes_code_and_browser_with_five_minute_ttl(visitor):
    raw = create(visitor)
    browser = visitor.cookies.get(LOGIN_COOKIE)
    with SessionFactory() as db:
        code = db.get(TelegramLoginCode, digest(raw))
        assert code and code.browser_hash == digest(browser)
        assert raw not in vars(code).values() and browser not in vars(code).values()
        assert 295 < (as_utc(code.expires_at) - now(db)).total_seconds() <= 300
    cookie = visitor.cookies.jar._cookies['127.0.0.1']['/api/auth/telegram'][LOGIN_COOKIE]
    assert cookie._rest['HttpOnly'] is None and cookie._rest['SameSite'] == 'lax'
    assert visitor.get('/api/auth/telegram/code').json() == {'state': 'pending'}


def test_confirmation_session_and_one_time_consumption(visitor):
    raw, bot = create(visitor), FakeBot()
    start(bot, start_message(raw))
    assert visitor.get('/api/auth/telegram/code').json()['state'] == 'awaiting'
    assert visitor.post('/api/auth/telegram/complete', json={}).status_code == 400
    confirm(bot, callback(raw))
    edit_replies(bot)
    assert bot.calls[0][0] == 'sendMessage'
    assert bot.calls[0][1]['reply_markup']['inline_keyboard'][0][0]['text'] == 'Да, это я'
    assert bot.calls[-1][0] == 'editMessageText' and bot.calls[-1][1]['text'] == DONE
    browser = visitor.cookies.get(LOGIN_COOKIE)
    response = visitor.post('/api/auth/telegram/complete', json={})
    assert response.status_code == 200 and response.json()['user']['can_vote']
    assert response.json()['welcome']['text']
    assert 'httponly' in response.headers['set-cookie'].lower()
    assert visitor.get('/api/session').json()['user']['name'] == 'Максим'
    visitor.cookies.set(LOGIN_COOKIE, browser, domain='127.0.0.1', path='/api/auth/telegram')
    assert visitor.post('/api/auth/telegram/complete', json={}).status_code == 400
    confirm(bot, callback(raw))
    assert visitor.post('/api/auth/telegram/complete', json={}).status_code == 400
    with SessionFactory() as db:
        assert db.get(TelegramLoginCode, digest(raw)).state == 'consumed'
        assert db.scalar(select(TelegramAccess).where(TelegramAccess.username == 'alyonado')).telegram_id == '1234567890123'


def test_foreign_browser_and_foreign_callback_cannot_use_code(visitor):
    raw, bot = create(visitor), FakeBot()
    start(bot, start_message(raw))
    other = make_client()
    assert other.get('/api/auth/telegram/code').json()['state'] == 'idle'
    assert other.post('/api/auth/telegram/complete', json={'code': raw}).status_code == 400
    confirm(bot, callback(raw, sender(555)))
    confirm(bot, callback(raw, message_id=999))
    assert visitor.get('/api/auth/telegram/code').json()['state'] == 'awaiting'
    start(bot, start_message(raw, sender(555)))
    assert 'reply_markup' not in bot.calls[-1][1]
    confirm(bot, callback(raw))
    assert other.post('/api/auth/telegram/complete', json={}).status_code == 400
    assert visitor.post('/api/auth/telegram/complete', json={}).status_code == 200
