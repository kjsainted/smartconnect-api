from django.conf import settings
from django.core.validators import RegexValidator, MinLengthValidator
from django.db import models


class Person(models.Model):
    registered_by = models.ForeignKey("self", on_delete=models.SET_NULL, null=True, blank=True, related_name="registered_people")
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                related_name="person", null=True, blank=True)
    first_name = models.CharField("nombre", max_length=100, validators=[MinLengthValidator(3)])
    last_name = models.CharField("apellido", max_length=100, validators=[MinLengthValidator(3)])
    email = models.EmailField("correo", unique=True)
    phone = models.CharField("teléfono", max_length=20, blank=True, validators=[
        RegexValidator(r"\A[0-9]+\Z", "Ingresa solo dígitos del 0 al 9.")
    ])
    previous_phone = models.CharField("teléfono anterior", max_length=20, blank=True, editable=False)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(phone__regex=r"\A[0-9]*\Z"),
                                              name="person_phone_digits")]
        verbose_name = "persona"
        verbose_name_plural = "personas"

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

