import uuid

from .base import ProviderResult


class MockBillerProvider:
    """Stub bill-aggregator (Selcom-style) for validation and payment."""

    def validate(self, biller_id: int, account_number: str) -> ProviderResult:
        valid = len(account_number) >= 4
        return ProviderResult(
            success=valid,
            reference=f"acct_{account_number}",
            message="valid" if valid else "invalid_account",
            raw={"account_name": "Verified Customer"} if valid else None,
        )

    def pay(self, biller_id: int, account_number: str, amount, reference: str) -> ProviderResult:
        return ProviderResult(success=True, reference=f"bill_{uuid.uuid4().hex[:12]}", message="paid")


biller_provider = MockBillerProvider()
