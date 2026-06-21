import pytest

from apps.accounts.models import User
from apps.wallets.services import post_credit

pytestmark = pytest.mark.django_db


def _wallet(user):
    return user.wallets.first()


def test_add_money_and_transfer_with_idempotency(auth_api, user):
    wallet = _wallet(user)
    post_credit(wallet, 100000, "seed")

    recipient = User.objects.create(phone="+255712000777", name="Recipient")
    rec_wallet = recipient.wallets.first()

    payload = {
        "from_wallet_id": str(wallet.id),
        "to_phone": recipient.phone,
        "amount": "10000.00",
        "idempotency_key": "key-abc-1",
        "description": "Lunch",
    }
    first = auth_api.post("/api/v1/transactions/transfer", payload, format="json")
    assert first.status_code == 201
    tx_id = first.json()["data"]["id"]

    # Replay must return the same transaction, not a second transfer.
    second = auth_api.post("/api/v1/transactions/transfer", payload, format="json")
    assert second.status_code == 201
    assert second.json()["data"]["id"] == tx_id

    wallet.refresh_from_db()
    rec_wallet.refresh_from_db()
    # 100000 - 10000 - fee(50) = 89950
    assert str(wallet.balance) == "89950.00"
    assert str(rec_wallet.balance) == "10000.00"


def test_transfer_insufficient_funds(auth_api, user):
    wallet = _wallet(user)
    recipient = User.objects.create(phone="+255712000888", name="R2")
    payload = {
        "from_wallet_id": str(wallet.id),
        "to_phone": recipient.phone,
        "amount": "5000.00",
        "idempotency_key": "key-broke-1",
    }
    res = auth_api.post("/api/v1/transactions/transfer", payload, format="json")
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "insufficient_funds"


def test_transaction_list_paginated_meta(auth_api, user):
    wallet = _wallet(user)
    post_credit(wallet, 50000, "seed")
    res = auth_api.get("/api/v1/transactions")
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert "meta" in body and "total" in body["meta"]
