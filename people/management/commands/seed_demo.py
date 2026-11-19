from datetime import date

from django.core.management.base import BaseCommand
from django.db import transaction

from housing.models import Dwelling, Ownership
from people.models import Person


class Command(BaseCommand):
    help = "Carga datos ficticios de demostración sin duplicar personas, viviendas ni propiedades."

    @transaction.atomic
    def handle(self, *args, **options):
        names = [("Lía", "Solís"), ("Bruno", "Prado"), ("Inés", "Lago"),
                 ("Alma", "Vega"), ("Teo", "Ríos"), ("Luz", "Olmo")]
        owners = []
        for number, (first, last) in enumerate(names, start=1):
            person, _ = Person.objects.get_or_create(
                email=f"demo{number}@example.com",
                defaults={"first_name": first, "last_name": last, "phone": f"0000-00{number:02}"},
            )
            owners.append(person)

        homes = [
            ("A-101", "Departamento 101, edificio A", [0, 1]),
            ("A-102", "Departamento 102, edificio A", [0]),
            ("B-201", "Departamento 201, edificio B", [2]),
            ("B-202", "Departamento 202, edificio B", [3]),
        ]
        for code, description, indices in homes:
            home, _ = Dwelling.objects.get_or_create(code=code, defaults={"description": description})
            for index in indices:
                Ownership.objects.get_or_create(person=owners[index], dwelling=home,
                                                defaults={"since": date(2026, 3, 1)})
        self.stdout.write(self.style.SUCCESS("Datos ficticios de demostración disponibles."))

