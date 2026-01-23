import os
import json
import asyncio
from dotenv import load_dotenv
from aiokafka import AIOKafkaConsumer
import psycopg
from psycopg import sql
from models import ETLMessage

load_dotenv()

KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC")

PG_HOST = os.getenv("PG_HOST")
PG_PORT = int(os.getenv("PG_PORT", "5432"))
PG_DB = os.getenv("PG_DB")
PG_USER = os.getenv("PG_USER")
PG_PASSWORD = os.getenv("PG_PASSWORD")


def get_conn():
    return psycopg.connect(
        host=PG_HOST,
        port=PG_PORT,
        dbname=PG_DB,
        user=PG_USER,
        password=PG_PASSWORD,
        autocommit=True,
    )


def infer_pg_type(value):
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "bigint"
    if isinstance(value, float):
        return "double precision"
    return "text"


def ensure_table(conn, table_name, data: dict):
    columns = [
        sql.SQL("{} {}").format(sql.Identifier(col), sql.SQL(infer_pg_type(val)))
        for col, val in data.items()
    ]
    query = sql.SQL("CREATE TABLE IF NOT EXISTS {} ({});").format(
        sql.Identifier(table_name),
        sql.SQL(", ").join(columns),
    )
    with conn.cursor() as cur:
        cur.execute(query)


def insert_row(conn, table_name, data: dict):
    columns = [sql.Identifier(k) for k in data.keys()]
    placeholders = sql.SQL(", ").join(sql.Placeholder() for _ in data.values())
    values = list(data.values())

    query = sql.SQL("INSERT INTO {} ({}) VALUES ({});").format(
        sql.Identifier(table_name),
        sql.SQL(", ").join(columns),
        placeholders,
    )
    with conn.cursor() as cur:
        cur.execute(query, values)


async def run():
    import time

    print("Подключение к PostgreSQL...")
    conn = None
    while conn is None:
        try:
            conn = get_conn()
            print("PostgreSQL OK")
        except Exception as e:
            print("PostgreSQL недоступен, попробую снова через 5 сек:", e)
            time.sleep(5)


    consumer = AIOKafkaConsumer(
        KAFKA_TOPIC,
        bootstrap_servers=KAFKA_BOOTSTRAP,
        group_id="etl-consumer-group",
        auto_offset_reset="earliest",
        enable_auto_commit=True,
        value_deserializer=lambda v: json.loads(v.decode("utf-8")),
    )

    await consumer.start()
    print(f"Слушаю Kafka topic '{KAFKA_TOPIC}'")
    try:
        async for msg in consumer:
            try:
                m = ETLMessage(**msg.value)
                ensure_table(conn, m.table, m.data)
                insert_row(conn, m.table, m.data)
                print(f"OK -> {m.table}: {m.data}")
            except Exception as e:
                print("Ошибка обработки:", e, "RAW:", msg.value)
    finally:
        await consumer.stop()
        conn.close()


if __name__ == "__main__":
    asyncio.run(run())
