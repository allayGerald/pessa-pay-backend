from django.contrib import admin

from .models import Biller, BillCategory, BillPayment

admin.site.register(BillCategory)
admin.site.register(Biller)
admin.site.register(BillPayment)
