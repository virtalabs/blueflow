from django.contrib import auth
from django.core.management import base

from blueflow.models import token as tokens


class Command(base.BaseCommand):
    """Issue an API token (e.g. a scanner's BLUEFLOW_TOKEN); it is shown once."""

    help = "Issue an API token for a user and print it"

    def add_arguments(self, parser):
        parser.add_argument("username")

    def handle(self, *_, **options) -> None:
        User = auth.get_user_model()  # noqa: N806
        try:
            user = User.objects.get(username=options["username"], is_active=True)
        except User.DoesNotExist:
            msg = f"No active user {options['username']!r}"
            raise base.CommandError(msg) from None
        self.stdout.write(tokens.ApiToken.issue(user))
