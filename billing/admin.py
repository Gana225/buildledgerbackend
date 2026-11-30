from django.contrib import admin

from .models import Payment

class CustomPayment(admin.ModelAdmin):
    list_display = ["user", "payment_id", "amount"]


admin.site.register(Payment, CustomPayment)