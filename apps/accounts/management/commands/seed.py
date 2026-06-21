from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.accounts.models import User
from apps.adminpanel.models import AMLAlert, Dispute, Merchant
from apps.bills.models import Biller, BillCategory
from apps.notifications.models import Notification
from apps.wallets.services import post_credit

DEMO_PIN = "1234"


class Command(BaseCommand):
    help = "Seed demo data mirroring the frontend mock layer."

    @transaction.atomic
    def handle(self, *args, **options):
        self._seed_users()
        self._seed_bills()
        self._seed_merchants()
        self._seed_compliance()
        self.stdout.write(self.style.SUCCESS("Seed complete. Demo PIN for all users: 1234"))

    def _seed_users(self):
        admin, created = User.objects.get_or_create(
            phone="+255700000000",
            defaults={"name": "Platform Admin", "is_staff": True, "is_superuser": True,
                      "kyc_status": User.KYC.VERIFIED, "tier": 2},
        )
        if created:
            admin.set_pin(DEMO_PIN)
            admin.set_password(DEMO_PIN)
            admin.save()

        demo_customers = [
            ("+255712345678", "Aisha Mwangi", User.KYC.VERIFIED, 2, Decimal("1285400")),
            ("+255756234890", "Zawadi Rashid", User.KYC.VERIFIED, 1, Decimal("85000")),
            ("+255742567123", "Hamisi Juma", User.KYC.REVIEW, 1, Decimal("234500")),
            ("+255769012345", "Said Kombo", User.KYC.FLAGGED, 2, Decimal("4821000")),
        ]
        for phone, name, kyc, tier, balance in demo_customers:
            user, created = User.objects.get_or_create(
                phone=phone,
                defaults={"name": name, "kyc_status": kyc, "tier": tier, "phone_verified": True},
            )
            if created:
                user.set_pin(DEMO_PIN)
                user.save()
                Notification.objects.create(
                    user=user, type="security", title="Welcome to PessaPay",
                    body="Your account is ready. Keep your PIN secret.",
                )
            wallet = user.wallets.first()
            if wallet and balance and wallet.balance == 0:
                post_credit(wallet, balance, "Opening balance")

    def _seed_bills(self):
        catalog = {
            "Electricity": ["TANESCO (LUKU)"],
            "Water": ["DAWASCO"],
            "TV": ["DStv", "Azam TV"],
            "Internet": ["TTCL Fiber"],
        }
        for index, (name, billers) in enumerate(catalog.items(), start=1):
            category, _ = BillCategory.objects.get_or_create(name=name, defaults={"icon": name.lower()})
            for biller_name in billers:
                Biller.objects.get_or_create(name=biller_name, category=category)

    def _seed_merchants(self):
        merchants = [
            ("MER-0042", "Jumia Online", "E-commerce", Merchant.Status.ACTIVE, 2, True),
            ("MER-0041", "Mlimani City Food Court", "Food & Dining", Merchant.Status.ACTIVE, 2, True),
            ("MER-0037", "Masomo Restaurant", "Food & Dining", Merchant.Status.PENDING, 1, False),
        ]
        for mid, name, category, status, tier, verified in merchants:
            Merchant.objects.get_or_create(
                id=mid,
                defaults={"name": name, "category": category, "status": status,
                          "kyc_tier": tier, "verified": verified},
            )

    def _seed_compliance(self):
        flagged = User.objects.filter(kyc_status=User.KYC.FLAGGED).first()
        if flagged and not flagged.aml_alerts.exists():
            AMLAlert.objects.create(
                user=flagged, type="High velocity",
                description="47 transactions in 2 hours, TZS 4.8M total movement",
                risk=AMLAlert.Risk.HIGH, status=AMLAlert.Status.OPEN, rule="RULE-VEL-003", score=92,
            )
            Dispute.objects.create(
                user=flagged, type="Unauthorized transaction",
                description="Did not authorize this transfer.", amount=Decimal("1200000"),
                status=Dispute.Status.UNDER_REVIEW, assigned_to="ops@pessapay.co.tz",
            )
