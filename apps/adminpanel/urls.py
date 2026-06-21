from django.urls import path

from . import views

urlpatterns = [
    path("admin/dashboard", views.DashboardView.as_view()),
    path("admin/users", views.AdminUserListView.as_view()),
    path("admin/users/<uuid:user_id>/kyc", views.KYCDecisionView.as_view()),
    path("admin/users/<uuid:user_id>/freeze", views.UserFreezeView.as_view()),
    path("admin/transactions", views.AdminTransactionListView.as_view()),
    path("admin/transactions/<str:tx_id>/reverse", views.TransactionReverseView.as_view()),
    path("admin/transactions/<str:tx_id>/flag", views.TransactionFlagView.as_view()),
    path("admin/merchants", views.MerchantListView.as_view()),
    path("admin/disputes", views.DisputeListView.as_view()),
    path("admin/aml-alerts", views.AMLAlertListView.as_view()),
    path("admin/audit-logs", views.AuditLogListView.as_view()),
]
