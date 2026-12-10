"""Let the runtime role delete a member row that has no later activity."""

from django.db import migrations

FORWARD_SQL = "GRANT DELETE ON TABLE members_member TO gym_runtime;"
REVERSE_SQL = "REVOKE DELETE ON TABLE members_member FROM gym_runtime;"


class Migration(migrations.Migration):
    dependencies = [
        ("members", "0028_desk_may_approve_own_payment"),
    ]

    operations = [migrations.RunSQL(FORWARD_SQL, REVERSE_SQL)]
