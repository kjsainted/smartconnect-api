from datetime import date
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from rest_framework.test import APITestCase

from housing.models import Dwelling, DwellingMembership, Site
from people.models import Person


class MembershipTests(APITestCase):
    def setUp(self):
        call_command("seed_demo", stdout=StringIO())
        account = get_user_model().objects.create_user("gestion-test", is_staff=True)
        administrator = Person.objects.get(email="demo2@example.com")
        administrator.user = account
        administrator.save(update_fields=["user"])
        self.client.force_authenticate(account)
        self.home = Dwelling.objects.get(reference="A-101")
        self.url = f"/api/viviendas/{self.home.pk}/"

    def test_seed_is_idempotent_and_crosses_sites(self):
        call_command("seed_demo", stdout=StringIO())
        self.assertEqual([model.objects.count() for model in (Person, Site, Dwelling, DwellingMembership)], [100, 100, 100, 104])
        links = Person.objects.get(email="demo1@example.com").dwelling_links
        self.assertTrue(links.filter(dwelling__site__name="Parque Norte", role="ADMIN_OWNER").exists())
        self.assertTrue(links.filter(dwelling__site__name="Patio Sur", role="TENANT").exists())

    def test_invalid_replacement_is_atomic(self):
        old_ids = list(self.home.members.values_list("pk", flat=True))
        tenant = self.home.memberships.get(role="TENANT")
        for invalid_ids in ([], [old_ids[0], old_ids[0]], [999999], [tenant.person_id]):
            response = self.client.put(self.url, {"code":"CAMBIO", "site":self.home.site_id,
                "kind":"HOUSE", "owner_ids":invalid_ids}, format="json")
            self.assertEqual(response.status_code, 400)
        self.home.refresh_from_db()
        self.assertEqual(self.home.code, str(self.home.pk))
        self.assertCountEqual(self.home.members.values_list("pk", flat=True), old_ids)

    def test_patch_preserves_tenants_and_admin_role(self):
        owner = self.home.memberships.get(role="ADMIN_OWNER")
        response = self.client.patch(self.url, {"description":"Prueba parcial"}, format="json")
        self.assertEqual(len(response.data["owners"]), 2)
        response = self.client.patch(self.url, {"owner_ids":[owner.person_id]}, format="json")
        self.assertEqual(response.status_code, 200)
        owner.refresh_from_db()
        self.assertEqual((owner.since, owner.role), (date(2026,3,1), "ADMIN_OWNER"))
        self.assertTrue(self.home.memberships.filter(role="TENANT", assigned_by_id=owner.person_id).exists())

    def test_delete_protection_and_cascade(self):
        person = Person.objects.get(email="demo3@example.com")
        url = f"/api/personas/{person.pk}/"
        self.assertEqual(self.client.delete(url).status_code, 400)
        home = Dwelling.objects.get(reference="B-201")
        self.assertEqual(self.client.delete(f"/api/viviendas/{home.pk}/").status_code, 204)
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_site_and_dwelling_type_are_required(self):
        for data in ({"kind":"HOUSE"}, {"site":self.home.site_id}, {"site":self.home.site_id,"kind":"OTRO"}):
            response = self.client.post("/api/viviendas/", {"code":"PR-X","owner_ids":[self.home.members.first().pk],**data}, format="json")
            self.assertEqual(response.status_code, 400)
        self.assertEqual(self.client.get("/api/terrenos/").status_code, 200)

