import uuid

from .base import ProviderResult

SUPPORTED = {"mpesa", "airtel", "tigopesa", "halopesa"}


class MockMobileMoneyProvider:
    """Stub mobile-money rails (M-Pesa, Airtel, Tigo Pesa, Halopesa).

    Always succeeds for supported channels; returns a provider reference so
    callers can persist it. Replace with real STK-push/B2C adapters later.
    """

    def collect(self, source: str, amount, reference: str) -> ProviderResult:
        return ProviderResult(success=True, reference=f"mm_in_{uuid.uuid4().hex[:12]}", message="collected")

    def payout(self, destination: str, amount, reference: str) -> ProviderResult:
        return ProviderResult(success=True, reference=f"mm_out_{uuid.uuid4().hex[:12]}", message="paid")


mobile_money_provider = MockMobileMoneyProvider()
