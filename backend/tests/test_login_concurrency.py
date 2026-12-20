from concurrent.futures import ThreadPoolExecutor

import pytest
from conftest import make_client
from login_helpers import FakeBot, callback, configure, create, sender, start_message

from awards.bot_confirm import confirm
from awards.bot_login import start
from awards.database import SessionFactory
from awards.login_codes import LOGIN_COOKIE
from awards.models_access import TelegramAccess


@pytest.fixture(autouse=True)
def configured(monkeypatch):
    configure(monkeypatch)


def test_parallel_completion_has_only_one_winner(visitor):
    raw, bot = create(visitor), FakeBot()
    start(bot, start_message(raw))
    confirm(bot, callback(raw))
    browser = visitor.cookies.get(LOGIN_COOKIE)
    def finish(_):
        client = make_client()
        client.cookies.set(LOGIN_COOKIE, browser, domain='127.0.0.1', path='/api/auth/telegram')
        return client.post('/api/auth/telegram/complete', json={}).status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(finish, range(2))) == [200, 400]


def test_access_revocation_before_browser_completion(visitor):
    raw, bot = create(visitor), FakeBot()
    start(bot, start_message(raw))
    confirm(bot, callback(raw))
    with SessionFactory.begin() as db:
        for entry in db.query(TelegramAccess).filter_by(username='alyonado'):
            entry.enabled = False
    assert visitor.post('/api/auth/telegram/complete', json={}).status_code == 403
    assert visitor.get('/api/session').json()['user'] is None


def test_confirmation_rechecks_username_instead_of_start_username(visitor):
    raw, bot = create(visitor), FakeBot()
    start(bot, start_message(raw))
    confirm(bot, callback(raw, sender(username='outsider')))
    assert visitor.post('/api/auth/telegram/complete', json={}).status_code == 403


def test_public_origin_sets_secure_cookie(monkeypatch):
    from fastapi.testclient import TestClient

    from awards.main import app
    from awards.settings import settings

    monkeypatch.setattr(settings, 'site_url', 'https://awards.songoku.ru')
    client = TestClient(app, base_url=settings.site_url, headers={'Origin': settings.site_url})
    response = client.post('/api/auth/telegram/code', json={})
    cookie = response.headers['set-cookie'].lower()
    assert 'secure' in cookie and 'httponly' in cookie and 'samesite=lax' in cookie


def test_bot_secret_is_required_for_code_creation(visitor, monkeypatch):
    from pydantic import SecretStr

    from awards.settings import settings

    monkeypatch.setattr(settings, 'telegram_bot_token', SecretStr(''))
    assert visitor.post('/api/auth/telegram/code', json={}).status_code == 503
