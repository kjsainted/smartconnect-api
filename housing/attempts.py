from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import serializers, status, viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response

from .models import AccessAttempt, AccessPoint
from config.pagination import StandardPagination, StableOrderingFilter


class AttemptInput(serializers.Serializer):
    acceso = serializers.IntegerField(min_value=1, max_value=2**63 - 1)


class HistoryFilters(serializers.Serializer):
    persona = serializers.IntegerField(min_value=1, max_value=2**63 - 1, required=False)
    acceso = serializers.IntegerField(min_value=1, max_value=2**63 - 1, required=False)
    medio = serializers.ChoiceField(choices=["uid", "movil", "qr"], required=False)
    resultado = serializers.ChoiceField(choices=AccessAttempt.Result.choices, required=False)
    desde = serializers.DateField(required=False)
    hasta = serializers.DateField(required=False)

    def validate(self, data):
        if "desde" in data and "hasta" in data and data["desde"] > data["hasta"]:
            raise serializers.ValidationError("Desde debe ser anterior o igual a hasta.")
        return data


class AttemptOutput(serializers.ModelSerializer):
    class Meta:
        model = AccessAttempt
        fields = ("id", "persona", "acceso", "fecha", "medio", "resultado", "motivo", "invitacion", "solicitante", "nombre_invitado")


class HistoryPagination(PageNumberPagination):
    page_size = 10


class AccessAttemptViewSet(viewsets.GenericViewSet):
    lookup_value_regex = r"[0-9]+"
    serializer_class = AttemptOutput
    pagination_class = StandardPagination
    filter_backends = [StableOrderingFilter]
    ordering_fields = ["id", "fecha", "resultado", "medio", "acceso"]
    ordering = ["-fecha", "-id"]

    def check_permissions(self, request):
        super().check_permissions(request)
        if request.method in ("PUT", "PATCH", "DELETE"):
            raise PermissionDenied("Los intentos registrados son de solo lectura.")

    def person(self):
        person = getattr(self.request.user, "person", None)
        if person is None:
            raise PermissionDenied("Se requiere una cuenta vinculada a una persona.")
        return person

    def get_queryset(self):
        person = self.person()
        if person.managed_sites.exists():
            return AccessAttempt.objects.filter(site__administrator=person)
        return AccessAttempt.objects.filter(persona=person)

    def list(self, request):
        records = self.filter_queryset(self.get_queryset())
        form = HistoryFilters(data=request.query_params)
        form.is_valid(raise_exception=True)
        filters = dict(form.validated_data)
        for parameter, lookup in (("desde", "fecha__date__gte"), ("hasta", "fecha__date__lte")):
            if parameter in filters:
                filters[lookup] = filters.pop(parameter)
        page = self.paginate_queryset(records.filter(**filters))
        return self.get_paginated_response(self.get_serializer(page, many=True).data)

    def retrieve(self, request, pk=None):
        record = get_object_or_404(AccessAttempt, pk=pk)
        if not self.get_queryset().filter(pk=record.pk).exists():
            raise PermissionDenied("El intento está fuera de tu alcance.")
        return Response(self.get_serializer(record).data)

    @transaction.atomic
    def create(self, request):
        person = self.person()
        form = AttemptInput(data=request.data)
        form.is_valid(raise_exception=True)
        if set(request.data) != {"acceso"}:
            raise serializers.ValidationError("Envía únicamente el identificador del acceso.")
        access = get_object_or_404(AccessPoint.objects.select_for_update(), pk=form.validated_data["acceso"])
        result = AccessAttempt.Result.DENIED
        if not access.enabled:
            reason = "Punto de acceso deshabilitado."
        elif access.grants.filter(person=person, active=True).exists():
            result = AccessAttempt.Result.ALLOWED
            reason = "Autorización individual vigente."
        else:
            reason = "Sin autorización individual vigente."
        record = AccessAttempt.objects.create(persona=person, acceso=access, site_id=access.site_id,
                                              resultado=result, motivo=reason)
        return Response(self.get_serializer(record).data, status=status.HTTP_201_CREATED)    def create(self, request):
        from entrances.serializers import MobileInput
        from entrances.services import mobile_attempt
        form = MobileInput(data=request.data)
        form.is_valid(raise_exception=True)
        record = mobile_attempt(request.user, form.validated_data["acceso"])
        return Response(self.get_serializer(record).data, status=status.HTTP_201_CREATED)
