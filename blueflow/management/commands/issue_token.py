from django.contrib import auth
from django.core.management import base

from blueflow.models import token as tokens


class Command(base.BaseCommand):
    """Issue an API token (e.g. a scanner's BLUEFLOW_TOKEN); it is shown once."""

    help = "Issue an API token for a user and print it"

    def add_arguments(self, parser):
        parser.add_argument("username")

    def handle(self, *_, **options) -> None:
        user = auth.get_user_model().objects.get(username=options["username"])
        self.stdout.write(tokens.ApiToken.issue(user))
