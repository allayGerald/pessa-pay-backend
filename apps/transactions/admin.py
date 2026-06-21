from django.contrib import admin

from .models import IdempotencyRecord, Transaction


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ("id", "tx_type", "from_label", "to_label", "amount", "fee", "status", "flagged", "created_at")
    list_filter = ("status", "tx_type", "flagged", "currency")
    search_fields = ("id", "from_label", "to_label", "ref")


admin.site.register(IdempotencyRecord)
