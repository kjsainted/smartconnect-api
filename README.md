# SmartConnect · Tercer avance

API Django REST para gestionar personas, terrenos, viviendas y puntos de acceso. Permite asignar personas a viviendas, decidir intentos de acceso con autorizaciones individuales y consultar su historial. La API identifica al solicitante con JWT y comprueba su autoridad sobre la vivienda elegida.

## Ejecutar en Windows con Python 3.12

Clona el repositorio, selecciona la rama `avance-3/semillas-accesos-historial` y abre PowerShell en la carpeta que contiene `manage.py`. Estos comandos preparan SQLite y crean cuatro cuentas ficticias para la revisión local. Elige una contraseña de laboratorio al ejecutar `Read-Host`.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
if (!(Test-Path .django-secret)) { .\.venv\Scripts\python -c "from pathlib import Path; import secrets; Path('.django-secret').write_text(secrets.token_urlsafe(64), encoding='ascii')" }
.\.venv\Scripts\python manage.py migrate
$env:SMARTCONNECT_DEMO_PASSWORD = [System.Net.NetworkCredential]::new('', (Read-Host 'Contraseña local de las cuentas demo' -AsSecureString)).Password
.\.venv\Scripts\python manage.py seed_demo --cuentas
Remove-Item Env:\SMARTCONNECT_DEMO_PASSWORD
.\.venv\Scripts\python manage.py runserver
```

Abre [la interfaz local](http://127.0.0.1:8000/). Las siguientes ejecuciones solo requieren la última línea. El proyecto también admite una clave configurada mediante `DJANGO_SECRET_KEY`. Al actualizar una instalación del avance 1, conserva `db.sqlite3`, genera la clave local y aplica `migrate` sobre la base existente. Las personas anteriores quedan disponibles para vincularlas a una cuenta.

## Cuentas y alcance

| Cuenta | Función en la muestra | Qué permite demostrar |
|---|---|---|
| `lia.demo` | Lía Solís, propietaria administradora en A-101, propietaria en A-102 y arrendataria en B-201 | Ve las tres viviendas. Puede asignar en A-101. La misma operación en B-201 devuelve 403. |
| `bruno.demo` | Bruno Prado, responsable de Parque Norte y Patio Sur y personal de gestión (`is_staff`) | Demuestra los cuatro CRUD. Su responsabilidad sobre estos terrenos también le permite asignar en sus viviendas. |
| `luz.demo` | Luz Olmo, trabajadora de Parque Norte sin vivienda | Puede usar Portón norte y consultar sus intentos. |
| `teo.demo` | Teo Ríos, residente sin autorización | Sus intentos en Portón norte quedan denegados. |

La cuenta de personal gestiona los cuatro maestros. Cada otra cuenta puede leer y editar su propia ficha personal. El responsable de un terreno puede editarlo y gestionar sus viviendas y puntos. Transferir la administración o crear terrenos requiere personal de gestión. Un participante ve sus viviendas, sus terrenos, los puntos comunes de esos terrenos y los particulares de sus viviendas. Un propietario administrador puede modificar su vivienda. Cambiarla de terreno requiere autoridad en el origen y en el destino. Un punto particular y su vivienda deben pertenecer al mismo terreno.

Para probar con otras cuentas, crea un superusuario con `manage.py createsuperuser`. En [Django Admin](http://127.0.0.1:8000/admin/), crea el usuario y selecciónalo en el campo **User** de su persona. La operación de asignación exige autoridad territorial incluso a usuarios con `is_staff`. La interfaz utiliza sesión Django y CSRF. Apidog utiliza `Authorization: Bearer <access>`.

## Rutas de la API

| Recurso o acción | Ruta | Métodos |
|---|---|---|
| Personas | `/api/personas/` | GET, POST |
| Terrenos | `/api/terrenos/` | GET, POST |
| Viviendas | `/api/viviendas/` | GET, POST |
| Puntos de acceso | `/api/puntos-acceso/` | GET, POST |
| Detalle de cada maestro | Ruta de colección seguida de `{id}/` | GET, PUT, PATCH, DELETE |
| Login | `/api/token/` | POST con `username` y `password`. Devuelve `access` y `refresh`. |
| Renovación | `/api/token/refresh/` | POST con `refresh`. Devuelve un nuevo `access`. |
| Asignación | `/api/viviendas/{id}/asignaciones/` | POST con `person`, `role` y `since` opcional en formato AAAA-MM-DD. |

Roles admitidos: `ADMIN_OWNER`, `OWNER`, `TENANT` y `COHABITANT`. El servidor guarda al solicitante en `assigned_by`. La respuesta de éxito es 201. Una segunda participación para la misma persona y vivienda devuelve 400. Puedes revisar los vínculos persistidos en `memberships` del detalle de la vivienda. Una persona vinculada, un terreno ocupado y una vivienda con un punto particular responden 400 al intentar eliminarlos. Al eliminar una vivienda sin puntos particulares se eliminan sus participaciones, como en el avance 1.

El teléfono es opcional y admite hasta 20 dígitos, incluidos ceros iniciales. La migración conserva los valores antiguos modificados en el campo de administración **Teléfono anterior**. El código de vivienda se obtiene automáticamente de su ID. Los códigos previos, como A-101, se conservan como referencias. En la ficha de vivienda puedes abrir la ficha de cada propietario y volver. Los datos de contacto siguen sujetos a los permisos de Personas. El formulario de terreno carga las personas disponibles para elegir al responsable por ID y nombre.

La interfaz adapta los cuatro módulos al tamaño de la ventana. Cada módulo tiene un fondo ASCII propio con desplazamiento horizontal. La preferencia del sistema de reducir movimiento deja el patrón estático. En el detalle de una vivienda se muestra tu participación. Con autoridad sobre esa vivienda, **Asignar persona** ofrece los candidatos disponibles y permite elegir su rol. Los diálogos mantienen el foco y se cierran con Escape.

## Semillas y control de acceso

En una BD vacía, `seed_demo` carga exactamente 100 filas en cada maestro (personas, terrenos, viviendas y puntos), 104 participaciones, un vínculo laboral y dos autorizaciones. Repite el comando para comprobar la idempotencia. Las claves de la carga son correo, nombre del terreno, referencia de vivienda y par terreno–nombre del punto. `--cuentas` vincula las cuatro cuentas de laboratorio y conserva sus contraseñas en ejecuciones sucesivas. El historial se genera con solicitudes reales durante la demostración.

| Operación | Petición | Efecto |
|---|---|---|
| Habilitar o deshabilitar un punto | `PATCH /api/puntos-acceso/{id}/` con `{"enabled": false}` o `true` | Gestión del terreno o personal de gestión. Un punto deshabilitado deniega incluso con autorización activa. |
| Otorgar o revocar permiso individual | `PUT /api/puntos-acceso/{id}/autorizaciones/` con `{"persona": 5, "activa": true}` o `false` | Gestión del terreno o personal de gestión. Reutiliza el par persona–punto. Trasladar un punto desactiva sus autorizaciones. |
| Intentar un acceso | `POST /api/intentos-acceso/` con `{"acceso": 12}` | El servidor identifica a la persona por JWT y guarda ID, persona, acceso, terreno, fecha, resultado y motivo. |
| Consultar el historial | `GET /api/intentos-acceso/` o `GET /api/intentos-acceso/{id}/` | Residentes y trabajadores ven sus propios registros. El administrador territorial ve los de sus terrenos. |

Un intento válido devuelve 201 tanto para `permitido` como para `denegado`. La API devuelve 400 para un cuerpo inválido, 401 por falta de autenticación, 403 por falta de persona vinculada o de permisos, y 404 para un punto inexistente. La participación en una vivienda y el vínculo laboral son independientes del permiso individual.

Combina `persona`, `acceso`, `resultado`, `desde` y `hasta` después de aplicar los permisos. Las fechas son inclusivas, en formato AAAA-MM-DD y hora de Santiago. Ejemplo: `GET /api/intentos-acceso/?resultado=denegado&desde=2026-01-01&hasta=2026-12-31&page=2`. Cada página contiene hasta diez filas, ordenadas por fecha e ID descendentes.

## Demostración del tercer avance

Importa [la colección del avance 3](docs/apidog/avance-3.postman_collection.json) y ejecuta en orden la carpeta **Pruebas obligatorias**. Define en el entorno local `base_url` y `clave_demo`. La colección inicia sesión, identifica los puntos por sus nombres y genera los intentos necesarios para demostrar dos páginas. La salida de [Apidog CLI](docs/apidog/ejecucion-avance-3.txt) incluye las comprobaciones de los cinco casos de la rúbrica. Para repetir desde PowerShell, con Django en ejecución y Apidog CLI instalado:

```powershell
$clave = [System.Net.NetworkCredential]::new('', (Read-Host 'Clave demo local' -AsSecureString)).Password
apidog run docs/apidog/avance-3.postman_collection.json --env-var "base_url=http://127.0.0.1:8000" --env-var "clave_demo=$clave" -r cli
.\.venv\Scripts\python manage.py test
```

## Demostración del segundo avance

1. Importa [la colección del segundo avance](docs/apidog/avance-2.postman_collection.json) en formato Postman v2.1. Selecciona un entorno local. Define `base_url` como `http://127.0.0.1:8000` y `clave_demo` como el valor local que elegiste al cargar la muestra.
2. Ejecuta las cuatro carpetas en orden, o añade las peticiones en ese orden a un escenario. La primera comprueba el 401 inicial, captura ambos tokens y usa el acceso renovado. Los scripts guardan automáticamente los identificadores de la ejecución.
3. La segunda carpeta lista, crea, edita y vuelve a leer cada maestro. La tercera registra una participación válida y compara el detalle persistido antes y después de dos rechazos. La cuarta demuestra bajas protegidas y elimina los datos temporales en orden de dependencia.
4. Revisa [el registro de las 42 solicitudes](docs/apidog/ejecucion-avance-2.txt). Se ejecutó con Newman contra Django y SQLite locales. Para correr las otras pruebas usa `.\.venv\Scripts\python manage.py test`.

## Modelo y entrega

- [Diagrama ER vigente](docs/er-v3.md), con trabajos, autorizaciones individuales e intentos.
- [Diagrama ER del segundo avance](docs/er-v2.md), con las relaciones implementadas y sus restricciones.
- [Ficha histórica del primer avance](docs/entrega-1.md), con el modelo inicial y la interfaz original.
- [Repositorio del equipo](https://github.com/kjsainted/smartconnect-api). Para identificar la revisión exacta de esta rama, ejecuta `git rev-parse HEAD`.
