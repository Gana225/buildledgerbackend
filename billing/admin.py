from django.contrib import admin

from .models import Payment

class CustomPayment(admin.ModelAdmin):
    list_display = ["user", "payment_id", "amount"]


admin.site.register(Payment, CustomPayment)
from .models import Plan, Entitlement


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ('id', 'months', 'price', 'offer_price', 'enabled')
    list_editable = ('price', 'offer_price', 'enabled')
    list_filter = ('enabled',)
    ordering = ('months',)


@admin.register(Entitlement)
class EntitlementAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'expires')
    list_editable = ('expires',)
    search_fields = ('user__username', 'user__email')
    autocomplete_fields = ('user',)
    ordering = ('-expires',)
