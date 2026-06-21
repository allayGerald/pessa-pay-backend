import secrets
import uuid
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone


def generate_tx_id() -> str:
    return f"PP{timezone.now():%Y%m%d}{secrets.randbelow(10**6):06d}"


class Transaction(models.Model):
    class Status(models.TextChoices):
        COMPLETED = "Completed", "Completed"
        PROCESSING = "Processing", "Processing"
        FAILED = "Failed", "Failed"
        REVERSED = "Reversed", "Reversed"

    id = models.CharField(primary_key=True, max_length=24, default=generate_tx_id, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="transactions", on_delete=models.PROTECT)
    tx_type = models.CharField(max_length=40)
    from_label = models.CharField(max_length=120, blank=True)
    to_label = models.CharField(max_length=120, blank=True)
    from_wallet = models.ForeignKey(
        "wallets.Wallet", null=True, blank=True, related_name="outgoing", on_delete=models.PROTECT
    )
    to_wallet = models.ForeignKey(
        "wallets.Wallet", null=True, blank=True, related_name="incoming", on_delete=models.PROTECT
    )
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    fee = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    channel = models.CharField(max_length=40, default="Mobile App")
    currency = models.CharField(max_length=3, default="TZS")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.COMPLETED)
    ref = models.CharField(max_length=255, blank=True)
    flagged = models.BooleanField(default=False)
    idempotency_key = models.CharField(max_length=80, blank=True)
    provider_ref = models.CharField(max_length=80, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "-created_at"]),
            models.Index(fields=["tx_type"]),
        ]

    def __str__(self):
        return f"{self.id} · {self.tx_type} · {self.amount}"


class IdempotencyRecord(models.Model):
    """Stores the first response for an (user, key) pair to replay on retries."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="idempotency_keys", on_delete=models.CASCADE)
    key = models.CharField(max_length=80)
    response_body = models.JSONField()
    status_code = models.PositiveSmallIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "key"], name="uniq_user_idempotency_key"),
        ]
