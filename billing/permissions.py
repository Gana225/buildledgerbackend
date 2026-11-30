from rest_framework.permissions import IsAuthenticated, SAFE_METHODS
from django.utils import timezone
from .models import Entitlement

class SubscriptionPermission(IsAuthenticated):
    message = 'Subscription required to modify data. Your existing data remains readable.'
    def has_permission(self, request, view):
        return super().has_permission(request, view) and (request.method in SAFE_METHODS or Entitlement.objects.filter(user=request.user, expires__gt=timezone.now()).exists())
