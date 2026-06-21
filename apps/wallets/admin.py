from django.contrib import admin

from .models import LedgerEntry, Wallet


@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "currency", "balance", "locked_balance", "is_frozen")
    list_filter = ("currency", "is_frozen", "is_primary")
    search_fields = ("user__phone", "user__name")


@admin.register(LedgerEntry)
class LedgerEntryAdmin(admin.ModelAdmin):
    list_display = ("id", "wallet", "entry_type", "amount", "running_balance", "created_at")
    list_filter = ("entry_type",)
