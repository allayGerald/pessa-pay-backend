import uuid
from decimal import Decimal

from django.conf import settings
from django.db import models


class Wallet(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="wallets", on_delete=models.CASCADE)
    currency = models.CharField(max_length=3, default="TZS")
    balance = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    locked_balance = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    is_primary = models.BooleanField(default=False)
    is_frozen = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_primary", "currency"]
        constraints = [
            models.UniqueConstraint(fields=["user", "currency"], name="uniq_user_currency_wallet"),
        ]

    def __str__(self):
        return f"{self.user} · {self.currency} {self.balance}"

    @property
    def available_balance(self) -> Decimal:
        return self.balance - self.locked_balance


class LedgerEntry(models.Model):
    """Immutable double-entry record. Every balance change posts a row here."""

    class EntryType(models.TextChoices):
        DEBIT = "D", "Debit"
        CREDIT = "C", "Credit"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    wallet = models.ForeignKey(Wallet, related_name="entries", on_delete=models.PROTECT)
    entry_type = models.CharField(max_length=1, choices=EntryType.choices)
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    running_balance = models.DecimalField(max_digits=18, decimal_places=2)
    narration = models.CharField(max_length=255, blank=True)
    transaction = models.ForeignKey(
        "transactions.Transaction",
        related_name="ledger_entries",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["wallet", "-created_at"])]
