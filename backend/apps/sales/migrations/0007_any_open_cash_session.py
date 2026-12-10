"""Let approval use any open cash session for the date and currency.

The receptionist who created or submitted a cash record no longer has to be
the person who opened the till. An owner can approve into the open session
they select.
"""

from django.db import migrations

FORWARD_SQL = r"""
DO $patch$
DECLARE
  src text;
  next text;
  retail text := $retail$            AND (
              NOT sale.created_with_reception_scope
              OR session.opened_by_membership_id = sale.created_by_membership_id
            )
            AND (
              NOT sale.submitted_with_reception_scope
              OR session.opened_by_membership_id = sale.submitted_by_membership_id
            )
$retail$;
  expense text := $expense$      IF current_row.created_with_reception_scope AND current_row.created_by_membership_id IS DISTINCT FROM (
        SELECT opened_by_membership_id
        FROM public.cashbook_cash_session
        WHERE gym_id = current_row.gym_id AND id = current_row.cash_session_id
      ) THEN
        RAISE EXCEPTION 'expense_posting: reception till mismatch';
      END IF;
      IF current_row.submitted_with_reception_scope AND current_row.submitted_by_membership_id IS DISTINCT FROM (
        SELECT opened_by_membership_id
        FROM public.cashbook_cash_session
        WHERE gym_id = current_row.gym_id AND id = current_row.cash_session_id
      ) THEN
        RAISE EXCEPTION 'expense_posting: reception till mismatch';
      END IF;
$expense$;
  salary text := $salary$          OR (
            NEW.created_with_reception_scope
            AND NEW.created_by_membership_id IS DISTINCT FROM (
              SELECT opened_by_membership_id
              FROM public.cashbook_cash_session
              WHERE gym_id = line.gym_id AND id = line.cash_session_id
            )
          )
          OR (
            NEW.submitted_with_reception_scope
            AND NEW.submitted_by_membership_id IS DISTINCT FROM (
              SELECT opened_by_membership_id
              FROM public.cashbook_cash_session
              WHERE gym_id = line.gym_id AND id = line.cash_session_id
            )
          )
$salary$;
BEGIN
  SELECT pg_get_functiondef(p.oid) INTO src
  FROM pg_proc p
  JOIN pg_namespace n ON n.oid = p.pronamespace
  WHERE n.nspname = 'public' AND p.proname = 'app_retail_posting_commit';
  IF src IS NULL OR position(retail IN src) = 0 THEN
    RAISE EXCEPTION 'open session: retail till rule was not found';
  END IF;
  next := replace(src, retail, '');
  IF position('opened_by_membership_id = sale.' IN next) > 0 THEN
    RAISE EXCEPTION 'open session: retail till rule remains';
  END IF;
  EXECUTE next;

  SELECT pg_get_functiondef(p.oid) INTO src
  FROM pg_proc p
  JOIN pg_namespace n ON n.oid = p.pronamespace
  WHERE n.nspname = 'public' AND p.proname = 'app_expense_posting_commit';
  IF src IS NULL OR position(expense IN src) = 0 THEN
    RAISE EXCEPTION 'open session: expense till rule was not found';
  END IF;
  next := replace(src, expense, '');
  IF position('expense_posting: reception till mismatch' IN next) > 0 THEN
    RAISE EXCEPTION 'open session: expense till rule remains';
  END IF;
  EXECUTE next;

  SELECT pg_get_functiondef(p.oid) INTO src
  FROM pg_proc p
  JOIN pg_namespace n ON n.oid = p.pronamespace
  WHERE n.nspname = 'public' AND p.proname = 'app_salary_posting_commit';
  IF src IS NULL OR position(salary IN src) = 0 THEN
    RAISE EXCEPTION 'open session: salary till rule was not found';
  END IF;
  next := replace(src, salary, '');
  IF position('opened_by_membership_id' IN next) > 0
     AND position('line.cash_session_id' IN next) > 0
     AND position('NEW.created_with_reception_scope' IN next) > 0 THEN
    RAISE EXCEPTION 'open session: salary till rule remains';
  END IF;
  EXECUTE next;
END
$patch$;
"""

REVERSE_SQL = r"""
DO $patch$
DECLARE
  src text;
  next text;
  retail text := $retail$            AND (
              NOT sale.created_with_reception_scope
              OR session.opened_by_membership_id = sale.created_by_membership_id
            )
            AND (
              NOT sale.submitted_with_reception_scope
              OR session.opened_by_membership_id = sale.submitted_by_membership_id
            )
$retail$;
  retail_anchor text := $retail_anchor$            AND txn.business_date = sale.business_date
        )
    ) THEN
      RAISE EXCEPTION 'retail_posting: cash movement does not match the sale';$retail_anchor$;
  expense text := $expense$      IF current_row.created_with_reception_scope AND current_row.created_by_membership_id IS DISTINCT FROM (
        SELECT opened_by_membership_id
        FROM public.cashbook_cash_session
        WHERE gym_id = current_row.gym_id AND id = current_row.cash_session_id
      ) THEN
        RAISE EXCEPTION 'expense_posting: reception till mismatch';
      END IF;
      IF current_row.submitted_with_reception_scope AND current_row.submitted_by_membership_id IS DISTINCT FROM (
        SELECT opened_by_membership_id
        FROM public.cashbook_cash_session
        WHERE gym_id = current_row.gym_id AND id = current_row.cash_session_id
      ) THEN
        RAISE EXCEPTION 'expense_posting: reception till mismatch';
      END IF;
$expense$;
  expense_anchor text := $expense_anchor$    ELSIF current_row.cash_session_id IS NOT NULL OR current_row.cash_transaction_id IS NOT NULL THEN
      RAISE EXCEPTION 'expense_posting: noncash expense prohibits cash links';$expense_anchor$;
  salary text := $salary$          OR (
            NEW.created_with_reception_scope
            AND NEW.created_by_membership_id IS DISTINCT FROM (
              SELECT opened_by_membership_id
              FROM public.cashbook_cash_session
              WHERE gym_id = line.gym_id AND id = line.cash_session_id
            )
          )
          OR (
            NEW.submitted_with_reception_scope
            AND NEW.submitted_by_membership_id IS DISTINCT FROM (
              SELECT opened_by_membership_id
              FROM public.cashbook_cash_session
              WHERE gym_id = line.gym_id AND id = line.cash_session_id
            )
          )
$salary$;
  salary_anchor text := $salary_anchor$          ) <> 1
        )
    ) THEN
      RAISE EXCEPTION 'salary_posting: cash line movement mismatch';$salary_anchor$;
BEGIN
  SELECT pg_get_functiondef(p.oid) INTO src
  FROM pg_proc p
  JOIN pg_namespace n ON n.oid = p.pronamespace
  WHERE n.nspname = 'public' AND p.proname = 'app_retail_posting_commit';
  IF src IS NULL OR position(retail_anchor IN src) = 0 THEN
    RAISE EXCEPTION 'open session: retail anchor was not found';
  END IF;
  next := replace(
    src,
    retail_anchor,
    '            AND txn.business_date = sale.business_date' || E'\n' || retail || '        )
    ) THEN
      RAISE EXCEPTION ''retail_posting: cash movement does not match the sale'';'
  );
  EXECUTE next;

  SELECT pg_get_functiondef(p.oid) INTO src
  FROM pg_proc p
  JOIN pg_namespace n ON n.oid = p.pronamespace
  WHERE n.nspname = 'public' AND p.proname = 'app_expense_posting_commit';
  IF src IS NULL OR position(expense_anchor IN src) = 0 THEN
    RAISE EXCEPTION 'open session: expense anchor was not found';
  END IF;
  next := replace(src, expense_anchor, expense || expense_anchor);
  EXECUTE next;

  SELECT pg_get_functiondef(p.oid) INTO src
  FROM pg_proc p
  JOIN pg_namespace n ON n.oid = p.pronamespace
  WHERE n.nspname = 'public' AND p.proname = 'app_salary_posting_commit';
  IF src IS NULL OR position(salary_anchor IN src) = 0 THEN
    RAISE EXCEPTION 'open session: salary anchor was not found';
  END IF;
  next := replace(
    src,
    salary_anchor,
    '          ) <> 1' || E'\n' || salary || '        )
    ) THEN
      RAISE EXCEPTION ''salary_posting: cash line movement mismatch'';'
  );
  EXECUTE next;
END
$patch$;
"""


class Migration(migrations.Migration):
    dependencies = [
        ("sales", "0006_catalog_product_detach"),
        ("expenses", "0006_owner_or_desk_may_approve_own_expense"),
        ("salaries", "0004_owner_or_desk_may_approve_own_salary"),
    ]

    operations = [
        migrations.RunSQL(FORWARD_SQL, REVERSE_SQL),
    ]
