from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("housing", "0003_accesspoint")]
    operations = [
        migrations.RenameField(model_name="dwelling", old_name="code", new_name="reference"),
        migrations.AlterField(model_name="dwelling", name="reference",
                              field=models.CharField("referencia anterior", max_length=20, unique=True,
                                                     null=True, blank=True, editable=False)),
    ]
