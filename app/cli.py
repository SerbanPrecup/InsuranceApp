import click
from flask import Flask

from app.extensions import db
from app.services.policy_expiration_sync_service import (
    PolicyExpirationSyncService,
)


@click.command("expire-policies")
def expire_policies_command():
    """Mark active policies whose end date has passed as expired.

    Meant to run once a day from a scheduler (cron, Task Scheduler).
    Does nothing if the sync already ran today.
    """
    count = PolicyExpirationSyncService(db.session).ensure_daily_expiration()
    click.echo(f"Expired {count} policies.")


def register_commands(app: Flask) -> None:
    app.cli.add_command(expire_policies_command)
