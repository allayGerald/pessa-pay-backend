import uuid

from django.conf import settings
from django.db import models


class BillCategory(models.Model):
    name = models.CharField(max_length=80, unique=True)
    icon = models.CharField(max_length=40, blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "bill categories"

    def __str__(self):
        return self.name


class Biller(models.Model):
    name = models.CharField(max_length=120)
    category = models.ForeignKey(BillCategory, related_name="billers", on_delete=models.CASCADE)
    account_format = models.CharField(max_length=120, blank=True)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class BillPayment(models.Model):
    class Status(models.TextChoices):
        COMPLETED = "Completed", "Completed"
        FAILED = "Failed", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="bill_payments", on_delete=models.PROTECT)
    biller = models.ForeignKey(Biller, related_name="payments", on_delete=models.PROTECT)
    account_number = models.CharField(max_length=80)
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.COMPLETED)
    transaction = models.ForeignKey(
        "transactions.Transaction", null=True, blank=True, on_delete=models.PROTECT
    )
    paid_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-paid_at"]
