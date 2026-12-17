from kafka import KafkaProducer
import json
import time

# 📝 설정: Kafka 브로커 주소
# (Kafka 서버가 실행 중인 주소와 포트로 변경해야 합니다.)
BROKER_SERVER = 'localhost:9092'
TOPIC_NAME = 'my_test_topic'


def create_producer():
    """Kafka 생산자를 생성하고 메시지를 전송하는 함수"""
    try:
        # KafkaProducer 생성
        # value_serializer: 메시지 값을 직렬화(Serialization)하여 전송 (여기서는 JSON 형식 사용)
        producer = KafkaProducer(
            bootstrap_servers=[BROKER_SERVER],
            value_serializer=lambda v: json.dumps(v).encode('utf-8')
        )
        print(f"✅ Kafka Producer가 {BROKER_SERVER}에 연결되었습니다.")

        # 메시지 전송 예제
        for i in range(100, 200):
            message = {'number': i, 'timestamp': time.time()}

            # 메시지를 지정된 토픽으로 전송
            future = producer.send(TOPIC_NAME, value=message)

            # 전송 성공 여부 확인 (선택 사항)
            record_metadata = future.get(timeout=10)

            print(
                f"➡️ 메시지 전송 성공: 토픽='{record_metadata.topic}', 파티션={record_metadata.partition}, 오프셋={record_metadata.offset}, 데이터={message}")
            time.sleep(1)  # 1초 간격으로 전송

        producer.flush()  # 남아있는 메시지를 모두 보냄
        print("✅ 메시지 전송 완료 및 Producer 종료.")

    except Exception as e:
        print(f"❌ Kafka 연결 또는 전송 오류 발생: {e}")
        print("💡 Kafka 서버(Broker)가 실행 중인지, 주소(localhost:9092)가 올바른지 확인해주세요.")


if __name__ == "__main__":
    create_producer()