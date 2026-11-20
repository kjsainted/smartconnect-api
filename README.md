# SmartConnect · Entrega 1

API REST de control de acceso a terrenos y viviendas. Primera entrega de Programación Back End, Unidad 3, INACAP. Caso formalizado por el docente Javier Ahumada. Integrante identificado en GitHub como **kj (@zoroikami)**.

## Ejecutar desde cero en PowerShell

Abre PowerShell en la carpeta que contiene `manage.py`. Para obtener la versión completa desde GitHub, usa `git clone --branch docs/entrega-1 https://github.com/zoroikami/smartconnect-api.git` y entra en `smartconnect-api`. También puedes extraer el ZIP de la entrega. Requiere Python 3.12 (versión usada en las pruebas). La instalación inicial descarga Django y DRF. Una vez instalados, la aplicación se ejecuta sin internet.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver
```

Abre [SmartConnect](http://127.0.0.1:8000/). Para detener el servidor en la terminal, usa Ctrl+C. Para volver a iniciarlo, basta la última línea. Para ejecutar la verificación automática, usa `.\.venv\Scripts\python.exe manage.py test`.

## Demostración de tres minutos

1. Abre Personas. La cuarta tarjeta es el registro activo. Haz clic en una tarjeta lateral para seleccionarla o en la activa para ver el detalle. Crea una persona ficticia y copia su ID.
2. Abre Viviendas y selecciona **A-101**. Parque Norte contiene esta casa. Lía y Bruno son propietarios. En el detalle de participación se ve a Teo como arrendatario y a Lía como quien lo incorporó.
3. Selecciona **B-201** en Patio Sur. La misma Lía ahora figura como arrendataria. El listado de terrenos muestra que Bruno es responsable de ambos.
4. Crea una vivienda de prueba, elige terreno, tipo y uno o más propietarios. Edita su descripción y verifica el cambio desde «Ver JSON en la API». Intenta eliminar a la persona vinculada. El 400 conserva el vínculo. Elimina la vivienda de prueba y luego la persona.
5. Ejecuta las carpetas Personas y Viviendas de la [colección de Apidog](docs/apidog/smartconnect.postman_collection.json). La [guía de peticiones](docs/apidog/peticiones.md) incluye cuerpos y códigos. El [registro real de Apidog CLI](docs/apidog/ejecucion-cli.txt) documenta 21 peticiones y 31 comprobaciones.

## Interfaz y API

| Recurso | Ruta | Uso |
|---|---|---|
| Interfaz | `/` | CRUD de Personas y Viviendas en el Flow 3 |
| Personas | `/api/personas/` y `/api/personas/{id}/` | GET, POST en colección. GET, PUT, PATCH y DELETE en detalle |
| Viviendas | `/api/viviendas/` y `/api/viviendas/{id}/` | Igual que Personas. Escribe site, kind y owner_ids. Lee owners y memberships |
| Terrenos | `/api/terrenos/` | Selección de terreno y consulta del administrador |
| Administración de Django | `/admin/` | Administración estándar de Django. Cuenta local opcional mediante createsuperuser |

El formulario utiliza POST para crear y PUT para editar. Apidog también permite probar una modificación parcial con PATCH. Se conserva la autenticación propia del administrador de Django. Los CRUD de la entrega están abiertos en el servidor de desarrollo local.

**Teclado.** ← y → seleccionan un registro. Enter abre el detalle, N crea, E edita, Supr pide confirmación y Esc cierra el panel. Dentro del formulario, Tab recorre los controles. El enfoque inicial del teclado también permite activar los botones con Enter.

**Adaptación del Flow 3.** Se conserva la maqueta original: textura ASCII, vivienda central, título a la izquierda y carrusel a la derecha. `web/static/web/css/tokens.css` define posiciones, medidas y paleta; `layout.css` ajusta la composición a escritorio, tablet y móvil sin reducir el tamaño de todo el lienzo. En móvil se ordenan el título, la vivienda y el mismo carrusel en vertical. Los formularios se muestran centrados en pantallas pequeñas y mantienen desplazamiento interno. `data-tema="claro"` selecciona el segundo tema, también disponible desde el botón inferior. Se respetan las preferencias de movimiento reducido. Se usa Inter si está instalada y la fuente del sistema en los demás equipos. El logo y el fondo originales fueron suministrados por el estudiante. Su licencia está por verificar antes de publicarlos.

**Cambios de módulo.** El objeto `MODULES` de `web/static/web/js/app.js` declara campos, selectores, detalle, tarjetas, rutas y estado de navegación. Credenciales y Puntos de acceso aparecen como «Próximamente».

## Modelo y evaluación

- [Modelo ER v1 y supuestos](docs/er-v1.md) · [Diagrama en PNG](docs/er-v1.png).
- [Ficha de entrega y evidencia](docs/entrega-1.md). Las explicaciones personales quedan para el integrante.
- El modelo distingue administración de terreno, participación en vivienda, trabajo y autorización por punto. Historial, RFID, proximidad, permisos y confirmación del dispositivo quedan en el diseño de las siguientes entregas.

<details>
<summary>Archivos del repositorio</summary>

```text
.gitattributes
.gitignore
README.md
config/__init__.py
config/asgi.py
config/exceptions.py
config/settings.py
config/urls.py
config/wsgi.py
docs/apidog/ejecucion-cli.txt
docs/apidog/peticiones.md
docs/apidog/smartconnect.postman_collection.json
docs/entrega-1.md
docs/er-v1.md
docs/er-v1.png
docs/interfaz/frame-2.png
docs/interfaz/frame-3.png
docs/interfaz/vivienda-detalle.png
housing/__init__.py
housing/migrations/0001_initial.py
housing/migrations/0002_territorial_context.py
housing/migrations/__init__.py
housing/models.py
housing/serializers.py
housing/tests.py
housing/views.py
manage.py
people/__init__.py
people/management/__init__.py
people/management/commands/__init__.py
people/management/commands/seed_demo.py
people/migrations/0001_initial.py
people/migrations/__init__.py
people/models.py
people/serializers.py
people/views.py
requirements.txt
web/__init__.py
web/static/web/css/layout.css
web/static/web/css/tokens.css
web/static/web/img/fondo-ascii.jpg
web/static/web/img/logo.png
web/static/web/img/logo.svg
web/static/web/js/app.js
web/templates/web/index.html
web/urls.py
web/views.py
```

</details>

