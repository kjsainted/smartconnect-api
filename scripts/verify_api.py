"""Run real HTTP evidence against local or AWS. Secrets stay in process/environment."""
import argparse
import concurrent.futures
import json
import os
import time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

parser = argparse.ArgumentParser()
parser.add_argument("--base-url", required=True)
parser.add_argument("--output", required=True)
parser.add_argument("--skip-expiry", action="store_true")
args = parser.parse_args()
base = args.base_url.rstrip("/")
password = os.environ["SMARTCONNECT_PASSWORD"]
reader_key = os.environ.get("SMARTCONNECT_READER_KEY") or Path(os.environ.get("SMARTCONNECT_READER_KEY_FILE", ".reader-key")).read_text().strip()
evidence, tokens = [], {}

def redact(value):
    sensitive = {"password", "access", "refresh", "codigo_qr", "uid", "Authorization", "X-Device-Key"}
    if isinstance(value, dict):
        return {k: "[REDACTADO]" if k in sensitive else redact(v) for k, v in value.items()}
    if isinstance(value, list):
        return [redact(v) for v in value]
    return value

def call(label, method, endpoint, body=None, who="admin", expected=200, headers=None):
    request_headers = {"Content-Type": "application/json"}
    if who:
        request_headers["Authorization"] = "Bearer " + tokens[who]
    request_headers.update(headers or {})
    req = Request(base+endpoint, data=json.dumps(body).encode() if body is not None else None, headers=request_headers, method=method)
    try:
        response = urlopen(req, timeout=30)
    except HTTPError as err:
        response = err
    raw = response.read()
    content_type = response.headers.get("Content-Type", "")
    data = json.loads(raw) if raw and "json" in content_type else {"bytes": len(raw), "content_type": content_type} if raw else None
    evidence.append({"prueba": label, "metodo": method, "url": base+endpoint,
        "solicitud": redact(body), "headers": redact(request_headers), "status": response.status, "respuesta": redact(data)})
    assert response.status == expected, (label, response.status, redact(data))
    print(f"OK {response.status} {label}", flush=True)
    return data

def persist(label, result, medium, expected):
    key = result.get("intento_id", result.get("id"))
    row = call(label+" - registro persistido", "GET", f"/api/intentos-acceso/{key}/")
    assert (row["resultado"], row["medio"]) == (expected, medium), row
    return row

def invite(label, who="lia"):
    return call(label, "POST", "/api/invitaciones/", {"nombre_invitado": "Invitado Prueba", "acceso": gate}, who, 201)

def redeem(label, invitation, access=None):
    return call(label, "POST", "/api/accesos/invitacion/", {"codigo_qr": invitation["codigo_qr"], "acceso": gate if access is None else access}, None, 201)

try:
    info = call("Información pública", "GET", "/api/info/", who=None)
    assert info["autor"] == ["Keoni Vergara", "Marcos Ortiz"] and "results" not in info
    call("Sin JWT", "GET", "/api/personas/", who=None, expected=401)
    for key, username in [("admin", "bruno"), ("lia", "lia"), ("worker", "luz"), ("denied", "teo")]:
        data = call("JWT "+username, "POST", "/api/token/", {"username": username+".demo", "password": password}, None)
        tokens[key] = data["access"]
        if key == "admin":
            refreshed = call("Renovar JWT", "POST", "/api/token/refresh/", {"refresh": data["refresh"]}, None)
            tokens[key] = refreshed["access"]
    points = call("Maestro puntos", "GET", "/api/puntos-acceso/?page_size=100")["results"]
    gate = next(p["id"] for p in points if p["name"] == "Portón norte")
    door = next(p["id"] for p in points if p["name"] == "Puerta A-101")
    site = next(p["site"] for p in points if p["id"] == gate)
    people = call("Maestro personas", "GET", "/api/personas/?page_size=100")["results"]
    admin_id = next(p["id"] for p in people if p["first_name"] == "Bruno")
    worker_id = next(p["id"] for p in people if p["first_name"] == "Luz")
    call("Maestro viviendas", "GET", "/api/viviendas/")
    call("Maestro terrenos", "GET", "/api/terrenos/")
    call("Duración inicial 30", "PATCH", f"/api/terrenos/{site}/", {"duracion_invitaciones": 30})
    first = invite("Crear QR 30 minutos")
    assert first["duracion_minutos"] == 30
    call("Imagen QR autorizada", "GET", f"/api/invitaciones/{first['id']}/qr/", who="lia")
    call("Imagen QR ajena", "GET", f"/api/invitaciones/{first['id']}/qr/", who="denied", expected=403)
    call("Duración predeterminada 1 minuto", "PATCH", f"/api/terrenos/{site}/", {"duracion_invitaciones": 1})
    expired = invite("Crear QR para prueba de vencimiento")
    expiry_started = time.monotonic()
    call("Restaurar predeterminada 30", "PATCH", f"/api/terrenos/{site}/", {"duracion_invitaciones": 30})
    assert call("Predeterminado no altera invitación emitida", "GET", f"/api/invitaciones/{first['id']}/")["duracion_minutos"] == 30
    for uid, expected in [("DEMO-LIA-ACTIVA", "permitido"), ("DEMO-LIA-BLOQUEADA", "denegado"), ("DEMO-LUZ-ACTIVA", "permitido")]:
        label = "UID "+expected+(" trabajador" if "LUZ" in uid else "")
        row = call(label, "POST", "/api/accesos/uid/", {"uid": uid, "acceso": gate}, None, 201, {"X-Device-Key": reader_key})
        persist(label, row, "uid", expected)
    for access, expected in [(gate, "permitido"), (door, "denegado")]:
        label = "Móvil "+expected
        row = call(label, "POST", "/api/accesos/movil/", {"acceso": access}, "lia", 201)
        persist(label, row, "movil", expected)
    denied = redeem("QR puerta incorrecta", first, door)
    assert denied["resultado"] == "denegado" and "persona" not in denied
    assert call("Puerta incorrecta no consume QR", "GET", f"/api/invitaciones/{first['id']}/")["estado"] == "vigente"
    call("Ajuste sin permiso", "PATCH", f"/api/invitaciones/{first['id']}/duracion/", {"duracion_minutos": 60}, "lia", 403)
    call("Duración inválida", "PATCH", f"/api/invitaciones/{first['id']}/duracion/", {"duracion_minutos": 0}, expected=400)
    adjusted = call("Ajuste autorizado a 60", "PATCH", f"/api/invitaciones/{first['id']}/duracion/", {"duracion_minutos": 60})
    assert adjusted["codigo_qr"] == first["codigo_qr"] and adjusted["emitida_en"] == first["emitida_en"]
    for expected in ("permitido", "denegado"):
        r = redeem("QR "+expected, first)
        persist("QR "+expected, r, "qr", expected)
        if expected == "denegado":
            assert "persona" not in r
    call("No reactivar QR consumido", "PATCH", f"/api/invitaciones/{first['id']}/duracion/", {"duracion_minutos": 120}, expected=400)
    revoked = invite("Crear QR revocable")
    call("Revocar como solicitante", "POST", f"/api/invitaciones/{revoked['id']}/revocar/", {}, "lia")
    r = redeem("QR revocado", revoked)
    persist("QR revocado", r, "qr", "denegado")
    race = invite("Crear QR para concurrencia")
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(redeem, f"Canje simultáneo {i+1}", race) for i in range(2)]
        race_results = [f.result() for f in futures]
    assert sorted(r["resultado"] for r in race_results) == ["denegado", "permitido"]
    for i, r in enumerate(race_results):
        persist(f"Concurrencia {i+1}", r, "qr", r["resultado"])
    call("Historial página 1", "GET", "/api/intentos-acceso/?ordering=-fecha&page=1")
    call("Historial página 2", "GET", "/api/intentos-acceso/?ordering=-fecha&page=2")
    call("Historial ascendente", "GET", "/api/intentos-acceso/?ordering=fecha&page=1")
    own = call("Aislamiento residente", "GET", f"/api/intentos-acceso/?persona={worker_id}", who="lia")
    assert own["count"] == 0
    call("Auditoría de duración", "GET", "/api/auditoria-duracion/")
    call("Cuerpo manipulado", "POST", "/api/accesos/movil/", {"acceso": gate, "persona": worker_id}, "lia", 400)
    call("Lector sin autenticación", "POST", "/api/accesos/uid/", {"acceso": gate, "uid": "DEMO-LIA-ACTIVA"}, "lia", 401)
    call("Ruta inexistente JSON", "GET", "/api/no-existe/", who=None, expected=404)
    call("Objeto inexistente JSON", "GET", "/api/viviendas/999999999/", expected=404)
    suffix = str(time.time_ns())
    person = call("CRUD crear persona", "POST", "/api/personas/", {"first_name": "Persona", "last_name": "Entrega", "email": f"entrega{suffix}@example.com"}, expected=201)
    newsite = call("CRUD crear terreno", "POST", "/api/terrenos/", {"name": "Terreno entrega "+suffix, "administrator": admin_id}, expected=201)
    home = call("CRUD crear vivienda", "POST", "/api/viviendas/", {"site": newsite["id"], "kind": "HOUSE", "owner_ids": [person["id"]]}, expected=201)
    point = call("CRUD crear punto", "POST", "/api/puntos-acceso/", {"site": newsite["id"], "name": "Puerta entrega", "kind": "DOOR", "dwelling": home["id"]}, expected=201)
    for resource, obj, patch in [("personas", person, {"first_name": "Editada"}), ("terrenos", newsite, {"name": "Editado "+suffix}), ("viviendas", home, {"description": "Editada"}), ("puntos-acceso", point, {"name": "Puerta editada"})]:
        call("CRUD editar "+resource, "PATCH", f"/api/{resource}/{obj['id']}/", patch)
        call("CRUD detalle "+resource, "GET", f"/api/{resource}/{obj['id']}/")
    assignment = {"person": worker_id, "role": "TENANT"}
    call("Asignación válida", "POST", f"/api/viviendas/{home['id']}/asignaciones/", assignment, expected=201)
    call("Asignación duplicada", "POST", f"/api/viviendas/{home['id']}/asignaciones/", assignment, expected=400)
    call("Asignación sin autoridad", "POST", f"/api/viviendas/{home['id']}/asignaciones/", assignment, "lia", 403)
    call("Borrado protegido", "DELETE", f"/api/terrenos/{newsite['id']}/", expected=400)
    for resource, obj in [("puntos-acceso", point), ("viviendas", home), ("terrenos", newsite), ("personas", person)]:
        call("CRUD eliminar "+resource, "DELETE", f"/api/{resource}/{obj['id']}/", expected=204)
    if not args.skip_expiry:
        remaining = 62-(time.monotonic()-expiry_started)
        while remaining > 0:
            print("Esperando vencimiento real del QR de un minuto", flush=True)
            time.sleep(min(remaining, 20))
            remaining = 62-(time.monotonic()-expiry_started)
        r = redeem("QR vencido por reloj del servidor", expired)
        persist("QR vencido", r, "qr", "denegado")
        call("No reactivar QR vencido", "PATCH", f"/api/invitaciones/{expired['id']}/duracion/", {"duracion_minutos": 120}, expected=400)
    else:
        call("Cancelar QR de vencimiento omitido", "POST", f"/api/invitaciones/{expired['id']}/revocar/", {})
    output = {"base_url": base, "entorno": "AWS HTTPS" if base.startswith("https://") else "local", "resultado": "PASS", "solicitudes": len(evidence), "evidencias": evidence}
finally:
    if "output" not in globals():
        output = {"base_url": base, "resultado": "FAIL", "evidencias": evidence}
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"PASS: {len(evidence)} solicitudes verificadas; evidencia sin secretos en {args.output}")
