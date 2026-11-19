from django.db import transaction
from django.db.models import Prefetch
from rest_framework.generics import ListAPIView
from rest_framework.viewsets import ModelViewSet

from .models import Dwelling, DwellingMembership, Site
from .serializers import DwellingSerializer, SiteSerializer


class SiteListView(ListAPIView):
    """Catálogo de apoyo para seleccionar el terreno al crear o editar viviendas."""
    queryset = Site.objects.order_by("id")
    serializer_class = SiteSerializer


class DwellingViewSet(ModelViewSet):
    queryset = Dwelling.objects.order_by("id").select_related("site").prefetch_related(
        Prefetch("memberships", queryset=DwellingMembership.objects.select_related("person").order_by("id"))
    )
    serializer_class = DwellingSerializer

    # La validación y la escritura de todos los vínculos forman una sola transacción.
    @transaction.atomic
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)

