from django.conf import settings
from django.http import JsonResponse
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def info(request):
    return Response({"autor": ["Keoni Vergara", "Marcos Ortiz"], "asignatura": "Programación Back End",
        "proyecto": "SmartConnect", "descripcion": "Control de acceso residencial simulado mediante UID, JWT e invitaciones QR.",
        "version": "1.0"})


def not_found(request, exception):
    return JsonResponse({"detail": "La ruta solicitada no existe."}, status=404)


def server_error(request):
    return JsonResponse({"detail": "Error interno del servidor."}, status=500)
