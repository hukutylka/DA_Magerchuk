import os
import random
import time
from sqlalchemy import create_engine, text
from faker import Faker
from datetime import datetime # Добавлено для работы со временем

# Настройки подключения
DB_USER = os.getenv('POSTGRES_USER', 'user')
DB_PASS = os.getenv('POSTGRES_PASSWORD', 'pass')
DB_NAME = os.getenv('POSTGRES_DB', 'analytics_db')
DB_HOST = 'db'

engine = create_engine(f'postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}/{DB_NAME}')
fake = Faker('ru_RU')

def generate_data():
    with engine.connect() as conn:
        print("Начинаю генерацию данных с временными метками...")
        
        # --- Блок справочников (без изменений) ---
        cities = ['Москва', 'Санкт-Петербург', 'Казань', 'Екатеринбург', 'Новосибирск']
        for c in cities:
            conn.execute(text("INSERT INTO cities (id) VALUES (:id) ON CONFLICT DO NOTHING"), {"id": c})
        
        categories = ['Электроника', 'Одежда', 'Дом', 'Спорт']
        for cat in categories:
            conn.execute(text("INSERT INTO category (id) VALUES (:id) ON CONFLICT DO NOTHING"), {"id": cat})
        
        brands = ['Samsung', 'Apple', 'Nike', 'IKEA', 'Xiaomi']
        for b in brands:
            conn.execute(text("INSERT INTO brand (id) VALUES (:id) ON CONFLICT DO NOTHING"), {"id": b})

        countries = ['Китай', 'Россия', 'Вьетнам', 'США']
        for cnt in countries:
            conn.execute(text("INSERT INTO manufacturer_country (id) VALUES (:id) ON CONFLICT DO NOTHING"), {"id": cnt})

        # --- Наполнение сущностей ---
        for _ in range(10):
            conn.execute(text("INSERT INTO \"PVZ\" (city, street) VALUES (:c, :s)"), 
                         {"c": random.choice(cities), "s": fake.street_name()})

        for _ in range(50):
            conn.execute(text("INSERT INTO clients (name, city) VALUES (:n, :c)"), 
                         {"n": fake.name(), "c": random.choice(cities)})

        for _ in range(30):
            cost = round(random.uniform(500, 50000), 2)
            conn.execute(text("""INSERT INTO article (category, name, cost, brand, manufacturing_country) 
                                 VALUES (:cat, :n, :cost, :b, :cnt)"""),
                         {"cat": random.choice(categories), "n": fake.catch_phrase(), 
                          "cost": cost, "b": random.choice(brands), "cnt": random.choice(countries)})

        conn.commit()
        
        # --- ГЕНЕРАЦИЯ ЗАКАЗОВ (Исправлено) ---
        client_ids = [r[0] for r in conn.execute(text("SELECT id FROM clients")).fetchall()]
        pvz_ids = [r[0] for r in conn.execute(text("SELECT id FROM \"PVZ\"")).fetchall()]
        article_data = [r for r in conn.execute(text("SELECT id, cost FROM article")).fetchall()]

        for _ in range(300): # Увеличим до 300 для наглядности графиков
            c_id = random.choice(client_ids)
            p_id = random.choice(pvz_ids)
            
            # ИЗМЕНЕНО: Генерируем полную дату со временем за последний год
            order_datetime = fake.date_time_between(start_date='-1y', end_date='now')
            
            res = conn.execute(text("INSERT INTO orders (\"clientID\", \"PVZID\", date) VALUES (:c, :p, :d) RETURNING id"),
                         {"c": c_id, "p": p_id, "d": order_datetime})
            order_id = res.fetchone()[0]

            for _ in range(random.randint(1, 4)):
                art_id, art_price = random.choice(article_data)
                conn.execute(text("""INSERT INTO order_items ("orderID", "articleID", quantity, unit_price) 
                                     VALUES (:o, :a, :q, :up)"""),
                             {"o": order_id, "a": art_id, "q": random.randint(1, 2), "up": art_price})
        
        conn.commit()
        print(f"Готово! Сгенерировано заказов с временными метками: {datetime.now()}")

if __name__ == "__main__":
    time.sleep(10)
    generate_data()