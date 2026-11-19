# Pruebas de Personas y Viviendas

Con Django iniciado y los datos de `seed_demo` cargados, importa `smartconnect.postman_collection.json` en Apidog (formato Postman v2.1). Ejecuta cada carpeta desde su primer GET, en orden. Los scripts guardan los identificadores creados y leen de los listados los valores necesarios para probar duplicados y propietarios. La variable `base_url` apunta a `http://127.0.0.1:8000`. En Apidog, comprueba el valor importado de la URL base antes de ejecutar. Las pruebas utilizan un correo y un código reservados para la práctica.

## Personas

| Operación | Método | URL | Cuerpo JSON | HTTP esperado |
|---|---|---|---|---:|
| Listar | GET | `{{base_url}}/api/personas/` | — | 200 |
| Crear | POST | `{{base_url}}/api/personas/` | `{"first_name": "Nora","last_name": "Ficticia","email": "prueba.api@example.com","phone": "0000"}` | 201 |
| Consultar | GET | `{{base_url}}/api/personas/{{id}}/` | — | 200 |
| Actualizar | PUT | `{{base_url}}/api/personas/{{id}}/` | `{"first_name": "Nora","last_name": "Prueba","email": "prueba.api@example.com","phone": "0001"}` | 200 |
| Modificar un campo | PATCH | `{{base_url}}/api/personas/{{id}}/` | `{"phone": "0002"}` | 200 |
| Eliminar | DELETE | `{{base_url}}/api/personas/{{id}}/` | — | 204 |
| Comprobar eliminación | GET | `{{base_url}}/api/personas/{{id}}/` | — | 404 |
| Rechazar datos inválidos | POST | `{{base_url}}/api/personas/` | `{"first_name": "Nora","last_name": "Prueba","email": "correo-invalido"}` | 400 |
| Rechazar duplicado | POST | `{{base_url}}/api/personas/` | `{"first_name": "Nora","last_name": "Ficticia","email": "{{existing_email}}","phone": "0000"}` | 400 |

## Viviendas

| Operación | Método | URL | Cuerpo JSON | HTTP esperado |
|---|---|---|---|---:|
| Listar | GET | `{{base_url}}/api/viviendas/` | — | 200 |
| Crear | POST | `{"site":{{site_id}},"kind":"APARTMENT",{base_url}}/api/viviendas/` | `{"site":{{site_id}},"kind":"APARTMENT","code": "PR-901","description": "Vivienda de prueba","owner_ids": [{{owner_id}}]}` | 201 |
| Consultar | GET | `{{base_url}}/api/viviendas/{{id}}/` | — | 200 |
| Actualizar | PUT | `{"site":{{site_id}},"kind":"APARTMENT",{base_url}}/api/viviendas/{{id}}/` | `{"site":{{site_id}},"kind":"APARTMENT","code": "PR-901","description": "Vivienda actualizada","owner_ids": [{{owner_id}}]}` | 200 |
| Modificar un campo | PATCH | `{{base_url}}/api/viviendas/{{id}}/` | `{"description": "Descripción parcial"}` | 200 |
| Eliminar | DELETE | `{{base_url}}/api/viviendas/{{id}}/` | — | 204 |
| Comprobar eliminación | GET | `{{base_url}}/api/viviendas/{{id}}/` | — | 404 |
| Rechazar datos inválidos | POST | `{"site":{{site_id}},"kind":"APARTMENT",{base_url}}/api/viviendas/` | `{"site":{{site_id}},"kind":"APARTMENT","code": "PR-902","owner_ids": []}` | 400 |
| Rechazar duplicado | POST | `{"site":{{site_id}},"kind":"APARTMENT",{base_url}}/api/viviendas/` | `{"site":{{site_id}},"kind":"APARTMENT","code": "{{existing_code}}","description": "Vivienda de prueba","owner_ids": [{{owner_id}}]}` | 400 |
| Rechazar propietarios repetidos | POST | `{"site":{{site_id}},"kind":"APARTMENT",{base_url}}/api/viviendas/` | `{"site":{{site_id}},"kind":"APARTMENT","code": "PR-901","description": "Vivienda de prueba","owner_ids": [{{owner_id}},{{owner_id}}]}` | 400 |
| Rechazar propietario inexistente | POST | `{"site":{{site_id}},"kind":"APARTMENT",{base_url}}/api/viviendas/` | `{"site":{{site_id}},"kind":"APARTMENT","code": "PR-901","description": "Vivienda de prueba","owner_ids": [2147483647]}` | 400 |
| Proteger a una persona con viviendas | DELETE | `{{base_url}}/api/personas/{{owner_id}}/` | — | 400 |

Las respuestas 204 deben tener cuerpo vacío. Comprueba que PUT y PATCH guarden el valor modificado y que la vivienda devuelva los datos de sus propietarios en `owners`. Al repetir el GET tras DELETE, el 404 confirma que el recurso dejó de existir.

