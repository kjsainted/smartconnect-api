from django.db import migrations, models
import django.db.models.deletion as deletion


def assign_existing_sites(apps, schema_editor):
    Dwelling = apps.get_model("housing", "Dwelling")
    Site = apps.get_model("housing", "Site")
    Person = apps.get_model("people", "Person")
    if not Dwelling.objects.exists():
        return
    # El catálogo de la versión anterior tenía viviendas sin terreno. Se conserva cada vínculo.
    admin = Person.objects.filter(email="demo2@example.com").first() or Person.objects.order_by("id").first()
    site = Site.objects.create(name="Parque Norte", administrator=admin)
    Dwelling.objects.update(site=site)


class Migration(migrations.Migration):
    dependencies = [("housing", "0001_initial")]
    operations = [
        migrations.RenameModel("Ownership", "DwellingMembership"),
        migrations.RenameField("dwelling", "owners", "members"),
        migrations.CreateModel(name="Site", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("name", models.CharField(max_length=100, unique=True, verbose_name="nombre")),
            ("administrator", models.ForeignKey(on_delete=deletion.PROTECT, related_name="managed_sites", to="people.person")),
        ]),
        migrations.AddField("dwelling", "site", models.ForeignKey(null=True, on_delete=deletion.PROTECT,
                                                                  related_name="dwellings", to="housing.site")),
        migrations.AddField("dwelling", "kind", models.CharField(max_length=12, verbose_name="tipo",
            choices=[("HOUSE", "Casa"), ("APARTMENT", "Departamento")], default="APARTMENT"), preserve_default=False),
        migrations.RunPython(assign_existing_sites, migrations.RunPython.noop),
        migrations.AlterField("dwelling", "site", models.ForeignKey(on_delete=deletion.PROTECT,
                                                                   related_name="dwellings", to="housing.site")),
        migrations.AlterField("dwellingmembership", "person", models.ForeignKey(on_delete=deletion.PROTECT,
                                                                                related_name="dwelling_links", to="people.person")),
        migrations.AlterField("dwellingmembership", "dwelling", models.ForeignKey(on_delete=deletion.CASCADE,
                                                                                  related_name="memberships", to="housing.dwelling")),
        migrations.AlterField("dwelling", "members", models.ManyToManyField(related_name="dwellings",
            through="housing.DwellingMembership", through_fields=("dwelling","person"), to="people.person")),
        migrations.AddField("dwellingmembership", "role", models.CharField(max_length=16, default="OWNER",
            choices=[("ADMIN_OWNER","Propietario administrador"),("OWNER","Propietario"),
                     ("TENANT","Arrendatario"),("COHABITANT","Conviviente")], verbose_name="participación")),
        migrations.AddField("dwellingmembership", "assigned_by", models.ForeignKey(null=True, blank=True,
            on_delete=deletion.SET_NULL, related_name="assigned_links", to="people.person")),
    ]

