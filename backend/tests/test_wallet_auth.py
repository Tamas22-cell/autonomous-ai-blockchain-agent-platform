import pytest
from eth_account import Account
from eth_account.messages import encode_defunct
from fastapi import HTTPException

from backend.app.security import wallet_auth


class FakeRedis:
    def __init__(self):
        self.data = {}

    def setex(self, key, ttl, value):
        self.data[key] = value
        return True

    def getdel(self, key):
        return self.data.pop(key, None)

    def get(self, key):
        return self.data.get(key)


def test_wallet_signature_authentication_and_replay_protection(monkeypatch):
    fake_redis = FakeRedis()
    monkeypatch.setattr(wallet_auth, "redis_client", fake_redis)
    monkeypatch.setattr(
        wallet_auth,
        "_get_active_agent",
        lambda address: object(),
    )

    account = Account.create()
    nonce_response = wallet_auth.issue_wallet_nonce(account.address)

    signed = Account.sign_message(
        encode_defunct(text=nonce_response["message"]),
        private_key=account.key,
    )

    result = wallet_auth.verify_wallet_signature(
        account.address,
        signed.signature.hex(),
    )

    assert result["authenticated"] is True
    assert result["address"].lower() == account.address.lower()
    assert result["token_type"] == "bearer"

    with pytest.raises(HTTPException) as exc_info:
        wallet_auth.verify_wallet_signature(
            account.address,
            signed.signature.hex(),
        )

    assert exc_info.value.status_code == 401
    assert exc_info.value.detail == "Nonce missing or expired"


def test_wallet_redis_namespace_and_session_resolution(monkeypatch):
    fake_redis = FakeRedis()
    monkeypatch.setattr(wallet_auth, "redis_client", fake_redis)
    monkeypatch.setattr(wallet_auth, "_get_active_agent", lambda address: object())

    account = Account.create()
    challenge = wallet_auth.issue_wallet_nonce(account.address)
    prefix = "autonomous-ai-blockchain-agent:v1:auth:"
    nonce_key = prefix + "nonce:" + account.address.lower()
    assert nonce_key in fake_redis.data
    assert challenge["expires_in"] == 300

    signed = account.sign_message(encode_defunct(text=challenge["message"]))
    result = wallet_auth.verify_wallet_signature(account.address, signed.signature.hex())
    token = result["access_token"]

    assert nonce_key not in fake_redis.data
    assert result["expires_in"] == 900
    assert wallet_auth.resolve_wallet_session(token) == account.address
    assert wallet_auth.resolve_wallet_session("invalid-token") is None
    assert len(fake_redis.data) == 1
    key = next(iter(fake_redis.data))
    assert key.startswith(prefix + "session:")
    assert token not in key

    fake_redis.data.clear()
    assert wallet_auth.resolve_wallet_session(token) is None
