# DA_Magerchuk

Работа по курсу Аналитики данных. Стек: PostgreSQL, Redash, генератор тестовых заказов.

---

## 1. Структура базы данных

PostgreSQL поднимается с **двумя базами**:

| База | Назначение |
|------|------------|
| **analytics_db** | Схема магазина: заказы, товары, клиенты, отзывы. Создаётся как `POSTGRES_DB`, заполняется генератором. |
| **redash** | Метаданные Redash: пользователи, запросы, дашборды. Создаётся скриптом `00-create-redash.sql`. |

### 1.1. Схема магазина (БД `analytics_db`)

image.png
#### Справочники (словари)

| Таблица | Поля | Описание |
|--------|------|----------|
| **cities** | `id` (PK) | Города доставки |
| **category** | `id` (PK) | Категории товаров (Электроника, Одежда, Дом, Спорт) |
| **brand** | `id` (PK) | Бренды (Samsung, Apple, Nike, IKEA, Xiaomi) |
| **manufacturer_country** | `id` (PK) | Страны производства (Китай, Россия, Вьетнам, США) |

#### Сущности

| Таблица | Ключевые поля | Описание |
|--------|----------------|----------|
| **clients** | `id`, `name`, `city` → cities | Покупатели |
| **PVZ** | `id`, `city` → cities, `street` | Пункты выдачи заказов |
| **article** | `id`, `name`, `cost`, `category`, `brand`, `manufacturing_country`, `specs` | Товары (артикулы) |
| **orders** | `id`, `clientID` → clients, `PVZID` → PVZ, `date` | Заказы |
| **order_items** | `id`, `orderID` → orders, `articleID` → article, `quantity`, `unit_price` | Позиции заказа (связь M:N заказ–товар) |
| **review** | `id`, `clientID` → clients, `articleID` → article, `rating`, `review_text` | Отзывы покупателей на товары |

### 1.2. Логика взаимодействия таблиц

```
                    ┌─────────────┐
                    │   cities    │
                    └──────┬─────┘
              ┌────────────┼────────────┐
              ▼            ▼            │
       ┌──────────┐  ┌──────────┐       │
       │ clients  │  │   PVZ    │       │
       └────┬─────┘  └────┬─────┘       │
            │             │             │
            │      ┌──────┴──────┐       │
            │      │   orders    │       │
            └──────┼──────┬─────┘       │
                   │      │             │
                   ▼      ▼             │
            ┌──────────────┐            │
            │ order_items  │            │
            └──────┬───────┘            │
                   │                    │
    ┌──────────────┼──────────────┐    │
    ▼              ▼              ▼    │
┌─────────┐  ┌──────────┐   ┌─────────────────────┐
│  brand  │  │ category │   │ manufacturer_country│
└────┬────┘  └────┬─────┘   └──────────┬──────────┘
     └─────────────┼──────────────┘
                   ▼
            ┌──────────┐
            │ article  │◄─────────── clients ──► review
            └──────────┘
```

- **Клиент** привязан к **городу**; **ПВЗ** — к городу и улице.
- **Заказ**: один **клиент**, один **ПВЗ**, дата/время. В одном заказе — несколько **order_items** (от 1 до 3 в генераторе).
- **order_items**: связь заказа и товара, количество и цена на момент заказа.
- **article**: привязан к **категории**, **бренду**, **стране производства**.
- **review**: клиент оставляет отзыв на **article**; в генераторе — только на купленный товар, с вероятностью 30%.

Целостность обеспечивается внешними ключами (FK). Инициализация: `db/00-create-redash.sql`, `db/10-init.sql`.

---

## 2. Образы Docker

### 2.1. Готовые образы

| Образ | Версия | Сервис | Назначение |
|-------|--------|--------|------------|
| **postgres** | 16 | db | PostgreSQL: БД `analytics_db` (схема магазина) и `redash`. При первом старте выполняет скрипты из `./db` в алфавитном порядке. |
| **redis** | 7-alpine | redis | Брокер для Celery (очереди Redash: запросы, отложенные задачи, рассылка). |
| **redash/redash** | 10.1.0.b50633 | redash-init, redash-server, redash-scheduler, redash-worker | Платформа визуализации и запросов. Один образ, разные роли через `command`. |

### 2.2. Собираемый образ (generator)

| Образ | Базовый | Исходники | Назначение |
|-------|---------|-----------|------------|
| **da_magerchuk-generator** | `python:3.10-slim` | `generator/Dockerfile`, `generator/main.py`, `generator/requirements.txt` | Генератор тестовых данных: справочники, клиенты, ПВЗ, артикулы, затем в цикле заказы и отзывы в `analytics_db`. Зависимости: SQLAlchemy, Faker, psycopg2. |

---

## 3. Порядок запуска системы (Docker Compose)
1. **db** (PostgreSQL)  
   - Стартует первым.  
   - Healthcheck: `pg_isready` по `POSTGRES_DB` (`analytics_db`).  
   - При первом запуске: `00-create-redash.sql` (создание БД `redash`), `10-init.sql` (схема магазина).  

2. **redis**  
   - Стартует параллельно с db.  
   - Healthcheck: `redis-cli ping`.  

3. **redash-init** (одноразовый)  
   - Ждёт `db` и `redis` по `service_healthy`.  
   - Выполняет `create_db`: миграции Alembic в БД `redash`.  
   - `restart: "no"` — после выхода контейнер не перезапускается.  

4. **generator**  
   - Ждёт только `db` (service_healthy).  
   - Пауза 10 с, затем: заполнение справочников и базовых сущностей (если пусто), далее цикл — заказ + (с вероятностью 30%) отзыв каждые 10 с.  

5. **redash-server**  
   - Ждёт `redash-init` с `service_completed_successfully`.  
   - Слушает порт 5000 (наружу: `localhost:5000`).  

6. **redash-scheduler** и **redash-worker**  
   - Ждёт `redash-server` (service_started) и `redis` (service_healthy).  
   - Scheduler — периодические и отложенные задачи (очередь `celery`).  
   - Worker — выполнение запросов, обновление схем, письма и т.п. (очереди `queries`, `scheduled_queries`, `schemas`, `periodic`, `emails`, `default`).  

### 3.3. Команды запуска

```bash
# Запуск (в фоне; при первом разе соберётся образ generator)
docker compose up -d

# С пересборкой generator после изменений в ./generator
docker compose up -d --build

# Остановка и удаление контейнеров и томов
docker compose down -v
```

### 3.4. Доступ после запуска

| Сервис | URL / хост | Назначение |
|--------|------------|------------|
| Redash | http://localhost:5000 | Веб-интерфейс. При первом входе — создание учётной записи администратора. |
| PostgreSQL | localhost:5432 | Прямое подключение (user/pass — из `.env` или умолчания в `docker-compose`). |

**Подключение БД магазина в Redash (Data Source):** тип PostgreSQL, хост `db`, порт 5432, пользователь/пароль из `POSTGRES_USER`/`POSTGRES_PASSWORD`, база `analytics_db` (или `DEMO_DB` из `.env`).

---

## 4. Переменные окружения

Значения по умолчанию заданы в `docker-compose.yml`; для переопределения скопируйте `".env example"` в `.env`:

- `POSTGRES_USER`, `POSTGRES_PASSWORD` — доступ к PostgreSQL.  
- `DEMO_DB` — база схемы магазина (по умолчанию `analytics_db`).  
- `REDASH_DB` — база метаданных Redash (`redash`).  
- `REDASH_COOKIE_SECRET`, `REDASH_SECRET_KEY` — подписи сессий и ключи Redash (в проде обязательно сменить).  

---

## 5. Файлы проекта

```
├── docker-compose.yml      # Описание сервисов и порядок запуска
├── .env example            # Пример переменных
├── db/
│   ├── 00-create-redash.sql   # Создание БД redash
│   └── 10-init.sql            # Схема магазина и FK
├── generator/
│   ├── Dockerfile
│   ├── main.py               # Логика генерации (Faker, SQLAlchemy)
│   └── requirements.txt
└── README.md
```
