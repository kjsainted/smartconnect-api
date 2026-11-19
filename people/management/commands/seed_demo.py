from datetime import date

from django.core.management.base import BaseCommand
from django.db import transaction

from housing.models import Dwelling, DwellingMembership, Site
from people.models import Person


class Command(BaseCommand):
    help = "Carga la muestra ficticia de dos terrenos y sus vínculos residenciales."

    @transaction.atomic
    def handle(self, *args, **options):
        names = [("Lía", "Solís"), ("Bruno", "Prado"), ("Inés", "Lago"),
                 ("Alma", "Vega"), ("Teo", "Ríos"), ("Luz", "Olmo")]
        people = []
        for number, (first, last) in enumerate(names, start=1):
            person, _ = Person.objects.get_or_create(
                email=f"demo{number}@example.com",
                defaults={"first_name": first, "last_name": last, "phone": f"0000-00{number:02}"},
            )
            people.append(person)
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
            home, _ = Dwelling.objects.update_or_create(code=code, defaults={"description":label,"site":site,"kind":kind})
            for index, participation, assigner in links:
                DwellingMembership.objects.update_or_create(
                    person=people[index], dwelling=home,
                    defaults={"role":participation, "since":date(2026,3,1),
                              "assigned_by":people[assigner] if assigner is not None else None},
                )
        self.stdout.write(self.style.SUCCESS("Muestra de SmartConnect cargada."))

