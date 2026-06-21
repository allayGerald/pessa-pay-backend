from rest_framework import serializers

from apps.accounts.models import User

from .models import AMLAlert, AuditLog, Dispute, Merchant


class AdminUserSerializer(serializers.ModelSerializer):
    status = serializers.CharField(source="kyc_status")

    class Meta:
        model = User
        fields = ["id", "name", "phone", "email", "tier", "status", "role", "is_active", "created_at"]


class KYCDecisionSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=["approve", "reject"])
    tier = serializers.IntegerField(required=False, min_value=0, max_value=2)


class MerchantSerializer(serializers.ModelSerializer):
    class Meta:
        model = Merchant
        fields = ["id", "name", "category", "phone", "email", "location",
                  "status", "kyc_tier", "verified", "joined"]


class DisputeSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source="user.name", read_only=True)
    tx_id = serializers.CharField(source="transaction_id", read_only=True)

    class Meta:
        model = Dispute
        fields = ["id", "tx_id", "user_name", "type", "description", "amount",
                  "status", "assigned_to", "resolution", "opened_at", "updated_at"]


class AMLAlertSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="user.name", read_only=True)
    phone = serializers.CharField(source="user.phone", read_only=True)

    class Meta:
        model = AMLAlert
        fields = ["id", "name", "phone", "type", "description", "risk", "status", "rule", "score", "created_at"]


class AuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLog
        fields = ["id", "actor", "actor_role", "action", "target", "before",
                  "after", "ip", "device", "category", "created_at"]
