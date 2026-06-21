from django.db import transaction as db_transaction

from apps.transactions.models import Transaction
from apps.wallets.services import post_credit, post_debit
from common.exceptions import DomainError

from .models import AuditLog


def record_audit(actor, action, target="", *, before=None, after=None, category="", ip=None, device=""):
    return AuditLog.objects.create(
        actor=getattr(actor, "phone", str(actor)),
        actor_role="Staff",
        action=action,
        target=target,
        before=before,
        after=after,
        category=category,
        ip=ip,
        device=device,
    )


@db_transaction.atomic
def reverse_transaction(tx: Transaction, actor) -> Transaction:
    if tx.status == Transaction.Status.REVERSED:
        raise DomainError("Transaction already reversed.", code="already_reversed")
    if tx.status != Transaction.Status.COMPLETED:
        raise DomainError("Only completed transactions can be reversed.", code="not_reversible")

    before = {"status": tx.status}
    if tx.from_wallet:
        post_credit(tx.from_wallet, tx.amount + tx.fee, f"Reversal of {tx.id}", transaction=tx)
    if tx.to_wallet:
        post_debit(tx.to_wallet, tx.amount, f"Reversal of {tx.id}", transaction=tx)

    tx.status = Transaction.Status.REVERSED
    tx.save(update_fields=["status"])
    record_audit(actor, "TRANSACTION_REVERSED", tx.id, before=before,
                 after={"status": tx.status}, category="Transaction")
    return tx
