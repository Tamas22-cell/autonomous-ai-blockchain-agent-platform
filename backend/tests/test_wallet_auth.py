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
