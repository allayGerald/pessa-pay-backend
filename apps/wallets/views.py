from drf_spectacular.utils import extend_schema
from rest_framework.generics import ListAPIView, RetrieveAPIView
from rest_framework.permissions import IsAuthenticated

from .models import LedgerEntry, Wallet
from .serializers import LedgerEntrySerializer, WalletSerializer


class WalletListView(ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = WalletSerializer
    pagination_class = None

    def get_queryset(self):
        return self.request.user.wallets.all()


class WalletDetailView(RetrieveAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = WalletSerializer
    lookup_url_kwarg = "wallet_id"

    def get_queryset(self):
        return self.request.user.wallets.all()


class WalletStatementView(ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = LedgerEntrySerializer

    @extend_schema(tags=["wallets"])
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        wallet = Wallet.objects.filter(id=self.kwargs["wallet_id"], user=self.request.user).first()
        if not wallet:
            return LedgerEntry.objects.none()
        return wallet.entries.all()

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        response.data = {"entries": response.data}
        return response
