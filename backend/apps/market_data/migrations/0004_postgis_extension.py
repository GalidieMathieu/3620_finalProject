from django.contrib.postgres.operations import CreateExtension
from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [('market_data', '0003_exact_observation_precision')]
    operations = [CreateExtension('postgis')]
