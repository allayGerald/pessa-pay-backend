import secrets
from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from rest_framework_simplejwt.tokens import RefreshToken

from providers.sms import sms_provider

from .models import OTPCode, User


def issue_tokens(user: User) -> dict:
    refresh = RefreshToken.for_user(user)
    return {"access_token": str(refresh.access_token), "refresh_token": str(refresh)}


def generate_otp(phone: str, purpose: str) -> tuple[OTPCode, str]:
    code = f"{secrets.randbelow(10**6):06d}"
    otp = OTPCode(
        phone=phone,
        purpose=purpose,
        expires_at=timezone.now() + timedelta(seconds=settings.OTP_TTL_SECONDS),
    )
    otp.set_code(code)
    otp.save()
    sms_provider.send_otp(phone, code)
    return otp, code


def verify_otp(phone: str, code: str, purpose: str) -> bool:
    otp = (
        OTPCode.objects.filter(phone=phone, purpose=purpose, consumed=False)
        .order_by("-created_at")
        .first()
    )
    if not otp or not otp.is_valid():
        return False
    otp.attempts += 1
    if not otp.check_code(code):
        otp.save(update_fields=["attempts"])
        return False
    otp.consumed = True
    otp.save(update_fields=["consumed", "attempts"])
    return True
