from django.apps import AppConfig
from django.db.backends.signals import connection_created


def activate_sqlite_pragmas(sender, connection, **kwargs):
    """Enable WAL mode and foreign key constraints for SQLite connections."""
    if connection.vendor == 'sqlite':
        with connection.cursor() as cursor:
            cursor.execute('PRAGMA journal_mode=WAL;')
            cursor.execute('PRAGMA foreign_keys=ON;')
            cursor.execute('PRAGMA synchronous=NORMAL;')


class AccountsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'accounts'

    def ready(self):
        connection_created.connect(activate_sqlite_pragmas)
