from rest_framework import serializers


from people.models import Person
from .models import AccessPoint, Dwelling, DwellingMembership, OWNER_ROLES, Site


class OwnerSerializer(serializers.ModelSerializer):
    can_view_profile = serializers.SerializerMethodField()

    def get_can_view_profile(self, person):
        user = self.context["request"].user
        from .scope import visible_people
        return visible_people(user).filter(pk=person.pk).exists()

    class Meta:
        model = Person
        fields = ("id", "first_name", "last_name", "can_view_profile")


class SiteSerializer(serializers.ModelSerializer):
    duracion_invitaciones = serializers.IntegerField(source="invitation_minutes", min_value=1, max_value=1440, required=False)
    administrator = serializers.PrimaryKeyRelatedField(
        queryset=Person.objects.all(),
        error_messages={"does_not_exist": "Selecciona una persona existente."},
    )

    class Meta:
        model = Site
        fields = ("id", "name", "administrator", "duracion_invitaciones")


class AccessPointSerializer(serializers.ModelSerializer):
    class Meta:
        model = AccessPoint
        fields = ("id", "site", "dwelling", "name", "kind", "enabled")

    def validate(self, attrs):
        dwelling = attrs.get("dwelling", getattr(self.instance, "dwelling", None))
        site = attrs.get("site", getattr(self.instance, "site", None))
        if dwelling and dwelling.site_id != site.pk:
            raise serializers.ValidationError({"dwelling": "La vivienda debe pertenecer al terreno del punto."})
        return attrs


class AssignmentSerializer(serializers.Serializer):
    person = serializers.PrimaryKeyRelatedField(queryset=Person.objects.all())
    role = serializers.ChoiceField(choices=DwellingMembership.Role.choices)
    since = serializers.DateField(required=False)


class MembershipSerializer(serializers.ModelSerializer):
    person = OwnerSerializer(read_only=True)
    role_label = serializers.CharField(source="get_role_display", read_only=True)

    class Meta:
        model = DwellingMembership
        fields = ("person", "role", "role_label", "since", "assigned_by")


class DwellingSerializer(serializers.ModelSerializer):
    site_name = serializers.CharField(source="site.name", read_only=True)
    kind_label = serializers.CharField(source="get_kind_display", read_only=True)
    owners = serializers.SerializerMethodField()
    memberships = MembershipSerializer(many=True, read_only=True)
    owner_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1), write_only=True, allow_empty=False,
        error_messages={"empty": "Selecciona al menos un propietario."},
    )

    class Meta:
        model = Dwelling
        fields = ("id", "code", "reference", "description", "site", "site_name", "kind", "kind_label",
                  "owners", "owner_ids", "memberships")
        extra_kwargs = {

            "site": {"error_messages": {"does_not_exist": "El terreno seleccionado no existe."}},
        }

    def get_owners(self, dwelling):
        owners = [link.person for link in dwelling.memberships.all() if link.role in OWNER_ROLES]
        return OwnerSerializer(owners, many=True, context=self.context).data

    def validate_owner_ids(self, values):
        if len(values) != len(set(values)):
            raise serializers.ValidationError("Los propietarios no pueden repetirse.")
        if Person.objects.filter(pk__in=values).count() != len(values):
            raise serializers.ValidationError("Uno o más propietarios no existen.")
        if self.instance and self.instance.memberships.filter(person_id__in=values).exclude(role__in=OWNER_ROLES).exists():
            raise serializers.ValidationError("Una persona seleccionada ya tiene otro rol en esta vivienda.")
        return values

    def validate(self, attrs):
        from django.db.models import Q
        site = attrs.get("site", getattr(self.instance, "site", None))
        if site and "owner_ids" in attrs:
            allowed = Person.objects.filter(
                Q(dwelling_links__dwelling__site=site) | Q(jobs__site=site) |
                Q(registered_by=site.administrator) | Q(pk=site.administrator_id)
            )
            if self.instance:
                allowed = (allowed | self.instance.members.all()).distinct()
            if allowed.filter(pk__in=attrs["owner_ids"]).distinct().count() != len(attrs["owner_ids"]):
                raise serializers.ValidationError({"owner_ids": "Los propietarios deben pertenecer al ámbito del terreno."})
        return attrs

    def replace_owners(self, dwelling, owner_ids):
        # Cambiar propietarios conserva arrendatarios, convivientes y fechas de vínculos vigentes.
        links = dwelling.memberships.filter(role__in=OWNER_ROLES)
        links.exclude(person_id__in=owner_ids).delete()
        retained = set(links.values_list("person_id", flat=True))
        DwellingMembership.objects.bulk_create([
            DwellingMembership(dwelling=dwelling, person_id=person_id)
            for person_id in owner_ids if person_id not in retained
        ])

    def create(self, validated_data):
        owner_ids = validated_data.pop("owner_ids")
        dwelling = Dwelling.objects.create(**validated_data)
        self.replace_owners(dwelling, owner_ids)
        return dwelling

    def update(self, instance, validated_data):
        owner_ids = validated_data.pop("owner_ids", None)
        instance = super().update(instance, validated_data)
        if owner_ids is not None:
            self.replace_owners(instance, owner_ids)
        return instance



class AuthorizationSerializer(serializers.Serializer):
    persona = serializers.PrimaryKeyRelatedField(queryset=Person.objects.all())
    activa = serializers.BooleanField(required=True)
