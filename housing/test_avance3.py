from datetime import timedelta
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APITestCase

from people.models import Person
from .models import AccessAttempt, AccessAuthorization, AccessPoint, SiteWorker


class AccessHistoryTests(APITestCase):
    url = "/api/intentos-acceso/"

    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", stdout=StringIO())
        for number in (1, 2, 6):
            person = Person.objects.get(email=f"demo{number}@example.com")
            person.user = get_user_model().objects.create_user(f"test-{number}", is_staff=number == 2)
            person.save()
        cls.lia, cls.bruno, cls.worker = [Person.objects.get(user__username=f"test-{n}") for n in (1, 2, 6)]
        cls.gate = AccessPoint.objects.get(name="Portón norte")
        cls.other = AccessPoint.objects.get(site__name="Terreno demo 004")

    def act(self, person):
        self.client.force_authenticate(person.user)

    def attempt(self, point):
        return self.client.post(self.url, {"acceso": point.pk}, format="json")

    def test_server_decision_and_persistence(self):
        self.assertEqual(self.attempt(self.gate).status_code, 401)
        self.client.force_authenticate(get_user_model().objects.create_user("sin-persona"))
        self.assertEqual(self.attempt(self.gate).status_code, 403)
        self.act(self.lia)
        for body in ({}, {"acceso": -1}, {"acceso": self.gate.pk, "resultado": "permitido"},
                     {"acceso": self.gate.pk, "persona": self.worker.pk}):
            self.assertEqual(self.client.post(self.url, body, format="json").status_code, 400)
        self.assertEqual(self.client.post(self.url, {"acceso": 999999}).status_code, 404)
        self.assertFalse(AccessAttempt.objects.exists())
        for person, point, expected in ((self.lia, self.gate, "permitido"), (self.lia, self.other, "denegado"),
                                        (self.worker, self.gate, "permitido")):
            self.act(person)
            response = self.attempt(point)
            self.assertEqual(response.status_code, 201)
            row = AccessAttempt.objects.get(pk=response.data["id"])
            self.assertEqual((row.persona, row.acceso, row.resultado), (person, point, expected))
            self.assertTrue(row.fecha and row.motivo)
        self.assertTrue(SiteWorker.objects.filter(person=self.worker, site=self.gate.site).exists())
        self.assertFalse(self.worker.dwellings.exists())

    def test_disable_revoke_and_restore(self):
        point = f"/api/puntos-acceso/{self.gate.pk}/"
        grant = point + "autorizaciones/"
        self.act(self.lia)
        self.assertEqual(self.client.put(grant, {"persona": self.lia.pk, "activa": True}).status_code, 403)
        self.act(self.bruno)
        for enabled, active, result in ((False, True, "denegado"), (True, False, "denegado"), (True, True, "permitido")):
            self.assertEqual(self.client.patch(point, {"enabled": enabled}, format="json").status_code, 200)
            self.assertEqual(self.client.put(grant, {"persona": self.lia.pk, "activa": active}, format="json").status_code, 200)
            self.act(self.lia)
            self.assertEqual(self.attempt(self.gate).data["resultado"], result)
            self.act(self.bruno)
        self.assertEqual(AccessAuthorization.objects.filter(person=self.lia, access=self.gate).count(), 1)

    def test_scoped_pages_dates_ties_and_mutations(self):
        self.act(self.worker)
        foreign = self.attempt(self.other).data["id"]
        ids = [self.attempt(self.gate).data["id"] for _ in range(12)]
        yesterday = timezone.now() - timedelta(days=2)
        AccessAttempt.objects.filter(pk__in=ids).update(fecha=yesterday)
        self.act(self.lia)
        self.assertEqual(self.client.get(self.url, {"persona": self.worker.pk}).data["count"], 0)
        self.assertEqual(self.client.get(f"{self.url}{ids[0]}/").status_code, 403)
        self.act(self.bruno)
        self.assertEqual(self.client.get(f"{self.url}{foreign}/").status_code, 403)
        day = timezone.localdate(yesterday).isoformat()
        query = {"desde": day, "hasta": day, "persona": self.worker.pk, "acceso": self.gate.pk, "resultado": "permitido"}
        first = self.client.get(self.url, query).data
        second = self.client.get(self.url, {**query, "page": 2}).data
        self.assertEqual((first["count"], len(first["results"]), len(second["results"])), (12, 10, 2))
        self.assertEqual([a["id"] for a in first["results"] + second["results"]], ids[::-1])
        for q in ({"desde": timezone.localdate()}, {"hasta": "2000-01-01"}, {"resultado": "denegado"}):
            self.assertEqual(self.client.get(self.url, q).data["count"], 0)
        self.assertEqual(self.client.get(self.url, {"desde": timezone.localdate(), "hasta": day}).status_code, 400)
        self.act(self.worker)
        detail = f"{self.url}{ids[0]}/"
        for method in (self.client.patch, self.client.put, self.client.delete):
            self.assertEqual(method(detail).status_code, 403)
        self.assertEqual(AccessAttempt.objects.count(), 13)
