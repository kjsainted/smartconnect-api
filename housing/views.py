from django.db import transaction
from rest_framework.viewsets import ModelViewSet

from .models import Dwelling
from .serializers import DwellingSerializer


class DwellingViewSet(ModelViewSet):
    queryset = Dwelling.objects.order_by("id").prefetch_related("owners")
    serializer_class = DwellingSerializer

    # Se validan y guardan la vivienda y sus propietarios en una sola transacción.
    @transaction.atomic
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)

