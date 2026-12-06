"""Owner delete removes the catalog row and keeps the stock and sale facts.

The delete trigger clears the product pointer on sale lines and stock
movements. Those rows stay. A category delete is rejected while a product
still points at it.
"""

from django.db import migrations, models


FORWARD_SQL = r"""
ALTER TABLE inventory_stock_movement ALTER COLUMN product_id DROP NOT NULL;

CREATE OR REPLACE FUNCTION app_guard_product_category_delete()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, public
AS $guard$
BEGIN
  RETURN OLD;
END;
$guard$;

CREATE OR REPLACE FUNCTION app_guard_product_delete()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, public
AS $guard$
BEGIN
  UPDATE public.sales_retail_sale_line
  SET product_id = NULL
  WHERE gym_id = OLD.gym_id AND product_id = OLD.id;
  UPDATE public.inventory_stock_movement
  SET product_id = NULL
  WHERE gym_id = OLD.gym_id AND product_id = OLD.id;
  RETURN OLD;
END;
$guard$;

CREATE OR REPLACE FUNCTION app_guard_stock_movement()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, public
AS $guard$
BEGIN
  IF TG_OP = 'UPDATE' THEN
    IF OLD.product_id IS NOT NULL
       AND NEW.product_id IS NULL
       AND NEW.gym_id IS NOT DISTINCT FROM OLD.gym_id
       AND NEW.id IS NOT DISTINCT FROM OLD.id
       AND NEW.created_at IS NOT DISTINCT FROM OLD.created_at
       AND NEW.updated_at IS NOT DISTINCT FROM OLD.updated_at
       AND NEW.quantity IS NOT DISTINCT FROM OLD.quantity
       AND NEW.movement_type IS NOT DISTINCT FROM OLD.movement_type
       AND NEW.unit_cost_snapshot IS NOT DISTINCT FROM OLD.unit_cost_snapshot
       AND NEW.reason IS NOT DISTINCT FROM OLD.reason
       AND NEW.business_date IS NOT DISTINCT FROM OLD.business_date
       AND NEW.reverses_movement_id IS NOT DISTINCT FROM OLD.reverses_movement_id
       AND NEW.retail_sale_line_id IS NOT DISTINCT FROM OLD.retail_sale_line_id
       AND NEW.created_by_membership_id IS NOT DISTINCT FROM OLD.created_by_membership_id
    THEN
      RETURN NEW;
    END IF;
    RAISE EXCEPTION 'stock_guard: stock movements are append-only';
  END IF;
  IF NEW.product_id IS NULL AND NEW.movement_type NOT IN ('SALE', 'SALE_RETURN') THEN
    RAISE EXCEPTION 'stock_guard: a stock movement requires a product';
  END IF;
  IF NEW.movement_type NOT IN (
    'OPENING', 'PURCHASE', 'SALE', 'SALE_RETURN', 'DAMAGE', 'LOSS', 'ADJUSTMENT', 'CORRECTION'
  ) THEN
    RAISE EXCEPTION 'stock_guard: movement classification is invalid';
  END IF;
  IF NEW.movement_type = 'SALE_RETURN' THEN
    IF NEW.retail_sale_line_id IS NULL OR NEW.reverses_movement_id IS NULL OR NEW.quantity <= 0 THEN
      RAISE EXCEPTION 'stock_guard: sale return evidence does not match';
    END IF;
    IF NOT EXISTS (
      SELECT 1
      FROM public.sales_retail_sale_line line
      JOIN public.inventory_stock_movement original
        ON original.gym_id = line.gym_id
       AND original.id = NEW.reverses_movement_id
      WHERE line.gym_id = NEW.gym_id
        AND line.id = NEW.retail_sale_line_id
        AND line.product_id IS NOT DISTINCT FROM NEW.product_id
        AND NEW.quantity <= line.quantity
        AND line.unit_cost_snapshot = NEW.unit_cost_snapshot
        AND original.movement_type = 'SALE'
        AND original.product_id IS NOT DISTINCT FROM NEW.product_id
        AND original.retail_sale_line_id = line.id
        AND original.quantity = -line.quantity
        AND original.unit_cost_snapshot = NEW.unit_cost_snapshot
        AND original.reverses_movement_id IS NULL
    ) THEN
      RAISE EXCEPTION 'stock_guard: sale return evidence does not match';
    END IF;
  ELSIF NEW.reverses_movement_id IS NOT NULL THEN
    RAISE EXCEPTION 'stock_guard: reversal evidence is not available';
  ELSIF NEW.movement_type = 'SALE' THEN
    IF NEW.retail_sale_line_id IS NULL OR NEW.quantity >= 0 THEN
      RAISE EXCEPTION 'stock_guard: sale and reversal evidence is not available';
    END IF;
    IF NOT EXISTS (
      SELECT 1
      FROM public.sales_retail_sale_line line
      WHERE line.gym_id = NEW.gym_id
        AND line.id = NEW.retail_sale_line_id
        AND line.product_id IS NOT DISTINCT FROM NEW.product_id
        AND line.quantity = -NEW.quantity
        AND line.unit_cost_snapshot = NEW.unit_cost_snapshot
    ) THEN
      RAISE EXCEPTION 'stock_guard: sale evidence does not match the retail line';
    END IF;
  ELSIF NEW.retail_sale_line_id IS NOT NULL THEN
    RAISE EXCEPTION 'stock_guard: sale and reversal evidence is not available';
  END IF;
  IF NEW.movement_type IN ('OPENING', 'PURCHASE') AND NEW.quantity <= 0 THEN
    RAISE EXCEPTION 'stock_guard: opening and purchase quantities must be positive';
  END IF;
  IF NEW.movement_type IN ('DAMAGE', 'LOSS') AND NEW.quantity >= 0 THEN
    RAISE EXCEPTION 'stock_guard: damage and loss quantities must be negative';
  END IF;
  IF NEW.movement_type IN ('ADJUSTMENT', 'CORRECTION') AND NEW.quantity = 0 THEN
    RAISE EXCEPTION 'stock_guard: adjustment quantity must be non-zero';
  END IF;
  IF NEW.movement_type IN ('LOSS', 'ADJUSTMENT', 'CORRECTION') AND btrim(NEW.reason) = '' THEN
    RAISE EXCEPTION 'stock_guard: manual loss, adjustment, and correction require a reason';
  END IF;
  IF NEW.unit_cost_snapshot < 0 THEN
    RAISE EXCEPTION 'stock_guard: unit cost snapshot cannot be negative';
  END IF;
  RETURN NEW;
END;
$guard$;

GRANT DELETE ON TABLE inventory_product_category TO gym_runtime;
GRANT DELETE ON TABLE inventory_product TO gym_runtime;
"""

REVERSE_SQL = r"""
REVOKE DELETE ON TABLE inventory_product FROM gym_runtime;
REVOKE DELETE ON TABLE inventory_product_category FROM gym_runtime;

CREATE OR REPLACE FUNCTION app_guard_product_delete()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, public
AS $guard$
BEGIN
  RAISE EXCEPTION 'product_guard: products cannot be deleted';
END;
$guard$;

CREATE OR REPLACE FUNCTION app_guard_product_category_delete()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, public
AS $guard$
BEGIN
  RAISE EXCEPTION 'category_guard: product categories cannot be deleted';
END;
$guard$;

CREATE OR REPLACE FUNCTION app_guard_stock_movement()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, public
AS $guard$
BEGIN
  IF TG_OP = 'UPDATE' THEN
    RAISE EXCEPTION 'stock_guard: stock movements are append-only';
  END IF;
  IF NEW.movement_type NOT IN (
    'OPENING', 'PURCHASE', 'SALE', 'SALE_RETURN', 'DAMAGE', 'LOSS', 'ADJUSTMENT', 'CORRECTION'
  ) THEN
    RAISE EXCEPTION 'stock_guard: movement classification is invalid';
  END IF;
  IF NEW.movement_type = 'SALE_RETURN' THEN
    IF NEW.retail_sale_line_id IS NULL OR NEW.reverses_movement_id IS NULL OR NEW.quantity <= 0 THEN
      RAISE EXCEPTION 'stock_guard: sale return evidence does not match';
    END IF;
    IF NOT EXISTS (
      SELECT 1
      FROM public.sales_retail_sale_line line
      JOIN public.inventory_stock_movement original
        ON original.gym_id = line.gym_id
       AND original.id = NEW.reverses_movement_id
      WHERE line.gym_id = NEW.gym_id
        AND line.id = NEW.retail_sale_line_id
        AND line.product_id = NEW.product_id
        AND NEW.quantity <= line.quantity
        AND line.unit_cost_snapshot = NEW.unit_cost_snapshot
        AND original.movement_type = 'SALE'
        AND original.product_id = NEW.product_id
        AND original.retail_sale_line_id = line.id
        AND original.quantity = -line.quantity
        AND original.unit_cost_snapshot = NEW.unit_cost_snapshot
        AND original.reverses_movement_id IS NULL
    ) THEN
      RAISE EXCEPTION 'stock_guard: sale return evidence does not match';
    END IF;
  ELSIF NEW.reverses_movement_id IS NOT NULL THEN
    RAISE EXCEPTION 'stock_guard: reversal evidence is not available';
  ELSIF NEW.movement_type = 'SALE' THEN
    IF NEW.retail_sale_line_id IS NULL OR NEW.quantity >= 0 THEN
      RAISE EXCEPTION 'stock_guard: sale and reversal evidence is not available';
    END IF;
    IF NOT EXISTS (
      SELECT 1
      FROM public.sales_retail_sale_line line
      WHERE line.gym_id = NEW.gym_id
        AND line.id = NEW.retail_sale_line_id
        AND line.product_id = NEW.product_id
        AND line.quantity = -NEW.quantity
        AND line.unit_cost_snapshot = NEW.unit_cost_snapshot
    ) THEN
      RAISE EXCEPTION 'stock_guard: sale evidence does not match the retail line';
    END IF;
  ELSIF NEW.retail_sale_line_id IS NOT NULL THEN
    RAISE EXCEPTION 'stock_guard: sale and reversal evidence is not available';
  END IF;
  IF NEW.movement_type IN ('OPENING', 'PURCHASE') AND NEW.quantity <= 0 THEN
    RAISE EXCEPTION 'stock_guard: opening and purchase quantities must be positive';
  END IF;
  IF NEW.movement_type IN ('DAMAGE', 'LOSS') AND NEW.quantity >= 0 THEN
    RAISE EXCEPTION 'stock_guard: damage and loss quantities must be negative';
  END IF;
  IF NEW.movement_type IN ('ADJUSTMENT', 'CORRECTION') AND NEW.quantity = 0 THEN
    RAISE EXCEPTION 'stock_guard: adjustment quantity must be non-zero';
  END IF;
  IF NEW.movement_type IN ('LOSS', 'ADJUSTMENT', 'CORRECTION') AND btrim(NEW.reason) = '' THEN
    RAISE EXCEPTION 'stock_guard: manual loss, adjustment, and correction require a reason';
  END IF;
  IF NEW.unit_cost_snapshot < 0 THEN
    RAISE EXCEPTION 'stock_guard: unit cost snapshot cannot be negative';
  END IF;
  RETURN NEW;
END;
$guard$;

ALTER TABLE inventory_stock_movement ALTER COLUMN product_id SET NOT NULL;
"""


class Migration(migrations.Migration):
    dependencies = [
        ("inventory", "0006_product_image"),
        ("sales", "0006_catalog_product_detach"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.AlterField(
                    model_name="stockmovement",
                    name="product",
                    field=models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=models.deletion.RESTRICT,
                        related_name="stock_movements",
                        to="inventory.product",
                    ),
                ),
            ],
            database_operations=[migrations.RunSQL(FORWARD_SQL, REVERSE_SQL)],
        ),
    ]
