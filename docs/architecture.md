# Robot poçtalyon — sistem arxitekturası

## 1. Arxitektura modeli

Layihə **modul monolit** arxitekturasına əsaslanır. Backend bir Python 3.12/FastAPI tətbiqi kimi işləyir, lakin xəritə, marşrut planlama, sifariş və verilənlər bazasına giriş funksiyaları ayrı modullarda təşkil olunub. Frontend brauzerdə işləyir və eyni serverə HTTP/JSON sorğuları göndərir. PostgreSQL məlumatları daimi saxlayır.

Modullar ayrıca mikroservislər deyil: onlar bir prosesdə funksiyalar vasitəsilə əlaqə saxlayır. Planlama modulunun HTTP və verilənlər bazasından asılı olmaması onun ayrıca test edilməsini mümkün edir.

## 2. Ümumi sistem və komponent diaqramı (C4 Level 1–3)

```mermaid
flowchart TB
    U["İstifadəçi"]

    subgraph Browser["Brauzer — frontend"]
        UI["index.html<br/>Sifariş formu, tarixçə, təkrar hesablama"]
        CSS["style.css<br/>İnterfeys dizaynı"]
        JS["app.js<br/>Fetch, Canvas xəritəsi, robot animasiyası"]
        UI --- CSS
        UI --- JS
    end

    subgraph Backend["Modul monolit — bir FastAPI prosesi"]
        HTTP["app/main.py<br/>HTTP endpoint-lər, Pydantic yoxlaması,<br/>sorğuların loqlanması, statik fayllar"]
        CITY["app/city.py<br/>read_map, network"]
        ORDERS["app/orders.py<br/>create, get, history, calculate"]
        PLAN["app/planner.py<br/>MapData, plan — enerjiyə həssas BFS"]
        SESSION["app/db.py<br/>SQLAlchemy engine və Session"]
        HTTP -->|"GET /map"| CITY
        HTTP -->|"Sifariş və preview"| ORDERS
        HTTP -->|"Session, health check"| SESSION
        ORDERS -->|"Xəritəni qraf kimi oxu"| CITY
        ORDERS -->|"Başlanğıc, ünvan, enerji, tutum"| PLAN
        PLAN -.->|"route, stops, charging_stops, message"| ORDERS
        CITY -->|"SELECT nodes, roads"| SESSION
        ORDERS -->|"INSERT / SELECT orders"| SESSION
    end

    subgraph Storage["PostgreSQL — daimi məlumatlar"]
        N[("nodes")]
        R[("roads")]
        O[("orders")]
    end

    U --> UI
    JS <-->|"HTTP / JSON — eyni origin"| HTTP
    HTTP -.->|"GET / və /static"| Browser
    SESSION <-->|"SQL / psycopg"| N
    SESSION <-->|"SQL / psycopg"| R
    SESSION <-->|"SQL / psycopg"| O
    MIG["Alembic migrations<br/>0001, 0002, 0003"] -->|"Sxem, demo xəritəsi"| Storage

    classDef user fill:#DCEBFA,stroke:#4178A5,color:#17324D
    classDef front fill:#E7F4EA,stroke:#469D75,color:#194B36
    classDef back fill:#E3F1F3,stroke:#238D86,color:#143F40
    classDef data fill:#FFF1DD,stroke:#BF812A,color:#593A15
    class U user
    class UI,CSS,JS front
    class HTTP,CITY,ORDERS,PLAN,SESSION back
    class N,R,O,MIG data
```

### Komponentlərin vəzifəsi

| Komponent | Fayl | Vəzifə |
|---|---|---|
| İstifadəçi interfeysi | `frontend/index.html`, `style.css` | Xəritə, sifariş formu, nəticə, tarixçə və istifadəçi hekayələri |
| Frontend məntiqi | `frontend/app.js` | API sorğuları, giriş yoxlaması, Canvas xəritəsi, animasiya və nəticələrin göstərilməsi |
| HTTP qatı | `app/main.py` | Endpoint-lər, Pydantic ilə 0–20 enerji yoxlaması, HTTP statusları, sorğu logları |
| Xəritə modulu | `app/city.py` | Məntəqə və istiqamətli yolları oxumaq, `MapData` qrafı yaratmaq |
| Sifariş modulu | `app/orders.py` | Məntəqələri yoxlamaq, planlayıcını çağırmaq, nəticəni saxlamaq və tarixçəni oxumaq |
| Planlama modulu | `app/planner.py` | `(node, energy)` vəziyyətləri üzrə BFS, doldurma və marşrutun bərpası |
| DB bağlantısı | `app/db.py` | `DATABASE_URL`, SQLAlchemy engine, sorğu üçün Session |
| Miqrasiyalar | `migrations/versions/` | Sxemin və demo məlumatlarının versiyalarla idarəsi |

## 3. Yeni sifarişin hesablanması — ardıcıllıq diaqramı

```mermaid
sequenceDiagram
    actor U as İstifadəçi
    participant F as Frontend
    participant A as FastAPI
    participant O as orders.py
    participant C as city.py
    participant P as planner.py
    participant D as PostgreSQL

    U->>F: A, B və 10 vahid enerji seçir
    F->>A: POST /orders {start, end, energy}
    A->>A: Pydantic ilə giriş sahələrini yoxla
    alt Yanlış giriş
        A-->>F: 422 Validation Error
        F-->>U: Xəta mesajını göstər
    else Düzgün format
        A->>O: create(db, start, end, energy)
        O->>C: network(db)
        C->>D: SELECT nodes və roads
        D-->>C: Məntəqələr və yollar
        C-->>O: MapData qrafı
        alt Naməlum məntəqə
            O-->>A: HTTPException 422
            A-->>F: Məntəqə xətası
            F-->>U: Xətanı göstər
        else Mövcud məntəqələr
            O->>P: plan(city, start, end, 10, 20)
            P->>P: Enerji vəziyyətləri üzrə BFS
            P-->>O: Marşrut və dayanacaqlar və ya boş nəticə
            O->>D: INSERT orders; commit
            D-->>O: Sifariş ID-si
            O-->>A: ID və saxlanmış nəticə
            A-->>F: 201 Created + JSON
            F-->>U: Marşrut, enerji, animasiya və tarixçə
        end
    end
```

Mümkün olmayan marşrut da sifariş kimi saxlanılır. `POST /orders/{order_id}/preview` əvvəlki sifarişin başlanğıc və ünvanını istifadə edir, yeni enerji ilə hesablayır, lakin yeni sifariş yaratmır və əvvəlki nəticəni dəyişmir.

## 4. Enerjiyə həssas BFS — alqoritm diaqramı

```mermaid
flowchart TD
    S(["Başla"]) --> INIT["İlk vəziyyəti yarat:<br/>(məntəqə, qalan enerji)<br/>Başlanğıc doldurma məntəqəsidirsə enerji 20"]
    INIT --> Q["Vəziyyəti növbəyə əlavə et"]
    Q --> EMPTY{"Növbə boşdur?"}
    EMPTY -->|Bəli| FAIL["Boş route, stops, charging_stops<br/>Mümkün marşrut yoxdur"]
    EMPTY -->|Xeyr| POP["Növbənin ilk vəziyyətini çıxar"]
    POP --> DEST{"Ünvana çatıb?"}
    DEST -->|Bəli| OK["Əvvəlki vəziyyətlərdən yolu bərpa et<br/>Gəliş və çıxış enerjisini qaytar"]
    DEST -->|Xeyr| MORE{"Yoxlanılmamış qonşu yol var?"}
    MORE -->|Xeyr| EMPTY
    MORE -->|Bəli| EDGE["Növbəti yolun enerji xərcini oxu"]
    EDGE --> EN{"Enerji yola çatır?"}
    EN -->|Xeyr| MORE
    EN -->|Bəli| LEFT["Gəliş enerjisi = qalan enerji − xərc"]
    LEFT --> CH{"Doldurma məntəqəsidir<br/>və son ünvan deyil?"}
    CH -->|Bəli| FULL["Çıxış enerjisi = 20"]
    CH -->|Xeyr| SAME["Çıxış enerjisi = gəliş enerjisi"]
    FULL --> SEEN{"Yeni vəziyyət artıq<br/>yoxlanılıb?"}
    SAME --> SEEN
    SEEN -->|Bəli| MORE
    SEEN -->|Xeyr| ADD["Əvvəlki vəziyyəti və gəliş enerjisini saxla;<br/>yeni vəziyyəti növbəyə əlavə et"]
    ADD --> MORE
    FAIL --> END(["Bitir"])
    OK --> END
```

BFS növbə (`deque`) ilə işləyir. Eyni məntəqədə fərqli qalan enerji fərqli vəziyyət sayılır. Robot ünvanı tapanda ən az yol hissəsi olan mümkün marşrut qaytarılır; bu, minimum ümumi enerji xərci zəmanəti deyil.

**Demo xəritəsi:** A → B birbaşa yolunun xərci 22, maksimum batareya 20-dir. İlkin enerji 10 olduqda A → D → B yolu seçilə bilər: D-yə 2 vahidlə çatır, 20 vahidə qədər doldurur və B-yə 2 vahidlə çatır.

## 5. Verilənlər bazasının ER diaqramı

```mermaid
erDiagram
    NODES {
        string name PK
        boolean charger
    }
    ROADS {
        string origin PK,FK
        string destination PK,FK
        integer cost
    }
    ORDERS {
        integer id PK
        string origin FK
        string destination FK
        integer energy
        text result
        boolean found
    }
    NODES ||--o{ ROADS : "başlanğıc"
    NODES ||--o{ ROADS : "son nöqtə"
    NODES ||--o{ ORDERS : "başlanğıc"
    NODES ||--o{ ORDERS : "ünvan"
```

- `nodes`: məntəqənin adı və doldurma imkanı.
- `roads`: istiqamətli yol; `(origin, destination)` mürəkkəb əsas açardır və `cost > 0`.
- `orders`: sifariş nömrəsi, başlanğıc, ünvan, enerji, JSON mətn şəklində saxlanmış nəticə və marşrutun tapılıb-tapılmadığı.

## 6. API xəritəsi

| Metod | Endpoint | Məqsəd |
|---|---|---|
| GET | `/` | Veb interfeys |
| GET | `/map` | Xəritənin məntəqələri və yolları |
| POST | `/orders` | Sifariş yaratmaq (201) |
| GET | `/orders` | Sifariş tarixçəsi |
| GET | `/orders/{order_id}` | Sifarişin saxlanmış nəticəsi (tapılmadıqda 404) |
| POST | `/orders/{order_id}/preview` | Alternativ başlanğıc enerjisi ilə hesablama |
| GET | `/health` | DB bağlantısını yoxlamaq (əlçatmazdırsa 503) |
| GET | `/docs` | FastAPI-nin avtomatik OpenAPI sənədləri |

## 7. Yerləşdirmə (deployment) və test

```mermaid
flowchart LR
    U["Brauzer"] -->|"HTTP :8000"| A["API konteyneri<br/>Uvicorn + FastAPI + frontend"]
    subgraph Compose["Docker Compose — runtime"]
        A -->|"DATABASE_URL / SQL"| DB[("PostgreSQL 18<br/>city_data volume")]
        M["Alembic upgrade head"] --> DB
        M -.->|"Miqrasiya bitdikdə"| A
    end
    subgraph Test["Ayrı test profili"]
        T["pytest: test_planner.py, test_api.py"]
        TD[("PostgreSQL postman_test")]
        T --> TD
    end
```

Docker Compose bazanın hazır olmasını gözləyir. API başlanarkən Alembic miqrasiyaları tətbiq edilir və sonra Uvicorn serveri işə düşür. Windows-da `robot.cmd` ayrıca lokal PostgreSQL bazası və Python mühiti hazırlayan PowerShell skriptini çağırır.

- **Unit testlər** (`tests/test_planner.py`): BFS-ni verilənlər bazasından asılı olmadan yoxlayır.
- **İnteqrasiya testləri** (`tests/test_api.py`): HTTP endpoint-lərini, validasiyanı və PostgreSQL-də saxlanmanı yoxlayır.

**Əlaqəli sənədlər:** [C4 kontekst və konteyner diaqramları](c4.md), [ADR-001](adr-001.md), [ADR-002](adr-002.md), [tələblər və qəbul meyarları](requirements.md).
