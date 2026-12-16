"""API tokens stored as sha256 digests, so a DB read yields no usable credentials."""

import hashlib
import secrets

from django.conf import settings
from django.db import models


class ApiToken(models.Model):
    """One row per issued token; the raw key is returned once and never stored."""

    # ponytail: one row per login, no expiry; add a TTL/cleanup if rows pile up.
    digest = models.CharField(max_length=64, unique=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="api_tokens"
    )
    created = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"ApiToken({self.user_id}, {self.created})"

    @staticmethod
    def hash(raw: str) -> str:
        return hashlib.sha256(raw.encode()).hexdigest()

    @classmethod
    def issue(cls, user) -> str:
        raw = secrets.token_hex(20)
        cls.objects.create(user=user, digest=cls.hash(raw))
        return raw
