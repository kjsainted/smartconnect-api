from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from housing.views import DwellingViewSet
from people.views import PersonViewSet

router = DefaultRouter()
router.register("personas", PersonViewSet, basename="person")
router.register("viviendas", DwellingViewSet, basename="dwelling")
urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include(router.urls)),
    path("", include("web.urls")),
]


