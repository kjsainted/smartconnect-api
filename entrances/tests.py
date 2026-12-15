import os
import secrets
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.core.cache import cache
from django.core.management import call_command
from django.db import close_old_connections, connections
from django.test import TransactionTestCase, override_settings
from django.utils import timezone
from rest_framework.test import APITestCase, APIClient
from rest_framework_simplejwt.tokens import RefreshToken
from housing.models import AccessAttempt, AccessPoint, Site, Dwelling, SiteOperator
from people.models import Person
from .models import Invitation, RFIDCredential, ReaderDevice, DurationAudit
from .services import redeem


class FinalAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        with patch.dict(os.environ, {"SMARTCONNECT_DEMO_PASSWORD": "test-only-password"}):
            call_command("seed_demo", cuentas=True, stdout=StringIO())
        cls.lia, cls.admin, cls.worker, cls.teo = [Person.objects.get(user__username=n+".demo") for n in ("lia", "bruno", "luz", "teo")]
        cls.gate = AccessPoint.objects.get(name="Portón norte")
        cls.door = AccessPoint.objects.get(name="Puerta A-101")
        cls.foreign = AccessPoint.objects.get(site__name="Terreno demo 004")
        RFIDCredential.objects.create(uid="ACTIVE-LIA", person=cls.lia)
        RFIDCredential.objects.create(uid="BLOCKED-LIA", person=cls.lia, active=False)
        RFIDCredential.objects.create(uid="WORKER-LUZ", person=cls.worker)
        secret = secrets.token_urlsafe(32)
        cls.device = ReaderDevice.objects.create(name="Reader test", access=cls.gate, key_hash=make_password(secret))
        cls.device_key = f"{cls.device.pk}.{secret}"

    def setUp(self):
        cache.clear()

    def jwt(self, person):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + str(RefreshToken.for_user(person.user).access_token))

    def invite(self, person=None, access=None):
        self.jwt(person or self.lia)
        response = self.client.post("/api/invitaciones/", {"nombre_invitado": "Camila Soto", "acceso": (access or self.gate).pk}, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        return response.data

    def redeem(self, invitation, access=None):
        self.client.credentials()
        return self.client.post("/api/accesos/invitacion/", {"codigo_qr": invitation["codigo_qr"], "acceso": (access or self.gate).pk}, format="json")

    def test_six_required_attempts_and_worker(self):
        for uid, expected in [("ACTIVE-LIA", "permitido"), ("BLOCKED-LIA", "denegado"), ("WORKER-LUZ", "permitido")]:
            self.client.credentials(HTTP_X_DEVICE_KEY=self.device_key)
            r = self.client.post("/api/accesos/uid/", {"uid": uid, "acceso": self.gate.pk}, format="json")
            self.assertEqual((r.status_code, r.data["resultado"]), (201, expected))
            row = AccessAttempt.objects.get(pk=r.data["id"])
            self.assertEqual((row.resultado, row.medio), (expected, "uid"))
            self.assertIsNotNone(row.persona_id)
        self.assertFalse(self.worker.dwellings.exists())
        for access, expected in [(self.gate, "permitido"), (self.door, "denegado")]:
            self.jwt(self.lia)
            r = self.client.post("/api/accesos/movil/", {"acceso": access.pk}, format="json")
            row = AccessAttempt.objects.get(pk=r.data["id"])
            self.assertEqual((r.status_code, row.persona_id, row.resultado, row.medio), (201, self.lia.pk, expected, "movil"))
        invitation = self.invite()
        for expected in ("permitido", "denegado"):
            r = self.redeem(invitation)
            row = AccessAttempt.objects.get(pk=r.data["intento_id"])
            self.assertEqual((r.status_code, row.resultado, row.medio), (201, expected, "qr"))
            self.assertEqual((row.solicitante_id, row.nombre_invitado), (self.lia.pk, "Camila Soto"))
            self.assertIsNone(row.persona_id)
            self.assertNotIn(invitation["codigo_qr"], str(row.__dict__))
            if expected == "denegado":
                self.assertNotIn("persona", r.data)
                self.assertNotIn("Camila", str(r.data))

    def test_authentication_body_identity_and_unknown_codes(self):
        for endpoint, body in [("movil", {"acceso": self.gate.pk}), ("uid", {"acceso": self.gate.pk, "uid": "ACTIVE-LIA"})]:
            self.assertEqual(self.client.post(f"/api/accesos/{endpoint}/", body).status_code, 401)
        self.jwt(self.teo)
        self.assertEqual(self.client.post("/api/accesos/uid/", {"acceso": self.gate.pk, "uid": "ACTIVE-LIA"}).status_code, 401)
        for extra in ({"persona": self.lia.pk}, {"medio": "uid"}, {"resultado": "permitido"}):
            self.assertEqual(self.client.post("/api/accesos/movil/", {"acceso": self.gate.pk, **extra}).status_code, 400)
        self.assertEqual(AccessAttempt.objects.count(), 0)
        self.client.credentials(HTTP_X_DEVICE_KEY=self.device_key)
        self.assertEqual(self.client.post("/api/accesos/uid/", {"acceso": self.door.pk, "uid": "ACTIVE-LIA"}).status_code, 403)
        r = self.client.post("/api/accesos/uid/", {"acceso": self.gate.pk, "uid": "UNKNOWN"})
        self.assertIsNone(AccessAttempt.objects.get(pk=r.data["id"]).persona_id)
        self.client.credentials()
        r = self.client.post("/api/accesos/invitacion/", {"acceso": self.gate.pk, "codigo_qr": "UNKNOWN"})
        row = AccessAttempt.objects.get(pk=r.data["intento_id"])
        self.assertIsNone(row.persona_id)
        self.assertIsNone(row.invitacion_id)
        self.assertEqual(r.data["resultado"], "denegado")

    def test_qr_ownership_image_and_invitation_authority(self):
        invitation = self.invite()
        image = self.client.get(invitation["link_qr"])
        self.assertEqual(image.status_code, 200)
        self.assertTrue(image.content.startswith(b"\x89PNG"))
        self.assertEqual(image["Cache-Control"], "no-store")
        self.jwt(self.teo)
        self.assertEqual(self.client.get(invitation["link_qr"]).status_code, 403)
        self.assertEqual(self.client.get(f"/api/invitaciones/{invitation['id']}/").status_code, 403)
        self.assertEqual(self.client.get("/api/invitaciones/").data["count"], 0)
        for person in (self.teo, self.worker):
            self.jwt(person)
            self.assertEqual(self.client.post("/api/invitaciones/", {"nombre_invitado": "Amigo Uno", "acceso": self.gate.pk}).status_code, 403)
        self.jwt(self.lia)
        self.assertEqual(self.client.post("/api/invitaciones/", {"nombre_invitado": "Amigo Uno", "acceso": self.door.pk}).status_code, 403)
        self.assertEqual(self.client.post("/api/invitaciones/", {"nombre_invitado": "Amigo Uno", "acceso": self.gate.pk, "duracion_minutos": 999}).status_code, 400)

    def test_invitation_picker_only_lists_enabled_points_with_authority(self):
        url = "/api/puntos-acceso/?para_invitar=1"
        for person, expected in [(self.lia, [self.gate.pk]), (self.teo, []), (self.worker, [])]:
            self.jwt(person)
            rows = self.client.get(url).data["results"]
            self.assertEqual([row["id"] for row in rows], expected)
        self.jwt(self.admin)
        AccessPoint.objects.filter(pk=self.gate.pk).update(enabled=False)
        ids = {row["id"] for row in self.client.get(url).data["results"]}
        self.assertIn(self.door.pk, ids)
        self.assertNotIn(self.gate.pk, ids)
        self.assertNotIn(self.foreign.pk, ids)
        self.assertIn(self.gate.pk, {row["id"] for row in self.client.get("/api/puntos-acceso/").data["results"]})

    def test_default_adjustment_audit_and_original_code(self):
        first = self.invite()
        row = Invitation.objects.get(pk=first["id"])
        self.assertEqual(row.expires_at-row.issued_at, timedelta(minutes=30))
        self.jwt(self.lia)
        url = f"/api/invitaciones/{row.pk}/duracion/"
        self.assertEqual(self.client.patch(url, {"duracion_minutos": 60}).status_code, 403)
        self.jwt(self.admin)
        site_url = f"/api/terrenos/{self.gate.site_id}/"
        self.assertEqual(self.client.patch(site_url, {"duracion_invitaciones": 45}).status_code, 200)
        row.refresh_from_db()
        self.assertEqual(row.duration_minutes, 30)
        second = self.invite()
        self.assertEqual(second["duracion_minutos"], 45)
        self.jwt(self.admin)
        for invalid in (0, -1, 1441):
            self.assertEqual(self.client.patch(url, {"duracion_minutos": invalid}).status_code, 400)
        r = self.client.patch(url, {"duracion_minutos": 60})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["codigo_qr"], first["codigo_qr"])
        row.refresh_from_db()
        self.assertEqual(row.expires_at-row.issued_at, timedelta(minutes=60))
        audit = DurationAudit.objects.get(invitation=row)
        self.assertEqual((audit.actor_id, audit.previous_minutes, audit.new_minutes), (self.admin.user_id, 30, 60))
        self.assertEqual(self.redeem(first).data["resultado"], "permitido")
        self.jwt(self.admin)
        self.assertEqual(self.client.patch(url, {"duracion_minutos": 120}).status_code, 400)

    def test_expired_revoked_wrong_door_and_nonconsumption(self):
        first = self.invite()
        self.assertEqual(self.redeem(first, self.door).data["resultado"], "denegado")
        self.assertEqual(Invitation.objects.get(pk=first["id"]).state, "vigente")
        self.assertEqual(self.redeem(first).data["resultado"], "permitido")
        expired = self.invite()
        Invitation.objects.filter(pk=expired["id"]).update(expires_at=timezone.now()-timedelta(seconds=1))
        self.assertEqual(self.redeem(expired).data["resultado"], "denegado")
        self.jwt(self.admin)
        self.assertEqual(self.client.patch(f"/api/invitaciones/{expired['id']}/duracion/", {"duracion_minutos": 120}).status_code, 400)
        revoked = self.invite()
        self.assertEqual(self.client.post(f"/api/invitaciones/{revoked['id']}/revocar/").status_code, 200)
        self.assertEqual(self.redeem(revoked).data["resultado"], "denegado")
        self.jwt(self.admin)
        self.assertEqual(self.client.patch(f"/api/invitaciones/{revoked['id']}/duracion/", {"duracion_minutos": 120}).status_code, 400)

    def test_staff_and_operator_are_scoped(self):
        self.jwt(self.admin)
        for method in (self.client.get, self.client.patch, self.client.delete):
            self.assertEqual(method(f"/api/puntos-acceso/{self.foreign.pk}/").status_code, 403)
        operator = get_user_model().objects.create_user("operator")
        person = Person.objects.create(first_name="Operador", last_name="Local", email="operator@example.com", user=operator)
        SiteOperator.objects.create(person=person, site=self.gate.site)
        self.jwt(person)
        self.assertEqual(self.client.get(f"/api/puntos-acceso/{self.gate.pk}/").status_code, 200)
        self.assertEqual(self.client.patch(f"/api/puntos-acceso/{self.gate.pk}/", {"enabled": False}).status_code, 403)
        self.assertEqual(self.client.get(f"/api/puntos-acceso/{self.foreign.pk}/").status_code, 403)
        self.assertEqual(self.client.get("/api/intentos-acceso/").data["count"], 0)

    def test_maestros_pagination_ordering_scope_and_name_validation(self):
        self.jwt(self.admin)
        for i in range(15):
            Site.objects.create(name=f"Ámbito test {i:02d}", administrator=self.admin)
        first = self.client.get("/api/terrenos/?ordering=name").data
        second = self.client.get("/api/terrenos/?ordering=name&page=2").data
        self.assertEqual((first["count"], len(first["results"]), len(second["results"])), (17, 10, 7))
        desc = self.client.get("/api/terrenos/?ordering=-name&page_size=100").data["results"]
        self.assertEqual([r["id"] for r in first["results"]+second["results"]], [r["id"] for r in desc][::-1])
        self.assertEqual(self.client.patch(f"/api/terrenos/{self.gate.site_id}/", {"name": "ab"}).status_code, 400)
        self.assertEqual(self.client.patch(f"/api/personas/{self.lia.pk}/", {"first_name": "ab"}).status_code, 400)
        self.assertEqual(self.client.get("/api/terrenos/?search=demo").data["count"], 0)

    @override_settings(DEBUG=False)
    def test_info_and_json_404(self):
        r = self.client.get("/api/info/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["autor"], ["Keoni Vergara", "Marcos Ortiz"])
        self.assertNotIn("results", r.data)
        r = self.client.get("/api/no-existe/")
        self.assertEqual(r.status_code, 404)
        self.assertEqual(r["Content-Type"], "application/json")
        self.jwt(self.lia)
        self.assertEqual(self.client.get("/api/viviendas/999999/").status_code, 404)

    def test_public_rate_limit(self):
        for _ in range(30):
            self.assertEqual(self.client.post("/api/accesos/invitacion/", {"acceso": self.gate.pk, "codigo_qr": "unknown"}).status_code, 201)
        self.assertEqual(self.client.post("/api/accesos/invitacion/", {"acceso": self.gate.pk, "codigo_qr": "unknown"}).status_code, 429)
        self.assertEqual(AccessAttempt.objects.count(), 30)

    def test_credentials_uniqueness_and_person_authority(self):
        self.jwt(self.admin)
        self.assertEqual(self.client.post("/api/credenciales/", {"uid": "ACTIVE-LIA", "person": self.lia.pk, "active": True}).status_code, 400)
        self.jwt(self.lia)
        cred = RFIDCredential.objects.get(uid="BLOCKED-LIA")
        self.assertEqual(self.client.patch(f"/api/credenciales/{cred.pk}/", {"active": True}).status_code, 403)

    def test_assignment_and_owner_ids_cannot_cross_territorial_scope(self):
        foreign_person = Person.objects.get(email="demo10@example.com")
        home = Dwelling.objects.get(reference="A-101")
        self.jwt(self.admin)
        response = self.client.patch(f"/api/viviendas/{home.pk}/", {"owner_ids": [foreign_person.pk]}, format="json")
        self.assertEqual(response.status_code, 400)
        response = self.client.post(f"/api/viviendas/{home.pk}/asignaciones/", {"person": foreign_person.pk, "role": "TENANT"})
        self.assertEqual(response.status_code, 403)
        self.assertFalse(home.memberships.filter(person=foreign_person).exists())

    def test_revoking_admin_role_removes_registered_person_management(self):
        self.jwt(self.admin)
        row = self.client.post("/api/personas/", {"first_name": "Persona", "last_name": "Registrada", "email": "registered@example.com"})
        self.assertEqual(row.status_code, 201)
        Site.objects.filter(administrator=self.admin).update(administrator=self.lia)
        self.assertEqual(self.client.get(f"/api/personas/{row.data['id']}/").status_code, 403)
        self.assertEqual(self.client.patch(f"/api/personas/{row.data['id']}/", {"first_name": "Cambio"}).status_code, 403)

    def test_final_seed_twice(self):
        with TemporaryDirectory() as folder:
            for _ in range(2):
                call_command("seed_final", reader_key_file=str(Path(folder)/"reader.key"), stdout=StringIO())
            self.assertEqual([m.objects.count() for m in (Person, Site, Dwelling, AccessPoint)], [100]*4)
            self.assertEqual(AccessAttempt.objects.filter(persona=self.worker, acceso=self.gate).count(), 25)
            self.assertEqual(ReaderDevice.objects.filter(name="Lector demo").count(), 1)

    def test_transaction_rolls_back_consumption_if_event_fails(self):
        invitation = self.invite()
        with patch("entrances.services.record", side_effect=RuntimeError("simulated storage failure")):
            with self.assertRaises(RuntimeError):
                redeem(invitation["codigo_qr"], self.gate.pk)
        self.assertEqual(Invitation.objects.get(pk=invitation["id"]).state, "vigente")
        self.assertFalse(AccessAttempt.objects.exists())


class ConcurrentRedemptionTests(TransactionTestCase):
    def test_two_simultaneous_requests_have_one_success(self):
        person = Person.objects.create(first_name="Admin", last_name="Prueba", email="race@example.com")
        site = Site.objects.create(name="Terreno concurrencia", administrator=person)
        access = AccessPoint.objects.create(site=site, name="Puerta concurrencia", kind="DOOR")
        invitation = Invitation.objects.create(requester=person, guest_name="Invitado Carrera", access=access,
            site=site, duration_minutes=30, expires_at=timezone.now()+timedelta(minutes=30))
        barrier = Barrier(2)
        def request():
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                response = APIClient().post("/api/accesos/invitacion/", {"codigo_qr": invitation.code, "acceso": access.pk}, format="json")
                return response.status_code, response.data["resultado"]
            finally:
                connections.close_all()
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: request(), range(2)))
        self.assertCountEqual(results, [(201, "permitido"), (201, "denegado")])
        self.assertEqual(AccessAttempt.objects.count(), 2)
        self.assertEqual(AccessAttempt.objects.filter(resultado="permitido").count(), 1)
