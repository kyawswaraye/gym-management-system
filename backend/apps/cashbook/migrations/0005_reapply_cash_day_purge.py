"""Install the cash-day purge that can turn triggers back on.

The first version is already recorded on existing databases, so replacing
the function here is what reaches production.
"""

from importlib import import_module

from django.db import migrations

FORWARD_SQL = import_module("apps.cashbook.migrations.0004_owner_cash_day_purge").FORWARD_SQL


class Migration(migrations.Migration):
    dependencies = [("cashbook", "0004_owner_cash_day_purge")]

    operations = [migrations.RunSQL(FORWARD_SQL, migrations.RunSQL.noop)]
