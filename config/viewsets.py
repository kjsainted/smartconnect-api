from django.db import transaction
from django.db.models.deletion import ProtectedError
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import SAFE_METHODS
from rest_framework.viewsets import ModelViewSet


class ScopedViewSet(ModelViewSet):
    """Filtra listados y distingue un objeto inexistente de uno fuera del alcance."""

    def scoped(self, queryset, *, write):
        raise NotImplementedError

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.action == "list" and not self.request.user.is_staff:
            return self.scoped(queryset, write=False).distinct()
        return queryset

    def check_object_permissions(self, request, obj):
        super().check_object_permissions(request, obj)
        if not request.user.is_staff:
            candidate = self.queryset.model.objects.filter(pk=obj.pk)
            if not self.scoped(candidate, write=request.method not in SAFE_METHODS).exists():
                raise PermissionDenied("Esta cuenta no tiene permiso sobre el registro.")

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError as exc:
            raise ValidationError({"detail": "Hay registros relacionados que impiden eliminar este recurso."}) from exc
