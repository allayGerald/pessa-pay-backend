from django.urls import path

from . import views

urlpatterns = [
    path("notifications", views.NotificationListView.as_view()),
    path("notifications/<uuid:notification_id>/read", views.NotificationReadView.as_view()),
]
