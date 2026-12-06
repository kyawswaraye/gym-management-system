"""Let an owner delete a catalog product without deleting the sale.

The sale line keeps its name, SKU, and money snapshots. ``product_id`` may
become null only when every other column stays the same. Posted money checks
then treat a missing catalog id as equal on both the line and its movement.
"""

from django.db import migrations, models


FORWARD_SQL = r"""
ALTER TABLE sales_retail_sale_line ALTER COLUMN product_id DROP NOT NULL;

CREATE OR REPLACE FUNCTION app_guard_retail_line()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, public
AS $guard$
DECLARE
  parent_status text;
BEGIN
  IF TG_OP = 'UPDATE'
     AND OLD.product_id IS NOT NULL
     AND NEW.product_id IS NULL
     AND NEW.gym_id IS NOT DISTINCT FROM OLD.gym_id
     AND NEW.id IS NOT DISTINCT FROM OLD.id
     AND NEW.sale_id IS NOT DISTINCT FROM OLD.sale_id
     AND NEW.quantity IS NOT DISTINCT FROM OLD.quantity
     AND NEW.discount IS NOT DISTINCT FROM OLD.discount
     AND NEW.sku_snapshot IS NOT DISTINCT FROM OLD.sku_snapshot
     AND NEW.name_snapshot IS NOT DISTINCT FROM OLD.name_snapshot
     AND NEW.unit_price_snapshot IS NOT DISTINCT FROM OLD.unit_price_snapshot
     AND NEW.unit_cost_snapshot IS NOT DISTINCT FROM OLD.unit_cost_snapshot
     AND NEW.line_revenue IS NOT DISTINCT FROM OLD.line_revenue
     AND NEW.cost_of_goods_sold IS NOT DISTINCT FROM OLD.cost_of_goods_sold
     AND NEW.gross_profit IS NOT DISTINCT FROM OLD.gross_profit
     AND NEW.created_at IS NOT DISTINCT FROM OLD.created_at
     AND NEW.updated_at IS NOT DISTINCT FROM OLD.updated_at
     AND NEW.created_by_membership_id IS NOT DISTINCT FROM OLD.created_by_membership_id
     AND NEW.updated_by_membership_id IS NOT DISTINCT FROM OLD.updated_by_membership_id
  THEN
    RETURN NEW;
  END IF;
  IF NEW.quantity <= 0 OR NEW.discount < 0 THEN
    RAISE EXCEPTION 'retail_line_guard: quantity and discount are invalid';
  END IF;
  IF btrim(NEW.sku_snapshot) = '' OR btrim(NEW.name_snapshot) = '' THEN
    RAISE EXCEPTION 'retail_line_guard: product snapshot is required';
  END IF;
  SELECT status INTO parent_status
  FROM public.sales_retail_sale
  WHERE gym_id = NEW.gym_id AND id = NEW.sale_id;
  IF parent_status IS DISTINCT FROM 'DRAFT' THEN
    RAISE EXCEPTION 'retail_line_guard: lines are editable only on a draft';
  END IF;
  IF TG_OP = 'UPDATE' AND (
    NEW.gym_id IS DISTINCT FROM OLD.gym_id
    OR NEW.id IS DISTINCT FROM OLD.id
    OR NEW.sale_id IS DISTINCT FROM OLD.sale_id
    OR NEW.created_at IS DISTINCT FROM OLD.created_at
    OR NEW.created_by_membership_id IS DISTINCT FROM OLD.created_by_membership_id
  ) THEN
    RAISE EXCEPTION 'retail_line_guard: identity columns are immutable';
  END IF;
  RETURN NEW;
END;
$guard$;

DO $patch$
DECLARE
  rec record;
  src text;
  next text;
BEGIN
  FOR rec IN
    SELECT p.oid, p.proname
    FROM pg_proc p
    JOIN pg_namespace n ON n.oid = p.pronamespace
    WHERE n.nspname = 'public'
      AND p.proname IN ('app_retail_posting_commit', 'app_guard_retail_return_line')
  LOOP
    src := pg_get_functiondef(rec.oid);
    next := src;
    next := replace(next, 'movement.product_id = line.product_id', 'movement.product_id IS NOT DISTINCT FROM line.product_id');
    next := replace(next, 'movement.product_id = sold_product', 'movement.product_id IS NOT DISTINCT FROM sold_product');
    next := replace(next, 'original.product_id = sold_product', 'original.product_id IS NOT DISTINCT FROM sold_product');
    IF next = src THEN
      RAISE EXCEPTION 'catalog detach: % did not change', rec.proname;
    END IF;
    IF position('movement.product_id = line.product_id' in next) > 0
       OR position('movement.product_id = sold_product' in next) > 0
       OR position('original.product_id = sold_product' in next) > 0 THEN
      RAISE EXCEPTION 'catalog detach: % still equates product ids', rec.proname;
    END IF;
    EXECUTE next;
  END LOOP;
END
$patch$;
"""

REVERSE_SQL = r"""
DO $patch$
DECLARE
  rec record;
  src text;
  next text;
BEGIN
  FOR rec IN
    SELECT p.oid, p.proname
    FROM pg_proc p
    JOIN pg_namespace n ON n.oid = p.pronamespace
    WHERE n.nspname = 'public'
      AND p.proname IN ('app_retail_posting_commit', 'app_guard_retail_return_line')
  LOOP
    src := pg_get_functiondef(rec.oid);
    next := src;
    next := replace(next, 'movement.product_id IS NOT DISTINCT FROM line.product_id', 'movement.product_id = line.product_id');
    next := replace(next, 'movement.product_id IS NOT DISTINCT FROM sold_product', 'movement.product_id = sold_product');
    next := replace(next, 'original.product_id IS NOT DISTINCT FROM sold_product', 'original.product_id = sold_product');
    IF next IS DISTINCT FROM src THEN
      EXECUTE next;
    END IF;
  END LOOP;
END
$patch$;

CREATE OR REPLACE FUNCTION app_guard_retail_line()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, public
AS $guard$
DECLARE
  parent_status text;
BEGIN
  IF NEW.quantity <= 0 OR NEW.discount < 0 THEN
    RAISE EXCEPTION 'retail_line_guard: quantity and discount are invalid';
  END IF;
  IF btrim(NEW.sku_snapshot) = '' OR btrim(NEW.name_snapshot) = '' THEN
    RAISE EXCEPTION 'retail_line_guard: product snapshot is required';
  END IF;
  SELECT status INTO parent_status
  FROM public.sales_retail_sale
  WHERE gym_id = NEW.gym_id AND id = NEW.sale_id;
  IF parent_status IS DISTINCT FROM 'DRAFT' THEN
    RAISE EXCEPTION 'retail_line_guard: lines are editable only on a draft';
  END IF;
  IF TG_OP = 'UPDATE' AND (
    NEW.gym_id IS DISTINCT FROM OLD.gym_id
    OR NEW.id IS DISTINCT FROM OLD.id
    OR NEW.sale_id IS DISTINCT FROM OLD.sale_id
    OR NEW.created_at IS DISTINCT FROM OLD.created_at
    OR NEW.created_by_membership_id IS DISTINCT FROM OLD.created_by_membership_id
  ) THEN
    RAISE EXCEPTION 'retail_line_guard: identity columns are immutable';
  END IF;
  RETURN NEW;
END;
$guard$;

ALTER TABLE sales_retail_sale_line ALTER COLUMN product_id SET NOT NULL;
"""


class Migration(migrations.Migration):
    dependencies = [
        ("sales", "0005_owner_or_desk_may_approve_own_retail_sale"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.AlterField(
                    model_name="retailsaleline",
                    name="product",
                    field=models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=models.deletion.RESTRICT,
                        related_name="retail_lines",
                        to="inventory.product",
                    ),
                ),
            ],
            database_operations=[migrations.RunSQL(FORWARD_SQL, REVERSE_SQL)],
        ),
    ]
