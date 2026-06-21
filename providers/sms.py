import logging

from .base import ProviderResult

logger = logging.getLogger("providers.sms")


class MockSMSProvider:
    """Stub SMS/OTP gateway. Logs instead of sending; swap for a real adapter."""

    def send_otp(self, phone: str, code: str) -> ProviderResult:
        logger.info("MOCK SMS to %s: your PessaPay code is %s", phone, code)
        return ProviderResult(success=True, reference=f"sms_{phone}", message="sent")


sms_provider = MockSMSProvider()
