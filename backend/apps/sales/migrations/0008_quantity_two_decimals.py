"""Store retail quantities with two decimal places.

Sale and return quantities follow the same two-place stock scale. Existing
values are rounded half away from zero.
"""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("sales", "0007_any_open_cash_session"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.AlterField(
                    model_name="retailsaleline",
                    name="quantity",
                    field=models.DecimalField(decimal_places=2, max_digits=18),
                ),
                migrations.AlterField(
                    model_name="retailreturnline",
                    name="quantity",
                    field=models.DecimalField(decimal_places=2, max_digits=18),
                ),
            ],
            database_operations=[
                migrations.RunSQL(
                    sql="""
                    ALTER TABLE sales_retail_sale_line
                      ALTER COLUMN quantity TYPE numeric(18, 2)
                      USING round(quantity, 2);
                    ALTER TABLE sales_retail_return_line
                      ALTER COLUMN quantity TYPE numeric(18, 2)
                      USING round(quantity, 2);
                    """,
                    reverse_sql="""
                    ALTER TABLE sales_retail_sale_line
                      ALTER COLUMN quantity TYPE numeric(18, 3);
                    ALTER TABLE sales_retail_return_line
                      ALTER COLUMN quantity TYPE numeric(18, 3);
                    """,
                )
            ],
        )
    ]
