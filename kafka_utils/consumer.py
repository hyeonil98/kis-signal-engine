from kafka import KafkaConsumer
import json

# 📝 설정: Kafka 브로커 주소 및 토픽 이름
BROKER_SERVER = 'localhost:9092'
TOPIC_NAME = 'my_test_topic'
# 메시지를 읽어갈 소비자 그룹 이름
GROUP_ID = 'my_python_group'


def create_consumer():
    """Kafka 소비자를 생성하고 메시지를 수신하는 함수"""
    try:
        # KafkaConsumer 생성
        # value_deserializer: 받은 메시지   값을 역직렬화(Deserialization)하여 사용 (여기서는 JSON 형식 사용)
        consumer = KafkaConsumer(
            TOPIC_NAME,
            bootstrap_servers=[BROKER_SERVER],
            group_id=GROUP_ID,
            auto_offset_reset='earliest',  # 'earliest'로 설정하면 토픽의 가장 처음부터 메시지를 읽어옵니다.
            value_deserializer=lambda m: json.loads(m.decode('utf-8'))
        )
        print(f"✅ Kafka Consumer가 {TOPIC_NAME} 토픽을 구독했습니다. (Group ID: {GROUP_ID})")

        # 메시지 수신
        for message in consumer:
            # message는 ConsumerRecord 객체입니다.
            # message.value에 역직렬화된 실제 데이터가 들어 있습니다.
            print(
                f"📥 메시지 수신: 토픽='{message.topic}', 파티션={message.partition}, 오프셋={message.offset}, 키={message.key}, 값={message.value}")

    except Exception as e:
        print(f"❌ Kafka 연결 또는 수신 오류 발생: {e}")
        print("💡 Kafka 서버(Broker)가 실행 중인지, 주소(localhost:9092)가 올바른지 확인해주세요.")


if __name__ == "__main__":
    create_consumer()