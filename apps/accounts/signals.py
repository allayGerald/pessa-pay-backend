from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import User


@receiver(post_save, sender=User)
def create_primary_wallet(sender, instance, created, **kwargs):
    if not created:
        return
    from apps.wallets.models import Wallet

    Wallet.objects.get_or_create(
        user=instance,
        currency="TZS",
        defaults={"is_primary": True},
    )
