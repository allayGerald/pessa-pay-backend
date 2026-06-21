from decimal import Decimal

from django.db import transaction as db_transaction

from common.exceptions import InsufficientFunds, WalletFrozen
from common.money import to_money

from .models import LedgerEntry, Wallet


def _lock(wallet: Wallet) -> Wallet:
    return Wallet.objects.select_for_update().get(pk=wallet.pk)


@db_transaction.atomic
def post_debit(wallet: Wallet, amount, narration: str, transaction=None) -> LedgerEntry:
    amount = to_money(amount)
    locked = _lock(wallet)
    if locked.is_frozen:
        raise WalletFrozen()
    if locked.available_balance < amount:
        raise InsufficientFunds()
    locked.balance -= amount
    locked.save(update_fields=["balance", "updated_at"])
    return LedgerEntry.objects.create(
        wallet=locked,
        entry_type=LedgerEntry.EntryType.DEBIT,
        amount=amount,
        running_balance=locked.balance,
        narration=narration,
        transaction=transaction,
    )


@db_transaction.atomic
def post_credit(wallet: Wallet, amount, narration: str, transaction=None) -> LedgerEntry:
    amount = to_money(amount)
    locked = _lock(wallet)
    if locked.is_frozen:
        raise WalletFrozen()
    locked.balance += amount
    locked.save(update_fields=["balance", "updated_at"])
    return LedgerEntry.objects.create(
        wallet=locked,
        entry_type=LedgerEntry.EntryType.CREDIT,
        amount=amount,
        running_balance=locked.balance,
        narration=narration,
        transaction=transaction,
    )


def primary_wallet(user, currency: str = "TZS") -> Wallet:
    return user.wallets.filter(currency=currency).order_by("-is_primary").first()
