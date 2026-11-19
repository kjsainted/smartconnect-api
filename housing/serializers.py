from rest_framework import serializers
from rest_framework.validators import UniqueValidator

from people.models import Person
from .models import Dwelling


class OwnerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Person
        fields = ("id", "first_name", "last_name")


class DwellingSerializer(serializers.ModelSerializer):
    owners = OwnerSerializer(many=True, read_only=True)
    owner_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1), write_only=True, allow_empty=False,
        error_messages={"empty": "Selecciona al menos un propietario."},
    )

    class Meta:
        model = Dwelling
        fields = ("id", "code", "description", "owners", "owner_ids")
        extra_kwargs = {"code": {"validators": [
            UniqueValidator(queryset=Dwelling.objects.all(), message="Ya existe una vivienda con este código.")
        ]}}

    def validate_owner_ids(self, values):
        if len(values) != len(set(values)):
            raise serializers.ValidationError("Los propietarios no pueden repetirse.")
        if Person.objects.filter(pk__in=values).count() != len(values):
            raise serializers.ValidationError("Uno o más propietarios no existen.")
        return values

    def create(self, validated_data):
        owner_ids = validated_data.pop("owner_ids")
        dwelling = Dwelling.objects.create(**validated_data)
        dwelling.owners.set(owner_ids)
        return dwelling

    def update(self, instance, validated_data):
        owner_ids = validated_data.pop("owner_ids", None)
        instance = super().update(instance, validated_data)
        if owner_ids is not None:
            # Conserva la fecha de los vínculos que continúan vigentes.
            instance.owners.set(owner_ids)
        return instance

