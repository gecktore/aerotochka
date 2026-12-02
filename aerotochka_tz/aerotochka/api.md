# API «АэроТочка»: контракты

Контракты всех эндпоинтов. Реализация должна им соответствовать: пути, методы, тела запросов, коды ответов и коды ошибок. Swagger (`/docs`), который генерирует FastAPI, должен показывать то же самое.

## Общие соглашения

- Базовый путь: `/api/v1`. Все пути ниже указаны относительно него.
- Формат: JSON, кодировка UTF-8. Имена полей — `snake_case`.
- Идентификаторы — UUID4 строкой: `"3f2a9c1e-7b4d-4e0a-9f1c-2b3d4e5f6a7b"`. Их генерирует сервер, клиент `id` не передаёт.
- Деньги — целое число копеек: `1499000` = 14 990,00 ₽.
- Дата — `"2026-11-01"`, дата и время — ISO 8601 с часовым поясом: `"2026-11-01T19:40:05+03:00"`.
- Перечисления (enum) передаются строкой: `"rank": "PRO"`, `"purpose": "fpv"`.
- Поля, которых нет в описании запроса, сервер не принимает (422). Поля «только для чтения» (`id`, `customer_id` и `sold_*` у дрона, `rank` у покупателя, `key` лицензии, `created_at` и т. п.) клиент передать не может.

### Коды ответов

| Код | Когда |
|---|---|
| `200 OK` | успешное чтение, изменение или действие, в теле — объект |
| `201 Created` | объект создан, в теле — созданный объект |
| `204 No Content` | объект удалён, тела нет |
| `404 Not Found` | объекта с таким `id` нет — и в пути, и в теле запроса (например, `drone_id` у запчасти) |
| `409 Conflict` | запрос корректный, но нарушает бизнес-правило или уникальность |
| `422 Unprocessable Entity` | запрос не прошёл валидацию: не тот тип, нет обязательного поля, число ≤ 0, неверный формат телефона |

### Формат ошибок

Ошибки `404` и `409` — в одном формате: машинный код и понятное человеку сообщение.

```json
{
  "detail": {
    "code": "LICENSE_RANK_TOO_LOW",
    "message": "Для дрона ранга PRO нужна лицензия ранга PRO или выше, у покупателя — PILOT"
  }
}
```

В FastAPI это `HTTPException(status_code=409, detail={"code": ..., "message": ...})`. Ошибки `422` остаются в стандартном формате FastAPI.

### Список с пагинацией

Все эндпоинты-списки (`GET` коллекции) принимают `limit` и `offset` и отвечают так:

```json
{
  "items": [ ... ],
  "total": 57,
  "limit": 20,
  "offset": 40
}
```

| Параметр | Тип | По умолчанию | Правила |
|---|---|---|---|
| `limit` | int | 20 | от 1 до 100 |
| `offset` | int | 0 | ≥ 0 |

`total` — сколько всего объектов подходит под фильтры, без учёта `limit` и `offset`. Сортировка по умолчанию — `created_at` по убыванию (новые сверху), у лицензий — `issued_at` по убыванию.

### Коды ошибок

| Код | HTTP | Когда |
|---|---|---|
| `DRONE_NOT_FOUND` | 404 | нет дрона |
| `PART_NOT_FOUND` | 404 | нет запчасти |
| `CUSTOMER_NOT_FOUND` | 404 | нет покупателя |
| `LICENSE_NOT_FOUND` | 404 | нет лицензии |
| `SKU_ALREADY_EXISTS` | 409 | дрон с таким `sku` уже есть |
| `PHONE_ALREADY_EXISTS` | 409 | покупатель с таким телефоном уже есть |
| `DRONE_NOT_AVAILABLE` | 409 | дрон не в статусе `in_stock` |
| `DRONE_SOLD` | 409 | попытка изменить проданный дрон |
| `INVALID_DRONE_STATUS` | 409 | недопустимая смена статуса дрона |
| `NO_LICENSE` | 409 | у покупателя нет лицензий или последняя отозвана |
| `LICENSE_SUSPENDED` | 409 | последняя лицензия покупателя приостановлена |
| `LICENSE_EXPIRED` | 409 | последняя лицензия покупателя истекла |
| `LICENSE_RANK_TOO_LOW` | 409 | ранг лицензии ниже ранга дрона |
| `PART_PURPOSE_MISMATCH` | 409 | тип запчасти не совпадает с типом дрона |
| `PART_ALREADY_ATTACHED` | 409 | запчасть уже привязана к другому дрону |
| `DAILY_LIMIT_REACHED` | 409 | за сегодня уже выдано 3 лицензии |
| `CUSTOMER_UNDERAGE` | 409 | покупателю нет 18 лет на дату выдачи лицензии — при выдаче или при исправлении `birth_date` |
| `ACTIVE_LICENSE_EXISTS` | 409 | у покупателя уже есть действующая лицензия того же или более высокого ранга |
| `INVALID_LICENSE_TRANSITION` | 409 | из текущего статуса лицензии этот переход невозможен |

## Объекты в ответах

### Drone

```json
{
  "id": "3f2a9c1e-7b4d-4e0a-9f1c-2b3d4e5f6a7b",
  "sku": "DJI-MINI4-0001",
  "name": "DJI Mini 4 Pro",
  "manufacturer": "DJI",
  "purpose": "camera",
  "rank": "PILOT",
  "weight_g": 249,
  "max_flight_time_min": 34,
  "max_range_m": 20000,
  "has_camera": true,
  "price": 8999000,
  "status": "in_stock",
  "customer_id": null,
  "sold_at": null,
  "sold_price": null,
  "sold_license_id": null,
  "created_at": "2026-11-01T19:40:05+03:00",
  "updated_at": "2026-11-01T19:40:05+03:00"
}
```

У дрона в статусе `sold` поля `customer_id`, `sold_at`, `sold_price`, `sold_license_id` всегда заполнены, в остальных статусах — всегда `null`. `sold_price` — цена на момент покупки, после изменения `price` она не меняется.

### Part

```json
{
  "id": "9b1d2c3e-4f5a-4b6c-8d7e-0f1a2b3c4d5e",
  "name": "Пропеллеры 6030, комплект 4 шт.",
  "purpose": "fpv",
  "price": 59000,
  "drone_id": null
}
```

### Customer

```json
{
  "id": "c1d2e3f4-a5b6-4c7d-8e9f-0a1b2c3d4e5f",
  "full_name": "Иванов Иван Иванович",
  "phone": "+79161234567",
  "email": "ivanov@example.com",
  "birth_date": "1995-04-12",
  "rank": "PRO",
  "created_at": "2026-11-01T19:40:05+03:00"
}
```

`rank` — вычисляемое поле: ранг действующей лицензии покупателя (`active` и не истекла), иначе `null`. В таблице покупателей его нет, сервер считает его при каждом ответе.

### License

```json
{
  "id": "5e6f7a8b-9c0d-4e1f-a2b3-c4d5e6f7a8b9",
  "key": "drl_3f2a9c1e7b4d4e0a9f1c2b3d4e5f6a7b",
  "customer_id": "c1d2e3f4-a5b6-4c7d-8e9f-0a1b2c3d4e5f",
  "rank": "PRO",
  "status": "active",
  "issued_at": "2026-11-01T19:40:05+03:00",
  "valid_until": "2027-11-01",
  "revoke_reason": null
}
```

`status` в ответе всегда актуальный: если срок действия прошёл, лицензия отдаётся как `expired`, даже если в базе ещё записано `active`. Как этого добиться — ваше решение (раздел 5 ТЗ).

---

## Дроны

### `POST /drones` — добавить дрон

Тело запроса — все поля дрона, кроме `id`, `status`, `customer_id`, `created_at`, `updated_at`. `has_camera` можно не передавать (по умолчанию `false`).

```json
{
  "sku": "DJI-MINI4-0001",
  "name": "DJI Mini 4 Pro",
  "manufacturer": "DJI",
  "purpose": "camera",
  "rank": "PILOT",
  "weight_g": 249,
  "max_flight_time_min": 34,
  "max_range_m": 20000,
  "has_camera": true,
  "price": 8999000
}
```

- `201` — `Drone`, статус `in_stock`, `customer_id: null`.
- `409 SKU_ALREADY_EXISTS`.
- `422` — ошибка валидации.

### `GET /drones` — список дронов

Фильтры (все необязательные, комбинируются через «И»):

| Параметр | Тип | Что отбирает |
|---|---|---|
| `purpose` | `DronePurpose` | назначение |
| `rank` | `FlightRank` | ровно этот ранг |
| `max_rank` | `FlightRank` | ранг не выше указанного — «что можно купить с такой лицензией» |
| `status` | `DroneStatus` | статус |
| `manufacturer` | str | производитель, точное совпадение без учёта регистра |
| `has_camera` | bool | наличие камеры |
| `min_price`, `max_price` | int | цена в копейках, границы включительно |
| `customer_id` | UUID | дроны этого владельца |
| `limit`, `offset` | int | пагинация |

Пример: `GET /drones?purpose=fpv&max_rank=PRO&status=in_stock&max_price=5000000&limit=10`

- `200` — список `Drone` в формате пагинации.
- `422` — неверное значение фильтра (например, `min_price` больше `max_price`).

### `GET /drones/{drone_id}` — один дрон

- `200` — `Drone`.
- `404 DRONE_NOT_FOUND`.

### `PATCH /drones/{drone_id}` — изменить дрон

Передаются только меняемые поля. Можно менять: `sku`, `name`, `manufacturer`, `purpose`, `rank`, `weight_g`, `max_flight_time_min`, `max_range_m`, `has_camera`, `price`, `status`.

```json
{ "price": 7999000, "purpose": "inspection" }
```

Правила:

- `status` можно менять только между `in_stock` и `withdrawn`. Перевести в `sold` или из `sold` нельзя — продажа идёт только через покупку.
- Проданный дрон (`sold`) не меняется совсем.
- При смене `purpose` запчасти, тип которых больше не совпадает, отвязываются (`drone_id` становится `null`).

Ответы:

- `200` — обновлённый `Drone`.
- `404 DRONE_NOT_FOUND`.
- `409 DRONE_SOLD` — дрон уже продан.
- `409 INVALID_DRONE_STATUS` — попытка поставить или снять `sold`.
- `409 SKU_ALREADY_EXISTS`.
- `422` — ошибка валидации.

### `GET /drones/{drone_id}/parts` — запчасти дрона

- `200` — список `Part` в формате пагинации.
- `404 DRONE_NOT_FOUND`.

### `POST /drones/{drone_id}/purchase` — купить дрон

Бизнес-операция, а не простое изменение полей, поэтому отдельный эндпоинт-действие.

```json
{ "customer_id": "c1d2e3f4-a5b6-4c7d-8e9f-0a1b2c3d4e5f" }
```

- `200` — `Drone` со статусом `sold`, заполненными `customer_id`, `sold_at`, `sold_price` (текущая `price`) и `sold_license_id`.
- `404 DRONE_NOT_FOUND`, `404 CUSTOMER_NOT_FOUND`.
- `409 DRONE_NOT_AVAILABLE` — дрон не в `in_stock`.
- `409 NO_LICENSE` — лицензий нет или последняя отозвана.
- `409 LICENSE_SUSPENDED` — последняя лицензия приостановлена.
- `409 LICENSE_EXPIRED` — последняя лицензия истекла.
- `409 LICENSE_RANK_TOO_LOW` — лицензия действует, но её ранг ниже ранга дрона.

Причина отказа определяется по последней выданной лицензии покупателя.

Порядок проверок вы описываете в диаграмме последовательности (раздел 5 ТЗ).

---

## Запчасти

### `POST /parts` — добавить запчасть

```json
{
  "name": "Пропеллеры 6030, комплект 4 шт.",
  "purpose": "fpv",
  "price": 59000,
  "drone_id": null
}
```

`drone_id` необязательный: запчасть можно сразу привязать к дрону.

- `201` — `Part`.
- `404 DRONE_NOT_FOUND` — указан несуществующий `drone_id`.
- `409 PART_PURPOSE_MISMATCH` — тип запчасти не совпадает с типом дрона.
- `422` — ошибка валидации.

### `GET /parts` — список запчастей

| Параметр | Тип | Что отбирает |
|---|---|---|
| `purpose` | `DronePurpose` | тип запчасти |
| `attached` | bool | `true` — привязанные к дрону, `false` — свободные |
| `limit`, `offset` | int | пагинация |

- `200` — список `Part` в формате пагинации.

### `GET /parts/{part_id}` — одна запчасть

- `200` — `Part`.
- `404 PART_NOT_FOUND`.

### `PATCH /parts/{part_id}` — изменить, привязать или отвязать

Можно менять `name`, `purpose`, `price`, `drone_id`.

- Привязать: `{ "drone_id": "<id дрона>" }`.
- Отвязать: `{ "drone_id": null }`.
- Перенести на другой дрон нельзя одним запросом: сначала отвязать, потом привязать.
- При смене `purpose` у привязанной запчасти новый тип тоже должен совпадать с типом дрона.

Ответы:

- `200` — обновлённая `Part`.
- `404 PART_NOT_FOUND`, `404 DRONE_NOT_FOUND`.
- `409 PART_PURPOSE_MISMATCH`.
- `409 PART_ALREADY_ATTACHED` — запчасть уже привязана к другому дрону.
- `422` — ошибка валидации.

### `DELETE /parts/{part_id}` — удалить запчасть

- `204`.
- `404 PART_NOT_FOUND`.

---

## Покупатели

### `POST /customers` — добавить покупателя

```json
{
  "full_name": "Иванов Иван Иванович",
  "phone": "+79161234567",
  "email": "ivanov@example.com",
  "birth_date": "1995-04-12"
}
```

`phone` принимается только в формате `+7XXXXXXXXXX` (ровно 10 цифр после `+7`). `email` необязательный. `birth_date` не может быть в будущем.

- `201` — `Customer`.
- `409 PHONE_ALREADY_EXISTS`.
- `422` — ошибка валидации.

### `GET /customers` — список покупателей

| Параметр | Тип | Что отбирает |
|---|---|---|
| `phone` | str | точный телефон — так продавец находит покупателя |
| `limit`, `offset` | int | пагинация |

- `200` — список `Customer` в формате пагинации. Если по телефону никого нет — `items` пустой, это не ошибка.

### `GET /customers/{customer_id}` — один покупатель

- `200` — `Customer`.
- `404 CUSTOMER_NOT_FOUND`.

### `PATCH /customers/{customer_id}` — изменить покупателя

Можно менять `full_name`, `phone`, `email`, `birth_date`.

Новая `birth_date` должна оставлять покупателю не меньше 18 лет на дату выдачи каждой его лицензии.

- `200` — обновлённый `Customer`.
- `404 CUSTOMER_NOT_FOUND`.
- `409 PHONE_ALREADY_EXISTS`.
- `409 CUSTOMER_UNDERAGE` — с новой датой рождения какая-то лицензия оказалась бы выдана несовершеннолетнему.
- `422` — ошибка валидации.

### `GET /customers/{customer_id}/licenses` — лицензии покупателя

Все лицензии, включая отозванные и истёкшие.

- `200` — список `License` в формате пагинации.
- `404 CUSTOMER_NOT_FOUND`.

Купленные дроны покупателя — через `GET /drones?customer_id=...`.

---

## Лицензии

Как устроены выдача и проверки внутри — вы проектируете сами (раздел 5 ТЗ). Здесь — только внешний контракт.

**Продления лицензии в этом файле нет намеренно.** Эндпоинт продления вы проектируете целиком: путь, тело, ответы, ошибки и правила. Его контракт описываете в `docs/license.md` в том же формате, что и здесь.

**Истечение.** `valid_until` — последний день действия. Со следующего дня по московскому времени лицензия отдаётся со статусом `expired` и не считается действующей.

### `POST /licenses` — выдать лицензию

```json
{
  "customer_id": "c1d2e3f4-a5b6-4c7d-8e9f-0a1b2c3d4e5f",
  "rank": "PRO"
}
```

`key`, `status`, `issued_at`, `valid_until` проставляет сервер.

Если у покупателя уже есть действующая лицензия ниже запрошенного ранга, это повышение: старая лицензия отзывается с причиной «заменена новой лицензией», выдаётся новая.

- `201` — новая `License` со статусом `active`.
- `404 CUSTOMER_NOT_FOUND`.
- `409 DAILY_LIMIT_REACHED` — за сегодняшний день (по Москве) уже выдано 3 лицензии.
- `409 CUSTOMER_UNDERAGE` — покупателю нет 18 лет на дату выдачи.
- `409 ACTIVE_LICENSE_EXISTS` — уже есть действующая лицензия того же или более высокого ранга.
- `422` — ошибка валидации.

### `GET /licenses` — список лицензий

| Параметр | Тип | Что отбирает |
|---|---|---|
| `customer_id` | UUID | лицензии покупателя |
| `status` | `LicenseStatus` | статус (с учётом истечения) |
| `key` | str | точный ключ — проверка лицензии по ключу |
| `limit`, `offset` | int | пагинация |

- `200` — список `License` в формате пагинации.

### `GET /licenses/{license_id}` — одна лицензия

- `200` — `License`.
- `404 LICENSE_NOT_FOUND`.

### `POST /licenses/{license_id}/suspend` — приостановить

Тела нет.

- `200` — `License` со статусом `suspended`.
- `404 LICENSE_NOT_FOUND`.
- `409 INVALID_LICENSE_TRANSITION` — лицензия не в `active`.

### `POST /licenses/{license_id}/resume` — возобновить

Тела нет.

- `200` — `License` со статусом `active`.
- `404 LICENSE_NOT_FOUND`.
- `409 INVALID_LICENSE_TRANSITION` — лицензия не в `suspended` или уже истекла.

### `POST /licenses/{license_id}/revoke` — отозвать

```json
{ "reason": "Нарушение правил полётов" }
```

`reason` обязательный, непустой.

- `200` — `License` со статусом `revoked` и заполненным `revoke_reason`.
- `404 LICENSE_NOT_FOUND`.
- `409 INVALID_LICENSE_TRANSITION` — лицензия уже `revoked` или `expired`.
- `422` — нет причины.

---

## Сводная таблица

| Метод | Путь | Что делает | Успех |
|---|---|---|---|
| POST | `/drones` | добавить дрон | 201 |
| GET | `/drones` | список с фильтрами | 200 |
| GET | `/drones/{drone_id}` | один дрон | 200 |
| PATCH | `/drones/{drone_id}` | изменить дрон | 200 |
| GET | `/drones/{drone_id}/parts` | запчасти дрона | 200 |
| POST | `/drones/{drone_id}/purchase` | купить дрон | 200 |
| POST | `/parts` | добавить запчасть | 201 |
| GET | `/parts` | список запчастей | 200 |
| GET | `/parts/{part_id}` | одна запчасть | 200 |
| PATCH | `/parts/{part_id}` | изменить, привязать, отвязать | 200 |
| DELETE | `/parts/{part_id}` | удалить запчасть | 204 |
| POST | `/customers` | добавить покупателя | 201 |
| GET | `/customers` | список, поиск по телефону | 200 |
| GET | `/customers/{customer_id}` | один покупатель | 200 |
| PATCH | `/customers/{customer_id}` | изменить покупателя | 200 |
| GET | `/customers/{customer_id}/licenses` | лицензии покупателя | 200 |
| POST | `/licenses` | выдать (или повысить) лицензию | 201 |
| GET | `/licenses` | список, поиск по ключу | 200 |
| GET | `/licenses/{license_id}` | одна лицензия | 200 |
| POST | `/licenses/{license_id}/suspend` | приостановить | 200 |
| POST | `/licenses/{license_id}/resume` | возобновить | 200 |
| POST | `/licenses/{license_id}/revoke` | отозвать | 200 |
