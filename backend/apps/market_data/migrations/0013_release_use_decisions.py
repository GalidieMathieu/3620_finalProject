import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("market_data", "0012_align_payload_kind_width")]

    operations = [
        migrations.CreateModel(
            name="ReleaseUseDecision",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("approved", models.BooleanField()),
                ("recorded_at", models.DateTimeField(auto_now_add=True)),
                ("reviewer", models.CharField(max_length=120)),
                ("evidence_reference", models.CharField(max_length=500)),
                ("attribution", models.CharField(blank=True, max_length=250)),
                (
                    "release",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        to="market_data.datasetrelease",
                    ),
                ),
            ],
            options={
                "indexes": [
                    models.Index(
                        fields=["release", "-id"], name="md_use_release_latest"
                    )
                ],
                "constraints": [
                    models.CheckConstraint(
                        condition=~models.Q(reviewer="")
                        & ~models.Q(evidence_reference=""),
                        name="md_use_review_required",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(approved=False) | ~models.Q(attribution=""),
                        name="md_use_attribution_required",
                    ),
                ],
            },
        ),
        migrations.RunSQL(
            "CREATE TRIGGER md_use_append_only BEFORE UPDATE OR DELETE ON market_data_releaseusedecision "
            "FOR EACH ROW EXECUTE FUNCTION ns_md_immutable_guard()",
            "DROP TRIGGER md_use_append_only ON market_data_releaseusedecision",
        ),
    ]
