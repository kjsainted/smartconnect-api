from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from housing.attempts import AccessAttemptViewSet
from housing.views import AccessPointViewSet, DwellingViewSet, SiteViewSet
from people.views import PersonViewSet
from config.public import info
from entrances.views import MobileView, UIDView, RedeemView, InvitationViewSet, CredentialViewSet, DurationAuditViewSet

router = DefaultRouter()
router.register("personas", PersonViewSet, basename="person")
router.register("viviendas", DwellingViewSet, basename="dwelling")
router.register("terrenos", SiteViewSet, basename="site")
router.register("puntos-acceso", AccessPointViewSet, basename="access-point")
router.register("intentos-acceso", AccessAttemptViewSet, basename="access-attempt")
router.register("invitaciones", InvitationViewSet, basename="invitation")
router.register("credenciales", CredentialViewSet, basename="credential")
router.register("auditoria-duracion", DurationAuditViewSet, basename="duration-audit")
handler404 = "config.public.not_found"
handler500 = "config.public.server_error"
urlpatterns = [
    path("api/info/", info),
    path("api/accesos/movil/", MobileView.as_view()),
    path("api/accesos/uid/", UIDView.as_view()),
    path("api/accesos/invitacion/", RedeemView.as_view()),
    path("admin/", admin.site.urls),
    path("api/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/", include(router.urls)),
    path("", include("web.urls")),
]


