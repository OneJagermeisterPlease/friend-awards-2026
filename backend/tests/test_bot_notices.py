from bot_helpers import start_update
from login_helpers import FakeBot
from sqlalchemy import select
from test_round import create_nomination, create_nominee

from awards.bot_updates import process_updates
from awards.database import SessionFactory
from awards.models_access import BotMessage, BotNotice


def assert_no_notices():
    with SessionFactory() as db:
        assert not list(db.scalars(select(BotMessage)))
        assert not list(db.scalars(select(BotNotice)))


def test_arbitrary_private_messages_never_get_replies():
    bot = FakeBot()
    process_updates(bot, [start_update(text='привет')])
    assert bot.calls == []
    assert_no_notices()


def test_forbidden_admin_and_closed_vote_do_not_notify(organizer, participant):
    assert participant.get('/api/admin/access-check').status_code == 403
    category = create_nomination(organizer, 'Ёж')
    for title in ('Один', 'Два'):
        create_nominee(organizer, category, title)
    assert organizer.post('/api/admin/season/schedule').status_code == 200
    assert organizer.post('/api/admin/season/close').status_code == 200
    assert participant.put(f'/api/nominations/{category}/vote', json={'choices': []}).status_code == 409
    assert_no_notices()


def test_invalid_ballot_and_unauthenticated_requests_do_not_notify(organizer, participant, visitor):
    category = create_nomination(organizer, 'Ёж')
    items = [create_nominee(organizer, category, title) for title in ('Один', 'Два')]
    assert organizer.post('/api/admin/season/schedule').status_code == 200
    url = f'/api/nominations/{category}/vote'
    ballot = {'choices': [{'place': 1, 'nominee_id': items[0]['id']}]}
    assert participant.put(url, json=ballot).status_code == 200
    ballot['choices'] *= 2
    assert participant.put(url, json=ballot).status_code == 422
    assert visitor.put(url, json={'choices': []}).status_code == 401
    assert_no_notices()
