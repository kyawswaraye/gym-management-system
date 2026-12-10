"""Store stock quantities with two decimal places.

Gym stock is counted like money. A third decimal place is not used. Existing
values are rounded half away from zero to two places.
"""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("inventory", "0007_catalog_delete"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.AlterField(
                    model_name="product",
                    name="low_stock_threshold",
                    field=models.DecimalField(decimal_places=2, max_digits=18),
                ),
                migrations.AlterField(
                    model_name="stockmovement",
                    name="quantity",
                    field=models.DecimalField(decimal_places=2, max_digits=18),
                ),
            ],
            database_operations=[
                migrations.RunSQL(
                    sql="""
                    ALTER TABLE inventory_product
                      ALTER COLUMN low_stock_threshold TYPE numeric(18, 2)
                      USING round(low_stock_threshold, 2);
                    ALTER TABLE inventory_stock_movement
                      ALTER COLUMN quantity TYPE numeric(18, 2)
                      USING round(quantity, 2);
                    """,
                    reverse_sql="""
                    ALTER TABLE inventory_product
                      ALTER COLUMN low_stock_threshold TYPE numeric(18, 3);
                    ALTER TABLE inventory_stock_movement
                      ALTER COLUMN quantity TYPE numeric(18, 3);
                    """,
                )
            ],
        )
    ]
