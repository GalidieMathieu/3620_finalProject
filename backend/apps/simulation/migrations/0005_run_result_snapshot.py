from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("simulation", "0004_alter_comparison_compatibility_summary_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="run",
            name="result_snapshot",
            field=models.JSONField(null=True, blank=True, editable=False),
        ),
        migrations.RunSQL(
            "ALTER TABLE simulation_run ADD CONSTRAINT simulation_run_snapshot_bounded "
            "CHECK (result_snapshot IS NULL OR (jsonb_typeof(result_snapshot) = 'object' "
            "AND octet_length(result_snapshot::text) <= 16777216))",
            "ALTER TABLE simulation_run DROP CONSTRAINT simulation_run_snapshot_bounded",
        ),
    ]
