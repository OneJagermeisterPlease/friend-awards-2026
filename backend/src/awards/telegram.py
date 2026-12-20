from urllib.parse import urlencode

import httpx
import jwt

from .crypto import pkce_challenge
from .errors import Problem
from .identities import TELEGRAM_ISSUER
from .settings import settings

JWKS = jwt.PyJWKClient(f"{TELEGRAM_ISSUER}/.well-known/jwks.json", timeout=10)


def callback_url() -> str:
    return f"{settings.site_url}/api/auth/telegram/callback"


def authorization_url(state: str, verifier: str) -> str:
    fields = {
        "client_id": settings.telegram_client_id,
        "redirect_uri": callback_url(),
        "response_type": "code",
        "scope": "openid profile",
        "state": state,
        "code_challenge": pkce_challenge(verifier),
        "code_challenge_method": "S256",
    }
    return f"{TELEGRAM_ISSUER}/auth?{urlencode(fields)}"


def exchange_identity(code: str, verifier: str) -> tuple[str, str, str | None]:
    try:
        response = httpx.post(
            f"{TELEGRAM_ISSUER}/token",
            auth=(settings.telegram_client_id, settings.telegram_client_secret.get_secret_value()),
            data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": callback_url(),
                "client_id": settings.telegram_client_id,
                "code_verifier": verifier,
            },
            timeout=12,
        )
        response.raise_for_status()
        id_token = response.json()["id_token"]
        claims = jwt.decode(
            id_token,
            JWKS.get_signing_key_from_jwt(id_token).key,
            algorithms=["RS256"],
            audience=settings.telegram_client_id,
            issuer=TELEGRAM_ISSUER,
            options={"require": ["iss", "aud", "exp", "sub", "iat"]},
        )
        subject = claims["sub"]
        if not isinstance(subject, str) or not 1 <= len(subject) <= 160:
            raise ValueError("Invalid subject")
        name = claims.get("name") or claims.get("preferred_username") or "Участник Telegram"
        username = claims.get("preferred_username")
        return subject, str(name).strip()[:120] or "Участник Telegram", (
            username if isinstance(username, str) else None
        )
    except (httpx.HTTPError, jwt.PyJWTError, ValueError, TypeError, KeyError) as error:
        raise Problem(502, "telegram_failed") from error
