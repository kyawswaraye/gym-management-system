"""Let an owner remove a closed cash day and the rows recorded on it.

Ordinary deletes stay rejected. This function turns user triggers off only
inside the caller's transaction, removes that day's till, movements, and the
payments, receipts, expenses, and sales those movements settled, rebuilds any
other till that lost a reversal, and turns the triggers back on.
"""

from django.db import migrations

FORWARD_SQL = r"""
CREATE OR REPLACE FUNCTION app_purge_cash_session(p_gym uuid, p_session uuid, p_actor uuid)
RETURNS void
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, public
SET row_security = on
AS $fn$
DECLARE
  removed integer;
  changed integer;
  guard integer;
  rel text;
  relations text[] := ARRAY[
    'sales_retail_return_line',
    'sales_retail_return',
    'inventory_stock_movement',
    'sales_retail_sale_line',
    'sales_retail_sale',
    'members_receipt',
    'members_payment',
    'members_membership',
    'trainers_service_session_ledger',
    'trainers_pt_booking',
    'trainers_member_service_package',
    'trainers_pt_commission_payment',
    'trainers_pt_commission',
    'trainers_pt_sale',
    'expenses_expense',
    'salaries_staff_salary_line',
    'salaries_salary_period',
    'cashbook_cash_transaction',
    'cashbook_cash_session',
    'files_file_asset'
  ];
BEGIN
  IF current_setting('app.gym_id', true) IS DISTINCT FROM p_gym::text THEN
    RAISE EXCEPTION 'cash_day_purge: gym context is required';
  END IF;
  IF NOT EXISTS (
    SELECT 1
    FROM tenants_gym_membership
    WHERE gym_id = p_gym
      AND id = p_actor
      AND is_owner
      AND status = 'ACTIVE'
  ) THEN
    RAISE EXCEPTION 'cash_day_purge: owner is required';
  END IF;
  IF NOT EXISTS (
    SELECT 1
    FROM cashbook_cash_session
    WHERE gym_id = p_gym AND id = p_session AND status = 'CLOSED'
    FOR UPDATE
  ) THEN
    RAISE EXCEPTION 'cash_day_purge: closed cash day was not found';
  END IF;

  DROP TABLE IF EXISTS purge_payment;
  DROP TABLE IF EXISTS purge_sale;
  DROP TABLE IF EXISTS purge_pt_sale;
  DROP TABLE IF EXISTS purge_return;
  DROP TABLE IF EXISTS purge_cash;
  DROP TABLE IF EXISTS purge_session;
  DROP TABLE IF EXISTS purge_expense;
  DROP TABLE IF EXISTS purge_line;
  DROP TABLE IF EXISTS purge_period;
  DROP TABLE IF EXISTS purge_package;
  DROP TABLE IF EXISTS purge_file;
  DROP TABLE IF EXISTS purge_membership;
  DROP TABLE IF EXISTS purge_commission;
  CREATE TEMP TABLE purge_payment (id uuid PRIMARY KEY) ON COMMIT DROP;
  CREATE TEMP TABLE purge_sale (id uuid PRIMARY KEY) ON COMMIT DROP;
  CREATE TEMP TABLE purge_pt_sale (id uuid PRIMARY KEY) ON COMMIT DROP;
  CREATE TEMP TABLE purge_return (id uuid PRIMARY KEY) ON COMMIT DROP;
  CREATE TEMP TABLE purge_cash (id uuid PRIMARY KEY) ON COMMIT DROP;
  CREATE TEMP TABLE purge_session (id uuid PRIMARY KEY) ON COMMIT DROP;
  CREATE TEMP TABLE purge_expense (id uuid PRIMARY KEY) ON COMMIT DROP;
  CREATE TEMP TABLE purge_line (id uuid PRIMARY KEY) ON COMMIT DROP;
  CREATE TEMP TABLE purge_period (id uuid PRIMARY KEY) ON COMMIT DROP;
  CREATE TEMP TABLE purge_package (id uuid PRIMARY KEY) ON COMMIT DROP;
  CREATE TEMP TABLE purge_file (id uuid PRIMARY KEY) ON COMMIT DROP;
  CREATE TEMP TABLE purge_membership (id uuid PRIMARY KEY) ON COMMIT DROP;
  CREATE TEMP TABLE purge_commission (id uuid PRIMARY KEY) ON COMMIT DROP;

  guard := 0;
  LOOP
    changed := 0;
    INSERT INTO purge_cash
    SELECT id FROM cashbook_cash_transaction
    WHERE gym_id = p_gym AND cash_session_id = p_session
    ON CONFLICT DO NOTHING;
    GET DIAGNOSTICS removed = ROW_COUNT;
    changed := changed + removed;
    INSERT INTO purge_cash
    SELECT id FROM cashbook_cash_transaction
    WHERE gym_id = p_gym AND reversal_of_id IN (SELECT id FROM purge_cash)
    ON CONFLICT DO NOTHING;
    GET DIAGNOSTICS removed = ROW_COUNT;
    changed := changed + removed;
    INSERT INTO purge_payment
    SELECT id FROM members_payment
    WHERE gym_id = p_gym AND (
      cash_session_id = p_session
      OR cash_transaction_id IN (SELECT id FROM purge_cash)
      OR retail_sale_id IN (SELECT id FROM purge_sale)
      OR pt_sale_id IN (SELECT id FROM purge_pt_sale)
    )
    ON CONFLICT DO NOTHING;
    GET DIAGNOSTICS removed = ROW_COUNT;
    changed := changed + removed;
    INSERT INTO purge_payment
    SELECT id FROM members_payment
    WHERE gym_id = p_gym AND (
      original_payment_id IN (SELECT id FROM purge_payment)
      OR id IN (
        SELECT reversal_payment_id FROM members_payment
        WHERE gym_id = p_gym
          AND reversal_payment_id IS NOT NULL
          AND id IN (SELECT id FROM purge_payment)
      )
    )
    ON CONFLICT DO NOTHING;
    GET DIAGNOSTICS removed = ROW_COUNT;
    changed := changed + removed;
    INSERT INTO purge_expense
    SELECT id FROM expenses_expense
    WHERE gym_id = p_gym AND (
      cash_session_id = p_session
      OR cash_transaction_id IN (SELECT id FROM purge_cash)
    )
    ON CONFLICT DO NOTHING;
    GET DIAGNOSTICS removed = ROW_COUNT;
    changed := changed + removed;
    INSERT INTO purge_expense
    SELECT id FROM expenses_expense
    WHERE gym_id = p_gym AND (
      original_expense_id IN (SELECT id FROM purge_expense)
      OR id IN (
        SELECT reversal_expense_id FROM expenses_expense
        WHERE gym_id = p_gym
          AND reversal_expense_id IS NOT NULL
          AND id IN (SELECT id FROM purge_expense)
      )
    )
    ON CONFLICT DO NOTHING;
    GET DIAGNOSTICS removed = ROW_COUNT;
    changed := changed + removed;
    INSERT INTO purge_return
    SELECT id FROM sales_retail_return
    WHERE gym_id = p_gym AND (
      cash_session_id = p_session
      OR payment_id IN (SELECT id FROM purge_payment)
    )
    ON CONFLICT DO NOTHING;
    GET DIAGNOSTICS removed = ROW_COUNT;
    changed := changed + removed;
    INSERT INTO purge_sale
    SELECT id FROM sales_retail_sale
    WHERE gym_id = p_gym AND payment_id IN (SELECT id FROM purge_payment)
    ON CONFLICT DO NOTHING;
    GET DIAGNOSTICS removed = ROW_COUNT;
    changed := changed + removed;
    INSERT INTO purge_sale
    SELECT sale_id FROM sales_retail_return
    WHERE gym_id = p_gym AND id IN (SELECT id FROM purge_return)
    ON CONFLICT DO NOTHING;
    GET DIAGNOSTICS removed = ROW_COUNT;
    changed := changed + removed;
    INSERT INTO purge_pt_sale
    SELECT id FROM trainers_pt_sale
    WHERE gym_id = p_gym AND payment_id IN (SELECT id FROM purge_payment)
    ON CONFLICT DO NOTHING;
    GET DIAGNOSTICS removed = ROW_COUNT;
    changed := changed + removed;
    INSERT INTO purge_payment
    SELECT payment_id FROM sales_retail_sale
    WHERE gym_id = p_gym
      AND id IN (SELECT id FROM purge_sale)
      AND payment_id IS NOT NULL
    ON CONFLICT DO NOTHING;
    GET DIAGNOSTICS removed = ROW_COUNT;
    changed := changed + removed;
    INSERT INTO purge_payment
    SELECT payment_id FROM trainers_pt_sale
    WHERE gym_id = p_gym
      AND id IN (SELECT id FROM purge_pt_sale)
      AND payment_id IS NOT NULL
    ON CONFLICT DO NOTHING;
    GET DIAGNOSTICS removed = ROW_COUNT;
    changed := changed + removed;
    INSERT INTO purge_cash
    SELECT cash_transaction_id FROM members_payment
    WHERE gym_id = p_gym
      AND id IN (SELECT id FROM purge_payment)
      AND cash_transaction_id IS NOT NULL
    ON CONFLICT DO NOTHING;
    GET DIAGNOSTICS removed = ROW_COUNT;
    changed := changed + removed;
    INSERT INTO purge_cash
    SELECT cash_transaction_id FROM expenses_expense
    WHERE gym_id = p_gym
      AND id IN (SELECT id FROM purge_expense)
      AND cash_transaction_id IS NOT NULL
    ON CONFLICT DO NOTHING;
    GET DIAGNOSTICS removed = ROW_COUNT;
    changed := changed + removed;
    INSERT INTO purge_expense
    SELECT expense_id FROM trainers_pt_commission_payment
    WHERE gym_id = p_gym AND expense_id IS NOT NULL AND (
      cash_session_id = p_session
      OR cash_transaction_id IN (SELECT id FROM purge_cash)
      OR reversal_cash_transaction_id IN (SELECT id FROM purge_cash)
      OR pt_commission_id IN (
        SELECT id FROM trainers_pt_commission
        WHERE gym_id = p_gym AND pt_sale_id IN (SELECT id FROM purge_pt_sale)
      )
    )
    ON CONFLICT DO NOTHING;
    GET DIAGNOSTICS removed = ROW_COUNT;
    changed := changed + removed;
    INSERT INTO purge_cash
    SELECT cash_transaction_id FROM trainers_pt_commission_payment
    WHERE gym_id = p_gym AND cash_transaction_id IS NOT NULL AND (
      cash_session_id = p_session
      OR expense_id IN (SELECT id FROM purge_expense)
    )
    ON CONFLICT DO NOTHING;
    GET DIAGNOSTICS removed = ROW_COUNT;
    changed := changed + removed;
    INSERT INTO purge_cash
    SELECT reversal_cash_transaction_id FROM trainers_pt_commission_payment
    WHERE gym_id = p_gym AND reversal_cash_transaction_id IS NOT NULL AND (
      cash_session_id = p_session
      OR expense_id IN (SELECT id FROM purge_expense)
    )
    ON CONFLICT DO NOTHING;
    GET DIAGNOSTICS removed = ROW_COUNT;
    changed := changed + removed;
    guard := guard + 1;
    EXIT WHEN changed = 0 OR guard > 8;
  END LOOP;

  INSERT INTO purge_package
  SELECT id FROM trainers_member_service_package
  WHERE gym_id = p_gym AND (
    pt_sale_id IN (SELECT id FROM purge_pt_sale)
    OR payment_id IN (SELECT id FROM purge_payment)
  )
  ON CONFLICT DO NOTHING;
  INSERT INTO purge_line
  SELECT id FROM salaries_staff_salary_line
  WHERE gym_id = p_gym AND (
    cash_session_id = p_session
    OR expense_id IN (SELECT id FROM purge_expense)
  )
  ON CONFLICT DO NOTHING;
  INSERT INTO purge_period
  SELECT DISTINCT salary_period_id FROM salaries_staff_salary_line
  WHERE gym_id = p_gym AND id IN (SELECT id FROM purge_line)
  ON CONFLICT DO NOTHING;
  INSERT INTO purge_session
  SELECT DISTINCT cash_session_id FROM cashbook_cash_transaction
  WHERE gym_id = p_gym AND id IN (SELECT id FROM purge_cash)
  ON CONFLICT DO NOTHING;
  INSERT INTO purge_membership
  SELECT DISTINCT membership_id FROM members_payment
  WHERE gym_id = p_gym
    AND id IN (SELECT id FROM purge_payment)
    AND membership_id IS NOT NULL
  ON CONFLICT DO NOTHING;
  INSERT INTO purge_file
  SELECT rendered_file_asset_id FROM members_receipt
  WHERE gym_id = p_gym
    AND payment_id IN (SELECT id FROM purge_payment)
    AND rendered_file_asset_id IS NOT NULL
  ON CONFLICT DO NOTHING;
  INSERT INTO purge_file
  SELECT receipt_file_asset_id FROM expenses_expense
  WHERE gym_id = p_gym
    AND id IN (SELECT id FROM purge_expense)
    AND receipt_file_asset_id IS NOT NULL
  ON CONFLICT DO NOTHING;

  FOREACH rel IN ARRAY relations LOOP
    EXECUTE format('ALTER TABLE %I DISABLE TRIGGER USER', rel);
  END LOOP;

  guard := 0;
  LOOP
    DELETE FROM trainers_service_session_ledger AS entry
    WHERE entry.gym_id = p_gym
      AND (
        entry.member_service_package_id IN (SELECT id FROM purge_package)
        OR entry.pt_booking_id IN (
          SELECT id FROM trainers_pt_booking
          WHERE gym_id = p_gym
            AND member_service_package_id IN (SELECT id FROM purge_package)
        )
      )
      AND NOT EXISTS (
        SELECT 1 FROM trainers_service_session_ledger AS child
        WHERE child.gym_id = entry.gym_id AND child.reverses_entry_id = entry.id
      );
    GET DIAGNOSTICS removed = ROW_COUNT;
    guard := guard + 1;
    EXIT WHEN removed = 0 OR guard > 8;
  END LOOP;
  DELETE FROM trainers_pt_booking
  WHERE gym_id = p_gym
    AND member_service_package_id IN (SELECT id FROM purge_package);
  DELETE FROM trainers_member_service_package
  WHERE gym_id = p_gym AND id IN (SELECT id FROM purge_package);
  INSERT INTO purge_commission
  SELECT DISTINCT pt_commission_id FROM trainers_pt_commission_payment
  WHERE gym_id = p_gym AND (
    cash_session_id = p_session
    OR cash_transaction_id IN (SELECT id FROM purge_cash)
    OR reversal_cash_transaction_id IN (SELECT id FROM purge_cash)
    OR expense_id IN (SELECT id FROM purge_expense)
    OR pt_commission_id IN (
      SELECT id FROM trainers_pt_commission
      WHERE gym_id = p_gym AND pt_sale_id IN (SELECT id FROM purge_pt_sale)
    )
  )
  ON CONFLICT DO NOTHING;
  DELETE FROM trainers_pt_commission_payment
  WHERE gym_id = p_gym AND (
    cash_session_id = p_session
    OR cash_transaction_id IN (SELECT id FROM purge_cash)
    OR reversal_cash_transaction_id IN (SELECT id FROM purge_cash)
    OR expense_id IN (SELECT id FROM purge_expense)
    OR pt_commission_id IN (
      SELECT id FROM trainers_pt_commission
      WHERE gym_id = p_gym AND pt_sale_id IN (SELECT id FROM purge_pt_sale)
    )
  );
  DELETE FROM trainers_pt_commission
  WHERE gym_id = p_gym AND pt_sale_id IN (SELECT id FROM purge_pt_sale);
  UPDATE trainers_pt_commission AS commission
  SET paid_amount = LEAST(
        GREATEST(COALESCE(paid.total, 0), 0),
        commission.commission_amount
      ),
      outstanding_amount = commission.commission_amount - LEAST(
        GREATEST(COALESCE(paid.total, 0), 0),
        commission.commission_amount
      ),
      status = CASE
        WHEN COALESCE(paid.total, 0) <= 0 THEN 'ACCRUED'
        WHEN COALESCE(paid.total, 0) < commission.commission_amount THEN 'PARTIALLY_PAID'
        ELSE 'PAID'
      END,
      paid_at = CASE
        WHEN COALESCE(paid.total, 0) >= commission.commission_amount
          THEN COALESCE(commission.paid_at, now())
        ELSE NULL
      END
  FROM (
    SELECT c.id,
      SUM(p.amount) FILTER (WHERE p.status = 'POSTED') AS total
    FROM trainers_pt_commission c
    LEFT JOIN trainers_pt_commission_payment p
      ON p.gym_id = c.gym_id AND p.pt_commission_id = c.id
    WHERE c.gym_id = p_gym
      AND c.status <> 'VOID'
      AND c.commission_amount > 0
      AND c.id IN (SELECT id FROM purge_commission)
      AND c.pt_sale_id NOT IN (SELECT id FROM purge_pt_sale)
    GROUP BY c.id
  ) AS paid
  WHERE commission.id = paid.id
    AND (
      COALESCE(paid.total, 0) <= 0
      OR commission.commission_amount > 0
    )
    AND commission.paid_amount IS DISTINCT FROM LEAST(
      GREATEST(COALESCE(paid.total, 0), 0),
      commission.commission_amount
    );

  DELETE FROM sales_retail_return_line
  WHERE gym_id = p_gym AND (
    retail_return_id IN (SELECT id FROM purge_return)
    OR retail_return_id IN (
      SELECT id FROM sales_retail_return
      WHERE gym_id = p_gym AND sale_id IN (SELECT id FROM purge_sale)
    )
  );
  guard := 0;
  LOOP
    DELETE FROM inventory_stock_movement AS movement
    WHERE movement.gym_id = p_gym
      AND movement.retail_sale_line_id IN (
        SELECT id FROM sales_retail_sale_line
        WHERE gym_id = p_gym AND sale_id IN (SELECT id FROM purge_sale)
      )
      AND NOT EXISTS (
        SELECT 1 FROM inventory_stock_movement AS child
        WHERE child.gym_id = movement.gym_id
          AND child.reverses_movement_id = movement.id
      );
    GET DIAGNOSTICS removed = ROW_COUNT;
    guard := guard + 1;
    EXIT WHEN removed = 0 OR guard > 8;
  END LOOP;
  DELETE FROM sales_retail_return
  WHERE gym_id = p_gym AND (
    id IN (SELECT id FROM purge_return)
    OR sale_id IN (SELECT id FROM purge_sale)
  );

  UPDATE members_payment
  SET reversal_payment_id = NULL,
      retail_sale_id = NULL,
      pt_sale_id = NULL,
      cash_session_id = NULL,
      cash_transaction_id = NULL
  WHERE gym_id = p_gym AND id IN (SELECT id FROM purge_payment);
  UPDATE sales_retail_sale
  SET payment_id = NULL, receipt_id = NULL
  WHERE gym_id = p_gym AND id IN (SELECT id FROM purge_sale);
  UPDATE trainers_pt_sale
  SET payment_id = NULL
  WHERE gym_id = p_gym AND id IN (SELECT id FROM purge_pt_sale);
  UPDATE members_receipt
  SET replacement_receipt_id = NULL, rendered_file_asset_id = NULL
  WHERE gym_id = p_gym AND payment_id IN (SELECT id FROM purge_payment);
  DELETE FROM members_receipt
  WHERE gym_id = p_gym AND payment_id IN (SELECT id FROM purge_payment);
  DELETE FROM members_payment
  WHERE gym_id = p_gym
    AND id IN (SELECT id FROM purge_payment)
    AND entry_type IN ('REFUND', 'REVERSAL');
  DELETE FROM members_payment
  WHERE gym_id = p_gym AND id IN (SELECT id FROM purge_payment);
  DELETE FROM sales_retail_sale_line
  WHERE gym_id = p_gym AND sale_id IN (SELECT id FROM purge_sale);
  DELETE FROM sales_retail_sale
  WHERE gym_id = p_gym AND id IN (SELECT id FROM purge_sale);
  DELETE FROM trainers_pt_sale
  WHERE gym_id = p_gym AND id IN (SELECT id FROM purge_pt_sale);

  UPDATE expenses_expense
  SET reversal_expense_id = NULL,
      original_expense_id = NULL,
      receipt_file_asset_id = NULL,
      cash_session_id = NULL,
      cash_transaction_id = NULL
  WHERE gym_id = p_gym AND id IN (SELECT id FROM purge_expense);
  DELETE FROM salaries_staff_salary_line
  WHERE gym_id = p_gym AND id IN (SELECT id FROM purge_line);
  DELETE FROM salaries_salary_period AS period
  WHERE period.gym_id = p_gym
    AND period.id IN (SELECT id FROM purge_period)
    AND NOT EXISTS (
      SELECT 1 FROM salaries_staff_salary_line AS line
      WHERE line.gym_id = period.gym_id AND line.salary_period_id = period.id
    );
  DELETE FROM expenses_expense
  WHERE gym_id = p_gym AND id IN (SELECT id FROM purge_expense);

  guard := 0;
  LOOP
    DELETE FROM cashbook_cash_transaction AS movement
    WHERE movement.gym_id = p_gym
      AND movement.id IN (SELECT id FROM purge_cash)
      AND NOT EXISTS (
        SELECT 1 FROM cashbook_cash_transaction AS child
        WHERE child.gym_id = movement.gym_id AND child.reversal_of_id = movement.id
      );
    GET DIAGNOSTICS removed = ROW_COUNT;
    guard := guard + 1;
    EXIT WHEN removed = 0 OR guard > 8;
  END LOOP;

  UPDATE cashbook_cash_session AS session
  SET cash_sales = totals.sales,
      cash_expenses = totals.expenses,
      manual_net = totals.manual_net,
      expected_closing = session.opening_cash + totals.sales
        - totals.expenses + totals.manual_net,
      difference = CASE
        WHEN session.actual_closing IS NULL THEN NULL
        ELSE session.actual_closing - (
          session.opening_cash + totals.sales - totals.expenses + totals.manual_net
        )
      END,
      difference_reason = CASE
        WHEN session.status = 'OPEN' THEN ''
        WHEN session.actual_closing IS NOT DISTINCT FROM (
          session.opening_cash + totals.sales - totals.expenses + totals.manual_net
        ) THEN session.difference_reason
        WHEN btrim(session.difference_reason) = '' THEN 'Cash day removed'
        ELSE session.difference_reason
      END
  FROM (
    SELECT waiting.id, counted.sales, counted.expenses, counted.manual_net
    FROM purge_session AS waiting
    CROSS JOIN LATERAL app_cash_session_totals(p_gym, waiting.id) AS counted
    WHERE waiting.id <> p_session
  ) AS totals
  WHERE session.gym_id = p_gym AND session.id = totals.id;

  DELETE FROM cashbook_cash_session
  WHERE gym_id = p_gym AND id = p_session;

  UPDATE members_membership AS membership
  SET payment_status = computed.status
  FROM (
    SELECT waiting.id,
      CASE
        WHEN COALESCE(paid.amount, 0) <= 0 AND NOT COALESCE(paid.has_refund, false) THEN
          CASE WHEN plan.final_amount <= 0 THEN 'PAID' ELSE 'UNPAID' END
        WHEN COALESCE(paid.amount, 0) <= 0 THEN 'REFUNDED'
        WHEN COALESCE(paid.has_refund, false)
          AND COALESCE(paid.amount, 0) < plan.final_amount THEN 'PARTIALLY_REFUNDED'
        WHEN COALESCE(paid.amount, 0) < plan.final_amount THEN 'PARTIAL'
        ELSE 'PAID'
      END AS status
    FROM purge_membership AS waiting
    JOIN members_membership AS plan
      ON plan.gym_id = p_gym AND plan.id = waiting.id
    LEFT JOIN LATERAL (
      SELECT
        SUM(
          CASE
            WHEN payment.entry_type IN ('REFUND', 'REVERSAL') THEN -payment.amount
            ELSE payment.amount
          END
        ) AS amount,
        bool_or(payment.entry_type IN ('REFUND', 'REVERSAL')) AS has_refund
      FROM members_payment AS payment
      WHERE payment.gym_id = p_gym
        AND payment.membership_id = waiting.id
        AND (
          (payment.entry_type = 'CHARGE' AND payment.status IN ('POSTED', 'VOID'))
          OR (
            payment.entry_type IN ('REFUND', 'REVERSAL')
            AND payment.status = 'POSTED'
          )
        )
    ) AS paid ON true
  ) AS computed
  WHERE membership.gym_id = p_gym
    AND membership.id = computed.id
    AND membership.payment_status IS DISTINCT FROM computed.status;

  DELETE FROM files_file_asset AS asset
  WHERE asset.gym_id = p_gym
    AND asset.id IN (SELECT id FROM purge_file)
    AND NOT EXISTS (
      SELECT 1 FROM members_receipt AS receipt
      WHERE receipt.gym_id = asset.gym_id
        AND receipt.rendered_file_asset_id = asset.id
    )
    AND NOT EXISTS (
      SELECT 1 FROM expenses_expense AS expense
      WHERE expense.gym_id = asset.gym_id
        AND expense.receipt_file_asset_id = asset.id
    )
    AND NOT EXISTS (
      SELECT 1 FROM assistant_attachment_reference AS attachment
      WHERE attachment.gym_id = asset.gym_id
        AND attachment.file_asset_id = asset.id
    )
    AND NOT EXISTS (
      SELECT 1 FROM members_member AS member
      WHERE member.gym_id = asset.gym_id
        AND member.profile_photo_asset_id = asset.id
    )
    AND NOT EXISTS (
      SELECT 1 FROM inventory_product AS product
      WHERE product.gym_id = asset.gym_id
        AND product.image_asset_id = asset.id
    );

  SET CONSTRAINTS ALL IMMEDIATE;
  FOREACH rel IN ARRAY relations LOOP
    EXECUTE format('ALTER TABLE %I ENABLE TRIGGER USER', rel);
  END LOOP;
END;
$fn$;

REVOKE ALL ON FUNCTION app_purge_cash_session(uuid, uuid, uuid) FROM PUBLIC;

DO $$
DECLARE
  table_owner name;
BEGIN
  SELECT pg_get_userbyid(c.relowner)
    INTO table_owner
  FROM pg_class c
  JOIN pg_namespace n ON n.oid = c.relnamespace
  WHERE n.nspname = 'public' AND c.relname = 'cashbook_cash_session';
  EXECUTE format(
    'ALTER FUNCTION app_purge_cash_session(uuid, uuid, uuid) OWNER TO %I',
    table_owner
  );
END $$;

GRANT EXECUTE ON FUNCTION app_purge_cash_session(uuid, uuid, uuid) TO gym_runtime;
"""

REVERSE_SQL = r"""
DROP FUNCTION IF EXISTS app_purge_cash_session(uuid, uuid, uuid);
"""


class Migration(migrations.Migration):
    dependencies = [
        ("cashbook", "0003_unused_session_delete"),
        ("members", "0030_owner_member_purge"),
        ("sales", "0008_quantity_two_decimals"),
        ("inventory", "0008_quantity_two_decimals"),
        ("expenses", "0006_owner_or_desk_may_approve_own_expense"),
        ("salaries", "0004_owner_or_desk_may_approve_own_salary"),
        ("trainers", "0022_owner_or_desk_may_approve_own_pt_sale"),
        ("files", "0006_product_image"),
    ]

    operations = [migrations.RunSQL(FORWARD_SQL, REVERSE_SQL)]
