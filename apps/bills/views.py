from django.db import transaction as db_transaction
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.transactions.models import Transaction
from apps.wallets.models import Wallet
from apps.wallets.services import post_debit
from common.exceptions import DomainError
from common.idempotency import IdempotencyMixin
from common.money import to_money
from providers.bills import biller_provider

from .models import Biller, BillCategory, BillPayment
from .serializers import (
    BillCategorySerializer,
    BillerSerializer,
    BillPaymentSerializer,
    PayPayloadSerializer,
    ValidatePayloadSerializer,
    ValidateResultSerializer,
)


class CategoryListView(ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = BillCategorySerializer
    pagination_class = None
    queryset = BillCategory.objects.all()


class BillerListView(ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = BillerSerializer
    pagination_class = None

    def get_queryset(self):
        return Biller.objects.filter(category_id=self.kwargs["category_id"], active=True)


class ValidateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=ValidatePayloadSerializer, responses=ValidateResultSerializer, tags=["bills"])
    def post(self, request):
        serializer = ValidatePayloadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        result = biller_provider.validate(data["biller_id"], data["account_number"])
        if not result.success:
            raise DomainError("Invalid biller account.", code="invalid_account")
        return Response({"valid": True, "account_name": result.raw["account_name"]})


class PayView(IdempotencyMixin, APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=PayPayloadSerializer, responses=BillPaymentSerializer, tags=["bills"])
    def post(self, request):
        replay = self.replay_or_none(request)
        if replay is not None:
            return replay

        serializer = PayPayloadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        biller = Biller.objects.filter(id=data["biller_id"], active=True).first()
        if not biller:
            raise DomainError("Biller not found.", code="not_found", status_code=404)
        wallet = Wallet.objects.filter(id=data["wallet_id"], user=request.user).first()
        if not wallet:
            raise DomainError("Wallet not found.", code="not_found", status_code=404)

        amount = to_money(data["amount"])
        if amount <= 0:
            raise DomainError("Amount must be positive.", code="invalid_amount")

        with db_transaction.atomic():
            tx = Transaction.objects.create(
                user=request.user,
                tx_type="Bill Payment",
                from_label=request.user.name or request.user.phone,
                to_label=biller.name,
                from_wallet=wallet,
                amount=amount,
                channel="Mobile App",
                currency=wallet.currency,
                ref=f"{biller.name} {data['account_number']}",
                idempotency_key=data["idempotency_key"],
            )
            post_debit(wallet, amount, f"Bill payment to {biller.name}", transaction=tx)
            result = biller_provider.pay(biller.id, data["account_number"], amount, reference=tx.id)
            payment = BillPayment.objects.create(
                user=request.user,
                biller=biller,
                account_number=data["account_number"],
                amount=amount,
                status=BillPayment.Status.COMPLETED if result.success else BillPayment.Status.FAILED,
                transaction=tx,
            )

        body = BillPaymentSerializer(payment).data
        self.store_idempotent_response(request, body, status.HTTP_201_CREATED)
        return Response(body, status=status.HTTP_201_CREATED)


class HistoryView(ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = BillPaymentSerializer
    pagination_class = None

    def get_queryset(self):
        return self.request.user.bill_payments.all()
