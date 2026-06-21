from django.urls import path

from . import views

auth_urls = [
    path("auth/otp/send", views.SendOTPView.as_view()),
    path("auth/otp/verify", views.VerifyOTPView.as_view()),
    path("auth/login", views.LoginView.as_view()),
    path("auth/token/refresh", views.RefreshView.as_view()),
    path("auth/token/revoke", views.RevokeView.as_view()),
    path("auth/pin/change", views.ChangePinView.as_view()),
]

profile_urls = [
    path("profile", views.ProfileView.as_view()),
    path("kyc/status", views.KYCStatusView.as_view()),
    path("kyc/documents", views.KYCDocumentUploadView.as_view()),
    path("devices", views.DeviceListView.as_view()),
    path("devices/<uuid:device_id>", views.DeviceRevokeView.as_view()),
]

urlpatterns = auth_urls + profile_urls
