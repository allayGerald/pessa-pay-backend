from django.urls import path

from . import views

urlpatterns = [
    path("bills/categories", views.CategoryListView.as_view()),
    path("bills/billers/<int:category_id>", views.BillerListView.as_view()),
    path("bills/validate", views.ValidateView.as_view()),
    path("bills/pay", views.PayView.as_view()),
    path("bills/history", views.HistoryView.as_view()),
]
