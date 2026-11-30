from django.conf import settings
from django.db import models

class Plan(models.Model):
    months = models.PositiveSmallIntegerField(unique=True)
    price = models.PositiveIntegerField(help_text='Price in paise')
    offer_price = models.PositiveIntegerField(null=True, blank=True)
    enabled = models.BooleanField(default=True)

class Entitlement(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    expires = models.DateTimeField()

class Payment(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    months = models.PositiveSmallIntegerField()
    amount = models.PositiveIntegerField()
    order_id = models.CharField(max_length=100, unique=True)
    payment_id = models.CharField(max_length=100, unique=True, null=True)
    created = models.DateTimeField(auto_now_add=True)
    paid = models.DateTimeField(null=True)
    failed = models.BooleanField(default=False)

    review_required = models.BooleanField(default=False)
