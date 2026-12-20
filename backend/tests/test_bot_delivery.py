
from login_helpers import FakeBot, callback, configure, create, start_message

from awards.bot_confirm import confirm, edit_replies
from awards.bot_login import start
from awards.bot_updates import process_updates
from awards.crypto import digest
from awards.database import SessionFactory, now
from awards.models_access import BotMessage
from awards.models_login import TelegramLoginCode
from awards.telegram_bot import BotUnavailable


def test_legacy_queue_never_delivered_and_updates_not_replayed(visitor, monkeypatch):
    configure(monkeypatch)
    raw, bot = create(visitor), FakeBot()
    with SessionFactory.begin() as db:
        db.add(BotMessage(chat_id='123', text='legacy notice', available_at=now(db)))
    update = {'update_id': 1, 'message': start_message(raw)}
    process_updates(bot, [update])
    process_updates(bot, [update])
    assert len(bot.calls) == 1 and bot.calls[0][0] == 'sendMessage'
    assert bot.calls[0][1]['text'] != 'legacy notice'


def test_uncertain_send_is_not_retried(visitor, monkeypatch):
    configure(monkeypatch)
    raw = create(visitor)
    class FailingBot(FakeBot):
        def call(self, method, **payload):
            super().call(method, **payload)
            raise BotUnavailable()
    bot = FailingBot()
    update = {'update_id': 1, 'message': start_message(raw)}
    process_updates(bot, [update])
    process_updates(bot, [update])
    assert len(bot.calls) == 1
    assert visitor.get('/api/auth/telegram/code').json()['state'] == 'cancelled'


def test_edit_retries_without_second_message(visitor, monkeypatch):
    configure(monkeypatch)
    raw, bot = create(visitor), FakeBot()
    start(bot, start_message(raw))
    confirm(bot, callback(raw))
    class FailedEdit(FakeBot):
        def call(self, method, **payload):
            raise BotUnavailable()
    edit_replies(FailedEdit())
    with SessionFactory() as db:
        assert db.get(TelegramLoginCode, digest(raw)).edit_pending
    edit_replies(bot)
    assert [m for m, _ in bot.calls] == ['sendMessage', 'answerCallbackQuery', 'editMessageText']
    edit_replies(bot)
    assert len(bot.calls) == 3


def test_restart_discards_backlog_without_sending_messages(monkeypatch):
    from awards.bot import discard_backlog
    from awards.models_telegram import TelegramPollState

    class BacklogBot(FakeBot):
        def call(self, method, **payload):
            assert method == 'getUpdates' and payload['offset'] == -1
            assert payload['allowed_updates'] == ['message', 'callback_query']
            return [{'update_id': 91, 'message': start_message('old-code')}]
    bot = BacklogBot()
    discard_backlog(bot)
    with SessionFactory() as db:
        assert db.get(TelegramPollState, 1).next_update == 92
