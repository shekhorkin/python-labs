import os
import json
import asyncio
from dotenv import load_dotenv
from aiokafka import AIOKafkaProducer
from models import ETLMessage

load_dotenv()

KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC")


async def run():
    producer = AIOKafkaProducer(
        bootstrap_servers=KAFKA_BOOTSTRAP,
        value_serializer=lambda v: json.dumps(v, ensure_ascii=False).encode("utf-8"),
    )
    await producer.start()
    try:
        print("Вставь JSON и Enter")
        print('Пример: {"table":"users","data":{"id":1,"name":"Ivan","age":20}}')
        raw = input("> ").strip()

        payload = json.loads(raw)
        msg = ETLMessage(**payload)

        await producer.send_and_wait(KAFKA_TOPIC, msg.model_dump())
        print("Отправлено в Kafka")
    finally:
        await producer.stop()


if __name__ == "__main__":
    asyncio.run(run())
