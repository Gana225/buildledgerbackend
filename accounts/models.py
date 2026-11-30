from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    email = models.EmailField(unique=True)

    token_version = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.username

class SocialIdentity(models.Model):
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='social_identities')
    provider = models.CharField(max_length=20)
    subject = models.CharField(max_length=255)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['provider', 'subject'], name='unique_social_subject')]
