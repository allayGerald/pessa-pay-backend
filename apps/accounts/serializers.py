from rest_framework import serializers

from .models import Device, KYCDocument, User


class SendOTPSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=20)


class VerifyOTPSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=20)
    otp = serializers.CharField(max_length=6)
    purpose = serializers.CharField(max_length=20, default="signup")


class LoginSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=20)
    pin_hash = serializers.CharField(max_length=128)


class RefreshSerializer(serializers.Serializer):
    refresh_token = serializers.CharField()


class RevokeSerializer(serializers.Serializer):
    refresh_token = serializers.CharField()


class ChangePinSerializer(serializers.Serializer):
    current_pin_hash = serializers.CharField(max_length=128, allow_blank=True, required=False)
    new_pin_hash = serializers.CharField(max_length=128)


class TokenPairSerializer(serializers.Serializer):
    access_token = serializers.CharField()
    refresh_token = serializers.CharField()


class AccessTokenSerializer(serializers.Serializer):
    access_token = serializers.CharField()


class OTPSentSerializer(serializers.Serializer):
    sent = serializers.BooleanField()
    debug_code = serializers.CharField(required=False)


class ChangedSerializer(serializers.Serializer):
    changed = serializers.BooleanField()


class RevokedSerializer(serializers.Serializer):
    revoked = serializers.BooleanField()


class UserProfileSerializer(serializers.ModelSerializer):
    kyc_status = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = ["id", "name", "phone", "email", "tier", "kyc_status"]
        read_only_fields = ["id", "phone", "tier", "kyc_status"]


class KYCStatusSerializer(serializers.Serializer):
    tier = serializers.IntegerField()
    status = serializers.CharField()
    submitted_at = serializers.DateTimeField(required=False, allow_null=True)
    verified_at = serializers.DateTimeField(required=False, allow_null=True)


class KYCDocumentSerializer(serializers.ModelSerializer):
    document_id = serializers.UUIDField(source="id", read_only=True)

    class Meta:
        model = KYCDocument
        fields = ["document_id", "doc_type", "file", "status"]
        extra_kwargs = {"file": {"write_only": True}, "doc_type": {"required": True}}


class DeviceSerializer(serializers.ModelSerializer):
    current = serializers.SerializerMethodField()

    class Meta:
        model = Device
        fields = ["id", "name", "platform", "last_active", "current"]

    def get_current(self, obj) -> bool:
        return obj.trusted
