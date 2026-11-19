# SmartConnect · Diagrama ER v1

**Caso del docente Javier Ahumada.** Modelo previsto para varios terrenos. Esta entrega implementa Persona, Terreno, Vivienda y Participación. Las otras seis entidades quedan diseñadas para las siguientes etapas.

```mermaid
erDiagram
    PERSONA ||--o{ TERRENO : administra
    TERRENO ||--o{ VIVIENDA : contiene
    PERSONA ||--o{ PARTICIPACION : participa
    VIVIENDA ||--|{ PARTICIPACION : vincula
    PERSONA |o--o{ PARTICIPACION : "asignó la participación"
    PERSONA ||--o{ TRABAJO_TERRENO : realiza
    TERRENO ||--o{ TRABAJO_TERRENO : emplea
    PERSONA ||--o{ CREDENCIAL : "es titular"
    TERRENO ||--o{ PUNTO_ACCESO : dispone
    VIVIENDA |o--o{ PUNTO_ACCESO : "acceso particular"
    PERSONA ||--o{ AUTORIZACION : recibe
    PUNTO_ACCESO ||--o{ AUTORIZACION : habilita
    PERSONA |o--o{ INTENTO_ACCESO : "identificada en"
    CREDENCIAL |o--o{ INTENTO_ACCESO : "reconocida en"
    PUNTO_ACCESO ||--o{ INTENTO_ACCESO : registra
    INTENTO_ACCESO ||--o| CONFIRMACION_DISPOSITIVO : "puede recibir"
    PERSONA {
        int id PK
        string nombre
        string apellido
        string correo UK
        string telefono
    }
    TERRENO {
        int id PK
        string nombre UK
        int administrador_id FK
    }
    VIVIENDA {
        int id PK
        string codigo UK
        int terreno_id FK
        string tipo "casa o departamento"
        string descripcion
    }
    PARTICIPACION {
        int id PK
        int persona_id FK
        int vivienda_id FK
        string rol
        date desde
        int asignada_por_id FK "opcional"
    }
    TRABAJO_TERRENO {
        int id PK
        int persona_id FK
        int terreno_id FK
        string funcion
    }
    CREDENCIAL {
        int id PK
        string uid UK
        int titular_id FK
        string estado
    }
    PUNTO_ACCESO {
        int id PK
        int terreno_id FK
        int vivienda_id FK "opcional"
        string nombre
        string tipo
    }
    AUTORIZACION {
        int id PK
        int persona_id FK
        int punto_acceso_id FK
        string fundamento
        boolean vigente
    }
    INTENTO_ACCESO {
        int id PK
        int punto_acceso_id FK
        int persona_id FK "opcional"
        int credencial_id FK "opcional"
        string identificador_recibido "RFID si corresponde"
        string medio "RFID o aplicación"
        datetime solicitado_en
        string proximidad "simulada o sin evaluar"
        string resultado "permitido o denegado"
        string motivo
    }
    CONFIRMACION_DISPOSITIVO {
        int id PK
        int intento_id FK,UK
        datetime confirmado_en
        string estado "abrió o falló"
    }
```

## Cardinalidades propuestas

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


La participación es única por par (persona, vivienda). Una persona puede cambiar de rol entre viviendas de distintos terrenos. La responsabilidad sobre todo un terreno se almacena en Terreno. El propietario administrador se registra en Participación y su alcance es una sola vivienda.

## Del diagrama al código

| Entidad | Modelo | Correspondencia del modelo físico |
|---|---|---|
| PERSONA | `people.Person` | nombre → first_name, apellido → last_name, correo → email, telefono → phone |
| TERRENO | `housing.Site` | nombre → name, administrador_id → administrator |
| VIVIENDA | `housing.Dwelling` | codigo → code, descripcion → description, terreno_id → site, tipo → kind |
| PARTICIPACION | `housing.DwellingMembership` | persona_id → person, vivienda_id → dwelling, rol → role, desde → since, asignada_por_id → assigned_by |
| TRABAJO_TERRENO, CREDENCIAL, PUNTO_ACCESO, AUTORIZACION, INTENTO_ACCESO, CONFIRMACION_DISPOSITIVO | Previstas | Sin tablas, endpoints ni reglas operativas en la primera entrega. |

La migración 0002 transforma la tabla intermedia de propiedad de la versión inicial en participación. Conserva sus filas y fechas, asigna el rol propietario a los vínculos anteriores y completa el terreno y tipo de las viviendas existentes con valores de transición para revisar. Los datos de muestra se actualizan con `seed_demo`.

## Situaciones del caso

| Situación | Demostración o recorrido previsto |
|---|---|
| Dos terrenos, distinto rol | Lía Solís es propietaria administradora de A-101 en Parque Norte y arrendataria de B-201 en Patio Sur. Ambas participaciones se consultan en Viviendas. |
| Incorporación de arrendatario | A-101 registra a Teo Ríos como arrendatario y a Lía como quien lo incorporó. La muestra conserva la asignación. La verificación de quién puede realizarla corresponde a la futura etapa de permisos. |
| Administración de varios terrenos | Bruno Prado es responsable de Parque Norte y Patio Sur. Su condición de copropietario en A-101 se registra por separado. |
| Trabajador sin vivienda | Luz Olmo carece de participación residencial. En el diseño futuro, un trabajo en Parque Norte puede fundamentar una autorización vigente para su acceso de servicio. |
| Un acceso permitido y otro denegado | En el ejemplo anterior, el intento de Luz en el acceso de servicio se permite. En una puerta particular para la que carece de autorización se registra una denegación. |
| Consultas de historial | Intento identifica persona opcional, punto, medio, fecha/hora y resultado. El terreno se obtiene desde el punto. Un RFID desconocido conserva el identificador presentado y el motivo con persona y credencial nulas. |

## Propuestas para confirmar con el docente

- Cada par persona–vivienda tiene un rol vigente. Los roles son propietario administrador, propietario, arrendatario y conviviente. Conviviente identifica a quien reside sin propiedad ni arriendo. El modelo inicial conserva la fecha de inicio.
- Se exige al menos un propietario por vivienda. Se usa código único en el conjunto de terrenos. El equipo debe confirmar si la unicidad debería ser por terreno.
- El CRUD lleva `owner_ids` para gestionar propietarios. El campo de lectura `memberships` muestra a todas las personas y su rol. Editar propietarios preserva arrendatarios, convivientes, fechas y roles de los propietarios que permanecen.
- Se propone conceder acceso por persona y punto con fundamento en una participación residencial o laboral vigente del mismo terreno. Para un punto particular se requiere vínculo o autorización específica para esa vivienda. La vivienda opcional del punto debe pertenecer al mismo terreno que el punto. Administración de terreno y administración de vivienda son responsabilidades distintas.
- Para RFID se prevén los estados activa, suspendida y revocada. Un identificador desconocido genera un intento denegado con el motivo. El tratamiento y retención del identificador quedan por acordar.
- En la práctica futura, la aplicación podrá enviar un escenario simulado de proximidad (cerca, lejos o sin evaluar), marcado como simulación. El método real, sus umbrales y el alcance del acceso se definirán con el docente.
- La API registrará tanto decisiones permitidas como denegadas. Un 201 podrá indicar la creación del registro de intento. La confirmación del dispositivo se asociará por separado, con hora y resultado propios. Un permiso concedido podrá quedar sin confirmación.
- Para conservar la trazabilidad se propone mantener históricos los puntos utilizados y su terreno. Los plazos de conservación, la reasignación de puntos y el número de eventos de dispositivo por intento quedan por confirmar.

