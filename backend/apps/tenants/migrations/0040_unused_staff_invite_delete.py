"""Let the runtime role delete a staff profile that was only invited."""

from django.db import migrations

FORWARD_SQL = "GRANT DELETE ON TABLE tenants_staff_profile TO gym_runtime;"
REVERSE_SQL = "REVOKE DELETE ON TABLE tenants_staff_profile FROM gym_runtime;"


class Migration(migrations.Migration):
    dependencies = [
        ("tenants", "0039_gym_ai_subscription_prices"),
    ]

    operations = [migrations.RunSQL(FORWARD_SQL, REVERSE_SQL)]
