import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("customer", "0005_workspace_preferences_and_goal_progress")]

    operations = [
        migrations.AddField(
            model_name=model_name,
            name="day_of_month",
            field=models.SmallIntegerField(
                blank=True, null=True,
                validators=[django.core.validators.MinValueValidator(1), django.core.validators.MaxValueValidator(31)],
            ),
        )
        for model_name in ("incomestream", "expense")
    ] + [
        migrations.AddConstraint(
            model_name=model_name,
            constraint=models.CheckConstraint(
                condition=models.Q(day_of_month__isnull=True) | models.Q(cadence="monthly", day_of_month__range=(1, 31)),
                name=constraint_name,
            ),
        )
        for model_name, constraint_name in (
            ("incomestream", "customer_income_monthly_day"),
            ("expense", "customer_expense_monthly_day"),
        )
    ]
