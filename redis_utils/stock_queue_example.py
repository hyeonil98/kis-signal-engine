import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import time
import random
from redis_utils import redis_client


class StockAPIQueue:
    """종목 API 호출 큐 관리 클래스"""

    def __init__(self, queue_name="stock_api_queue"):
        self.queue_name = queue_name
        self.processing_key = f"{queue_name}:processing"
        self.failed_key = f"{queue_name}:failed"
        self.success_key = f"{queue_name}:success"

    def add_stocks(self, stock_codes):
        """
        큐에 종목 목록 추가

        Args:
            stock_codes: 종목 코드 리스트 (예: ['005930', '000660', '035420'])
        """
        if not stock_codes:
            return 0

        # 큐 초기화 (기존 데이터 삭제)
        redis_client.delete(self.queue_name)

        # 여러 종목을 한번에 큐에 추가 (오른쪽에서 추가)
        redis_client.rpush(self.queue_name, *stock_codes)

        print(f"[OK] {len(stock_codes)}개 종목을 큐에 추가했습니다.")
        return len(stock_codes)

    def get_queue_size(self):
        """현재 큐에 남은 종목 수 반환"""
        return redis_client.llen(self.queue_name)

    def get_next_stock(self):
        """
        큐에서 다음 종목 꺼내기 (왼쪽에서 꺼냄 = FIFO)

        Returns:
            종목 코드 또는 None
        """
        stock_code = redis_client.lpop(self.queue_name)
        if stock_code:
            # 처리 중인 종목으로 기록
            redis_client.sadd(self.processing_key, stock_code)
        return stock_code

    def requeue_failed_stock(self, stock_code):
        """
        실패한 종목을 큐의 마지막에 다시 추가

        Args:
            stock_code: 종목 코드
        """
        # 큐의 오른쪽(마지막)에 추가
        redis_client.rpush(self.queue_name, stock_code)

        # 처리 중 목록에서 제거
        redis_client.srem(self.processing_key, stock_code)

        # 실패 카운트 증가
        redis_client.hincrby(self.failed_key, stock_code, 1)

        print(f"  [RETRY] {stock_code} 종목을 큐 마지막에 다시 추가했습니다.")

    def mark_success(self, stock_code):
        """
        성공한 종목 기록

        Args:
            stock_code: 종목 코드
        """
        # 처리 중 목록에서 제거
        redis_client.srem(self.processing_key, stock_code)

        # 성공 목록에 추가
        redis_client.sadd(self.success_key, stock_code)

        print(f"  [SUCCESS] {stock_code} 종목 API 호출 성공!")

    def get_failed_count(self, stock_code):
        """특정 종목의 실패 횟수 조회"""
        count = redis_client.hget(self.failed_key, stock_code)
        return int(count) if count else 0

    def get_statistics(self):
        """큐 통계 정보 반환"""
        return {
            "queue_size": self.get_queue_size(),
            "processing": redis_client.scard(self.processing_key),
            "success_count": redis_client.scard(self.success_key),
            "failed_stocks": redis_client.hgetall(self.failed_key)
        }

    def clear_all(self):
        """모든 큐 데이터 삭제"""
        redis_client.delete(self.queue_name)
        redis_client.delete(self.processing_key)
        redis_client.delete(self.failed_key)
        redis_client.delete(self.success_key)


def call_stock_api(stock_code):
    """
    실제 API 호출 함수 (예시)

    Returns:
        dict: API 응답 데이터

    Raises:
        Exception: API 호출 실패 시
    """
    # 실제로는 여기서 외부 API를 호출합니다
    # 예: requests.get(f"https://api.example.com/stock/{stock_code}")

    # 데모를 위해 랜덤하게 성공/실패 시뮬레이션
    time.sleep(0.5)  # API 호출 시뮬레이션

    if random.random() < 0.7:  # 70% 성공률
        return {
            "code": stock_code,
            "price": random.randint(50000, 200000),
            "volume": random.randint(100000, 1000000),
            "status": "success"
        }
    else:
        raise Exception(f"API 호출 실패: {stock_code}")


def process_stock_queue(queue_name="stock_api_queue", max_retries=3):
    """
    큐에 있는 종목들을 순차적으로 처리

    Args:
        queue_name: 큐 이름
        max_retries: 최대 재시도 횟수
    """
    queue = StockAPIQueue(queue_name)

    print(f"\n{'='*60}")
    print(f"종목 API 호출 큐 처리 시작 (최대 재시도: {max_retries}회)")
    print(f"{'='*60}\n")

    processed_count = 0

    while True:
        # 큐에서 다음 종목 꺼내기
        stock_code = queue.get_next_stock()

        if not stock_code:
            print("\n[OK] 큐가 비었습니다. 모든 종목 처리 완료!")
            break

        # 실패 횟수 확인
        failed_count = queue.get_failed_count(stock_code)

        if failed_count >= max_retries:
            print(f"\n[SKIP] {stock_code}: 최대 재시도 횟수({max_retries}회) 초과 - 스킵합니다.")
            continue

        # API 호출 시도
        retry_info = f" (재시도 {failed_count}/{max_retries})" if failed_count > 0 else ""
        print(f"\n[{processed_count + 1}] {stock_code} 처리 중...{retry_info}")

        try:
            # API 호출
            result = call_stock_api(stock_code)

            # 성공 처리
            queue.mark_success(stock_code)
            print(f"     -> 가격: {result['price']:,}원, 거래량: {result['volume']:,}")

            processed_count += 1

        except Exception as e:
            # 실패 처리 - 큐 마지막에 다시 추가
            print(f"  [ERROR] 오류: {e}")
            queue.requeue_failed_stock(stock_code)

        # 현재 큐 상태 출력
        stats = queue.get_statistics()
        print(f"     큐 상태: 대기 {stats['queue_size']}개 | 성공 {stats['success_count']}개")

    # 최종 통계
    print(f"\n{'='*60}")
    print("최종 통계")
    print(f"{'='*60}")
    stats = queue.get_statistics()
    print(f"[OK] 성공: {stats['success_count']}개")
    print(f"[FAIL] 실패: {len(stats['failed_stocks'])}개")

    if stats['failed_stocks']:
        print(f"\n실패한 종목 목록:")
        for code, count in stats['failed_stocks'].items():
            print(f"  - {code}: {count}회 실패")


def example_basic_queue():
    """기본 큐 사용 예제"""
    print("\n" + "="*60)
    print("예제 1: 기본 큐 사용")
    print("="*60)

    queue = StockAPIQueue("test_queue")
    queue.clear_all()

    # 종목 추가
    stocks = ["005930", "000660", "035420", "051910", "035720"]
    queue.add_stocks(stocks)

    print(f"\n큐 크기: {queue.get_queue_size()}")

    # 종목 하나씩 꺼내기
    print("\n종목 꺼내기:")
    for i in range(3):
        stock = queue.get_next_stock()
        print(f"  {i+1}. {stock}")

    print(f"\n남은 큐 크기: {queue.get_queue_size()}")

    # 실패한 종목 다시 추가
    print("\n실패한 종목 재추가:")
    queue.requeue_failed_stock("005930")

    print(f"\n최종 큐 크기: {queue.get_queue_size()}")

    # 남은 종목 확인
    print("\n남은 종목:")
    while True:
        stock = queue.get_next_stock()
        if not stock:
            break
        print(f"  - {stock}")


def example_with_retry_limit():
    """재시도 제한이 있는 큐 처리 예제"""
    print("\n" + "="*60)
    print("예제 2: 재시도 제한이 있는 큐 처리")
    print("="*60)

    queue = StockAPIQueue("retry_limit_queue")
    queue.clear_all()

    # 종목 추가
    stocks = ["005930", "000660", "035420"]
    queue.add_stocks(stocks)

    # 최대 3회 재시도
    process_stock_queue(queue_name="retry_limit_queue", max_retries=3)


def example_daily_batch():
    """일일 배치 작업 예제"""
    print("\n" + "="*60)
    print("예제 3: 일일 배치 작업 (전체 종목 처리)")
    print("="*60)

    queue = StockAPIQueue("daily_batch_queue")
    queue.clear_all()

    # 많은 종목 추가
    stocks = [
        "005930",  # 삼성전자
        "000660",  # SK하이닉스
        "035420",  # NAVER
        "051910",  # LG화학
        "035720",  # 카카오
        "006400",  # 삼성SDI
        "005380",  # 현대차
        "000270",  # 기아
        "068270",  # 셀트리온
        "207940",  # 삼성바이오로직스
    ]

    queue.add_stocks(stocks)

    # 재시도 5회까지 허용
    process_stock_queue(queue_name="daily_batch_queue", max_retries=5)


def main():
    """메인 실행 함수"""
    try:
        print("\n" + "="*60)
        print("Redis 종목 API 호출 큐 예제")
        print("="*60)

        # 예제 1: 기본 큐 사용
        example_basic_queue()

        # 예제 2: 재시도 제한
        time.sleep(1)
        example_with_retry_limit()

        # 예제 3: 일일 배치 작업
        time.sleep(1)
        example_daily_batch()

        print("\n" + "="*60)
        print("모든 예제 완료!")
        print("="*60)

    except Exception as e:
        print(f"\n오류 발생: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()