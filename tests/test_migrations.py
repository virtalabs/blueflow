"""Project-level migration tests.

PostgreSQL required via DATABASE_URL in test settings.
"""

import pytest


def test_blueflow_initial_migration_applies(migrator):
    """Ensure blueflow initial migration applies (project-level migration sanity)."""
    # Before: no blueflow tables
    old_state = migrator.apply_initial_migration(("blueflow", None))
    with pytest.raises(LookupError):
        old_state.apps.get_model("blueflow", "Asset")

    # Apply initial migration
    new_state = migrator.apply_tested_migration(("blueflow", "0001_initial"))
    Asset = new_state.apps.get_model("blueflow", "Asset")
    assert Asset is not None
    assert hasattr(Asset, "objects")


def test_apitoken_migration_round_trip(migrator):
    """0017 drops authtoken_token; reversing it leaves an empty usable table."""
    from django.db import connection  # noqa: PLC0415

    migrator.apply_initial_migration(("blueflow", "0017_apitoken"))
    assert "authtoken_token" not in connection.introspection.table_names()

    migrator.apply_tested_migration(
        ("blueflow", "0016_alter_networkinterface_network_and_more")
    )
    with connection.cursor() as cursor:
        cursor.execute("SELECT count(*) FROM authtoken_token")
        assert cursor.fetchone() == (0,)
