# Despliegue AWS de SmartConnect

Verificado el 15 de diciembre de 2026 desde HTTPS:
https://44-200-3-4.sslip.io/api/info/

| Recurso | Valor |
|---|---|
| Región | us-east-1 |
| Instancia | i-07721177ba0c6c073 · SmartConnect-Final |
| Tipo / SO | t3.small · Ubuntu Server 24.04 |
| IP pública observada | 44.200.3.4 |
| Grupo de seguridad | sg-06011c920aba2279a |
| Servicios | Caddy, Gunicorn/Django, PostgreSQL 16 |
| Persistencia | Volúmenes pg_data, caddy_data/caddy_config y demo_state |
| Directorio remoto | /home/ubuntu/smartconnect |
| Puerto público | 443 HTTPS; 80 para certificado/redirección; 22 limitado a la IP del equipo de entrega |
| Puertos privados | 8000 Django y 5432 PostgreSQL sin publicación al host |

El 15 de diciembre se actualizó la aplicación a `ca4bfa6`. Las evidencias originales del 4 de diciembre corresponden a la IP anterior. Si usas un entorno privado en Apidog, cambia `base_url` a `https://44-200-3-4.sslip.io` antes de solicitar el JWT.

## Arquitectura y configuración

Caddy termina TLS, redirige HTTP a HTTPS y envía la solicitud a Gunicorn. Django reconoce el proxy configurado, valida JWT/lector/código y aplica permisos antes de consultar. PostgreSQL conserva maestros, credenciales, invitaciones, intentos, auditoría y caché compartida.

El certificado público se obtiene y renueva automáticamente con el dominio configurado y puertos 80/443 accesibles; sus datos persisten en volumen. Véase [Caddy Automatic HTTPS](https://caddyserver.com/docs/automatic-https). El nombre sslip.io resuelve la IP incorporada; es una dependencia externa de laboratorio. Un dominio propio con registro A puede sustituirlo.

Variables privadas en `.env` remoto: DOMAIN, DJANGO_SECRET_KEY, DJANGO_ALLOWED_HOSTS, DJANGO_CSRF_TRUSTED_ORIGINS, DB_PASSWORD, SMARTCONNECT_DEMO_PASSWORD. Compose fija DB_HOST=db, DB_NAME/DB_USER, DEBUG=0, proxy confiable, cookies seguras, redirección SSL y HSTS. Los archivos públicos solo contienen nombres y ejemplos vacíos.

No se activa HSTS preload para un dominio temporal del laboratorio; por ello check --deploy informa únicamente W021. Esto no impide HTTPS, cookies seguras o HSTS normal. No se almacenan credenciales AWS en el repo ni en la instancia.

## Reproducción en una EC2 nueva

1. Activar AWS Academy, seleccionar región y crear una instancia Ubuntu 24.04 con almacenamiento cifrado. Usar un par SSH propio y el grupo de seguridad indicado; no exponer PostgreSQL. [Referencia de claves EC2](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-key-pairs.html).
2. Instalar Docker/Compose siguiendo [la documentación oficial de Ubuntu](https://docs.docker.com/engine/install/ubuntu/). El despliegue observado usó los paquetes docker.io y docker-compose-v2 de Ubuntu.
3. Copiar/clonar la rama y fijar el commit de la entrega. Crear `.env` desde `deploy/.env.example`, generar secretos aleatorios y configurar DOMAIN, ALLOWED_HOSTS y CSRF_TRUSTED_ORIGINS=https://DOMAIN. Proteger el archivo con `chmod 600 .env`.
4. Ejecutar en la raíz del repositorio:

```bash
docker compose --env-file .env -f deploy/compose.yaml up -d --build
docker compose --env-file .env -f deploy/compose.yaml exec -T web python manage.py seed_final --reader-key-file /app/demo_state/reader.key
docker compose --env-file .env -f deploy/compose.yaml exec -T web python manage.py seed_final --reader-key-file /app/demo_state/reader.key
docker compose --env-file .env -f deploy/compose.yaml ps
```

El arranque aplica migraciones, crea la tabla de caché y recoge estáticos antes de iniciar Gunicorn. La clave del lector se genera una sola vez en el volumen privado. Para usarla en Apidog, recuperarla por el canal SSH autorizado y guardarla únicamente en un entorno privado.

## Verificación

- GET /api/info/ debe devolver 200 público y ambos integrantes.
- GET /api/personas/ sin JWT debe devolver 401 JSON.
- Login/renovación, maestros, seis intentos y registros persistidos: colección final.
- Rechazos QR: vencida, revocada, reutilizada, puerta incorrecta; ajuste autorizado/denegado.
- Concurrencia real: `scripts/verify_api.py`. Dos canjes remotos crearon exactamente un permitido y un denegado.
- Suite PostgreSQL en una BD de pruebas independiente:

```bash
docker compose --env-file .env -f deploy/compose.yaml exec -T -e DJANGO_TESTING=1 -e DJANGO_SECURE_SSL_REDIRECT=0 web python manage.py test --noinput -v 2
```

Solo se desactiva redirección para el proceso de pruebas interno; el servicio público mantiene HTTPS. Las evidencias y capturas reales están en docs/evidencias/.

## Mantenimiento del laboratorio

AWS Academy y la instancia deben estar activos durante la defensa. La IPv4 pública puede cambiar al volver a iniciar EC2. En esta instancia, `smartconnect-domain.service` consulta la IPv4 por IMDSv2 en cada arranque y actualiza `DOMAIN`, `DJANGO_ALLOWED_HOSTS` y `DJANGO_CSRF_TRUSTED_ORIGINS` en el archivo privado `.env`. Solo acepta la configuración de un único dominio sslip.io. Docker Compose aplica el cambio a web y Caddy. PostgreSQL conserva su volumen y su contenedor.

Para obtener el enlace actual, ejecuta `grep '^DOMAIN=' .env` desde la raíz del proyecto en EC2 y antepone `https://` al dominio. Ajusta `base_url` en tu entorno de Apidog si cambia la IP. Para verificar el servicio usa `systemctl status smartconnect-domain.service` y comprueba `/api/info/` por HTTPS.

En otra EC2 Ubuntu con la misma ruta, el usuario ubuntu debe poder ejecutar Docker y escribir en el directorio del proyecto. Después del primer despliegue, instala la unidad una sola vez desde la raíz del repositorio.

```bash
sudo install -m 644 deploy/smartconnect-domain.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now smartconnect-domain.service
```

Para repetir la sincronización usa `sudo systemctl restart smartconnect-domain.service`. Si vas a usar un dominio propio, desactiva antes la sincronización con `sudo systemctl disable --now smartconnect-domain.service`. Las pruebas locales se ejecutan con `python -m unittest deploy.test_sync_ec2_domain` y no requieren acceso a AWS.

Antes de una actualización hacer respaldo de PostgreSQL en un destino privado:
`docker compose --env-file .env -f deploy/compose.yaml exec -T db pg_dump -U smartconnect -d smartconnect > respaldo.sql`.
Ese respaldo contiene datos/códigos de invitación y no es un entregable público. Las operaciones de la colección generan datos ficticios; sus CRUD temporales se eliminan y el historial se conserva.

Para inspeccionar servicio: `docker compose --env-file .env -f deploy/compose.yaml logs --tail=100 web`.
Para detener la aplicación sin borrar volúmenes: `docker compose --env-file .env -f deploy/compose.yaml stop`.
No se ha programado apagado automático. No ejecutar down -v salvo que se quiera eliminar expresamente la base de datos.
