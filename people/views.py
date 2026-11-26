from rest_framework.exceptions import PermissionDenied

from config.viewsets import ScopedViewSet
from .models import Person
from .serializers import PersonSerializer


class PersonViewSet(ScopedViewSet):
    queryset = Person.objects.order_by("id")
    serializer_class = PersonSerializer

    def scoped(self, queryset, *, write):
        return queryset.filter(user=self.request.user)

    def perform_create(self, serializer):
        if not self.request.user.is_staff:
            raise PermissionDenied("Solo el personal de gestión puede registrar personas.")
        serializer.save()

    def perform_destroy(self, instance):
        if not self.request.user.is_staff:
            raise PermissionDenied("Solo el personal de gestión puede eliminar personas.")
        instance.delete()
