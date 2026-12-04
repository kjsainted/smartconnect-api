from rest_framework import serializers
from housing.models import AccessPoint
from .models import Invitation, RFIDCredential, DurationAudit


class StrictSerializer(serializers.Serializer):
    def to_internal_value(self, data):
        if not isinstance(data, dict):
            raise serializers.ValidationError("Envía un objeto JSON.")
        unknown = set(data) - set(self.fields)
        if unknown:
            raise serializers.ValidationError({"detail": "Campos no permitidos: " + ", ".join(sorted(unknown))})
        return super().to_internal_value(data)


class MobileInput(StrictSerializer):
    acceso = serializers.IntegerField(min_value=1, max_value=2**63-1)


class UIDInput(MobileInput):
    uid = serializers.CharField(min_length=3, max_length=128)


class QRInput(MobileInput):
    codigo_qr = serializers.CharField(min_length=3, max_length=128, trim_whitespace=False)


class InvitationInput(StrictSerializer):
    nombre_invitado = serializers.CharField(min_length=3, max_length=120)
    acceso = serializers.PrimaryKeyRelatedField(queryset=AccessPoint.objects.all())


class DurationInput(StrictSerializer):
    duracion_minutos = serializers.IntegerField(min_value=1, max_value=1440)


class InvitationOutput(serializers.ModelSerializer):
    nombre_invitado = serializers.CharField(source="guest_name")
    acceso = serializers.IntegerField(source="access_id")
    solicitante = serializers.IntegerField(source="requester_id")
    duracion_minutos = serializers.IntegerField(source="duration_minutes")
    emitida_en = serializers.DateTimeField(source="issued_at")
    vence_en = serializers.DateTimeField(source="expires_at")
    codigo_qr = serializers.CharField(source="code")
    estado = serializers.CharField(source="effective_state")
    link_qr = serializers.SerializerMethodField()

    def get_link_qr(self, invitation):
        return self.context["request"].build_absolute_uri(f"/api/invitaciones/{invitation.pk}/qr/")

    class Meta:
        model = Invitation
        fields = ("id", "nombre_invitado", "acceso", "solicitante", "duracion_minutos",
                  "emitida_en", "vence_en", "estado", "link_qr", "codigo_qr")


class CredentialSerializer(serializers.ModelSerializer):
    class Meta:
        model = RFIDCredential
        fields = ("id", "uid", "person", "active")


class AuditSerializer(serializers.ModelSerializer):
    class Meta:
        model = DurationAudit
        fields = ("id", "site", "invitation", "actor", "changed_at", "previous_minutes", "new_minutes")
