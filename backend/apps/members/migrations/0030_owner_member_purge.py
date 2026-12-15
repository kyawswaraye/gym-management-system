"""Let an owner remove one member and the gym rows that belong to that member.

User triggers stay in place for ordinary writes. This function turns them off
only inside the caller's transaction, deletes that member's graph, rebuilds
the affected till totals, and turns the triggers back on before it returns.
"""

from django.db import migrations

FORWARD_SQL = r"""
CREATE OR REPLACE FUNCTION app_purge_member(p_gym uuid, p_member uuid, p_actor uuid)
RETURNS void
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, public
SET row_security = on
AS $fn$
DECLARE
  linked uuid;
  photo uuid;
  removed integer;
  guard integer;
  rel text;
  relations text[] := ARRAY[
    'notifications_push_attempt',
    'notifications_notification',
    'trainers_service_session_ledger',
    'trainers_pt_booking',
    'classes_class_booking',
    'trainers_member_service_package',
    'trainers_pt_commission_payment',
    'trainers_pt_commission',
    'trainers_trainer_assignment',
    'trainers_pt_sale',
    'sales_retail_return_line',
    'sales_retail_return',
    'inventory_stock_movement',
    'sales_retail_sale_line',
    'sales_retail_sale',
    'members_receipt',
    'members_payment',
    'expenses_expense',
    'cashbook_cash_transaction',
    'cashbook_cash_session',
    'members_check_in',
    'members_membership',
    'members_member_device',
    'tenants_idempotency_record',
    'users_refresh_session',
    'files_file_asset',
    'members_member'
  ];
BEGIN
  IF current_setting('app.gym_id', true) IS DISTINCT FROM p_gym::text THEN
    RAISE EXCEPTION 'member_purge: gym context is required';
  END IF;
  IF NOT EXISTS (
    SELECT 1
    FROM tenants_gym_membership
    WHERE gym_id = p_gym
      AND id = p_actor
      AND is_owner
      AND status = 'ACTIVE'
  ) THEN
    RAISE EXCEPTION 'member_purge: owner is required';
  END IF;

  SELECT linked_user_id, profile_photo_asset_id
    INTO linked, photo
  FROM members_member
  WHERE gym_id = p_gym AND id = p_member
  FOR UPDATE;
  IF NOT FOUND THEN
    RAISE EXCEPTION 'member_purge: member was not found';
  END IF;

  DROP TABLE IF EXISTS purge_payment;
  DROP TABLE IF EXISTS purge_sale;
  DROP TABLE IF EXISTS purge_pt_sale;
  DROP TABLE IF EXISTS purge_cash;
  DROP TABLE IF EXISTS purge_session;
  DROP TABLE IF EXISTS purge_expense;
  DROP TABLE IF EXISTS purge_file;
  CREATE TEMP TABLE purge_payment (id uuid PRIMARY KEY) ON COMMIT DROP;
  CREATE TEMP TABLE purge_sale (id uuid PRIMARY KEY) ON COMMIT DROP;
  CREATE TEMP TABLE purge_pt_sale (id uuid PRIMARY KEY) ON COMMIT DROP;
  CREATE TEMP TABLE purge_cash (id uuid PRIMARY KEY) ON COMMIT DROP;
  CREATE TEMP TABLE purge_session (id uuid PRIMARY KEY) ON COMMIT DROP;
  CREATE TEMP TABLE purge_expense (id uuid PRIMARY KEY) ON COMMIT DROP;
  CREATE TEMP TABLE purge_file (id uuid PRIMARY KEY) ON COMMIT DROP;

  INSERT INTO purge_sale
  SELECT id FROM sales_retail_sale WHERE gym_id = p_gym AND member_id = p_member;
  INSERT INTO purge_pt_sale
  SELECT id FROM trainers_pt_sale WHERE gym_id = p_gym AND member_id = p_member;
  INSERT INTO purge_payment
  SELECT id FROM members_payment WHERE gym_id = p_gym AND member_id = p_member
  ON CONFLICT DO NOTHING;
  INSERT INTO purge_payment
  SELECT payment_id FROM sales_retail_sale
  WHERE gym_id = p_gym AND id IN (SELECT id FROM purge_sale) AND payment_id IS NOT NULL
  ON CONFLICT DO NOTHING;
  INSERT INTO purge_payment
  SELECT payment_id FROM sales_retail_return
  WHERE gym_id = p_gym AND sale_id IN (SELECT id FROM purge_sale) AND payment_id IS NOT NULL
  ON CONFLICT DO NOTHING;
  INSERT INTO purge_payment
  SELECT payment_id FROM trainers_pt_sale
  WHERE gym_id = p_gym AND id IN (SELECT id FROM purge_pt_sale) AND payment_id IS NOT NULL
  ON CONFLICT DO NOTHING;
  guard := 0;
  LOOP
    INSERT INTO purge_payment
    SELECT id FROM members_payment
    WHERE gym_id = p_gym
      AND (
        original_payment_id IN (SELECT id FROM purge_payment)
        OR id IN (
          SELECT reversal_payment_id FROM members_payment
          WHERE gym_id = p_gym
            AND id IN (SELECT id FROM purge_payment)
            AND reversal_payment_id IS NOT NULL
        )
      )
    ON CONFLICT DO NOTHING;
    GET DIAGNOSTICS removed = ROW_COUNT;
    guard := guard + 1;
    EXIT WHEN removed = 0 OR guard > 8;
  END LOOP;

  INSERT INTO purge_expense
  SELECT expense_id FROM trainers_pt_commission_payment
  WHERE gym_id = p_gym
    AND pt_commission_id IN (
      SELECT id FROM trainers_pt_commission
      WHERE gym_id = p_gym AND pt_sale_id IN (SELECT id FROM purge_pt_sale)
    )
  ON CONFLICT DO NOTHING;
  INSERT INTO purge_expense
  SELECT reversal_expense_id FROM trainers_pt_commission_payment
  WHERE gym_id = p_gym
    AND reversal_expense_id IS NOT NULL
    AND pt_commission_id IN (
      SELECT id FROM trainers_pt_commission
      WHERE gym_id = p_gym AND pt_sale_id IN (SELECT id FROM purge_pt_sale)
    )
  ON CONFLICT DO NOTHING;

  INSERT INTO purge_cash
  SELECT cash_transaction_id FROM members_payment
  WHERE gym_id = p_gym AND id IN (SELECT id FROM purge_payment) AND cash_transaction_id IS NOT NULL
  ON CONFLICT DO NOTHING;
  INSERT INTO purge_cash
  SELECT id FROM cashbook_cash_transaction
  WHERE gym_id = p_gym
    AND source_id IN (SELECT id FROM purge_payment UNION SELECT id FROM purge_expense)
  ON CONFLICT DO NOTHING;
  INSERT INTO purge_cash
  SELECT cash_transaction_id FROM trainers_pt_commission_payment
  WHERE gym_id = p_gym AND cash_transaction_id IS NOT NULL
    AND pt_commission_id IN (
      SELECT id FROM trainers_pt_commission
      WHERE gym_id = p_gym AND pt_sale_id IN (SELECT id FROM purge_pt_sale)
    )
  ON CONFLICT DO NOTHING;
  INSERT INTO purge_cash
  SELECT reversal_cash_transaction_id FROM trainers_pt_commission_payment
  WHERE gym_id = p_gym AND reversal_cash_transaction_id IS NOT NULL
    AND pt_commission_id IN (
      SELECT id FROM trainers_pt_commission
      WHERE gym_id = p_gym AND pt_sale_id IN (SELECT id FROM purge_pt_sale)
    )
  ON CONFLICT DO NOTHING;
  INSERT INTO purge_cash
  SELECT cash_transaction_id FROM expenses_expense
  WHERE gym_id = p_gym AND id IN (SELECT id FROM purge_expense) AND cash_transaction_id IS NOT NULL
  ON CONFLICT DO NOTHING;
  guard := 0;
  LOOP
    INSERT INTO purge_cash
    SELECT id FROM cashbook_cash_transaction
    WHERE gym_id = p_gym AND reversal_of_id IN (SELECT id FROM purge_cash)
    ON CONFLICT DO NOTHING;
    GET DIAGNOSTICS removed = ROW_COUNT;
    guard := guard + 1;
    EXIT WHEN removed = 0 OR guard > 8;
  END LOOP;
  INSERT INTO purge_session
  SELECT DISTINCT cash_session_id FROM cashbook_cash_transaction
  WHERE gym_id = p_gym AND id IN (SELECT id FROM purge_cash);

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
  IF photo IS NOT NULL THEN
    INSERT INTO purge_file VALUES (photo) ON CONFLICT DO NOTHING;
  END IF;
  INSERT INTO purge_file
  SELECT id FROM files_file_asset
  WHERE gym_id = p_gym AND (
    uploaded_by_member_id = p_member
    OR (owner_type = 'MEMBER' AND owner_id = p_member)
  )
  ON CONFLICT DO NOTHING;

  FOREACH rel IN ARRAY relations LOOP
    EXECUTE format('ALTER TABLE %I DISABLE TRIGGER USER', rel);
  END LOOP;

  DELETE FROM notifications_push_attempt
  WHERE gym_id = p_gym AND (
    notification_id IN (
      SELECT id FROM notifications_notification
      WHERE gym_id = p_gym AND recipient_member_id = p_member
    )
    OR member_device_id IN (
      SELECT id FROM members_member_device WHERE gym_id = p_gym AND member_id = p_member
    )
  );
  DELETE FROM notifications_notification
  WHERE gym_id = p_gym AND recipient_member_id = p_member;

  guard := 0;
  LOOP
    DELETE FROM trainers_service_session_ledger AS entry
    WHERE entry.gym_id = p_gym
      AND (
        entry.member_service_package_id IN (
          SELECT id FROM trainers_member_service_package
          WHERE gym_id = p_gym AND member_id = p_member
        )
        OR entry.pt_booking_id IN (
          SELECT id FROM trainers_pt_booking WHERE gym_id = p_gym AND member_id = p_member
        )
        OR entry.class_booking_id IN (
          SELECT id FROM classes_class_booking
          WHERE gym_id = p_gym AND (
            member_id = p_member
            OR created_by_member_id = p_member
            OR updated_by_member_id = p_member
          )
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
  DELETE FROM classes_class_booking
  WHERE gym_id = p_gym AND (
    member_id = p_member
    OR created_by_member_id = p_member
    OR updated_by_member_id = p_member
  );
  DELETE FROM trainers_pt_booking WHERE gym_id = p_gym AND member_id = p_member;
  DELETE FROM trainers_member_service_package WHERE gym_id = p_gym AND member_id = p_member;
  DELETE FROM trainers_pt_commission_payment
  WHERE gym_id = p_gym AND pt_commission_id IN (
    SELECT id FROM trainers_pt_commission
    WHERE gym_id = p_gym AND pt_sale_id IN (SELECT id FROM purge_pt_sale)
  );
  DELETE FROM trainers_pt_commission
  WHERE gym_id = p_gym AND pt_sale_id IN (SELECT id FROM purge_pt_sale);
  DELETE FROM trainers_trainer_assignment WHERE gym_id = p_gym AND member_id = p_member;

  DELETE FROM sales_retail_return_line
  WHERE gym_id = p_gym AND retail_return_id IN (
    SELECT id FROM sales_retail_return
    WHERE gym_id = p_gym AND sale_id IN (SELECT id FROM purge_sale)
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
        WHERE child.gym_id = movement.gym_id AND child.reverses_movement_id = movement.id
      );
    GET DIAGNOSTICS removed = ROW_COUNT;
    guard := guard + 1;
    EXIT WHEN removed = 0 OR guard > 8;
  END LOOP;
  DELETE FROM sales_retail_return
  WHERE gym_id = p_gym AND sale_id IN (SELECT id FROM purge_sale);

  UPDATE members_payment
  SET reversal_payment_id = NULL, retail_sale_id = NULL, pt_sale_id = NULL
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
  DELETE FROM sales_retail_sale WHERE gym_id = p_gym AND id IN (SELECT id FROM purge_sale);
  DELETE FROM trainers_pt_sale WHERE gym_id = p_gym AND id IN (SELECT id FROM purge_pt_sale);

  UPDATE expenses_expense
  SET reversal_expense_id = NULL,
      original_expense_id = NULL,
      receipt_file_asset_id = NULL
  WHERE gym_id = p_gym AND id IN (SELECT id FROM purge_expense);
  DELETE FROM expenses_expense WHERE gym_id = p_gym AND id IN (SELECT id FROM purge_expense);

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
      expected_closing = session.opening_cash + totals.sales - totals.expenses + totals.manual_net,
      difference = CASE
        WHEN session.actual_closing IS NULL THEN NULL
        ELSE session.actual_closing
          - (session.opening_cash + totals.sales - totals.expenses + totals.manual_net)
      END,
      difference_reason = CASE
        WHEN session.status = 'OPEN' THEN ''
        WHEN session.actual_closing IS NOT DISTINCT FROM (
          session.opening_cash + totals.sales - totals.expenses + totals.manual_net
        ) THEN session.difference_reason
        WHEN btrim(session.difference_reason) = '' THEN 'Member record removed'
        ELSE session.difference_reason
      END
  FROM (
    SELECT waiting.id, counted.sales, counted.expenses, counted.manual_net
    FROM purge_session AS waiting
    CROSS JOIN LATERAL app_cash_session_totals(p_gym, waiting.id) AS counted
  ) AS totals
  WHERE session.gym_id = p_gym AND session.id = totals.id;

  DELETE FROM members_check_in WHERE gym_id = p_gym AND member_id = p_member;
  DELETE FROM members_membership WHERE gym_id = p_gym AND member_id = p_member;
  DELETE FROM members_member_device WHERE gym_id = p_gym AND member_id = p_member;
  DELETE FROM tenants_idempotency_record
  WHERE gym_id = p_gym AND actor_member_id = p_member;
  UPDATE users_refresh_session
  SET replaced_by_session_id = NULL
  WHERE selected_gym_id = p_gym
    AND member_id = p_member
    AND replaced_by_session_id IS NOT NULL;
  DELETE FROM users_refresh_session
  WHERE selected_gym_id = p_gym AND member_id = p_member;
  DELETE FROM files_file_asset
  WHERE gym_id = p_gym AND id IN (SELECT id FROM purge_file);
  DELETE FROM members_member WHERE gym_id = p_gym AND id = p_member;

  SET CONSTRAINTS ALL IMMEDIATE;
  FOREACH rel IN ARRAY relations LOOP
    EXECUTE format('ALTER TABLE %I ENABLE TRIGGER USER', rel);
  END LOOP;

  IF linked IS NOT NULL THEN
    PERFORM app_retire_passwordless_member_login(linked);
  END IF;
END;
$fn$;

REVOKE ALL ON FUNCTION app_purge_member(uuid, uuid, uuid) FROM PUBLIC;

DO $$
DECLARE
  table_owner name;
BEGIN
  SELECT pg_get_userbyid(c.relowner)
    INTO table_owner
  FROM pg_class c
  JOIN pg_namespace n ON n.oid = c.relnamespace
  WHERE n.nspname = 'public' AND c.relname = 'members_member';
  EXECUTE format('ALTER FUNCTION app_purge_member(uuid, uuid, uuid) OWNER TO %I', table_owner);
END $$;

GRANT EXECUTE ON FUNCTION app_purge_member(uuid, uuid, uuid) TO gym_runtime;
"""

REVERSE_SQL = r"""
DROP FUNCTION IF EXISTS app_purge_member(uuid, uuid, uuid);
"""


class Migration(migrations.Migration):
    dependencies = [
        ("members", "0029_unused_member_delete"),
        ("sales", "0008_quantity_two_decimals"),
        ("inventory", "0008_quantity_two_decimals"),
        ("trainers", "0022_owner_or_desk_may_approve_own_pt_sale"),
        ("classes", "0008_member_self_actors"),
        ("cashbook", "0003_unused_session_delete"),
        ("expenses", "0006_owner_or_desk_may_approve_own_expense"),
        ("notifications", "0005_phase7_channel_contract"),
        ("files", "0006_product_image"),
        ("users", "0010_retire_passwordless_member_login"),
        ("tenants", "0029_member_self_actors"),
    ]

    operations = [migrations.RunSQL(FORWARD_SQL, REVERSE_SQL)]
