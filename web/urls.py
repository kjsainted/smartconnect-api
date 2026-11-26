from django.contrib.auth import views as auth_views
from django.urls import path
from .views import HomeView

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
    path("ingresar/", auth_views.LoginView.as_view(template_name="web/login.html"), name="login"),
    path("salir/", auth_views.LogoutView.as_view(), name="logout"),
]
