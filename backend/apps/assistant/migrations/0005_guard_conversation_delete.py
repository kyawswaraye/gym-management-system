"""Keep the delete guard. A chat delete sets the transaction-local flag."""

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

_FUNCTION = r"""
CREATE OR REPLACE FUNCTION app_guard_assistant_delete()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, public
AS $guard$
BEGIN
  IF current_setting('app.assistant_delete', true) IS DISTINCT FROM 'on' THEN
    RAISE EXCEPTION 'assistant_guard: assistant records cannot be deleted';
  END IF;
  RETURN OLD;
END;
$guard$;
"""

_ALWAYS_RAISE = r"""
CREATE OR REPLACE FUNCTION app_guard_assistant_delete()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, public
AS $guard$
BEGIN
  RAISE EXCEPTION 'assistant_guard: assistant records cannot be deleted';
END;
$guard$;
"""

FORWARD_SQL = _FUNCTION + "".join(
    f"""CREATE TRIGGER {table}_delete_trg
BEFORE DELETE ON {table}
FOR EACH ROW EXECUTE FUNCTION app_guard_assistant_delete();
"""
    for table in _TABLES
)

REVERSE_SQL = (
    "".join(f"DROP TRIGGER IF EXISTS {table}_delete_trg ON {table};\n" for table in _TABLES)
    + _ALWAYS_RAISE
)


class Migration(migrations.Migration):
    dependencies = [
        ("assistant", "0004_allow_conversation_delete"),
    ]

    operations = [
        migrations.RunSQL(FORWARD_SQL, REVERSE_SQL),
    ]
