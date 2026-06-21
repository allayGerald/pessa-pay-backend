from django.conf import settings
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.generics import ListAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from common.exceptions import DomainError

from .models import Device, KYCDocument, User
from .serializers import (
    AccessTokenSerializer,
    ChangedSerializer,
    ChangePinSerializer,
    DeviceSerializer,
    KYCDocumentSerializer,
    KYCStatusSerializer,
    LoginSerializer,
    OTPSentSerializer,
    RefreshSerializer,
    RevokedSerializer,
    RevokeSerializer,
    SendOTPSerializer,
    TokenPairSerializer,
    UserProfileSerializer,
    VerifyOTPSerializer,
)
from .services import generate_otp, issue_tokens, verify_otp


class SendOTPView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(request=SendOTPSerializer, responses=OTPSentSerializer, tags=["auth"])
    def post(self, request):
        serializer = SendOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        phone = serializer.validated_data["phone"]
        _, code = generate_otp(phone, "signup")
        data = {"sent": True}
        if settings.OTP_DEBUG_RETURN_CODE:
            data["debug_code"] = code
        return Response(data)


class VerifyOTPView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(request=VerifyOTPSerializer, responses=TokenPairSerializer, tags=["auth"])
    def post(self, request):
        serializer = VerifyOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        if not verify_otp(data["phone"], data["otp"], data["purpose"]):
            raise DomainError("Invalid or expired code.", code="invalid_otp")

        user, _ = User.objects.get_or_create(phone=data["phone"])
        user.phone_verified = True
        user.save(update_fields=["phone_verified"])
        return Response(issue_tokens(user))


class LoginView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(request=LoginSerializer, responses=TokenPairSerializer, tags=["auth"])
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user = User.objects.filter(phone=data["phone"]).first()
        if not user or not user.check_pin(data["pin_hash"]):
            raise DomainError("Invalid phone or PIN.", code="invalid_credentials", status_code=401)
        if not user.is_active:
            raise DomainError("Account is inactive.", code="account_inactive", status_code=403)
        return Response(issue_tokens(user))


class RefreshView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(request=RefreshSerializer, responses=AccessTokenSerializer, tags=["auth"])
    def post(self, request):
        serializer = RefreshSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            refresh = RefreshToken(serializer.validated_data["refresh_token"])
            return Response({"access_token": str(refresh.access_token)})
        except TokenError:
            raise DomainError("Invalid refresh token.", code="invalid_token", status_code=401)


class RevokeView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(request=RevokeSerializer, responses=RevokedSerializer, tags=["auth"])
    def post(self, request):
        serializer = RevokeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response({"revoked": True})


class ChangePinView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=ChangePinSerializer, responses=ChangedSerializer, tags=["auth"])
    def post(self, request):
        serializer = ChangePinSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user = request.user
        if user.has_pin and not user.check_pin(data.get("current_pin_hash") or ""):
            raise DomainError("Current PIN is incorrect.", code="invalid_pin")
        user.set_pin(data["new_pin_hash"])
        user.save(update_fields=["pin_hash", "updated_at"])
        return Response({"changed": True})


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=UserProfileSerializer, tags=["profile"])
    def get(self, request):
        return Response(UserProfileSerializer(request.user).data)

    @extend_schema(request=UserProfileSerializer, responses=UserProfileSerializer, tags=["profile"])
    def put(self, request):
        serializer = UserProfileSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class KYCStatusView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=KYCStatusSerializer, tags=["kyc"])
    def get(self, request):
        latest = request.user.kyc_documents.first()
        payload = {
            "tier": request.user.tier,
            "status": request.user.kyc_status,
            "submitted_at": latest.submitted_at if latest else None,
            "verified_at": latest.verified_at if latest else None,
        }
        return Response(KYCStatusSerializer(payload).data)


class KYCDocumentUploadView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=KYCDocumentSerializer, responses=KYCDocumentSerializer, tags=["kyc"])
    def post(self, request):
        serializer = KYCDocumentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        document = serializer.save(user=request.user)
        if request.user.kyc_status == User.KYC.PENDING:
            request.user.kyc_status = User.KYC.REVIEW
            request.user.save(update_fields=["kyc_status", "updated_at"])
        return Response(
            {"status": document.status, "document_id": str(document.id)},
            status=status.HTTP_201_CREATED,
        )


class DeviceListView(ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = DeviceSerializer
    pagination_class = None

    def get_queryset(self):
        return self.request.user.devices.all()


class DeviceRevokeView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=None, tags=["devices"])
    def delete(self, request, device_id):
        deleted, _ = Device.objects.filter(id=device_id, user=request.user).delete()
        if not deleted:
            raise DomainError("Device not found.", code="not_found", status_code=404)
        return Response({"revoked": True})
