from decimal import Decimal

from django.db import transaction as db_transaction

from apps.wallets.models import Wallet
from apps.wallets.services import post_credit, post_debit
from common.exceptions import DomainError
from common.money import to_money

from .models import Transaction

FEE_RATE = Decimal("0.005")
MAX_FEE = Decimal("1000.00")


def compute_fee(amount: Decimal) -> Decimal:
    return min(to_money(amount * FEE_RATE), MAX_FEE)


def _resolve_destination_wallet(to_wallet_id, to_phone, currency):
    if to_wallet_id:
        wallet = Wallet.objects.filter(id=to_wallet_id).first()
        if not wallet:
            raise DomainError("Recipient wallet not found.", code="not_found", status_code=404)
        return wallet
    if to_phone:
        wallet = Wallet.objects.filter(user__phone=to_phone, currency=currency).order_by("-is_primary").first()
        if not wallet:
            raise DomainError("Recipient not found.", code="recipient_not_found", status_code=404)
        return wallet
    raise DomainError("A recipient wallet or phone is required.", code="recipient_required")


@db_transaction.atomic
def transfer(user, from_wallet_id, amount, *, to_wallet_id=None, to_phone=None,
             description="", channel="Mobile App", idempotency_key=""):
    amount = to_money(amount)
    if amount <= 0:
        raise DomainError("Amount must be positive.", code="invalid_amount")

    source = Wallet.objects.filter(id=from_wallet_id, user=user).first()
    if not source:
        raise DomainError("Source wallet not found.", code="not_found", status_code=404)

    destination = _resolve_destination_wallet(to_wallet_id, to_phone, source.currency)
    if destination.pk == source.pk:
        raise DomainError("Cannot transfer to the same wallet.", code="invalid_recipient")

    fee = compute_fee(amount)
    tx = Transaction.objects.create(
        user=user,
        tx_type="Wallet Transfer",
        from_label=user.name or user.phone,
        to_label=destination.user.name or destination.user.phone,
        from_wallet=source,
        to_wallet=destination,
        amount=amount,
        fee=fee,
        channel=channel,
        currency=source.currency,
        ref=description,
        idempotency_key=idempotency_key,
        status=Transaction.Status.COMPLETED,
    )
    post_debit(source, amount + fee, f"Transfer to {tx.to_label}", transaction=tx)
    post_credit(destination, amount, f"Transfer from {tx.from_label}", transaction=tx)
    return tx


@db_transaction.atomic
def add_money(user, wallet_id, source, amount, *, channel="Mobile App", idempotency_key=""):
    amount = to_money(amount)
    if amount <= 0:
        raise DomainError("Amount must be positive.", code="invalid_amount")

    wallet = Wallet.objects.filter(id=wallet_id, user=user).first()
    if not wallet:
        raise DomainError("Wallet not found.", code="not_found", status_code=404)

    from providers.mobile_money import mobile_money_provider

    result = mobile_money_provider.collect(source, amount, reference=str(wallet.id))
    if not result.success:
        raise DomainError("Funding failed at provider.", code="provider_error", status_code=502)

    tx = Transaction.objects.create(
        user=user,
        tx_type="Add Money",
        from_label=source,
        to_label=f"{user.name or user.phone} Wallet",
        to_wallet=wallet,
        amount=amount,
        fee=Decimal("0.00"),
        channel=channel,
        currency=wallet.currency,
        idempotency_key=idempotency_key,
        provider_ref=result.reference,
        status=Transaction.Status.COMPLETED,
    )
    post_credit(wallet, amount, f"Add money from {source}", transaction=tx)
    return tx


@db_transaction.atomic
def cash_out(user, wallet_id, destination, amount, *, channel="Mobile App", idempotency_key=""):
    amount = to_money(amount)
    if amount <= 0:
        raise DomainError("Amount must be positive.", code="invalid_amount")

    wallet = Wallet.objects.filter(id=wallet_id, user=user).first()
    if not wallet:
        raise DomainError("Wallet not found.", code="not_found", status_code=404)

    fee = compute_fee(amount)
    tx = Transaction.objects.create(
        user=user,
        tx_type="Mobile Money OUT",
        from_label=f"{user.name or user.phone} Wallet",
        to_label=destination,
        from_wallet=wallet,
        amount=amount,
        fee=fee,
        channel=channel,
        currency=wallet.currency,
        idempotency_key=idempotency_key,
        status=Transaction.Status.PROCESSING,
    )
    post_debit(wallet, amount + fee, f"Cash out to {destination}", transaction=tx)

    from providers.mobile_money import mobile_money_provider

    result = mobile_money_provider.payout(destination, amount, reference=tx.id)
    tx.provider_ref = result.reference
    tx.status = Transaction.Status.COMPLETED if result.success else Transaction.Status.FAILED
    tx.save(update_fields=["provider_ref", "status"])
    return tx
