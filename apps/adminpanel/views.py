from django.db.models import Count, Sum
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework.generics import ListAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.transactions.models import Transaction
from apps.transactions.serializers import TransactionSerializer
from common.exceptions import DomainError
from common.permissions import IsStaff

from . import services
from .models import AMLAlert, AuditLog, Dispute, Merchant
from .serializers import (
    AdminUserSerializer,
    AMLAlertSerializer,
    AuditLogSerializer,
    DisputeSerializer,
    KYCDecisionSerializer,
    MerchantSerializer,
)


class DashboardView(APIView):
    permission_classes = [IsStaff]

    @extend_schema(tags=["admin"])
    def get(self, request):
        agg = Transaction.objects.aggregate(volume=Sum("amount"), count=Count("id"))
        return Response({
            "users_total": User.objects.count(),
            "users_pending_kyc": User.objects.filter(kyc_status=User.KYC.REVIEW).count(),
            "transactions_count": agg["count"] or 0,
            "transactions_volume": agg["volume"] or 0,
            "open_disputes": Dispute.objects.filter(status=Dispute.Status.OPEN).count(),
            "open_aml_alerts": AMLAlert.objects.filter(status=AMLAlert.Status.OPEN).count(),
            "timestamp": timezone.now().isoformat(),
        })


class AdminUserListView(ListAPIView):
    permission_classes = [IsStaff]
    serializer_class = AdminUserSerializer

    def get_queryset(self):
        qs = User.objects.all()
        status_filter = self.request.query_params.get("status")
        if status_filter:
            qs = qs.filter(kyc_status=status_filter)
        return qs


class KYCDecisionView(APIView):
    permission_classes = [IsStaff]

    @extend_schema(request=KYCDecisionSerializer, tags=["admin"])
    def post(self, request, user_id):
        user = User.objects.filter(id=user_id).first()
        if not user:
            raise DomainError("User not found.", code="not_found", status_code=404)
        serializer = KYCDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        before = {"kyc_status": user.kyc_status, "tier": user.tier}
        if data["decision"] == "approve":
            user.kyc_status = User.KYC.VERIFIED
            user.tier = data.get("tier", max(user.tier, 1))
        else:
            user.kyc_status = User.KYC.REJECTED
        user.save(update_fields=["kyc_status", "tier", "updated_at"])
        services.record_audit(
            request.user, f"KYC_{data['decision'].upper()}", str(user.id),
            before=before, after={"kyc_status": user.kyc_status, "tier": user.tier}, category="KYC",
        )
        return Response(AdminUserSerializer(user).data)


class UserFreezeView(APIView):
    permission_classes = [IsStaff]

    @extend_schema(tags=["admin"])
    def post(self, request, user_id):
        user = User.objects.filter(id=user_id).first()
        if not user:
            raise DomainError("User not found.", code="not_found", status_code=404)
        freeze = bool(request.data.get("freeze", True))
        user.is_active = not freeze
        user.kyc_status = User.KYC.FROZEN if freeze else User.KYC.VERIFIED
        user.save(update_fields=["is_active", "kyc_status", "updated_at"])
        user.wallets.update(is_frozen=freeze)
        services.record_audit(
            request.user, "USER_FROZEN" if freeze else "USER_UNFROZEN", str(user.id), category="Compliance"
        )
        return Response(AdminUserSerializer(user).data)


class AdminTransactionListView(ListAPIView):
    permission_classes = [IsStaff]
    serializer_class = TransactionSerializer

    def get_queryset(self):
        qs = Transaction.objects.all()
        status_filter = self.request.query_params.get("status")
        if status_filter:
            qs = qs.filter(status=status_filter)
        if self.request.query_params.get("flagged") == "true":
            qs = qs.filter(flagged=True)
        return qs


class TransactionReverseView(APIView):
    permission_classes = [IsStaff]

    @extend_schema(responses=TransactionSerializer, tags=["admin"])
    def post(self, request, tx_id):
        tx = Transaction.objects.filter(id=tx_id).first()
        if not tx:
            raise DomainError("Transaction not found.", code="not_found", status_code=404)
        tx = services.reverse_transaction(tx, request.user)
        return Response(TransactionSerializer(tx).data)


class TransactionFlagView(APIView):
    permission_classes = [IsStaff]

    @extend_schema(responses=TransactionSerializer, tags=["admin"])
    def post(self, request, tx_id):
        tx = Transaction.objects.filter(id=tx_id).first()
        if not tx:
            raise DomainError("Transaction not found.", code="not_found", status_code=404)
        tx.flagged = bool(request.data.get("flagged", True))
        tx.save(update_fields=["flagged"])
        services.record_audit(request.user, "TRANSACTION_FLAGGED", tx.id, category="Transaction")
        return Response(TransactionSerializer(tx).data)


class MerchantListView(ListAPIView):
    permission_classes = [IsStaff]
    serializer_class = MerchantSerializer
    queryset = Merchant.objects.all()


class DisputeListView(ListAPIView):
    permission_classes = [IsStaff]
    serializer_class = DisputeSerializer
    queryset = Dispute.objects.select_related("user", "transaction").all()


class AMLAlertListView(ListAPIView):
    permission_classes = [IsStaff]
    serializer_class = AMLAlertSerializer
    queryset = AMLAlert.objects.select_related("user").all()


class AuditLogListView(ListAPIView):
    permission_classes = [IsStaff]
    serializer_class = AuditLogSerializer
    queryset = AuditLog.objects.all()
