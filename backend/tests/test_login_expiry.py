from datetime import timedelta

import pytest
from login_helpers import FakeBot, callback, configure, create, sender, start_message

from awards.access import DENIAL
from awards.bot_confirm import confirm, edit_replies
from awards.bot_login import start
from awards.crypto import digest
from awards.database import SessionFactory, now
from awards.models_login import TelegramLoginCode


@pytest.fixture(autouse=True)
def configured(monkeypatch):
    configure(monkeypatch)


@pytest.mark.parametrize('when', ['before_start', 'before_confirm', 'before_complete'])
def test_expired_code_never_authenticates(visitor, when):
    raw, bot = create(visitor), FakeBot()
    if when != 'before_start':
        start(bot, start_message(raw))
    if when == 'before_complete':
        confirm(bot, callback(raw))
    with SessionFactory.begin() as db:
        db.get(TelegramLoginCode, digest(raw)).expires_at = now(db) - timedelta(seconds=1)
    if when == 'before_start':
        start(bot, start_message(raw))
        assert 'reply_markup' not in bot.calls[-1][1]
    else:
        confirm(bot, callback(raw))
    assert visitor.get('/api/auth/telegram/code').json()['state'] == 'expired'
    assert visitor.post('/api/auth/telegram/complete', json={}).status_code == 400
    assert visitor.get('/api/session').json()['user'] is None


def test_outsider_edits_exact_denial_and_does_not_bind(visitor):
    raw, bot = create(visitor), FakeBot()
    actor = sender(username='outsider')
    start(bot, start_message(raw, actor))
    confirm(bot, callback(raw, actor))
    edit_replies(bot)
    assert bot.calls[-1][1]['text'] == DENIAL
    assert sum(method == 'sendMessage' for method, _ in bot.calls) == 1
    assert visitor.get('/api/auth/telegram/code').json()['state'] == 'denied'
    assert visitor.post('/api/auth/telegram/complete', json={}).status_code == 403
    assert visitor.get('/api/session').json()['user'] is None


@pytest.mark.parametrize('confirmed', [False, True])
def test_cancel_and_new_attempt_invalidate_previous_code(visitor, confirmed):
    raw, bot = create(visitor), FakeBot()
    start(bot, start_message(raw))
    if confirmed:
        confirm(bot, callback(raw))
    assert visitor.delete('/api/auth/telegram/code').status_code == 204
    confirm(bot, callback(raw))
    edit_replies(bot)
    assert 'отменён' in bot.calls[-1][1]['text']
    assert visitor.post('/api/auth/telegram/complete', json={}).json()['detail'] == 'login_cancelled'
    second = create(visitor)
    third = create(visitor)
    with SessionFactory() as db:
        assert db.get(TelegramLoginCode, digest(second)).state == 'cancelled'
        assert db.get(TelegramLoginCode, digest(third)).state == 'pending'


def test_origin_and_old_endpoints(visitor):
    assert visitor.post('/api/auth/telegram/code', json={}, headers={'Origin': 'https://foreign.test'}).status_code == 403
    assert visitor.post('/api/auth/telegram/widget', json={}).status_code == 404
    assert visitor.get('/api/auth/telegram/callback').status_code == 404
    assert visitor.get('/api/auth/telegram', params={'next': '/nominations/42'}).headers['location'].startswith('/login?')
