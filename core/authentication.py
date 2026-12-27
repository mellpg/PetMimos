from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication

from .jwt import is_access_token_revoked


class RevocableJWTAuthentication(JWTAuthentication):
    def get_validated_token(self, raw_token):
        validated_token = super().get_validated_token(raw_token)
        if is_access_token_revoked(validated_token.get("jti")):
            raise AuthenticationFailed("Token revogado.")
        return validated_token
