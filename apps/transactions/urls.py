from django.urls import path

from . import views

urlpatterns = [
    path("transactions", views.TransactionListView.as_view()),
    path("transactions/transfer", views.TransferView.as_view()),
    path("transactions/add-money", views.AddMoneyView.as_view()),
    path("transactions/cash-out", views.CashOutView.as_view()),
    path("transactions/<str:tx_id>", views.TransactionDetailView.as_view()),
]
