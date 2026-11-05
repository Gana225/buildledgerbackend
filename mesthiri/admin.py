from django.contrib import admin
from django.db.models import Sum
from .models import Mesthiri, MesthiriAssignment, MesthiriEntry, MesthiriPayment


@admin.register(Mesthiri)
class MesthiriAdmin(admin.ModelAdmin):

    list_display = [
        "id",
        "name",
        "current_site",
        "is_active",
        "created_at",
    ]

    list_filter = [
        "is_active",
    ]

    search_fields = [
        "name",
        "user__email",
    ]

    @admin.display(description="Current site")
    def current_site(self, obj):
        assignment = obj.assignments.filter(end_date__isnull=True).select_related("site").first()
        return assignment.site if assignment else None


@admin.register(MesthiriAssignment)
class MesthiriAssignmentAdmin(admin.ModelAdmin):
    list_display = ["id", "mesthiri", "site", "start_date", "end_date"]
    list_filter = ["site", "start_date", "end_date"]
    search_fields = ["mesthiri__name", "site__name", "site__code"]


@admin.register(MesthiriEntry)
class MesthiriEntryAdmin(admin.ModelAdmin):

    list_display = [
        "id",
        "mesthiri",
        "date",
        "wage",
        "remaining",
    ]

    list_filter = [
        "date",
    ]

    search_fields = [
        "mesthiri__name",
    ]

    @admin.display(description="Remaining")
    def remaining(self, obj):
        # Sum up all payments made to this labour for this site on this specific day
        total_paid_today = obj.mesthiri.payments.filter(
            site=obj.site,
            payment_date=obj.date
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        return obj.wage - total_paid_today


@admin.register(MesthiriPayment)
class LabourPaymentDisplay(admin.ModelAdmin):
    list_display = ["mesthiri", "site", "amount", "payment_date", "notes"]
