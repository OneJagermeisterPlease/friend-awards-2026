from hashlib import sha256
from hmac import new
from time import time

from awards.bot_updates import record_updates
from awards.database import SessionFactory

TOKEN = "123456789:fictional-token-only-for-unit-tests"


def signed_identity(user_id=1234567890123, **changes):
    identity = {"id": user_id, "first_name": "Максим", "username": "alyonado", "auth_date": int(time())} | changes
    identity = {key: value for key, value in identity.items() if value is not None}
    data = "\n".join(f"{key}={identity[key]}" for key in sorted(identity))
    signature = new(sha256(TOKEN.encode()).digest(), data.encode(), sha256).hexdigest()
    return identity | {"hash": signature}


def start_update(update_id=1, user_id=1234567890123, **message_changes):
    message = {"chat": {"id": user_id, "type": "private"},
               "from": {"id": user_id, "is_bot": False, "username": "alyonado"}, "text": "/start"}
    return {"update_id": update_id, "message": message | message_changes}


def register(user_id=1234567890123):
    with SessionFactory.begin() as db:
        record_updates(db, [start_update(user_id, user_id)])
