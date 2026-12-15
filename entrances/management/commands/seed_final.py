import secrets
from pathlib import Path
from django.contrib.auth.hashers import make_password, check_password
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from housing.models import AccessAttempt, AccessPoint
from people.models import Person
from entrances.models import ReaderDevice, RFIDCredential
from entrances.services import mobile_attempt


class Command(BaseCommand):
    help = "Carga final idempotente: maestros, cuentas, RFID, lector e historial local."

    def add_arguments(self, parser):
        parser.add_argument("--reader-key-file", default=".reader-key")

    @transaction.atomic
    def handle(self, *args, **options):
        call_command("seed_demo", cuentas=True, stdout=self.stdout)
        gate = AccessPoint.objects.get(name="Portón norte", site__name="Parque Norte")
        lia, worker = [Person.objects.get(user__username=name) for name in ("lia.demo", "luz.demo")]
        for uid, person, active in [("DEMO-LIA-ACTIVA", lia, True), ("DEMO-LIA-BLOQUEADA", lia, False), ("DEMO-LUZ-ACTIVA", worker, True)]:
            RFIDCredential.objects.get_or_create(uid=uid, defaults={"person": person, "active": active})
        keyfile = Path(options["reader_key_file"]).resolve()
        device = ReaderDevice.objects.filter(name="Lector demo", access=gate).first()
        if keyfile.exists():
            try:
                device_id, secret = keyfile.read_text().strip().split(".", 1)
                valid = device and str(device.pk) == device_id and check_password(secret, device.key_hash)
            except ValueError:
                valid = False
            if not valid:
                raise CommandError("El archivo del lector no coincide con la BD. Usa otro archivo para una base nueva.")
        elif device:
            raise CommandError("El lector ya existe. Recupera su archivo local o rota su clave desde administración.")
        else:
            secret = secrets.token_urlsafe(32)
            device = ReaderDevice.objects.create(name="Lector demo", access=gate, key_hash=make_password(secret))
            keyfile.parent.mkdir(parents=True, exist_ok=True)
            keyfile.write_text(f"{device.pk}.{secret}", encoding="ascii")
            try:
                keyfile.chmod(0o600)
            except OSError:
                pass
        # Generate only the missing records, using the same controlled service as the API.
        missing = max(0, 25 - AccessAttempt.objects.filter(persona=worker, acceso=gate, medio="movil").count())
        for _ in range(missing):
            mobile_attempt(worker.user, gate.pk)
        self.stdout.write(self.style.SUCCESS(f"Carga final lista. Clave del lector guardada en {keyfile.name}; no se imprime."))
