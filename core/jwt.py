from django.conf import settings
from django.core.cache import cache


def _revoked_access_key(jti):
    return f"revoked_jwt_access:{jti}"


def revoke_access_token(jti):
    lifetime = settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"]
    cache.set(
        _revoked_access_key(jti),
        True,
        timeout=int(lifetime.total_seconds()),
    )


def is_access_token_revoked(jti):
    return bool(jti and cache.get(_revoked_access_key(jti)))
