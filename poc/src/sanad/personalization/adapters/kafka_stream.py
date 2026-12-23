import json
from collections.abc import Iterable
from dataclasses import asdict
from datetime import datetime

from confluent_kafka import Consumer, KafkaException, Producer, TopicPartition

from ..domain.models import Event, Kind
from ..domain.ports import EventStream

TOPIC = "shop.events"


class KafkaStream(EventStream):
    def __init__(self, servers: str, group: str = "customer-store", topic: str = TOPIC):
        self.servers, self.group, self.topic = servers, group, topic
        self.producer = Producer({"bootstrap.servers": servers, "enable.idempotence": True, "linger.ms": 20})
        self.consumer: Consumer | None = None
        self.batch: dict[int, int] = {}                                    # partition and first offset of the last read

    def publish(self, events: Iterable[Event]) -> None:
        for event in events:
            body = json.dumps({**asdict(event), "at": event.at.isoformat()})
            self.producer.produce(self.topic, key=event.customer_id, value=body)            # same customer, same order
            self.producer.poll(0)
        if self.producer.flush(10):
            raise KafkaException("Kafka did not confirm every event")

    def read(self, limit: int) -> list[Event]:
        if self.consumer is None:
            self.consumer = Consumer({"bootstrap.servers": self.servers, "group.id": self.group, "enable.auto.commit": False, "auto.offset.reset": "earliest", "allow.auto.create.topics": True})
            self.consumer.subscribe([self.topic])
        messages = [m for m in self.consumer.consume(limit, timeout=1.0) if m.error() is None]
        self.batch = {}
        for message in messages:
            self.batch.setdefault(message.partition(), message.offset())
        return [_event(json.loads(m.value())) for m in messages]

    def done(self) -> None:
        self.consumer.commit(asynchronous=False)

    def rewind(self) -> None:
        for partition, offset in self.batch.items():
            self.consumer.seek(TopicPartition(self.topic, partition, offset))


def _event(row: dict) -> Event:
    return Event(**{**row, "kind": Kind(row["kind"]), "at": datetime.fromisoformat(row["at"])})
