from datetime import timedelta
from io import BytesIO
import qrcode
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.authentication import JWTAuthentication
from config.pagination import StandardPagination, StableOrderingFilter
from config.viewsets import ScopedViewSet
from housing.scope import can_invite, managed_sites, person_for, visible_people
from housing.attempts import AttemptOutput
from .authentication import DeviceAuthentication
from .models import Invitation, RFIDCredential, DurationAudit
from .serializers import (MobileInput, UIDInput, QRInput, InvitationInput, InvitationOutput,
                          DurationInput, CredentialSerializer, AuditSerializer)
from .services import mobile_attempt, uid_attempt, redeem


class PublicQRThrottle(SimpleRateThrottle):
    scope = "public_qr"

    def get_cache_key(self, request, view):
        return self.cache_format % {"scope": self.scope, "ident": self.get_ident(request)}


class MobileView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        form = MobileInput(data=request.data)
        form.is_valid(raise_exception=True)
        return Response(AttemptOutput(mobile_attempt(request.user, form.validated_data["acceso"])).data, status=201)


class UIDView(APIView):
    authentication_classes = [DeviceAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        form = UIDInput(data=request.data)
        form.is_valid(raise_exception=True)
        event = uid_attempt(request.auth, form.validated_data["uid"], form.validated_data["acceso"])
        return Response(AttemptOutput(event).data, status=201)


class RedeemView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [PublicQRThrottle]

    def post(self, request):
        form = QRInput(data=request.data)
        form.is_valid(raise_exception=True)
        return Response(redeem(form.validated_data["codigo_qr"], form.validated_data["acceso"]), status=201)


class InvitationViewSet(viewsets.GenericViewSet):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = InvitationOutput
    pagination_class = StandardPagination
    filter_backends = [StableOrderingFilter]
    ordering_fields = ["id", "issued_at", "expires_at", "guest_name"]
    ordering = ["-issued_at", "-id"]

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        response["Cache-Control"] = "no-store"
        return response

    def get_queryset(self):
        return Invitation.objects.filter(Q(requester__user=self.request.user) |
                                         Q(site__administrator__user=self.request.user)).distinct()

    def invitation(self, pk, lock=False):
        queryset = Invitation.objects.select_for_update() if lock else Invitation.objects.all()
        obj = get_object_or_404(queryset, pk=pk)
        if not self.get_queryset().filter(pk=obj.pk).exists():
            raise PermissionDenied("La invitación está fuera de tu ámbito.")
        return obj

    def list(self, request):
        rows = self.filter_queryset(self.get_queryset())
        state = request.query_params.get("estado")
        if state:
            if state == "vencida":
                rows = rows.filter(state="vigente", expires_at__lte=timezone.now())
            elif state in Invitation.State.values:
                rows = rows.filter(state=state)
                if state == "vigente":
                    rows = rows.filter(expires_at__gt=timezone.now())
            else:
                raise ValidationError({"estado": "Estado inválido."})
        return self.get_paginated_response(self.get_serializer(self.paginate_queryset(rows), many=True).data)

    def retrieve(self, request, pk=None):
        return Response(self.get_serializer(self.invitation(pk)).data)

    @transaction.atomic
    def create(self, request):
        form = InvitationInput(data=request.data)
        form.is_valid(raise_exception=True)
        access = form.validated_data["acceso"]
        if not can_invite(request.user, access):
            raise PermissionDenied("No puedes autorizar invitados para este acceso.")
        if not access.enabled:
            raise ValidationError({"acceso": "El acceso está deshabilitado."})
        issued = timezone.now()
        minutes = access.site.invitation_minutes
        invitation = Invitation.objects.create(requester=person_for(request.user), access=access, site_id=access.site_id,
            guest_name=form.validated_data["nombre_invitado"], issued_at=issued,
            duration_minutes=minutes, expires_at=issued + timedelta(minutes=minutes))
        return Response(self.get_serializer(invitation).data, status=201)

    @action(detail=True, methods=["get"])
    def qr(self, request, pk=None):
        invitation = self.invitation(pk)
        buffer = BytesIO()
        qrcode.make(invitation.code).save(buffer, format="PNG")
        return HttpResponse(buffer.getvalue(), content_type="image/png")

    @action(detail=True, methods=["patch"], url_path="duracion")
    @transaction.atomic
    def duration(self, request, pk=None):
        invitation = self.invitation(pk, lock=True)
        if not managed_sites(request.user).filter(pk=invitation.site_id).exists():
            raise PermissionDenied("Solo el administrador del terreno ajusta la duración.")
        form = DurationInput(data=request.data)
        form.is_valid(raise_exception=True)
        if invitation.effective_state != "vigente":
            raise ValidationError("Solo se ajustan invitaciones vigentes.")
        minutes = form.validated_data["duracion_minutos"]
        expires = invitation.issued_at + timedelta(minutes=minutes)
        if expires <= timezone.now():
            raise ValidationError("La duración debe mantener un vencimiento futuro desde la emisión original.")
        DurationAudit.objects.create(site_id=invitation.site_id, invitation=invitation, actor=request.user,
                                     previous_minutes=invitation.duration_minutes, new_minutes=minutes)
        invitation.duration_minutes, invitation.expires_at = minutes, expires
        invitation.save(update_fields=["duration_minutes", "expires_at"])
        return Response(self.get_serializer(invitation).data)

    @action(detail=True, methods=["post"], url_path="revocar")
    @transaction.atomic
    def revoke(self, request, pk=None):
        invitation = self.invitation(pk, lock=True)
        if invitation.effective_state != "vigente":
            raise ValidationError("Solo se revocan invitaciones vigentes.")
        invitation.state = Invitation.State.REVOKED
        invitation.revoked_at, invitation.revoked_by = timezone.now(), request.user
        invitation.save(update_fields=["state", "revoked_at", "revoked_by"])
        return Response(self.get_serializer(invitation).data)


class CredentialViewSet(ScopedViewSet):
    queryset = RFIDCredential.objects.select_related("person").order_by("id")
    serializer_class = CredentialSerializer
    ordering_fields = ["id", "uid", "active"]

    def scoped(self, queryset, *, write):
        user = self.request.user
        people = visible_people(user, write=True)
        # A resident can read their own credential but cannot issue or unblock it.
        managed = queryset.filter(person__in=people) if managed_sites(user).exists() else queryset.none()
        return managed if write else (managed | queryset.filter(person__user=user)).distinct()

    def check_person(self, person):
        if not managed_sites(self.request.user).exists() or not visible_people(self.request.user, write=True).filter(pk=person.pk).exists():
            raise PermissionDenied("Se requiere administrar un terreno de la persona.")

    def perform_create(self, serializer):
        self.check_person(serializer.validated_data["person"])
        serializer.save()

    def perform_update(self, serializer):
        self.check_person(serializer.validated_data.get("person", serializer.instance.person))
        serializer.save()


class DurationAuditViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AuditSerializer
    pagination_class = StandardPagination
    filter_backends = [StableOrderingFilter]
    ordering_fields = ["id", "changed_at"]
    ordering = ["-changed_at", "-id"]

    def get_queryset(self):
        return DurationAudit.objects.filter(site__administrator__user=self.request.user)
