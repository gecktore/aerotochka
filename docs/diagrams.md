# UML-диаграммы лицензий «АэроТочка»

Диаграммы к разделу 5 ТЗ. Пояснение к ним — в [license.md](license.md).
Формат — Mermaid: GitHub и VS Code (расширение «Markdown Preview Mermaid Support») показывают их прямо в этом файле.

Диаграммы соответствуют коду:

| Что на диаграмме | Где в коде |
|---|---|
| Сущности и их методы | `app/domain/entities/` |
| Справочники | `app/domain/enums.py` |
| Сценарии выдачи, покупки, продления | `app/application/use_cases/licenses.py`, `drones.py` |
| Эндпоинты | `app/presentation/api/routers/` |
| Блокировка выдачи | `app/infrastructure/limiter.py`, `app/infrastructure/db/session.py` |

## 1. Диаграмма классов

Доменные сущности, справочники и связи. Поля — как в таблицах ER-схемы, методы — бизнес-правила, которые сущность проверяет сама.

```mermaid
classDiagram
    direction LR

    class Customer {
        +id: UUID
        +full_name: str
        +phone: str
        +email: Optional~str~
        +birth_date: date
        +created_at: datetime
        +create(full_name, phone, birth_date, now, email)$ Customer
        +age_on(day: date) int
        +is_adult_on(day: date) bool
        +ensure_adult_on(day: date) None
        +change_birth_date(new_birth_date: date, licenses) None
    }

    class License {
        +id: UUID
        +key: str
        +customer_id: UUID
        +rank: FlightRank
        +status: LicenseStatus
        +issued_at: datetime
        +valid_until: date
        +revoke_reason: Optional~str~
        +issue(customer_id, rank, key, issued_at)$ License
        +is_past_due(today: date) bool
        +effective_status(today: date) LicenseStatus
        +is_active(today: date) bool
        +suspend(today: date) None
        +resume(today: date) None
        +revoke(reason: str, today: date) None
        +renew(today: date) None
    }

    class Drone {
        +id: UUID
        +sku: str
        +name: str
        +manufacturer: str
        +purpose: DronePurpose
        +rank: FlightRank
        +weight_g: int
        +max_flight_time_min: int
        +max_range_m: int
        +has_camera: bool
        +price: int
        +status: DroneStatus
        +customer_id: Optional~UUID~
        +sold_at: Optional~datetime~
        +sold_price: Optional~int~
        +sold_license_id: Optional~UUID~
        +created_at: datetime
        +updated_at: datetime
        +create(sku, name, ..., price, now, has_camera)$ Drone
        +update(changes: dict, now: datetime) bool
        +sell(customer_id: UUID, last_license: Optional~License~, now: datetime) None
    }

    class FlightRank {
        <<enumeration>>
        ROOKIE = 1
        PILOT = 2
        PRO = 3
        ACE = 4
        +level: int
        +covers(required: FlightRank) bool
    }

    class LicenseStatus {
        <<enumeration>>
        active
        suspended
        revoked
        expired
    }

    class DroneStatus {
        <<enumeration>>
        in_stock
        sold
        withdrawn
    }

    class DronePurpose {
        <<enumeration>>
        toy
        camera
        fpv
        agro
        cargo
        inspection
    }

    Customer "1" --> "0..*" License : владеет
    Customer "0..1" --> "0..*" Drone : купил
    License "0..1" --> "0..*" Drone : по ней куплен (sold_license_id)

    License ..> FlightRank
    License ..> LicenseStatus
    Drone ..> FlightRank
    Drone ..> DroneStatus
    Drone ..> DronePurpose

    note for Customer "rank не хранится: current_rank(licenses, today)\nвозвращает ранг действующей лицензии или None"
    note for License "status в базе может быть active после valid_until.\nАктуальный статус даёт effective_status(today)"
```

Где живут правила, которым мало одной сущности (лимит в день, возраст, «одна действующая лицензия»):

```mermaid
classDiagram
    direction LR

    class LicenseUseCases {
        -uow: UnitOfWork
        -clock: Clock
        -daily_limit: int
        +issue(customer_id, rank) LicenseView
        +renew(license_id) LicenseView
        +suspend(license_id) LicenseView
        +resume(license_id) LicenseView
        +revoke(license_id, reason) LicenseView
        +get(license_id) LicenseView
        +list(filters, limit, offset) Page
    }

    class UnitOfWork {
        <<interface>>
        +customers: CustomerRepository
        +licenses: LicenseRepository
        +drones: DroneRepository
        +issuance_lock: IssuanceLimiter
        +commit() None
        +rollback() None
    }

    class LicenseRepository {
        <<interface>>
        +get(license_id) Optional~License~
        +add(license) None
        +save(license) None
        +list_by_customer(customer_id) list~License~
        +last_for_customer(customer_id) Optional~License~
        +count_issued_between(start, end) int
    }

    class IssuanceLimiter {
        <<interface>>
        +acquire() None
    }

    class Clock {
        <<interface>>
        +now() datetime
        +today() date
    }

    class DatabaseIssuanceLimiter {
        +acquire() None
    }

    class MoscowClock {
        +now() datetime
        +today() date
    }

    LicenseUseCases --> UnitOfWork
    LicenseUseCases --> Clock
    UnitOfWork --> LicenseRepository
    UnitOfWork --> IssuanceLimiter
    DatabaseIssuanceLimiter ..|> IssuanceLimiter
    MoscowClock ..|> Clock
```

## 2. Диаграмма состояний лицензии

`expired` в базе не записывается: это вычисляемое состояние (`effective_status`), в которое лицензия переходит сама со дня после `valid_until` по Москве.

```mermaid
stateDiagram-v2
    direction LR

    [*] --> active : POST /licenses<br/>выдача (все проверки пройдены)

    active --> suspended : POST /suspend
    suspended --> active : POST /resume<br/>если срок не прошёл

    active --> revoked : POST /revoke с причиной<br/>или выдача лицензии выше рангом<br/>(причина «заменена новой лицензией»)
    suspended --> revoked : POST /revoke с причиной

    active --> expired : наступил день после valid_until<br/>(само, без запроса)
    suspended --> expired : наступил день после valid_until<br/>(само, без запроса)

    active --> active : POST /renew<br/>за 30 дней до конца или меньше<br/>valid_until = valid_until + 1 год
    expired --> active : POST /renew<br/>не позже 30 дней после истечения<br/>valid_until = сегодня + 1 год

    revoked --> [*]
    expired --> [*] : прошло больше 30 дней<br/>(нужна новая лицензия)

    note right of expired
        Продлить можно только ту истёкшую лицензию,
        которая в базе active. Истёкшая во время
        приостановки (в базе suspended) не продлевается.
    end note

    note left of revoked
        Конечное состояние: suspend, resume,
        revoke и renew дают INVALID_LICENSE_TRANSITION.
    end note
```

Недопустимые переходы (`409 INVALID_LICENSE_TRANSITION`):

| Из | suspend | resume | revoke | renew |
|---|---|---|---|---|
| active | ✅ | ❌ | ✅ | ✅ в окне 30 дней, иначе `RENEWAL_TOO_EARLY` |
| suspended | ❌ | ✅ | ✅ | ❌ |
| revoked | ❌ | ❌ | ❌ | ❌ |
| expired (из active) | ❌ | ❌ | ❌ | ✅ 30 дней после истечения, потом `RENEWAL_PERIOD_EXPIRED` |
| expired (из suspended) | ❌ | ❌ | ❌ | ❌ |

## 3. Диаграммы последовательности

Участники — как требует ТЗ: клиент, эндпоинт (`routers/`), наша логика (use case + доменные сущности), база данных. Ошибка из логики — это доменное исключение: транзакция откатывается, а обработчик в `presentation/api/errors.py` превращает его в 404 или 409.

### 3.1. Выдача лицензии (включая исчерпанный дневной лимит)

```mermaid
sequenceDiagram
    autonumber
    participant C as Клиент
    participant E as Эндпоинт<br/>POST /api/v1/licenses
    participant L as Логика<br/>LicenseUseCases + License, Customer
    participant DB as База данных

    C->>E: POST /licenses {customer_id, rank}
    E->>E: Pydantic-валидация
    alt тело некорректно
        E-->>C: 422
    end
    E->>L: issue(customer_id, rank)

    L->>DB: BEGIN IMMEDIATE (uow.issuance_lock.acquire)
    Note over L,DB: Блокировка записи на всю базу.<br/>Параллельная выдача ждёт здесь до COMMIT/ROLLBACK этой транзакции

    L->>DB: SELECT customer WHERE id = customer_id
    DB-->>L: покупатель или пусто
    alt покупателя нет
        L->>DB: ROLLBACK
        L-->>E: CustomerNotFound
        E-->>C: 404 CUSTOMER_NOT_FOUND
    end

    L->>L: now = Clock.now() по Москве, today = now.date()
    L->>DB: SELECT count(*) FROM license<br/>WHERE issued_at в [today 00:00, завтра 00:00) МСК
    DB-->>L: issued_today
    alt issued_today >= 3 (лимит исчерпан)
        L->>DB: ROLLBACK (блокировка снята)
        L-->>E: DailyLimitReached
        E-->>C: 409 DAILY_LIMIT_REACHED
    end

    L->>L: customer.ensure_adult_on(today)
    alt меньше 18 лет
        L->>DB: ROLLBACK
        L-->>E: CustomerUnderage
        E-->>C: 409 CUSTOMER_UNDERAGE
    end

    L->>DB: SELECT license WHERE customer_id = ...
    DB-->>L: лицензии покупателя
    L->>L: active = лицензии, где is_active(today)
    alt есть действующая того же или более высокого ранга
        L->>DB: ROLLBACK
        L-->>E: ActiveLicenseExists
        E-->>C: 409 ACTIVE_LICENSE_EXISTS
    end

    opt есть действующая ниже рангом (повышение)
        L->>L: old.revoke("заменена новой лицензией", today)
        L->>DB: UPDATE license SET status = revoked, revoke_reason = ...
    end

    L->>L: key = generate_license_key()<br/>License.issue(customer_id, rank, key, now)
    L->>DB: INSERT license (status = active, valid_until = today + 1 год)
    L->>DB: COMMIT (блокировка снята)
    L-->>E: LicenseView
    E-->>C: 201 License
```

### 3.2. Покупка дрона с проверкой лицензии

```mermaid
sequenceDiagram
    autonumber
    participant C as Клиент
    participant E as Эндпоинт<br/>POST /api/v1/drones/{id}/purchase
    participant L as Логика<br/>DroneUseCases + Drone, License
    participant DB as База данных

    C->>E: POST /drones/{drone_id}/purchase {customer_id}
    E->>E: Pydantic-валидация (UUID)
    E->>L: purchase(drone_id, customer_id)

    L->>DB: BEGIN IMMEDIATE + SELECT drone WHERE id = drone_id
    alt дрона нет
        L-->>E: DroneNotFound
        E-->>C: 404 DRONE_NOT_FOUND
    end
    L->>DB: SELECT customer WHERE id = customer_id
    alt покупателя нет
        L-->>E: CustomerNotFound
        E-->>C: 404 CUSTOMER_NOT_FOUND
    end

    L->>DB: SELECT license WHERE customer_id = ...<br/>ORDER BY issued_at DESC LIMIT 1
    DB-->>L: последняя лицензия или пусто

    L->>L: drone.sell(customer_id, last_license, now)
    Note over L: Проверки внутри Drone.sell строго по порядку,<br/>статус лицензии — effective_status(today)

    alt дрон не in_stock
        L-->>E: DroneNotAvailable
        E-->>C: 409 DRONE_NOT_AVAILABLE
    else лицензий нет или последняя revoked
        L-->>E: NoLicense
        E-->>C: 409 NO_LICENSE
    else последняя suspended
        L-->>E: LicenseSuspended
        E-->>C: 409 LICENSE_SUSPENDED
    else последняя expired
        L-->>E: LicenseExpired
        E-->>C: 409 LICENSE_EXPIRED
    else ранг лицензии ниже ранга дрона
        L-->>E: LicenseRankTooLow
        E-->>C: 409 LICENSE_RANK_TOO_LOW<br/>«Для дрона ранга PRO нужна лицензия ранга PRO или выше, у покупателя — PILOT»
    else все проверки пройдены
        L->>L: status = sold, customer_id, sold_at = now,<br/>sold_price = price, sold_license_id = license.id
        L->>DB: UPDATE drone
        L->>DB: COMMIT
        L-->>E: DroneView
        E-->>C: 200 Drone (status = sold)
    end
    Note over L,DB: При любой ошибке транзакция откатывается (ROLLBACK), дрон не меняется
```

### 3.3. Продление лицензии

```mermaid
sequenceDiagram
    autonumber
    participant C as Клиент
    participant E as Эндпоинт<br/>POST /api/v1/licenses/{id}/renew
    participant L as Логика<br/>LicenseUseCases + License
    participant DB as База данных

    C->>E: POST /licenses/{license_id}/renew (без тела)
    E->>L: renew(license_id)

    L->>DB: BEGIN IMMEDIATE + SELECT license WHERE id = license_id
    alt лицензии нет
        L-->>E: LicenseNotFound
        E-->>C: 404 LICENSE_NOT_FOUND
    end

    L->>L: today = Clock.today() по Москве
    L->>DB: SELECT license WHERE customer_id = ...
    DB-->>L: все лицензии покупателя
    L->>L: others_active = действующие, кроме этой

    L->>L: license.renew(today)
    alt в базе suspended или revoked
        L-->>E: InvalidLicenseTransition
        E-->>C: 409 INVALID_LICENSE_TRANSITION
    else действует и до valid_until больше 30 дней
        L-->>E: RenewalTooEarly
        E-->>C: 409 RENEWAL_TOO_EARLY
    else истекла больше 30 дней назад
        L-->>E: RenewalPeriodExpired
        E-->>C: 409 RENEWAL_PERIOD_EXPIRED
    else действует, до конца 30 дней или меньше
        L->>L: valid_until = valid_until + 1 год
    else истекла не больше 30 дней назад
        L->>L: valid_until = today + 1 год
    end

    alt others_active не пуст
        L->>DB: ROLLBACK
        L-->>E: ActiveLicenseExists
        E-->>C: 409 ACTIVE_LICENSE_EXISTS
    end

    Note over L,DB: Дневной лимит не проверяется и не расходуется:<br/>продление — не выдача новой лицензии
    L->>DB: UPDATE license SET valid_until = ...
    L->>DB: COMMIT
    L-->>E: LicenseView
    E-->>C: 200 License (status = active, тот же key)
```
