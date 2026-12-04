from django.db import models
from django.core.validators import MinLengthValidator, MinValueValidator, MaxValueValidator

from people.models import Person


class Site(models.Model):
    invitation_minutes = models.PositiveIntegerField(default=30, validators=[MinValueValidator(1), MaxValueValidator(1440)])
    name = models.CharField("nombre", max_length=100, unique=True, validators=[MinLengthValidator(3)])
    administrator = models.ForeignKey(Person, on_delete=models.PROTECT, related_name="managed_sites")

    def __str__(self):
        return self.name


class Dwelling(models.Model):
    class Kind(models.TextChoices):
        HOUSE = "HOUSE", "Casa"
        APARTMENT = "APARTMENT", "Departamento"

    reference = models.CharField("referencia anterior", max_length=20, unique=True, null=True, blank=True, editable=False)
    description = models.CharField("descripción", max_length=200, blank=True)
    site = models.ForeignKey(Site, on_delete=models.PROTECT, related_name="dwellings")
    kind = models.CharField("tipo", max_length=12, choices=Kind.choices)
    members = models.ManyToManyField(Person, through="DwellingMembership",
                                     through_fields=("dwelling", "person"), related_name="dwellings")

    class Meta:
        verbose_name = "vivienda"
        verbose_name_plural = "viviendas"

    @property
    def code(self):
        return str(self.pk) if self.pk is not None else ""

    def __str__(self):
        return self.reference or self.code


class AccessPoint(models.Model):
    enabled = models.BooleanField("habilitado", default=True)

    class Kind(models.TextChoices):
        GATE = "GATE", "Portón"
        DOOR = "DOOR", "Puerta"

    site = models.ForeignKey(Site, on_delete=models.PROTECT, related_name="access_points")
    dwelling = models.ForeignKey(Dwelling, on_delete=models.PROTECT, related_name="access_points",
                                 null=True, blank=True)
    name = models.CharField("nombre", max_length=100, validators=[MinLengthValidator(3)])
    kind = models.CharField("tipo", max_length=8, choices=Kind.choices)

    class Meta:
        constraints = [models.UniqueConstraint(fields=("site", "name"), name="unique_access_name_per_site")]

    def __str__(self):
        return self.name


class DwellingMembership(models.Model):
    class Role(models.TextChoices):
        ADMIN_OWNER = "ADMIN_OWNER", "Propietario administrador"
        OWNER = "OWNER", "Propietario"
        TENANT = "TENANT", "Arrendatario"
        COHABITANT = "COHABITANT", "Conviviente"

    person = models.ForeignKey(Person, on_delete=models.PROTECT, related_name="dwelling_links")
    dwelling = models.ForeignKey(Dwelling, on_delete=models.CASCADE, related_name="memberships")
    role = models.CharField("participación", max_length=16, choices=Role.choices, default=Role.OWNER)
    since = models.DateField("desde", null=True, blank=True)
    assigned_by = models.ForeignKey(Person, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name="assigned_links")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["person", "dwelling"], name="unique_person_dwelling"),
        ]


OWNER_ROLES = (DwellingMembership.Role.ADMIN_OWNER, DwellingMembership.Role.OWNER)


class SiteWorker(models.Model):
    person = models.ForeignKey(Person, on_delete=models.PROTECT, related_name="jobs")
    site = models.ForeignKey(Site, on_delete=models.CASCADE, related_name="workers")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["person", "site"], name="unique_site_worker")]


class AccessAuthorization(models.Model):
    person = models.ForeignKey(Person, on_delete=models.CASCADE, related_name="access_grants")
    access = models.ForeignKey(AccessPoint, on_delete=models.CASCADE, related_name="grants")
    active = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["person", "access"], name="unique_access_grant")]


class SiteOperator(models.Model):
    person = models.ForeignKey(Person, on_delete=models.CASCADE, related_name="operator_roles")
    site = models.ForeignKey(Site, on_delete=models.CASCADE, related_name="operators")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["person", "site"], name="unique_site_operator")]


class AccessAttempt(models.Model):
    medio = models.CharField(max_length=5, choices=[("movil", "Móvil"), ("uid", "UID"), ("qr", "QR")], default="movil")
    invitacion = models.ForeignKey("entrances.Invitation", on_delete=models.PROTECT, null=True, blank=True, related_name="attempts")
    solicitante = models.ForeignKey(Person, on_delete=models.PROTECT, null=True, blank=True, related_name="guest_attempts")
    nombre_invitado = models.CharField(max_length=120, blank=True)
    class Result(models.TextChoices):
        ALLOWED = "permitido", "Permitido"
        DENIED = "denegado", "Denegado"

    persona = models.ForeignKey(Person, on_delete=models.PROTECT, related_name="attempts", null=True, blank=True)
    acceso = models.ForeignKey(AccessPoint, on_delete=models.PROTECT, related_name="attempts")
    # Conserva la jurisdicción histórica si se reubica el punto.
    site = models.ForeignKey(Site, on_delete=models.PROTECT, related_name="attempts")
    fecha = models.DateTimeField(auto_now_add=True)
    resultado = models.CharField(max_length=9, choices=Result.choices)
    motivo = models.CharField(max_length=100)

    class Meta:
        ordering = ["-fecha", "-id"]
