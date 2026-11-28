from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('market_data', '0011_alter_acquisitionevent_receipt_metadata_and_more')]

    operations = [
        migrations.AlterField(
            model_name='marketdataset', name='payload_kind',
            field=models.CharField(
                max_length=20, default='numerical',
                choices=[('numerical', 'Numerical'), ('spatial', 'Spatial'),
                         ('reference', 'Reference'), ('relations', 'Relations')],
            ),
        ),
    ]
