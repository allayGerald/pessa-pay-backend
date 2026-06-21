from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from common.exceptions import DomainError
from common.idempotency import IdempotencyMixin

from . import services
from .models import Transaction
from .serializers import (
    AddMoneyPayloadSerializer,
    CashOutPayloadSerializer,
    TransactionSerializer,
    TransferPayloadSerializer,
)


class TransactionListView(ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = TransactionSerializer

    def get_queryset(self):
        qs = self.request.user.transactions.all()
        tx_type = self.request.query_params.get("type")
        if tx_type:
            qs = qs.filter(tx_type__iexact=tx_type)
        return qs


class TransactionDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=TransactionSerializer, tags=["transactions"])
    def get(self, request, tx_id):
        tx = Transaction.objects.filter(id=tx_id, user=request.user).first()
        if not tx:
            raise DomainError("Transaction not found.", code="not_found", status_code=404)
        return Response(TransactionSerializer(tx).data)


class _MoneyView(IdempotencyMixin, APIView):
    permission_classes = [IsAuthenticated]
    payload_serializer = None

    def execute(self, request, data):  # pragma: no cover - overridden
        raise NotImplementedError

    def post(self, request):
        replay = self.replay_or_none(request)
        if replay is not None:
            return replay
        serializer = self.payload_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        tx = self.execute(request, serializer.validated_data)
        body = TransactionSerializer(tx).data
        self.store_idempotent_response(request, body, status.HTTP_201_CREATED)
        return Response(body, status=status.HTTP_201_CREATED)


class TransferView(_MoneyView):
    payload_serializer = TransferPayloadSerializer

    @extend_schema(request=TransferPayloadSerializer, responses=TransactionSerializer, tags=["transactions"])
    def post(self, request):
        return super().post(request)

    def execute(self, request, data):
        return services.transfer(
            request.user,
            data["from_wallet_id"],
            data["amount"],
            to_wallet_id=data.get("to_wallet_id"),
            to_phone=data.get("to_phone"),
            description=data.get("description", ""),
            channel=data.get("channel", "Mobile App"),
            idempotency_key=data["idempotency_key"],
        )


class AddMoneyView(_MoneyView):
    payload_serializer = AddMoneyPayloadSerializer

    @extend_schema(request=AddMoneyPayloadSerializer, responses=TransactionSerializer, tags=["transactions"])
    def post(self, request):
        return super().post(request)

    def execute(self, request, data):
        return services.add_money(
            request.user, data["wallet_id"], data["source"], data["amount"],
            idempotency_key=data["idempotency_key"],
        )


class CashOutView(_MoneyView):
    payload_serializer = CashOutPayloadSerializer

    @extend_schema(request=CashOutPayloadSerializer, responses=TransactionSerializer, tags=["transactions"])
    def post(self, request):
        return super().post(request)

    def execute(self, request, data):
        return services.cash_out(
            request.user, data["wallet_id"], data["destination"], data["amount"],
            idempotency_key=data["idempotency_key"],
        )
