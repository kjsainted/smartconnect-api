import os
from datetime import date

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from housing.models import AccessPoint, Dwelling, DwellingMembership, Site, AccessAuthorization, SiteWorker
from people.models import Person


class Command(BaseCommand):
    help = "Carga 100 personas, terrenos, viviendas y puntos para el laboratorio."

    def add_arguments(self, parser):
        parser.add_argument("--cuentas", action="store_true", help="Prepara las cuentas del laboratorio local.")

    @transaction.atomic
    def handle(self, *args, **options):
        names = [("Lía", "Solís"), ("Bruno", "Prado"), ("Inés", "Lago"),
                 ("Alma", "Vega"), ("Teo", "Ríos"), ("Luz", "Olmo")]
        people = []
        for number, (first, last) in enumerate(names, start=1):
            person, _ = Person.objects.get_or_create(
                email=f"demo{number}@example.com",
                defaults={"first_name": first, "last_name": last, "phone": f"000000{number:02}"},
            )
            people.append(person)
        Person.objects.filter(pk__in=[p.pk for p in people if p.pk != people[1].pk], registered_by__isnull=True).update(registered_by=people[1])
        north, _ = Site.objects.get_or_create(name="Parque Norte", defaults={"administrator":people[1]})
        south, _ = Site.objects.get_or_create(name="Patio Sur", defaults={"administrator":people[1]})
        role = DwellingMembership.Role
        homes = [
            ("A-101", "Casa del pasaje norte", north, "HOUSE", [(0,role.ADMIN_OWNER,None),(1,role.OWNER,None),(4,role.TENANT,0)]),
            ("A-102", "Casa del patio central", north, "HOUSE", [(0,role.OWNER,None)]),
            ("B-201", "Departamento del segundo piso", south, "APARTMENT", [(2,role.ADMIN_OWNER,None),(0,role.TENANT,2)]),
            ("B-202", "Departamento del ala sur", south, "APARTMENT", [(3,role.ADMIN_OWNER,None),(4,role.COHABITANT,3)]),
        ]
        for code, label, site, kind, links in homes:
            home, _ = Dwelling.objects.update_or_create(reference=code, defaults={"description":label,"site":site,"kind":kind})
            for index, participation, assigner in links:
                DwellingMembership.objects.update_or_create(
                    person=people[index], dwelling=home,
                    defaults={"role":participation, "since":date(2026,3,1),
                              "assigned_by":people[assigner] if assigner is not None else None},
                )
        for site, name, kind, dwelling in [
            (north, "Portón norte", "GATE", None), (south, "Portón sur", "GATE", None),
            (north, "Puerta A-101", "DOOR", Dwelling.objects.get(reference="A-101")),
        ]:
            AccessPoint.objects.get_or_create(site=site, name=name, defaults={"kind": kind, "dwelling": dwelling})
        for number in range(7, 101):
            person, _ = Person.objects.get_or_create(
                email=f"demo{number}@example.com",
                defaults={"first_name": "Vecino", "last_name": f"Demo {number:03d}"},
            )
            people.append(person)

        for number in range(3, 101):
            owner = people[6 + (number - 3) % 94]
            site, _ = Site.objects.get_or_create(
                name=f"Terreno demo {number:03d}", defaults={"administrator": owner}
            )
            if number >= 5:
                home, _ = Dwelling.objects.get_or_create(
                    reference=f"DEMO-{number:03d}",
                    defaults={"site": site, "kind": Dwelling.Kind.HOUSE, "description": f"Casa demo {number:03d}"},
                )
                DwellingMembership.objects.get_or_create(person=owner, dwelling=home, defaults={"role": role.OWNER})
            if number >= 4:
                AccessPoint.objects.get_or_create(site=site, name="Portón común", defaults={"kind": "GATE"})

        gate = AccessPoint.objects.get(site=north, name="Portón norte")
        SiteWorker.objects.get_or_create(site=north, person=people[5])
        for person in (people[0], people[5]):
            AccessAuthorization.objects.get_or_create(access=gate, person=person)
        if options["cuentas"]:
            for username, person, staff in [("lia.demo", people[0], False), ("bruno.demo", people[1], True),
                                            ("luz.demo", people[5], False), ("teo.demo", people[4], False)]:
                if person.user_id and person.user.username == username:
                    continue
                if person.user_id or get_user_model().objects.filter(username=username).exists():
                    raise CommandError(f"Revisa el vínculo de {username} en Django Admin.")
                password = os.environ.get("SMARTCONNECT_DEMO_PASSWORD")
                if not password:
                    raise CommandError("Define SMARTCONNECT_DEMO_PASSWORD antes de crear cuentas locales.")
                person.user = get_user_model().objects.create_user(username, password=password, is_staff=staff)
                person.save(update_fields=["user"])
        self.stdout.write(self.style.SUCCESS("Muestra de SmartConnect cargada."))

