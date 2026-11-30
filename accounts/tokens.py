from rest_framework_simplejwt.serializers import TokenObtainPairSerializer, TokenRefreshSerializer
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework_simplejwt.exceptions import InvalidToken
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model

class VersionedTokenSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['ver'] = user.token_version
        return token

class VersionedRefreshSerializer(TokenRefreshSerializer):
    def validate(self, attrs):
        token = RefreshToken(attrs['refresh'])
        user = get_user_model().objects.filter(pk=token.get('user_id'), is_active=True).first()
        if not user or token.get('ver') != user.token_version:
            raise InvalidToken('Session revoked.')
        return super().validate(attrs)

class LoginView(TokenObtainPairView):
    serializer_class = VersionedTokenSerializer

class RefreshView(TokenRefreshView):
    serializer_class = VersionedRefreshSerializer
