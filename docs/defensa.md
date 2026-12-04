# Guion de demostración y defensa

Integrantes: Keoni Vergara y Marcos Ortiz. API: https://32-197-220-250.sslip.io.

## Antes de la clase

1. Activar AWS Academy y comprobar /api/info/ con HTTPS. Confirmar que la IP de la instancia no cambió.
2. Importar entrega-final.postman_collection.json en Apidog y elegir el entorno privado; no proyectar sus secretos.
3. Tener abierto el repositorio en la rama de cierre, el PDF y los registros de pruebas.
4. Cada integrante debe poder levantar localmente con README, explicar el código y responder preguntas. La defensa y revisión del compañero son tareas humanas pendientes hasta su realización.

## Recorrido (12–18 minutos)

| Tiempo | Demostración | Explicación y archivo |
|---|---|---|
| 1 min | GET info, login y renovación JWT; petición sin token | config/urls.py, config/public.py, settings REST_FRAMEWORK. 401 identifica ausencia de autenticación. |
| 3 min | CRUD de un maestro; disponibilidad de los otros tres | ViewSet → serializer → modelo. Los borrados protegidos conservan referencias. |
| 2 min | Asignación válida, duplicada y sin autoridad | housing/views.py: rol pertenece a vivienda/terreno; assigned_by sale del servidor. 403: identidad válida sin permiso. |
| 3 min | UID permitido/bloqueado, móvil permitido/denegado, QR permitido/reutilizado | entrances/authentication.py y services.py. ID acceso es puerta; UID identifica titular; QR al invitado. Mostrar evento guardado tras cada intento. |
| 2 min | Trabajador sin vivienda e historial propio/admin | SiteWorker separado de vivienda; autorización por punto. Propietario administrador no ve todo el terreno. |
| 2 min | Predeterminado, ajuste autorizado, revocación, puerta incorrecta | Emisión original + minutos. Auditar antes/después. No reactivar estados terminales. |
| 2 min | Dos páginas, orden asc/desc, filtros; evidencia de concurrencia | config/pagination.py, housing/attempts.py. Permisos antes de consulta. Dos canjes: un solo permitido. |
| 1 min | Arquitectura AWS, ER, hash y PR | Caddy HTTPS → Gunicorn → Django → PostgreSQL; secretos fuera de Git. |

La carpeta de vencimiento espera 62 segundos: iniciarla y explicar arquitectura mientras transcurre. El resultado permitido representa una decisión simulada, no prueba una apertura física.

## Preguntas que ambos deben dominar

- ¿Por qué un JWT residencial no puede presentar el UID de otro? El endpoint UID usa exclusivamente DeviceAuthentication y verifica el vínculo lector–puerta.
- ¿Cómo se evita reutilización simultánea? Bloqueo en transacción y actualización condicional; consumo/evento se confirman juntos. Mostrar prueba concurrente.
- ¿Cómo se cambia duración sin reemplazar el QR? Se conserva el código y la fecha de emisión; el servidor consulta el nuevo vencimiento.
- ¿Quién puede ver la imagen? Solicitante y administrador territorial. Conocer ID no autoriza.
- ¿Por qué denegado es 201? La solicitud válida creó un intento de dominio, aunque su decisión sea negativa.
- ¿Qué diferencia hay entre operador, administrador y propietario administrador? Ámbito de lectura de maestros; gestión territorial; gestión de vivienda e invitación autorizada, respectivamente.
- ¿Qué está simulado? Lectura física RFID, cercanía móvil y apertura. No se exige hardware ni app móvil.
- ¿Cómo se reproduce? requirements fijados, migraciones, .env.example, seed_final idempotente, colección y scripts.
