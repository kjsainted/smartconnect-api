from django.db import transaction
from django.db.models import Prefetch, Q
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from config.viewsets import ScopedViewSet
from people.models import Person
from .models import AccessPoint, Dwelling, DwellingMembership, Site
from .serializers import (
    AccessPointSerializer, AuthorizationSerializer, AssignmentSerializer, DwellingSerializer, MembershipSerializer, SiteSerializer,
)


def managed_homes(user):
    return Dwelling.objects.filter(
        Q(site__administrator__user=user) |
        Q(memberships__person__user=user, memberships__role=DwellingMembership.Role.ADMIN_OWNER)
    )


class SiteViewSet(ScopedViewSet):
    queryset = Site.objects.order_by("id")
    serializer_class = SiteSerializer

    def scoped(self, queryset, *, write):
        user = self.request.user
        allowed = Q(administrator__user=user)
        if not write:
            allowed |= Q(dwellings__memberships__person__user=user)
        return queryset.filter(allowed)

    def perform_create(self, serializer):
        if not self.request.user.is_staff:
            raise PermissionDenied("Solo el personal de gestión puede dar de alta terrenos.")
        serializer.save()

    def perform_update(self, serializer):
        administrator = serializer.validated_data.get("administrator", serializer.instance.administrator)
        if administrator.pk != serializer.instance.administrator_id and not self.request.user.is_staff:
            raise PermissionDenied("Solo el personal de gestión puede transferir la administración.")
        serializer.save()


class DwellingViewSet(ScopedViewSet):
    queryset = Dwelling.objects.order_by("id").select_related("site").prefetch_related(
        Prefetch("memberships", queryset=DwellingMembership.objects.select_related("person").order_by("id"))
    )
    serializer_class = DwellingSerializer

    def scoped(self, queryset, *, write):
        user = self.request.user
        if write:
            return queryset.filter(pk__in=managed_homes(user))
        return queryset.filter(Q(site__administrator__user=user) | Q(memberships__person__user=user))

    def require_site_admin(self, site):
        user = self.request.user
        if not user.is_staff and site.administrator.user_id != user.pk:
            raise PermissionDenied("Se requiere administrar el terreno.")

    def perform_create(self, serializer):
        self.require_site_admin(serializer.validated_data["site"])
        serializer.save()

    def perform_update(self, serializer):
        home = serializer.instance
        site = serializer.validated_data.get("site", home.site)
        if site.pk != home.site_id:
            self.require_site_admin(home.site)
            self.require_site_admin(site)
            if home.access_points.exists():
                raise ValidationError({"site": "Reubica primero los puntos de acceso particulares."})
        serializer.save()

    @action(detail=True, methods=["get", "post"], url_path="asignaciones")
    @transaction.atomic
    def assign(self, request, pk=None):
        home = self.get_object()
        if not managed_homes(request.user).filter(pk=home.pk).exists():
            raise PermissionDenied("Debes administrar este terreno o ser propietario administrador de la vivienda.")
        if request.method == "GET":
            available = Person.objects.exclude(dwelling_links__dwelling=home).order_by("last_name", "first_name", "pk")
            return Response({"people": list(available.values("id", "first_name", "last_name")),
                             "roles": dict(DwellingMembership.Role.choices)})
        form = AssignmentSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        link, created = DwellingMembership.objects.get_or_create(
            dwelling=home, person=data["person"],
            defaults={"role": data["role"], "since": data.get("since", timezone.localdate()),
                      "assigned_by": request.user.person},
        )
        if not created:
            raise ValidationError({"person": "La persona ya tiene una participación en esta vivienda."})
        return Response(MembershipSerializer(link, context=self.get_serializer_context()).data, status=status.HTTP_201_CREATED)


class AccessPointViewSet(ScopedViewSet):
    queryset = AccessPoint.objects.select_related("site", "dwelling").order_by("id")
    serializer_class = AccessPointSerializer

    def scoped(self, queryset, *, write):
        user = self.request.user
        allowed = Q(site__administrator__user=user)
        if not write:
            allowed |= Q(grants__person__user=user, grants__active=True) | Q(dwelling__memberships__person__user=user) | Q(
                dwelling__isnull=True, site__dwellings__memberships__person__user=user
            )
        return queryset.filter(allowed)

    def require_destination(self, site):
        user = self.request.user
        if not user.is_staff and site.administrator.user_id != user.pk:
            raise PermissionDenied("Debes administrar el terreno del punto de acceso.")

    def perform_create(self, serializer):
        self.require_destination(serializer.validated_data["site"])
        serializer.save()

    def perform_update(self, serializer):
        site = serializer.validated_data.get("site", serializer.instance.site)
        self.require_destination(site)
        if site.pk != serializer.instance.site_id:
            serializer.instance.grants.update(active=False)
        serializer.save()

    @action(detail=True, methods=["put"], url_path="autorizaciones")
    @transaction.atomic
    def authorization(self, request, pk=None):
        point = self.get_object()
        self.require_destination(point.site)
        form = AuthorizationSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        grant, created = point.grants.update_or_create(
            person=form.validated_data["persona"], defaults={"active": form.validated_data["activa"]}
        )
        return Response({"acceso": point.pk, "persona": grant.person_id, "activa": grant.active},
                        status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)
