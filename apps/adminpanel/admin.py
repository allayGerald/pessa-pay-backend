from django.contrib import admin

from .models import AMLAlert, AuditLog, Dispute, Merchant

admin.site.register(Merchant)
admin.site.register(Dispute)
admin.site.register(AMLAlert)
admin.site.register(AuditLog)
