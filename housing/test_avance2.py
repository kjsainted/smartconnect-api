import os
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from rest_framework.test import APITestCase

from people.models import Person
from .models import AccessPoint, Dwelling, DwellingMembership, Site


class AvanceDosTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.password = "clave-ficticia-de-prueba"
        with patch.dict(os.environ, {"SMARTCONNECT_DEMO_PASSWORD": cls.password}):
            call_command("seed_demo", cuentas=True, stdout=StringIO())
        cls.lia = Person.objects.get(user__username="lia.demo")
        cls.north = Dwelling.objects.get(reference="A-101")
        cls.south = Dwelling.objects.get(reference="B-201")
        cls.guest = Person.objects.get(email="demo6@example.com")

    def login(self, name="lia.demo"):
        result = self.client.post("/api/token/", {"username": name, "password": self.password})
        self.assertEqual(result.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + result.data["access"])
        return result.data

    def test_jwt_required_then_refresh(self):
        for resource in ["personas", "terrenos", "viviendas", "puntos-acceso"]:
            self.assertEqual(self.client.get(f"/api/{resource}/").status_code, 401)
        tokens = self.login()
        result = self.client.post("/api/token/refresh/", {"refresh": tokens["refresh"]})
        self.assertEqual(result.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + result.data["access"])
        self.assertEqual(self.client.get("/api/viviendas/").status_code, 200)

    def test_scope_limits_list_detail_and_update(self):
        self.login()
        visible = self.client.get("/api/viviendas/").data["results"]
        self.assertEqual({d["reference"] for d in visible}, {"A-101", "A-102", "B-201"})
        self.assertEqual(self.client.get(f"/api/viviendas/{Dwelling.objects.get(reference='B-202').pk}/").status_code, 403)
        result = self.client.patch(f"/api/viviendas/{self.south.pk}/", {"description": "Cambio"}, format="json")
        self.assertEqual(result.status_code, 403)
        self.assertEqual([p["id"] for p in self.client.get("/api/personas/").data["results"]], [self.lia.pk])

    def test_assignment_records_actor_and_rejections_preserve_rows(self):
        self.login()
        url = f"/api/viviendas/{self.north.pk}/asignaciones/"
        data = {"person": self.guest.pk, "role": "TENANT", "assigned_by": self.guest.pk}
        self.assertEqual(self.client.post(url, data).status_code, 201)
        link = DwellingMembership.objects.get(person=self.guest, dwelling=self.north)
        self.assertEqual((link.assigned_by_id, link.role), (self.lia.pk, "TENANT"))
        before = list(DwellingMembership.objects.order_by("pk").values())
        self.assertEqual(self.client.post(url, {**data, "role": "OWNER"}).status_code, 400)
        self.assertEqual(self.client.post(f"/api/viviendas/{self.south.pk}/asignaciones/", data).status_code, 403)
        self.assertEqual(before, list(DwellingMembership.objects.order_by("pk").values()))

    def test_private_point_and_destination_consistency(self):
        self.login("bruno.demo")
        url = "/api/puntos-acceso/"
        point = self.client.post(url, {"name": "Puerta particular sur", "site": self.south.site_id,
                                     "dwelling": self.south.pk, "kind": "DOOR"})
        self.assertEqual(point.status_code, 201)
        detail = f"{url}{point.data['id']}/"
        self.assertEqual(self.client.patch(detail, {"site": self.north.site_id}).status_code, 400)
        self.assertEqual(self.client.patch(f"/api/viviendas/{self.south.pk}/", {"site": self.north.site_id}).status_code, 400)
        self.assertEqual(self.client.delete(f"/api/viviendas/{self.south.pk}/").status_code, 400)
        self.assertTrue(AccessPoint.objects.filter(pk=point.data["id"], site_id=self.south.site_id).exists())

    def test_site_manager_cannot_move_resources_to_unmanaged_site(self):
        self.north.site.administrator = self.lia
        self.north.site.save(update_fields=["administrator"])
        self.login()
        target = {"site": self.south.site_id}
        self.assertEqual(self.client.patch(f"/api/viviendas/{self.north.pk}/", target).status_code, 403)
        point = AccessPoint.objects.get(name="Portón norte")
        self.assertEqual(self.client.patch(f"/api/puntos-acceso/{point.pk}/", target).status_code, 403)
        self.assertEqual(self.client.post("/api/puntos-acceso/", {**target, "name":"Otro", "kind":"GATE"}).status_code, 403)
        self.assertEqual(self.client.patch(f"/api/terrenos/{self.north.site_id}/", {"administrator":self.guest.pk}).status_code, 403)

    def test_unlinked_account_and_staff_without_domain_authority(self):
        account = get_user_model().objects.create_user("sin-vinculo")
        self.client.force_authenticate(account)
        for resource in ["personas", "terrenos", "viviendas", "puntos-acceso"]:
            self.assertEqual(self.client.get(f"/api/{resource}/").data["results"], [])
        account.is_staff = True
        account.save(update_fields=["is_staff"])
        url = f"/api/viviendas/{self.north.pk}/asignaciones/"
        self.assertEqual(self.client.post(url, {"person": self.guest.pk, "role": "TENANT"}).status_code, 403)

    def test_phone_requires_digits_and_preserves_leading_zero(self):
        self.login("bruno.demo")
        url = f"/api/personas/{self.guest.pk}/"
        for invalid in ["letras", "56-123", "+56123", "123 4"]:
            self.assertEqual(self.client.patch(url, {"phone": invalid}).status_code, 400)
        result = self.client.patch(url, {"phone": "0012345"})
        self.assertEqual(result.data["phone"], "0012345")
        self.assertEqual(self.client.patch(url, {"phone": ""}).status_code, 200)

    def test_generated_code_and_existing_responsible(self):
        self.login("bruno.demo")
        self.assertEqual(self.client.post("/api/terrenos/", {"name":"Prueba", "administrator":999999}).status_code, 400)
        result = self.client.post("/api/viviendas/", {"site":self.north.site_id, "kind":"HOUSE",
                                  "owner_ids":[self.lia.pk]}, format="json")
        self.assertEqual(result.status_code, 201)
        pk = result.data["id"]
        self.assertEqual(result.data["code"], str(pk))
        self.assertIsNone(result.data["reference"])
        updated = self.client.patch(f"/api/viviendas/{pk}/", {"code":"manual", "reference":"manual"})
        self.assertEqual(updated.data["code"], str(pk))
        self.assertIsNone(updated.data["reference"])

    def test_owner_navigation_respects_person_permissions(self):
        self.login()
        home = self.client.get(f"/api/viviendas/{self.north.pk}/").data
        for owner in home["owners"]:
            is_self = owner["id"] == self.lia.pk
            self.assertEqual(owner["can_view_profile"], is_self)
            self.assertEqual(self.client.get(f"/api/personas/{owner['id']}/").status_code, 200 if is_self else 403)

    def test_assignment_directory_uses_dwelling_authority_and_minimal_fields(self):
        self.login()
        url = f"/api/viviendas/{self.north.pk}/asignaciones/"
        result = self.client.get(url)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(set(result.data["roles"]), set(DwellingMembership.Role.values))
        people = result.data["results"]
        self.assertTrue(all(set(p) == {"id", "first_name", "last_name"} for p in people))
        self.assertIn(self.guest.pk, [p["id"] for p in people])
        self.assertNotIn(self.lia.pk, [p["id"] for p in people])
        self.assertEqual(self.client.get(f"/api/viviendas/{self.south.pk}/asignaciones/").status_code, 403)

    def test_seed_and_web_session(self):
        user = self.lia.user
        old_hash = user.password
        call_command("seed_demo", cuentas=True, stdout=StringIO())
        user.refresh_from_db()
        self.assertEqual(user.password, old_hash)
        self.assertEqual((Site.objects.count(), AccessPoint.objects.count()), (100, 100))
        self.assertRedirects(self.client.get("/"), "/ingresar/?next=/")
        self.assertRedirects(self.client.post("/ingresar/", {"username": user.username, "password": self.password}), "/")
        self.assertEqual(self.client.get("/api/viviendas/").status_code, 200)
        self.client.post("/salir/")
        self.assertEqual(self.client.get("/api/viviendas/").status_code, 401)
