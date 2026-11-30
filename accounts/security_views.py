import secrets
from urllib.parse import urlencode
from django.conf import settings
from django.contrib.auth import get_user_model, password_validation
from django.contrib.auth.tokens import default_token_generator
from django.db import IntegrityError, transaction
from django.db.models import F
from django.db.models.functions import Lower
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes
from rest_framework import serializers, status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework_simplejwt.tokens import RefreshToken
from .models import SocialIdentity
from .tokens import VersionedTokenSerializer
from .utils import send_password_reset_email

User = get_user_model()

class SensitiveThrottle(AnonRateThrottle):
    scope = 'sensitive'

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout(request):
    User.objects.filter(pk=request.user.pk).update(token_version=F('token_version') + 1)
    # Revokes all access and refresh tokens, including tokens already issued.
    return Response({'detail': 'All sessions revoked.'})

@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([SensitiveThrottle])
def forgot_password(request):
    email = str(request.data.get('email', '')).strip().lower()
    user = (
        User.objects.annotate(normalized=Lower('email'))
        .filter(normalized=email, is_active=True)
        .first()
    )
    if user and user.has_usable_password():
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        base = settings.FRONTEND_URL.rstrip('/') + '/reset-password'
        link = f"{base}?{urlencode({'uid': uid, 'token': token})}"
        send_password_reset_email(user.email, link)

    return Response({'detail': 'If the email is registered, a reset link has been sent.'})
@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([SensitiveThrottle])
def reset_password(request):
    try:
        uid = force_str(urlsafe_base64_decode(request.data.get('uid', '')))
        user = User.objects.get(pk=uid, is_active=True)
    except (ValueError, TypeError, OverflowError, User.DoesNotExist):
        return Response({'detail': 'Invalid or expired link.'}, status=400)
    token = request.data.get('token', '')
    if not default_token_generator.check_token(user, token):
        return Response({'detail': 'Invalid or expired link.'}, status=400)
    password = request.data.get('password', '')
    try:
        password_validation.validate_password(password, user)
    except Exception as exc:
        return Response({'detail': '; '.join(getattr(exc, 'messages', [str(exc)]))}, status=400)
    with transaction.atomic():
        user = User.objects.select_for_update().get(pk=user.pk)
        if not default_token_generator.check_token(user, token):
            return Response({'detail': 'Link already used.'}, status=400)
        user.set_password(password)
        user.token_version += 1
        user.save(update_fields=['password', 'token_version'])
    return Response({'detail': 'Password changed. Please sign in.'})

@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([SensitiveThrottle])
def social_login(request, provider):
    credential = request.data.get('credential')
    if not isinstance(credential, str) or not credential or len(credential) > 8192:
        return Response({'detail': 'Missing or invalid credential.'}, status=400)
    try:
        if provider == 'google':
            from google.oauth2 import id_token
            from google.auth.transport import requests as google_requests
            claims = id_token.verify_oauth2_token(credential, google_requests.Request(), settings.GOOGLE_CLIENT_ID)
            if not claims.get('email_verified'):
                raise ValueError('Email is not verified.')
            subject, email = claims['sub'], claims['email'].strip().lower()
        elif provider == 'facebook':
            import requests
            # Validate the access token with Meta and bind it to our app ID.
            result = requests.get('https://graph.facebook.com/debug_token', params={'input_token': credential, 'access_token': f'{settings.FACEBOOK_APP_ID}|{settings.FACEBOOK_APP_SECRET}'}, timeout=8)
            result.raise_for_status()
            data = result.json()['data']
            if not data.get('is_valid') or str(data.get('app_id')) != settings.FACEBOOK_APP_ID:
                raise ValueError('Invalid Facebook token.')
            profile = requests.get('https://graph.facebook.com/me', params={'fields': 'id,email', 'access_token': credential}, timeout=8)
            profile.raise_for_status()
            details = profile.json()
            subject, email = details['id'], details.get('email', '').strip().lower()
            if subject != str(data.get('user_id')):
                raise ValueError('Facebook identity mismatch.')
            # Facebook does not guarantee email verification; do not trust it for linking.
        else:
            return Response({'detail': 'Unsupported provider.'}, status=404)
        if not email:
            return Response({'detail': 'Provider did not supply an email address.'}, status=400)
    except Exception:
        return Response({'detail': 'Social authentication failed. Check provider permissions and configuration.'}, status=400)
    try:
        with transaction.atomic():
            identity = SocialIdentity.objects.select_related('user').filter(provider=provider, subject=subject).first()
            if identity:
                user = identity.user
                if not user.is_active:
                    return Response({'detail': 'Account disabled.'}, status=403)
            else:
                if User.objects.annotate(normalized=Lower('email')).filter(normalized=email).exists():
                    return Response({'detail': 'This email already has an account. Sign in using its existing method.'}, status=409)
                username = f'{provider}_{secrets.token_hex(12)}'
                user = User.objects.create_user(username=username, email=email)
                user.set_unusable_password()
                user.save(update_fields=['password'])
                SocialIdentity.objects.create(user=user, provider=provider, subject=subject)
    except IntegrityError:
        return Response({'detail': 'Account already exists. Please retry or use your existing sign-in.'}, status=409)
    refresh = VersionedTokenSerializer.get_token(user)
    return Response({'access': str(refresh.access_token), 'refresh': str(refresh)})
