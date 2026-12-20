from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from pydantic import SecretStr

from awards import telegram
from awards.errors import Problem
from awards.settings import settings


def test_sign_in_requires_telegram_signature_and_audience(monkeypatch):
    issuer = telegram.TELEGRAM_ISSUER
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = key.public_key()
    timestamp = datetime.now(UTC)
    claims = {
        "iss": issuer,
        "aud": "123",
        "iat": timestamp,
        "exp": timestamp + timedelta(minutes=5),
        "sub": "test-sub",
        "name": "Участник",
    }
    monkeypatch.setattr(settings, "telegram_client_id", "123")
    monkeypatch.setattr(settings, "telegram_client_secret", SecretStr("mock"))
    monkeypatch.setattr(
        telegram.JWKS,
        "get_signing_key_from_jwt",
        lambda _token: SimpleNamespace(key=public_key),
    )

    def post(url, **request):
        assert request["data"]["code_verifier"] == "verifier"
        payload = {"id_token": jwt.encode(claims, key, algorithm="RS256")}
        return httpx.Response(200, json=payload, request=httpx.Request("POST", url))

    monkeypatch.setattr(telegram.httpx, "post", post)
    assert telegram.exchange_identity("code", "verifier") == ("test-sub", "Участник", None)
    claims["aud"] = "different-client"
    with pytest.raises(Problem, match="telegram_failed"):
        telegram.exchange_identity("code", "verifier")
    claims["aud"] = "123"
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    with pytest.raises(Problem, match="telegram_failed"):
        telegram.exchange_identity("code", "verifier")
