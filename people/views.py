from rest_framework.exceptions import PermissionDenied
from config.viewsets import ScopedViewSet
from .models import Person
from .serializers import PersonSerializer


class PersonViewSet(ScopedViewSet):
    queryset = Person.objects.order_by("id")
    serializer_class = PersonSerializer
    ordering_fields = ["id", "first_name", "last_name"]
    search_fields = ["first_name", "last_name"]

    def scoped(self, queryset, *, write):
        from housing.scope import visible_people
        return queryset.filter(pk__in=visible_people(self.request.user, write=write))

    def perform_create(self, serializer):
        from housing.scope import managed_sites, person_for
        if not managed_sites(self.request.user).exists():
            raise PermissionDenied("Se requiere administrar un terreno para registrar personas.")
        serializer.save(registered_by=person_for(self.request.user))

    def perform_destroy(self, instance):
        from housing.scope import managed_sites
        if not managed_sites(self.request.user).exists():
            raise PermissionDenied("Se requiere administrar un terreno para eliminar personas.")
        instance.delete()
