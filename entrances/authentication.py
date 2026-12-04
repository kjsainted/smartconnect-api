from django.contrib.auth.hashers import check_password
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from .models import ReaderDevice


class DeviceAuthentication(BaseAuthentication):
    def authenticate(self, request):
        value = request.headers.get("X-Device-Key", "")
        try:
            device_id, secret = value.split(".", 1)
            if len(device_id) > 18 or not device_id.isdigit() or not 20 <= len(secret) <= 128:
                raise ValueError
            device = ReaderDevice.objects.select_related("access__site").get(pk=int(device_id), active=True)
        except (ValueError, ReaderDevice.DoesNotExist):
            raise AuthenticationFailed("Credencial de lector inválida.")
        if not check_password(secret, device.key_hash):
            raise AuthenticationFailed("Credencial de lector inválida.")
        return device, device

    def authenticate_header(self, request):
        return "Device"
