from datetime import date
from io import StringIO

from django.core.management import call_command
from rest_framework.test import APITestCase

from housing.models import Dwelling, Ownership
from people.models import Person


class OwnershipTests(APITestCase):
    def setUp(self):
        call_command("seed_demo", stdout=StringIO())
        self.home = Dwelling.objects.get(code="A-101")
        self.url = f"/api/viviendas/{self.home.pk}/"

    def test_seed_is_idempotent(self):
        call_command("seed_demo", stdout=StringIO())
        self.assertEqual((Person.objects.count(), Dwelling.objects.count(), Ownership.objects.count()), (6, 4, 5))

    def test_invalid_replacement_preserves_home_and_links(self):
        old_ids = list(self.home.owners.values_list("pk", flat=True))
        for invalid_ids in ([], [old_ids[0], old_ids[0]], [999999]):
            response = self.client.put(self.url, {"code": "CAMBIO", "owner_ids": invalid_ids}, format="json")
            self.assertEqual(response.status_code, 400)
        self.home.refresh_from_db()
        self.assertEqual(self.home.code, "A-101")
        self.assertCountEqual(self.home.owners.values_list("pk", flat=True), old_ids)

    def test_patch_omitted_owners_and_retained_dates(self):
        original = self.home.ownership_set.first()
        response = self.client.patch(self.url, {"description": "Prueba parcial"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["owners"]), 2)
        response = self.client.patch(self.url, {"owner_ids": [original.person_id]}, format="json")
        self.assertEqual(response.status_code, 200)
        original.refresh_from_db()
        self.assertEqual(original.since, date(2026, 3, 1))
        self.assertEqual(self.home.ownership_set.count(), 1)

    def test_delete_protection_and_cascade(self):
        person = Person.objects.get(email="demo2@example.com")
        url = f"/api/personas/{person.id}/"
        self.assertEqual(self.client.delete(url).status_code, 400)
        self.assertEqual(self.client.delete(self.url).status_code, 204)
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.get(url).status_code, 404)

