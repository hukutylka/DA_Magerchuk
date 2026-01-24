# DA_Magerchuk

Работа по курсу Аналитики данных.

## Запуск

**Одна команда** (из корня проекта):

```bash
docker compose up -d
```

При первом запуске будут собраны образы (`--build` не обязателен, но при изменении `generator/` пересоберите: `docker compose up -d --build`).

- **Redash:** http://localhost:5000 — при первом заходе создайте учётную запись администратора.
- **PostgreSQL (схема магазина):** порт `5432`. В Redash добавьте Data Source → PostgreSQL: Host `db`, Port `5432`, User/Password `user`/`pass` (по умолчанию), Database `analytics_db`.

Переменные окружения заданы по умолчанию в `docker-compose.yml`. Чтобы переопределить их, создайте `.env` из `".env example"` и отредактируйте.

## Структура

- **PostgreSQL:** порт `5432`. Две БД: `redash` (метаданные Redash), `analytics_db` (схема магазина, заполняется генератором).
- **Генератор** (`generator/main.py`): периодически добавляет заказы и отзывы в `analytics_db`.
- **Redash:** UI на порту `5000`.

Инициализация БД: `db/00-create-redash.sql`, `db/10-init.sql`.
