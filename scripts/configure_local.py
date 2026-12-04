import json
import getpass
import secrets
from pathlib import Path

root = Path(__file__).resolve().parent.parent
file = root / ".env"
if file.exists():
    print("Ya existe .env; se conserva. Revisa sus valores antes de ejecutar seed_final.")
else:
    password = getpass.getpass("Elige contraseña para las cuatro cuentas demo: ")
    if len(password) < 12:
        raise SystemExit("Usa al menos 12 caracteres.")
    file.write_text("DJANGO_SECRET_KEY="+secrets.token_urlsafe(64)+"\nDJANGO_DEBUG=1\nDJANGO_ALLOWED_HOSTS=localhost,127.0.0.1\nSMARTCONNECT_DEMO_PASSWORD="+json.dumps(password, ensure_ascii=False)+"\n", encoding="utf-8")
    print("Configuración local creada. .env está excluido de Git.")
