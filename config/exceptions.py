from django.http import Http404
from rest_framework.exceptions import NotFound
from rest_framework.views import exception_handler


def api_exception_handler(exc, context):
    if isinstance(exc, Http404):
        exc = NotFound("El registro solicitado no existe.")
    return exception_handler(exc, context)

