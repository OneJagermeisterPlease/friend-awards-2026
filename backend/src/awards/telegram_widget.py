from hashlib import sha256
from hmac import compare_digest, new

from pydantic import BaseModel, ConfigDict, Field

from .errors import Problem
from .settings import settings


class WidgetIdentity(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: int = Field(gt=0, lt=2**63)
    first_name: str = Field(default="", max_length=256)
    last_name: str | None = Field(default=None, max_length=256)
    username: str | None = Field(default=None, max_length=64)
    photo_url: str | None = Field(default=None, max_length=2048)
    auth_date: int = Field(gt=0)
    hash: str = Field(pattern=r"^[a-f0-9]{64}$")


def verify_widget(identity: WidgetIdentity, timestamp: float) -> tuple[str, str]:
    token = settings.telegram_bot_token.get_secret_value()
    if not token or not settings.telegram_bot_username:
        raise Problem(503, "telegram_unavailable")
    values = identity.model_dump(exclude_none=True, exclude_unset=True, exclude={"hash"})
    data = "\n".join(f"{key}={values[key]}" for key in sorted(values))
    expected = new(sha256(token.encode()).digest(), data.encode(), sha256).hexdigest()
    if not compare_digest(expected, identity.hash):
        raise Problem(401, "telegram_failed")
    if not -30 <= timestamp - identity.auth_date <= 300:
        raise Problem(400, "login_expired")
    name = " ".join(filter(None, (identity.first_name, identity.last_name))).strip()
    return str(identity.id), name[:120]
