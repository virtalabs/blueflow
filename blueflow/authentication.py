"""DRF authentication against hashed API tokens."""

from django.apps import apps
from django.utils.translation import gettext_lazy as _
from rest_framework import authentication, exceptions


class HashedTokenAuthentication(authentication.TokenAuthentication):
    """`Authorization: Token <key>`, looked up by sha256(key)."""

    def authenticate_credentials(self, key):
        # Resolved lazily: DRF imports this class while apps are still loading.
        ApiToken = apps.get_model("blueflow", "ApiToken")
        try:
            tok = ApiToken.objects.select_related("user").get(digest=ApiToken.hash(key))
        except ApiToken.DoesNotExist:
            raise exceptions.AuthenticationFailed(_("Invalid token.")) from None
        if not tok.user.is_active:
            raise exceptions.AuthenticationFailed(_("User inactive or deleted."))
        return (tok.user, tok)
