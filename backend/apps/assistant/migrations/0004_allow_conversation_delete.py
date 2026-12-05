"""Let the author remove one chat. Business records stay."""

from django.db import migrations

_TABLES = (
    "assistant_conversation",
    "assistant_goal",
    "assistant_message",
    "assistant_workflow",
    "assistant_workflow_step",
    "assistant_tool_execution",
    "assistant_attachment_reference",
    "assistant_logical_claim",
)

FORWARD_SQL = "".join(
    f"DROP TRIGGER IF EXISTS {table}_delete_trg ON {table};\n" for table in _TABLES
) + (
    "GRANT DELETE ON TABLE "
    + ", ".join(_TABLES)
    + " TO gym_runtime;\n"
)

REVERSE_SQL = (
    "REVOKE DELETE ON TABLE " + ", ".join(_TABLES) + " FROM gym_runtime;\n"
    + "".join(
        f"""CREATE TRIGGER {table}_delete_trg
BEFORE DELETE ON {table}
FOR EACH ROW EXECUTE FUNCTION app_guard_assistant_delete();
"""
        for table in _TABLES
    )
)


class Migration(migrations.Migration):
    dependencies = [
        ("assistant", "0003_logical_claim"),
    ]

    operations = [
        migrations.RunSQL(FORWARD_SQL, REVERSE_SQL),
    ]
