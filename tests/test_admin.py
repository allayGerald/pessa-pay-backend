import pytest

from apps.accounts.models import User
from apps.transactions.services import transfer
from apps.wallets.services import post_credit

pytestmark = pytest.mark.django_db


def test_non_staff_cannot_access_admin(auth_api):
    res = auth_api.get("/api/v1/admin/dashboard")
    assert res.status_code == 403


def test_staff_dashboard(staff_api):
    res = staff_api.get("/api/v1/admin/dashboard")
    assert res.status_code == 200
    assert "users_total" in res.json()["data"]


def test_reverse_transaction_restores_balances(staff_api):
    sender = User.objects.create(phone="+255712111000", name="S")
    receiver = User.objects.create(phone="+255712111001", name="R")
    sw = sender.wallets.first()
    rw = receiver.wallets.first()
    post_credit(sw, 20000, "seed")

    tx = transfer(sender, sw.id, "5000.00", to_phone=receiver.phone, idempotency_key="t1")

    res = staff_api.post(f"/api/v1/admin/transactions/{tx.id}/reverse", {}, format="json")
    assert res.status_code == 200
    assert res.json()["data"]["status"] == "Reversed"

    sw.refresh_from_db()
    rw.refresh_from_db()
    assert str(sw.balance) == "20000.00"
    assert str(rw.balance) == "0.00"
