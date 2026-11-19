# SmartConnect · Diagrama entidad–relación v1

Personas, viviendas y propiedad se implementan en esta entrega. Credenciales, puntos de acceso e intentos pertenecen al diseño previsto. Las cardinalidades son supuestos propuestos para confirmar con el equipo.

```mermaid
erDiagram
    PERSONA ||--o{ PROPIEDAD : "es propietaria mediante"
    VIVIENDA ||--|{ PROPIEDAD : "tiene propietarios mediante"
    PERSONA ||--o{ CREDENCIAL : "es titular de"
    VIVIENDA |o--o{ PUNTO_ACCESO : "tiene (si no es común)"
    CREDENCIAL ||--o{ INTENTO_ACCESO : "genera (prevista)"
    PUNTO_ACCESO ||--o{ INTENTO_ACCESO : "recibe (prevista)"

    PERSONA {
        int id PK
        string nombre
        string apellido
        string correo UK
        string telefono
    }
    VIVIENDA {
        int id PK
        string codigo UK
        string descripcion
    }
    PROPIEDAD {
        int id PK
        int persona_id FK
        int vivienda_id FK
        date desde
    }
    CREDENCIAL {
        int id PK
        string uid UK
        int titular_id FK
        string estado "activa, suspendida o revocada"
    }
    PUNTO_ACCESO {
        int id PK
        string nombre
        string tipo "puerta, portón o barrera"
        int vivienda_id FK "opcional"
        boolean es_comun
    }
    INTENTO_ACCESO {
        int id PK
        int credencial_id FK
        int punto_acceso_id FK
        datetime solicitado_en
        string resultado "concedido o denegado"
    }
```

## Cardinalidad y opcionalidad

| Relación A → B | B por cada A (mín.–máx.) | A por cada B (mín.–máx.) | Interpretación |
|---|---|---|---|
| Persona → Propiedad | 0–N | 1–1 | Se puede registrar una persona antes de asociarle viviendas. |
| Vivienda → Propiedad | 1–N | 1–1 | La vivienda nace con uno o más propietarios. Cada vínculo pertenece a una vivienda. |
| Persona → Credencial | 0–N | 1–1 | Cada credencial tiene un titular. Una persona puede carecer de credenciales. |
| Vivienda → Punto de acceso | 0–N | 0–1 | Un punto puede ser común o pertenecer a una sola vivienda. |
| Credencial → Intento de acceso | 0–N | 1–1 | Cada intento previsto identifica la credencial utilizada. |
| Punto de acceso → Intento de acceso | 0–N | 1–1 | Cada intento previsto identifica el punto solicitado. |

Cada par `(persona, vivienda)` es único en Propiedad. El mínimo de un propietario se valida en la API al crear la vivienda o sustituir sus propietarios. La clave foránea protegida impide eliminar personas vinculadas.

## Correspondencia entre el diseño y el código

| Diagrama | Modelo Django | Atributos del diagrama → código |
|---|---|---|
| PERSONA | `people.Person` | nombre → first_name, apellido → last_name, correo → email, telefono → phone |
| VIVIENDA | `housing.Dwelling` | codigo → code, descripcion → description, propietarios → owners (mediante Ownership) |
| PROPIEDAD | `housing.Ownership` | persona_id → person, vivienda_id → dwelling, desde → since |
| CREDENCIAL | `access.Credential` (previsto) | uid → uid, titular_id → holder, estado → status |
| PUNTO_ACCESO | `access.AccessPoint` (previsto) | nombre → name, tipo → kind, vivienda_id → dwelling, es_comun → is_common |
| INTENTO_ACCESO | Previsto, sin modelo | credencial_id, punto_acceso_id, solicitado_en, resultado |

