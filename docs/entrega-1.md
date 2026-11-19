# Entrega 1 · Diseño y funcionamiento inicial

**SmartConnect · Control de acceso a terrenos y viviendas**  
INACAP · Programación Back End · Unidad 3 · Docente Javier Ahumada

## 1. Integrante y módulos

| Integrante | Módulos que puede demostrar |
|---|---|
| kj (@zoroikami) | Personas y Viviendas |

Nombre para la portada definitiva, si corresponde: ____________________.

## 2. Repositorio y versión

[Repositorio privado](https://github.com/zoroikami/smartconnect-api) · [Código completo de la entrega](https://github.com/zoroikami/smartconnect-api/tree/docs/entrega-1).

Commit de implementación validado: `adacd6e3abb96d55dbaa29e272151052366221d4`. La rama de entrega añade esta ficha y el README. El SHA de la entrega empaquetada es `$Format:%H$` (Git lo sustituye al generar el ZIP). En un clon, consulta `git rev-parse HEAD`. El PR de entrega identifica el commit final exacto.

## 3. Ramas y revisión

| Rama | Autor de las propuestas en GitHub | Revisor | Estado al preparar la entrega |
|---|---|---|---|
| chore/setup-proyecto | @zoroikami | — | Base inicial de main |
| feature/crud-personas | @zoroikami | Por asignar | [PR 1](https://github.com/zoroikami/smartconnect-api/pull/1) abierto |
| feature/crud-viviendas | @zoroikami | Por asignar | [PR 2](https://github.com/zoroikami/smartconnect-api/pull/2) abierto |
| feat/seed-demo | @zoroikami | Por asignar | [PR 3](https://github.com/zoroikami/smartconnect-api/pull/3) abierto |
| docs/er-v1 | @zoroikami | Por asignar | [PR 4](https://github.com/zoroikami/smartconnect-api/pull/4) abierto |
| feature/interfaz-flow3 | @zoroikami | Por asignar | [PR 5](https://github.com/zoroikami/smartconnect-api/pull/5) abierto |
| docs/entrega-1 | @zoroikami | Por asignar | Integración del caso formalizado y evidencia final. Ver el PR de entrega. |

Las ramas parciales conservan el desarrollo inicial. La rama `docs/entrega-1` reúne todos los cambios, incluida la actualización del contexto del docente. Los commits de preparación local están identificados como tales. El espacio de revisión se completa cuando exista una revisión real.

## 4. Diagrama ER v1

![Diagrama de entidades y cardinalidades de SmartConnect](er-v1.png)

| Relación A → B | B por A | A por B | Justificación |
|---|---:|---:|---|
| Persona → Terreno (responsable) | 0–N | 1 | Una persona puede administrar varios terrenos. Cada terreno tiene un responsable. |
| Terreno → Vivienda | 0–N | 1 | Toda vivienda está en un terreno. Se propone permitir registrar primero el terreno vacío. |
| Persona → Participación | 0–N | 1 | El rol pertenece al vínculo con esa vivienda. |
| Vivienda → Participación | 1–N | 1 | Se propone exigir un propietario inicial y permitir copropietarios. |
| Persona → Participación (asignó) | 0–N | 0–1 | Se conserva quién incorporó a la persona, cuando se conoce. |
| Persona → Trabajo en terreno | 0–N | 1 | El trabajador puede prestar servicios sin tener vivienda. |
| Terreno → Trabajo en terreno | 0–N | 1 | Un terreno puede tener varios trabajadores. |
| Persona → Credencial | 0–N | 1 | Cada tarjeta o llavero conocido identifica a un titular. |
| Terreno → Punto de acceso | 0–N | 1 | Todo acceso corresponde a un terreno. |
| Vivienda → Punto de acceso | 0–N | 0–1 | Se propone distinguir el acceso particular del común mediante una vivienda opcional. |
| Persona → Autorización | 0–N | 1 | Una autorización concede un punto concreto a una persona. |
| Punto de acceso → Autorización | 0–N | 1 | Distintas personas pueden usar un mismo acceso autorizado. |
| Persona → Intento | 0–N | 0–1 | La identidad puede desconocerse en un intento denegado. |
| Credencial → Intento | 0–N | 0–1 | La app o una credencial desconocida generan un intento sin credencial vinculada. |
| Punto de acceso → Intento | 0–N | 1 | Todo intento identifica dónde se solicitó entrar. |
| Intento → Confirmación | 0–1 | 1 | Se propone una confirmación final opcional por intento autorizado. |


La tabla intermedia Participación identifica a la persona y a la vivienda, impide repetir el par y conserva el rol que tiene en esa vivienda. [Fuente Mermaid, correspondencia con Django y supuestos](er-v1.md).

## 5. Decisiones de diseño del integrante

Borrador para escoger una decisión: ubicación del rol de la persona en la relación con la vivienda, o distinción entre administrador del terreno y propietario administrador. Completar con tus propias palabras.

- Decisión: ____________________
- Alternativa considerada y motivo para descartarla: ____________________
- Implementación y ejemplo que vas a mostrar: ____________________

## 6. Evidencia de Apidog

[Importar colección](apidog/smartconnect.postman_collection.json) · [Peticiones y cuerpos](apidog/peticiones.md) · [Salida de Apidog CLI](apidog/ejecucion-cli.txt).

Se ejecutaron las peticiones y sus scripts con **Apidog CLI 2.2.12** contra Django en localhost usando la colección adaptada al formato del ejecutor. Se verificaron 21 peticiones y 31 aserciones. El cliente gráfico puede importar la colección Postman v2.1.

| Operación | Personas | Viviendas |
|---|---:|---:|
| GET colección | 200 | 200 |
| POST | 201 | 201 |
| GET detalle | 200 | 200 |
| PUT completo | 200 | 200 |
| PATCH de un campo | 200 | 200 |
| DELETE | 204 | 204 |
| GET posterior | 404 | 404 |
| POST inválido y duplicado | 400, 400 | 400, 400 |

También se obtuvieron 400 al repetir un propietario, indicar un propietario inexistente o eliminar una persona con vivienda. Los cinco tests de Django comprueban el alta sin terreno/tipo, las fechas y roles al actualizar, la integridad transaccional, el borrado protegido y la carga idempotente. Datos iniciales: 6 personas, 2 terrenos, 4 viviendas y 8 participaciones.

## 7. Evidencia de la interfaz

**Frame 2.** Entrada del título y las tarjetas.

![Entrada del Flow 3](interfaz/frame-2.png)

**Frame 3.** Distribución final, tarjeta activa y conexión con la API.

![Estado final del Flow 3](interfaz/frame-3.png)

**Detalle de vivienda.** La prueba de navegador creó una vivienda temporal en Patio Sur, cambió su descripción y verificó dos titulares. El registro se eliminó al finalizar la prueba.

![Detalle de una vivienda de prueba](interfaz/vivienda-detalle.png)

## 8. Pregunta final

**¿Cómo relacionaste una persona con sus viviendas?** Explica con tus palabras la cardinalidad, dónde se guarda el rol y qué muestran A-101 y B-201 sobre la misma persona.

Respuesta del integrante: ____________________.

