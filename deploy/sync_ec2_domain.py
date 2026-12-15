"""Actualiza el dominio de laboratorio de esta EC2 sin tocar la base de datos."""
from ipaddress import IPv4Address
from pathlib import Path
import os
import re
import subprocess
import tempfile
import time
from urllib.request import ProxyHandler, Request, build_opener

IMDS = "http://169.254.169.254/latest/"
ENV = Path(".env")


def public_domain():
    # IMDSv2 solo se consulta desde el host. No se necesitan credenciales de AWS.
    client = build_opener(ProxyHandler({}))
    request = Request(IMDS + "api/token", method="PUT",
                      headers={"X-aws-ec2-metadata-token-ttl-seconds": "60"})
    with client.open(request, timeout=3) as response:
        token = response.read().decode("ascii")
    request = Request(IMDS + "meta-data/public-ipv4",
                      headers={"X-aws-ec2-metadata-token": token})
    with client.open(request, timeout=3) as response:
        ip = IPv4Address(response.read().decode("ascii").strip())
    if not ip.is_global or ip.is_multicast:
        raise ValueError("La instancia no tiene una IPv4 pública válida.")
    return str(ip).replace(".", "-") + ".sslip.io"


def updated_env(content, domain):
    old = re.findall(r"^DOMAIN=([^\r\n]*)", content, re.MULTILINE)
    if len(old) != 1 or not re.fullmatch(r"(?:\d{1,3}-){3}\d{1,3}\.sslip\.io", old[0]):
        raise ValueError("Solo se actualiza un dominio sslip.io de laboratorio.")
    for key, prefix in (("DOMAIN", ""), ("DJANGO_ALLOWED_HOSTS", ""),
                        ("DJANGO_CSRF_TRUSTED_ORIGINS", "https://")):
        pattern = rf"^{key}=([^\r\n]*)"
        if re.findall(pattern, content, re.MULTILINE) != [prefix + old[0]]:
            raise ValueError(f"Configuración personalizada o incompleta en {key}.")
        content = re.sub(pattern, key + "=" + prefix + domain, content, flags=re.MULTILINE)
    return content


def save(content):
    with tempfile.NamedTemporaryFile(dir=ENV.parent, delete=False) as tmp:
        path = Path(tmp.name)
        try:
            tmp.write(content.encode())
            tmp.flush()
            os.fsync(tmp.fileno())
            os.replace(path, ENV)
        finally:
            path.unlink(missing_ok=True)


def sync(domain):
    original = ENV.read_bytes().decode()
    updated = updated_env(original, domain)
    if updated != original:
        save(updated)
    # Compose reconcilia los contenedores también si se interrumpió el arranque anterior.
    subprocess.run(["docker", "compose", "--env-file", ".env", "-f", "deploy/compose.yaml",
                    "up", "-d", "--no-build", "--no-deps", "web", "caddy"], check=True)
    print("SmartConnect https://" + domain + "/")


if __name__ == "__main__":
    for attempt in range(12):
        try:
            current = public_domain()
            break
        except OSError:
            if attempt == 11:
                raise
            time.sleep(5)
    sync(current)
