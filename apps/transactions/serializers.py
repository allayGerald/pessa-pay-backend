from rest_framework import serializers

from .models import Transaction


class TransactionSerializer(serializers.ModelSerializer):
    type = serializers.CharField(source="tx_type")
    from_ = serializers.CharField(source="from_label")
    to = serializers.CharField(source="to_label")
    time = serializers.SerializerMethodField()
    date = serializers.SerializerMethodField()

    class Meta:
        model = Transaction
        fields = ["id", "type", "from_", "to", "amount", "fee", "channel",
                  "status", "time", "date", "currency", "ref", "flagged"]

    def get_time(self, obj):
        return obj.created_at.strftime("%H:%M:%S")

    def get_date(self, obj):
        return obj.created_at.strftime("%d %b %Y")

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["from"] = data.pop("from_")
        return data


class TransferPayloadSerializer(serializers.Serializer):
    from_wallet_id = serializers.UUIDField()
    to_wallet_id = serializers.UUIDField(required=False)
    to_phone = serializers.CharField(required=False)
    amount = serializers.DecimalField(max_digits=18, decimal_places=2)
    idempotency_key = serializers.CharField(max_length=80)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    channel = serializers.CharField(required=False, default="Mobile App")


class AddMoneyPayloadSerializer(serializers.Serializer):
    wallet_id = serializers.UUIDField()
    source = serializers.CharField()
    amount = serializers.DecimalField(max_digits=18, decimal_places=2)
    idempotency_key = serializers.CharField(max_length=80)


class CashOutPayloadSerializer(serializers.Serializer):
    wallet_id = serializers.UUIDField()
    destination = serializers.CharField()
    amount = serializers.DecimalField(max_digits=18, decimal_places=2)
    idempotency_key = serializers.CharField(max_length=80)
