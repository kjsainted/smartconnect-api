from django.db import models

from people.models import Person


class Dwelling(models.Model):
    code = models.CharField("código", max_length=20, unique=True)
    description = models.CharField("descripción", max_length=200, blank=True)
    owners = models.ManyToManyField(Person, through="Ownership", related_name="dwellings")

    class Meta:
        verbose_name = "vivienda"
        verbose_name_plural = "viviendas"

    def __str__(self):
        return self.code


class Ownership(models.Model):
    person = models.ForeignKey(Person, on_delete=models.PROTECT)
    dwelling = models.ForeignKey(Dwelling, on_delete=models.CASCADE)
    since = models.DateField("desde", null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["person", "dwelling"], name="unique_person_dwelling")]

