# SmartConnect · Modelo implementado en el tercer avance

```mermaid
erDiagram
    CUENTA |o--o| PERSONA : identifica
    PERSONA ||--o{ TERRENO : administra
    TERRENO ||--o{ VIVIENDA : contiene
    VIVIENDA ||--|{ PARTICIPACION : vincula
    PERSONA ||--o{ PARTICIPACION : participa
    PERSONA |o--o{ PARTICIPACION : asigna
    TERRENO ||--o{ PUNTO_ACCESO : dispone
    VIVIENDA |o--o{ PUNTO_ACCESO : particular

    PERSONA ||--o{ TRABAJO : realiza
    TERRENO ||--o{ TRABAJO : emplea
    PERSONA ||--o{ AUTORIZACION : recibe
    PUNTO_ACCESO ||--o{ AUTORIZACION : habilita
    PERSONA ||--o{ INTENTO : solicita
    PUNTO_ACCESO ||--o{ INTENTO : registra
    TERRENO ||--o{ INTENTO : jurisdiccion

    TRABAJO {
        int id PK
        int person_id FK
        int site_id FK
    }
    AUTORIZACION {
        int id PK
        int person_id FK
        int access_id FK
        boolean active
    }
    INTENTO {
        int id PK
        int persona_id FK
        int acceso_id FK
        int site_id FK
        datetime fecha
        string resultado
        string motivo
    }
    CUENTA {
        int id PK
        string username UK
        boolean is_staff
    }
    PERSONA {
        int id PK
        int user_id FK,UK "opcional"
        string first_name
        string last_name
        string email UK
        string phone "solo dígitos"
        string previous_phone "original anterior a la validación"
    }
    TERRENO {
        int id PK
        string name UK
        int administrator_id FK
    }
    VIVIENDA {
        int id PK
        string reference UK "código histórico opcional"
        string description
        int site_id FK
        string kind
    }
    PARTICIPACION {
        int id PK
        int dwelling_id FK
        int person_id FK
        string role
        date since
        int assigned_by_id FK "opcional"
    }
    PUNTO_ACCESO {
        boolean enabled
        int id PK
        int site_id FK
        int dwelling_id FK "opcional"
        string name
        string kind
    }
```

La cuenta corresponde al usuario de Django. El vínculo con persona es opcional en ambos sentidos y único. La identidad que asigna se obtiene de la cuenta autenticada. La persona asignada puede carecer de cuenta.

Cada par persona–vivienda admite una participación. Al crear una vivienda, la API exige al menos un propietario. El rol pertenece a esa vivienda. La responsabilidad de un terreno se guarda por separado.

Los nombres de puntos son únicos dentro de cada terreno. Una vivienda vacía en el campo `dwelling` indica un acceso común. Para los particulares, la API comprueba que la vivienda esté en el terreno elegido tanto al crear como al editar.

Cada trabajo es único por persona y terreno y puede existir sin vivienda. Cada autorización es única por persona y punto. Los intentos protegen las referencias a persona, punto y terreno. El terreno se guarda al registrar el intento para conservar la jurisdicción si el punto se traslada.
