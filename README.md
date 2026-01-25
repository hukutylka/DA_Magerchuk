# DA_Magerchuk

Работа по курсу Аналитики данных. 
## Структура

- **PostgreSQL:** порт `5432`. Две БД: `redash` (метаданные Redash), `analytics_db` (схема магазина, заполняется генератором).
- **Генератор** (`generator/main.py`): периодически добавляет заказы и отзывы в `analytics_db`.
- **Redash:** UI на порту `5000`.
Базы данных
<img width="884" height="660" alt="image" src="https://github.com/user-attachments/assets/d55a10b7-4c79-4795-bbcf-2d4708aa065a" />

## Запуск

**Одна команда** (из корня проекта):

```bash
docker compose up -d
```

При первом запуске будут собраны образы (`--build` не обязателен, но при изменении `generator/` пересоберите: `docker compose up -d --build`).

- **Redash:** http://localhost:5000 — при первом заходе создайте учётную запись администратора.
- **PostgreSQL (схема магазина):** порт `5432`. В Redash добавьте Data Source → PostgreSQL: Host `db`, Port `5432`, User/Password `user`/`pass` (по умолчанию), Database `analytics_db`.

Переменные окружения заданы по умолчанию в `docker-compose.yml`.

Инициализация БД: `db/00-create-redash.sql`, `db/10-init.sql`.

#Работа с редаш
Регистриуермся, подключаем бд, создаем дашборды
<img width="1320" height="354" alt="image" src="https://github.com/user-attachments/assets/5fdd0b42-3a9e-486a-9369-39f82ad94739" />
<img width="1756" height="1000" alt="image" src="https://github.com/user-attachments/assets/fe23810b-24d4-46e9-9ce0-18600d0cae46" />
<img width="1756" height="1012" alt="image" src="https://github.com/user-attachments/assets/f198bc40-be18-46e7-ae01-1e5936e31e1c" />
<img width="1753" height="986" alt="image" src="https://github.com/user-attachments/assets/ae9e74d1-c4e0-40d2-93f0-419a10abb59a" />

Список запросов
<img width="1398" height="791" alt="image" src="https://github.com/user-attachments/assets/56b3b5e4-7afb-4b36-8f6c-e9f17085c195" />




