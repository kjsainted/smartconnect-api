from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied
from housing.models import AccessAttempt, AccessPoint
from .models import Invitation, RFIDCredential


def record(access, medium, allowed, reason, person=None, invitation=None):
    return AccessAttempt.objects.create(
        acceso=access, site_id=access.site_id, persona=person, medio=medium,
        resultado="permitido" if allowed else "denegado", motivo=reason,
        invitacion=invitation,
        solicitante_id=invitation.requester_id if invitation else None,
        nombre_invitado=invitation.guest_name if invitation else "",
    )


def permission_result(access, person):
    if not access.enabled:
        return False, "Punto de acceso deshabilitado."
    if person and access.grants.filter(person=person, active=True).exists():
        return True, "Autorización individual vigente."
    return False, "Sin autorización individual vigente."


@transaction.atomic
def mobile_attempt(user, access_id):
    person = getattr(user, "person", None)
    if person is None:
        raise PermissionDenied("Se requiere una cuenta vinculada a una persona.")
    access = get_object_or_404(AccessPoint.objects.select_for_update(), pk=access_id)
    allowed, reason = permission_result(access, person)
    return record(access, "movil", allowed, reason, person)


@transaction.atomic
def uid_attempt(device, uid, access_id):
    if device.access_id != access_id:
        raise PermissionDenied("El lector no está vinculado a este acceso.")
    access = get_object_or_404(AccessPoint.objects.select_for_update(), pk=access_id)
    credential = RFIDCredential.objects.select_related("person").filter(uid=uid).first()
    person = credential.person if credential else None
    if not credential:
        allowed, reason = False, "Credencial desconocida."
    elif not credential.active:
        allowed, reason = False, "Credencial bloqueada."
    else:
        allowed, reason = permission_result(access, person)
    return record(access, "uid", allowed, reason, person)


@transaction.atomic
def redeem(code, access_id):
    # Lock the access first: consistent lock order with all access operations.
    access = get_object_or_404(AccessPoint.objects.select_for_update(), pk=access_id)
    invitation = Invitation.objects.select_for_update().filter(code=code).first()
    now = timezone.now()
    allowed = False
    if invitation is None:
        reason = "Código desconocido."
    elif invitation.access_id != access.pk or invitation.site_id != access.site_id:
        reason = "La invitación corresponde a otro acceso."
    elif invitation.state == Invitation.State.USED:
        reason = "Invitación ya utilizada."
    elif invitation.state == Invitation.State.REVOKED:
        reason = "Invitación revocada."
    elif invitation.expires_at <= now:
        reason = "Invitación vencida."
    elif not access.enabled:
        reason = "Punto de acceso deshabilitado."
    else:
        # The conditional update is a second guard against concurrent redemption.
        changed = Invitation.objects.filter(pk=invitation.pk, state=Invitation.State.ACTIVE,
                                             expires_at__gt=now).update(state=Invitation.State.USED, used_at=now)
        allowed = changed == 1
        reason = "Invitación vigente." if allowed else "Invitación no disponible."
    event = record(access, "qr", allowed, reason, invitation=invitation)
    output = {"intento_id": event.pk, "resultado": event.resultado, "motivo": event.motivo}
    if allowed:
        output.update(persona={"nombre": invitation.guest_name, "tipo": "invitado"},
                      acceso={"id": access.pk, "nombre": access.name}, invitacion_estado="utilizada")
    return output
