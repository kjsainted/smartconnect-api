# Modelo ER final

El esquema físico real está en [modelo-fisico-postgresql.sql](modelo-fisico-postgresql.sql), extraído sin datos desde PostgreSQL en AWS. [schema.json](schema.json) detalla tipos y claves de los modelos Django. Las migraciones reproducen ambos motores.

```mermaid
erDiagram
    CUENTA |o--o| PERSONA : identifica
    PERSONA |o--o{ PERSONA : registra
    PERSONA ||--o{ TERRENO : administra
    TERRENO ||--o{ VIVIENDA : contiene
    PERSONA ||--o{ PARTICIPACION : participa
    VIVIENDA ||--o{ PARTICIPACION : vincula
    PERSONA |o--o{ PARTICIPACION : asigna
    TERRENO ||--o{ TRABAJO : emplea
    PERSONA ||--o{ TRABAJO : trabaja
    TERRENO ||--o{ OPERADOR : delimita
    PERSONA ||--o{ OPERADOR : consulta
    TERRENO ||--o{ PUNTO : dispone
    VIVIENDA |o--o{ PUNTO : particular
    PERSONA ||--o{ AUTORIZACION : recibe
    PUNTO ||--o{ AUTORIZACION : permite
    PERSONA ||--o{ RFID : posee
    PUNTO ||--o{ LECTOR : vincula
    PERSONA ||--o{ INVITACION : solicita
    PUNTO ||--o{ INVITACION : destino
    TERRENO ||--o{ INVITACION : emision
    CUENTA |o--o{ INVITACION : revoca
    PUNTO ||--o{ INTENTO : registra
    TERRENO ||--o{ INTENTO : jurisdiccion
    PERSONA |o--o{ INTENTO : titular
    PERSONA |o--o{ INTENTO : solicitante
    INVITACION |o--o{ INTENTO : identifica
    TERRENO ||--o{ AUDITORIA : delimita
    INVITACION |o--o{ AUDITORIA : ajuste
    CUENTA ||--o{ AUDITORIA : realiza
```

## Cardinalidades y restricciones

- Cuenta/persona: vínculo opcional en ambos lados y único. Persona puede participar en varias viviendas y administrar varios terrenos.
- Cada vivienda tiene un terreno; cada participación enlaza una persona/vivienda y un rol contextual. Par persona–vivienda único. La API exige al menos un propietario al crear vivienda; la BD no impone ese mínimo inverso.
- Trabajador y operador son relaciones persona–terreno independientes de vivienda; ambos pares únicos.
- Cada punto pertenece a un terreno; puede ser común o asociarse a una vivienda del mismo terreno. Nombre único por terreno. Tipo GATE/DOOR, estado enabled.
- Autorización única por persona–punto. No se deriva automáticamente de propiedad o trabajo.
- RFID: UID único, titular requerido y estado active. Lector: punto requerido, activo y hash de clave. No se modela MAC porque no se identifica hardware por MAC.
- Invitación: solicitante separado del nombre invitado, punto/terreno, código aleatorio único, emisión, vencimiento, duración, estado y marcas de uso/revocación. Duración de 1–1440 validada y restringida en BD.
- Intento: persona opcional para invitado/desconocido; invitación/solicitante/nombre invitado cuando aplica, acceso/terreno históricos requeridos, fecha servidor, medio, decisión y motivo. No contiene secretos.
- Auditoría: terreno, invitación opcional (nula para cambio del predeterminado), usuario actor, fecha y minutos anterior/nuevo.
- FK con PROTECT conserva historial, invitaciones y responsables. Participaciones eliminan por CASCADE al borrar vivienda permitida; cuentas de persona y campos de actor opcionales usan SET_NULL donde se define en las migraciones.
