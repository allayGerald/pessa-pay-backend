from django.contrib import admin

from .models import Device, KYCDocument, OTPCode, User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("phone", "name", "tier", "kyc_status", "role", "is_staff", "created_at")
    list_filter = ("kyc_status", "role", "is_staff", "tier")
    search_fields = ("phone", "name", "email")


admin.site.register(Device)
admin.site.register(KYCDocument)
admin.site.register(OTPCode)
