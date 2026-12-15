# Contrato final de SmartConnect

Base remota: https://32-197-220-250.sslip.io. Todos los ejemplos con IDs son ilustrativos: la colección descubre los IDs por nombre. El código de acceso de un QR se muestra redactado; se envía el valor real solamente en el entorno privado.

## Autenticación y códigos

- Login público: `POST /api/token/` con `{"username":"lia.demo","password":"<clave-local>"}` → 200, `{"access":"<JWT>","refresh":"<JWT>"}`.
- Renovación pública: `POST /api/token/refresh/` con `{"refresh":"<JWT>"}` → 200 y nuevo `access`.
- Rutas protegidas: `Authorization: Bearer <access>`. La interfaz utiliza sesión/CSRF; las rutas dedicadas móvil e invitaciones solo aceptan JWT.
- 200 lectura/actualización; 201 creación o intento válido, incluso denegado; 204 borrado; 400 cuerpo/validación; 401 autenticación; 403 falta de autoridad; 404 objeto/ruta inexistente; 405 método no admitido; 429 límite público QR.
- Ejemplos: `{"first_name":["Ensure this field has at least 3 characters."]}` (400, idioma exacto depende del validador), `{"detail":"Esta cuenta no tiene permiso sobre el registro."}` (403), `{"detail":"La ruta solicitada no existe."}` (404). Evidencias de mensajes exactos en `evidencias/aws.json`.
- Peticiones inválidas o sin autenticación no generan intentos. No usar esos errores como uno de los seis intentos obligatorios.

## Maestros

Cada colección tiene GET y POST. Cada detalle `/{id}/` tiene GET, PUT, PATCH y DELETE. PUT exige los campos requeridos; PATCH acepta cambios parciales. Respuestas de creación/consulta contienen `id` y los campos serializados.

| Recurso | Campos de creación | Lectura/gestión |
|---|---|---|
| /api/personas/ | first_name, last_name, email único; phone opcional de 0–20 dígitos | Propia ficha, personas registradas por el actor, habitantes/trabajadores de terrenos administrados; operador consulta su ámbito. Alta/baja por administrador. |
| /api/terrenos/ | name único, administrator (ID persona) | Administrador gestiona; residentes/trabajadores/operadores consultan su terreno. Alta requiere is_staff y responsable propio. |
| /api/viviendas/ | site, kind HOUSE/APARTMENT, owner_ids no vacíos; description opcional | Administrador o propietario administrador modifica; participantes y operador territorial consultan. |
| /api/puntos-acceso/ | site, name, kind GATE/DOOR; dwelling opcional, enabled booleano | Administrador gestiona; residentes autorizados y operador consultan dentro del ámbito. |

`GET /api/puntos-acceso/?para_invitar=1` lista solo los puntos habilitados donde la cuenta puede invitar. Admite paginación, búsqueda y orden. Al crear la invitación se vuelve a verificar el permiso.

Ejemplo `POST /api/puntos-acceso/`: `{"site":1,"name":"Puerta peatonal","kind":"DOOR","enabled":true}` → 201, objeto con id/site/dwelling/name/kind/enabled. Una puerta particular debe pertenecer al mismo terreno que la vivienda. Trasladar un punto desactiva autorizaciones anteriores. Las invitaciones conservan el terreno de emisión y no son válidas si el punto cambia de terreno.

Nombres ≥3; integridad protegida por FK y validación. Al eliminar una vivienda sin puntos/eventos incompatibles se eliminan participaciones; al intentar eliminar personas, terrenos o puntos referenciados por historial/invitaciones se devuelve 400.

## Asignación y autorización

`GET /api/viviendas/{id}/asignaciones/`: candidatos mínimos (id, first_name, last_name), paginados, y mapa `roles`. Solo administrador del terreno o propietario administrador de esa vivienda. Los candidatos deben tener relación con el terreno o haber sido registrados por su administrador. No expone el directorio completo.

`POST /api/viviendas/{id}/asignaciones/`, cuerpo `{"person":6,"role":"TENANT","since":"2026-12-04"}` → 201 participación con persona, rol, fecha y assigned_by derivado del usuario. Roles: ADMIN_OWNER, OWNER, TENANT, COHABITANT. Rechaza duplicados, referencias inexistentes y ausencia de autoridad.

`PUT /api/puntos-acceso/{id}/autorizaciones/`, cuerpo `{"persona":6,"activa":true}` → 201 si nuevo, 200 si actualizado. Administrador del terreno; persona con participación/vínculo laboral o responsable del terreno. Respuesta: acceso/persona/activa. El vínculo laboral es independiente de la vivienda.

## Tres medios y registro

| Medio | Solicitud | Identificación | Decisión |
|---|---|---|---|
| UID | POST /api/accesos/uid/ con `{"uid":"<UID>","acceso":1}`, X-Device-Key | Dispositivo por ID/secreto; titular por UID | Lector activo y ligado al acceso; credencial activa; punto habilitado; autorización individual. |
| Móvil | POST /api/accesos/movil/ con `{"acceso":1}`, JWT | request.user.person | Punto habilitado y autorización individual. Solicitud equivale a cercanía simulada. |
| QR | POST /api/accesos/invitacion/ con `{"codigo_qr":"<código>","acceso":1}`, sin JWT | Invitación y nombre invitado; solicitante por separado | Puerta/terreno correctos, vigente, no revocada/usada y punto habilitado. |

UID/móvil → 201:
```json
{"id":26,"persona":1,"acceso":1,"fecha":"<hora-servidor>","medio":"uid","resultado":"permitido","motivo":"Autorización individual vigente.","invitacion":null,"solicitante":null,"nombre_invitado":""}
```

QR permitido → 201:
```json
{"intento_id":31,"resultado":"permitido","motivo":"Invitación vigente.","persona":{"nombre":"Invitado Prueba","tipo":"invitado"},"acceso":{"id":1,"nombre":"Portón norte"},"invitacion_estado":"utilizada"}
```

QR denegado → 201:
```json
{"intento_id":32,"resultado":"denegado","motivo":"Invitación ya utilizada."}
```

Código/UID desconocido: intento denegado con persona sin identificar. El historial guarda hora del servidor, acceso, terreno histórico, medio, resultado y motivo. QR agrega invitación, solicitante y nombre invitado; no vincula al invitado a una cuenta ni guarda el código.

`POST /api/intentos-acceso/` conserva compatibilidad con la web como operación móvil controlada; rechaza campos ajenos a `acceso`. No admite edición o borrado de eventos.

## Invitaciones

`POST /api/invitaciones/`: JWT, `{"nombre_invitado":"Camila Soto","acceso":1}`. Crea el administrador territorial o propietario administrador del ámbito con autorización individual. Propietario normal, arrendatario y trabajador no invitan. El cliente no puede imponer duración, solicitante, código ni estado.

201 devuelve id, nombre_invitado, acceso, solicitante, duracion_minutos, emitida_en, vence_en, estado, link_qr y codigo_qr. `link_qr` es URL HTTPS de imagen; requiere JWT. La imagen codifica exactamente `codigo_qr`. Detalle `GET /api/invitaciones/{id}/` e imagen `GET /api/invitaciones/{id}/qr/` solo para solicitante/admin. El listado también está limitado a ellos y no se cachea.

Duración inicial 30; admin cambia `PATCH /api/terrenos/{id}/` con `{"duracion_invitaciones":45}`. Ajuste `PATCH /api/invitaciones/{id}/duracion/`, `{"duracion_minutos":60}`: admin del terreno, límites 1–1440, vigente y vencimiento resultante futuro. Se calcula desde emisión original, conserva código y audita. Predeterminado no altera invitaciones existentes.

`POST /api/invitaciones/{id}/revocar/`, cuerpo vacío: solicitante/admin, solo vigente. No se reactiva una utilizada/revocada/vencida. No existe consulta pública previa adicional; consultar el detalle protegido o descargar la imagen no consume.

Canje en transacción: se bloquean punto e invitación, se valida y se cambia vigente→utilizada con condición de estado/vencimiento. El evento se guarda en la misma transacción. Si falla su persistencia se revierte el consumo. Dos solicitudes simultáneas producen un permitido y un denegado. Cambiar de puerta no consume.

## Consultas, paginación y filtros

El cuadro de README documenta todos los campos de orden y filtros. `page_size=10` por defecto, máximo 100, `page` desde 1; campos count/next/previous/results. Orden estable: ID como desempate. Para ascendente/descendente usa `ordering=fecha`/`ordering=-fecha`, o el campo admitido correspondiente.

Historial `GET /api/intentos-acceso/`: persona/acceso positivos, resultado permitido/denegado, medio uid/movil/qr, desde/hasta inclusivos AAAA-MM-DD. Administrador ve sus terrenos, residente/trabajador sus intentos. Propietario administrador no hereda historial completo. Intentos ajenos conocidos devuelven 403 en detalle.

Invitaciones filtran `estado=vigente|utilizada|revocada|vencida`. Auditoría `GET /api/auditoria-duracion/` y `/{id}/` devuelve actor, changed_at, previous_minutes, new_minutes, site e invitation opcional. Solo lectura territorial.

RFID `/api/credenciales/`: id, uid único, person existente, active booleano. Consulta propia o administración de personas del ámbito; creación/edición/borrado solo admin correspondiente. El lector se prepara mediante comando de semillas; una cuenta residencial no puede crear su credencial de dispositivo.

## Evidencia

`docs/evidencias/aws.json` contiene solicitudes/respuestas exactas y registros persistidos sin secretos; `newman-final.json` resume las 82 solicitudes y 115 comprobaciones. `tests-postgresql.txt` y `tests-sqlite.txt` incluyen aislamiento, cuerpo manipulado, límite QR, rollback transaccional, UID único, invalidaciones e idempotencia. `handler404` se prueba con DEBUG=False.
