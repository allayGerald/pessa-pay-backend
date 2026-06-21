from django.urls import path

from . import views

urlpatterns = [
    path("wallets", views.WalletListView.as_view()),
    path("wallets/<uuid:wallet_id>", views.WalletDetailView.as_view()),
    path("wallets/<uuid:wallet_id>/statement", views.WalletStatementView.as_view()),
]
