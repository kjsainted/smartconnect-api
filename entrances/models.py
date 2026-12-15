import secrets
from django.conf import settings
from django.core.validators import MinLengthValidator, MinValueValidator, MaxValueValidator
from django.db import models
from django.utils import timezone


def invitation_code():
    return secrets.token_urlsafe(32)


class RFIDCredential(models.Model):
    uid = models.CharField(max_length=128, unique=True, validators=[MinLengthValidator(3)])
    person = models.ForeignKey("people.Person", on_delete=models.PROTECT, related_name="rfid_credentials")
    active = models.BooleanField(default=True)


class ReaderDevice(models.Model):
    name = models.CharField(max_length=100)
    access = models.ForeignKey("housing.AccessPoint", on_delete=models.PROTECT, related_name="readers")
    key_hash = models.CharField(max_length=256)
    active = models.BooleanField(default=True)

    @property
    def is_authenticated(self):
        return True


class Invitation(models.Model):
    class State(models.TextChoices):
        ACTIVE = "vigente", "Vigente"
        USED = "utilizada", "Utilizada"
        REVOKED = "revocada", "Revocada"

    requester = models.ForeignKey("people.Person", on_delete=models.PROTECT, related_name="invitations")
    guest_name = models.CharField(max_length=120, validators=[MinLengthValidator(3)])
    access = models.ForeignKey("housing.AccessPoint", on_delete=models.PROTECT, related_name="invitations")
    site = models.ForeignKey("housing.Site", on_delete=models.PROTECT, related_name="invitations")
    code = models.CharField(max_length=64, unique=True, default=invitation_code, editable=False)
    issued_at = models.DateTimeField(default=timezone.now, editable=False)
    expires_at = models.DateTimeField()
    duration_minutes = models.PositiveIntegerField(validators=[MinValueValidator(1), MaxValueValidator(1440)])
    state = models.CharField(max_length=10, choices=State.choices, default=State.ACTIVE)
    used_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    revoked_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)

    @property
    def effective_state(self):
        if self.state == self.State.ACTIVE and self.expires_at <= timezone.now():
            return "vencida"
        return self.state

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(duration_minutes__gte=1, duration_minutes__lte=1440), name="invitation_positive_duration")]


class DurationAudit(models.Model):
    site = models.ForeignKey("housing.Site", on_delete=models.PROTECT, related_name="duration_audits")
    invitation = models.ForeignKey(Invitation, on_delete=models.PROTECT, null=True, blank=True, related_name="duration_audits")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    changed_at = models.DateTimeField(auto_now_add=True)
    previous_minutes = models.PositiveIntegerField()
    new_minutes = models.PositiveIntegerField()
