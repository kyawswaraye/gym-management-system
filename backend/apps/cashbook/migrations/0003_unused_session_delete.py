"""An owner may delete a closed till that has no cash movements.

A session that still has a movement, payment, expense, return, salary line,
or commission payout stays. The database rejects that delete.
"""

from django.db import migrations


FORWARD_SQL = r"""
CREATE OR REPLACE FUNCTION app_reject_cash_session_delete()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, public
AS $$
BEGIN
  IF OLD.status IS DISTINCT FROM 'CLOSED' THEN
    RAISE EXCEPTION 'cash session cannot be deleted';
  END IF;
  IF EXISTS (
    SELECT 1
    FROM cashbook_cash_transaction
    WHERE gym_id = OLD.gym_id AND cash_session_id = OLD.id
  ) THEN
    RAISE EXCEPTION 'cash session cannot be deleted';
  END IF;
  RETURN OLD;
END;
$$;

GRANT DELETE ON TABLE cashbook_cash_session TO gym_runtime;
"""

REVERSE_SQL = r"""
REVOKE DELETE ON TABLE cashbook_cash_session FROM gym_runtime;

CREATE OR REPLACE FUNCTION app_reject_cash_session_delete()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, public
AS $$
BEGIN
  RAISE EXCEPTION 'cash session cannot be deleted';
END;
$$;
"""


class Migration(migrations.Migration):
    dependencies = [
        ("cashbook", "0002_correction_runtime_reversal"),
    ]

    operations = [
        migrations.RunSQL(sql=FORWARD_SQL, reverse_sql=REVERSE_SQL),
    ]
