from rest_framework import serializers

from .models import BillCategory, Biller, BillPayment


class BillCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = BillCategory
        fields = ["id", "name", "icon"]


class BillerSerializer(serializers.ModelSerializer):
    category_id = serializers.IntegerField(source="category.id", read_only=True)

    class Meta:
        model = Biller
        fields = ["id", "name", "category_id", "account_format"]


class BillPaymentSerializer(serializers.ModelSerializer):
    biller_name = serializers.CharField(source="biller.name", read_only=True)

    class Meta:
        model = BillPayment
        fields = ["id", "biller_name", "account_number", "amount", "status", "paid_at"]


class ValidatePayloadSerializer(serializers.Serializer):
    biller_id = serializers.IntegerField()
    account_number = serializers.CharField()


class ValidateResultSerializer(serializers.Serializer):
    valid = serializers.BooleanField()
    account_name = serializers.CharField()


class PayPayloadSerializer(serializers.Serializer):
    biller_id = serializers.IntegerField()
    account_number = serializers.CharField()
    amount = serializers.DecimalField(max_digits=18, decimal_places=2)
    wallet_id = serializers.UUIDField()
    idempotency_key = serializers.CharField(max_length=80)
