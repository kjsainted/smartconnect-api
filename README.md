# SmartConnect · Entrega final TI3041

**Keoni Vergara y Marcos Ortiz · TI3041-P2-C1 · Javier Ahumada · INACAP La Serena**

API Django REST Framework para administrar personas, terrenos, viviendas y puntos de ingreso, con RFID simulado, JWT móvil e invitaciones QR de un uso. **Permitido no significa apertura física**: lector, cercanía y apertura están simulados.

- [API AWS](https://32-197-220-250.sslip.io/api/info/) y [interfaz web](https://32-197-220-250.sslip.io/).
- [Repositorio](https://github.com/kjsainted/smartconnect-api), rama `feat/entrega-final`.
- [Informe PDF](docs/informe-final.pdf), [ER](docs/modelo-er.md), [DDL real PostgreSQL](docs/modelo-fisico-postgresql.sql).
- [Colección Postman para Apidog](docs/apidog/entrega-final.postman_collection.json), [defensa](docs/defensa.md).
- [Evidencia AWS](docs/evidencias/aws.json): 80 solicitudes y comprobación de registros persistidos.

## Instalación local (Windows, Python 3.12)

```powershell
git clone --branch feat/entrega-final https://github.com/kjsainted/smartconnect-api.git
cd smartconnect-api
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python scripts/configure_local.py
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py createcachetable
.\.venv\Scripts\python manage.py seed_final
.\.venv\Scripts\python manage.py seed_final
.\.venv\Scripts\python manage.py runserver
```

El configurador solicita una contraseña local y genera una clave aleatoria. `.env`, `.django-secret`, `.reader-key` y SQLite están excluidos de Git. Conserva la BD de un avance anterior y aplica las migraciones. Las cuentas existentes conservan su contraseña; para cambiarla usa `manage.py changepassword bruno.demo`.

En Linux crea y activa un venv con Python 3.12 y usa `python` en los comandos. `.env.example` describe las variables. Con `DB_HOST` se activa PostgreSQL; sin ella se usa SQLite.

## Escenario de prueba

| Cuenta | Ámbito y función |
|---|---|
| bruno.demo | Administra Parque Norte y Patio Sur; CRUD y duración dentro de su ámbito. |
| lia.demo | Propietaria administradora de A-101, propietaria de A-102 y arrendataria de B-201. Puede invitar al Portón norte. |
| luz.demo | Trabajadora autorizada al Portón norte, sin vivienda. |
| teo.demo | Residente sin autorización al Portón norte. |

`seed_demo` carga 100 registros por maestro y relaciones válidas. `seed_final` añade cuentas, tres credenciales RFID, un lector y al menos 25 intentos móviles de Luz mediante el servicio controlado. Repetirlo no duplica registros ni reinicia contraseñas o estados gestionados.

La clave aleatoria del lector se escribe en `.reader-key`; se envía como `X-Device-Key: <id>.<secreto>`. La BD conserva su hash y el lector queda ligado al Portón norte. UID ficticias locales: `DEMO-LIA-ACTIVA`, `DEMO-LIA-BLOQUEADA`, `DEMO-LUZ-ACTIVA`. En AWS el archivo permanece en el volumen privado `demo_state`.

## Panel web

En **Personas**, busca por nombre, correo o ID. La búsqueda ignora tildes y mayúsculas. Usa `#2` para encontrar el registro con ID 2. Puedes alternar entre lista y tarjetas. Cada registro reúne las acciones disponibles para tu cuenta y el borrado exige confirmación.

En **Historial**, filtra por medio o resultado y ordena los intentos por fecha. En **Invitaciones**, confirma tu contraseña para obtener un JWT que se conserva en memoria hasta recargar la pestaña. Solo aparecen puntos habilitados donde puedes invitar. Abre una invitación vigente para descargar el QR o revocarlo. Quien administra el terreno también puede ajustar la duración.

## API y permisos

[Contrato completo](docs/api-final.md). JWT se obtiene en `POST /api/token/` y renueva en `POST /api/token/refresh/`. Usa `Authorization: Bearer <access>`. La web usa sesión Django/CSRF; móvil e invitaciones exigen JWT. El lector exige clave de dispositivo aunque se envíe un JWT.

| Operación | Método/ruta |
|---|---|
| Información pública | GET /api/info/ |
| Cuatro CRUD | /api/personas/, /api/terrenos/, /api/viviendas/, /api/puntos-acceso/ |
| Asignación contextual | POST /api/viviendas/{id}/asignaciones/ |
| Autorización individual | PUT /api/puntos-acceso/{id}/autorizaciones/ |
| UID autenticado por lector | POST /api/accesos/uid/ |
| Móvil con JWT | POST /api/accesos/movil/ |
| Canje QR público | POST /api/accesos/invitacion/ |
| Crear/listar invitaciones | POST/GET /api/invitaciones/ |
| Detalle e imagen protegidos | GET /api/invitaciones/{id}/ y /{id}/qr/ |
| Ajustar duración | PATCH /api/invitaciones/{id}/duracion/ |
| Revocar | POST /api/invitaciones/{id}/revocar/ |
| Historial | GET /api/intentos-acceso/ y /{id}/ |
| Auditoría | GET /api/auditoria-duracion/ |
| Credenciales RFID | /api/credenciales/ y /{id}/ |

Los maestros admiten GET lista/detalle, POST, PUT/PATCH y DELETE sujeto a integridad. El administrador gestiona sus terrenos; el propietario administrador asigna en sus viviendas e invita solo por accesos autorizados. El operador, asignado mediante `SiteOperator` en Django Admin, solo consulta maestros de sus terrenos. Residentes/trabajadores ven sus propios intentos. `is_staff` no concede acceso global: únicamente permite dar de alta terrenos bajo responsabilidad propia y, con los permisos Django necesarios, entrar al panel administrativo.

La asignación exige rol válido, persona del ámbito y ausencia de duplicados. Una persona nueva debe ser registrada por el administrador. Nombres de personas/terrenos/puntos requieren tres caracteres. El historial y las invitaciones protegen sus referencias contra borrado.

Duración por defecto: 30 minutos. El administrador configura `PATCH /api/terrenos/{id}/` con `{"duracion_invitaciones":45}`, solo para nuevas invitaciones. Ajusta una existente en `/{id}/duracion/` con `{"duracion_minutos":60}`. Límites: 1–1440 minutos. Conserva emisión/código y audita actor/fecha/antes/después; no reactiva usadas, vencidas o revocadas.

El canje bloquea filas y realiza actualización condicional: consumo y evento se confirman en una transacción. La puerta incorrecta no consume. El endpoint público limita 30 solicitudes/minuto/IP mediante caché compartida en PostgreSQL y responde 429 al excederlo. Los rechazos públicos no revelan datos personales; el historial no guarda tokens, UID ni códigos QR. Detalle e imagen QR solo son accesibles por solicitante/admin y usan `Cache-Control: no-store`.

## Colecciones y consultas

Todas las colecciones usan `page`, `page_size` (10 por defecto, máximo 100), `count/next/previous/results`. Permisos antes de filtros/paginación. Información, detalles y operaciones devuelven un objeto.

| Colección | ordering permitido | Orden predeterminado | Filtros |
|---|---|---|---|
| Personas | id, first_name, last_name | id | search por nombres |
| Terrenos | id, name | id | search por nombre |
| Viviendas | id, description, kind, site | id | search por descripción/referencia |
| Puntos | id, name, kind, site, enabled | id | search por nombre, `para_invitar=1` para los habilitados que admite la cuenta |
| Historial | id, fecha, resultado, medio, acceso | -fecha,-id | persona, acceso, resultado, medio, desde, hasta |
| Invitaciones | id, issued_at, expires_at, guest_name | -issued_at,-id | estado |
| RFID | id, uid, active | id | Sin filtros extra |
| Auditoría | id, changed_at | -changed_at,-id | Ámbito del administrador |
| Candidatos de asignación | id, first_name, last_name | last_name,id | Ámbito territorial; excluye asignados |

El prefijo `-` invierte el orden y se añade ID como desempate estable. Fechas inclusivas AAAA-MM-DD, hora de Santiago. Ejemplos: `?ordering=name`, `?ordering=-name`, `/api/intentos-acceso/?medio=qr&resultado=denegado&ordering=fecha&page=2`.

## Validación y Apidog

Importa la colección final como Postman v2.1. En un entorno privado define `base_url`, `clave_demo`, `reader_key`, `uid_activa`, `uid_bloqueada` y `uid_trabajador`. Los scripts obtienen JWT e IDs. El archivo público tiene credenciales vacías; el entorno privado no forma parte de la entrega.

Ejecuta carpetas 01–06. La última espera 62 segundos para demostrar vencimiento real; timeout de script mínimo 70000 ms. La colección consulta cada evento persistido. [Newman](docs/evidencias/newman-final.json): **82 solicitudes, 115 aserciones, cero fallos**. La importación visual en Apidog se realiza en el equipo del expositor.

```powershell
$env:DJANGO_TESTING='1'
$env:DJANGO_TEST_DATABASE="$PWD/test-final.sqlite3"
.\.venv\Scripts\python manage.py test --noinput
Remove-Item Env:DJANGO_TESTING
Remove-Item Env:DJANGO_TEST_DATABASE
```

La versión del panel suma una prueba de permisos para el selector de invitaciones, con 35 pruebas en total. La entrega anterior registró **34 pruebas** en [SQLite](docs/evidencias/tests-sqlite.txt) y [PostgreSQL AWS](docs/evidencias/tests-postgresql.txt), incluida concurrencia con clientes/conexiones independientes. SQLite usa archivo de pruebas en disco. El workflow está configurado para ambos motores. GitHub Actions no inició sus jobs por un bloqueo de facturación de la cuenta; los resultados publicados corresponden a ejecuciones reales en local y AWS.

`scripts/verify_api.py` ejecuta 80 solicitudes reales, concurrencia y vencimiento, leyendo `SMARTCONNECT_PASSWORD` y `SMARTCONNECT_READER_KEY_FILE` (o `SMARTCONNECT_READER_KEY`) del entorno. Ejemplo: `python scripts/verify_api.py --base-url https://32-197-220-250.sslip.io --output docs/evidencias/aws.json`. La evidencia redacta credenciales. Usa datos ficticios y limpia los registros del CRUD.

## Despliegue y versiones

[Guía AWS](deploy/README.md). Caddy, Gunicorn/Django y PostgreSQL 16 corren en una EC2 exclusiva. HTTPS público, DEBUG=False, secretos externos, BD sin puerto público. AWS Academy debe estar activo. La IP puede cambiar al detener/iniciar EC2; en ese caso actualiza dominio, configuración y colección.

[Captura API](docs/evidencias/aws-info.png) · [captura interfaz](docs/evidencias/aws-interfaz.png).
Se conservan migraciones y evidencias de avances anteriores. Para el cierre usa la colección nueva; las antiguas pueden esperar listas sin paginar.

Para regenerar el informe: instala requirements-docs.txt y ejecuta `python scripts/build_report.py`. Los diagramas fuente Mermaid y sus renders están en docs/diagramas/. Actualiza docs/report_metadata.json al confirmar los aportes y la revisión del compañero.
