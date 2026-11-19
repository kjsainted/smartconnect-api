from rest_framework import serializers
from rest_framework.validators import UniqueValidator

from .models import Person


class PersonSerializer(serializers.ModelSerializer):
    class Meta:
        model = Person
        fields = ("id", "first_name", "last_name", "email", "phone")
        extra_kwargs = {"email": {"validators": [
            UniqueValidator(queryset=Person.objects.all(), message="Ya existe una persona con este correo.")
        ]}}

