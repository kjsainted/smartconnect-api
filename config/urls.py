from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from housing.attempts import AccessAttemptViewSet
from housing.views import AccessPointViewSet, DwellingViewSet, SiteViewSet
from people.views import PersonViewSet

router = DefaultRouter()
router.register("personas", PersonViewSet, basename="person")
router.register("viviendas", DwellingViewSet, basename="dwelling")
router.register("terrenos", SiteViewSet, basename="site")
router.register("puntos-acceso", AccessPointViewSet, basename="access-point")
router.register("intentos-acceso", AccessAttemptViewSet, basename="access-attempt")
urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/", include(router.urls)),
    path("", include("web.urls")),
]


