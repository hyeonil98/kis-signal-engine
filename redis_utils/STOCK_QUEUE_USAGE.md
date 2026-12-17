# 종목 API 호출 큐 사용 가이드

Redis를 이용한 종목 API 호출 큐 시스템입니다. 실패한 종목은 자동으로 재시도하며, 최대 재시도 횟수를 설정할 수 있습니다.

## 주요 기능

- **FIFO 큐**: 종목을 순서대로 처리
- **자동 재시도**: API 호출 실패 시 큐의 마지막에 다시 추가
- **재시도 제한**: 최대 재시도 횟수 설정 가능
- **통계 추적**: 성공/실패 건수, 처리 중인 종목 추적

## 빠른 시작

### 1. StockAPIQueue 클래스 사용

```python
from redis_utils import redis_client
from redis_utils.stock_queue_example import StockAPIQueue

# 큐 생성
queue = StockAPIQueue("my_stock_queue")

# 종목 추가
stocks = ["005930", "000660", "035420", "051910"]
queue.add_stocks(stocks)

# 큐에서 종목 하나씩 처리
while True:
    stock_code = queue.get_next_stock()
    if not stock_code:
        break

    try:
        # API 호출
        result = call_your_api(stock_code)

        # 성공 처리
        queue.mark_success(stock_code)
        print(f"성공: {stock_code}")

    except Exception as e:
        # 실패 시 재시도
        queue.requeue_failed_stock(stock_code)
        print(f"실패 (재시도): {stock_code}")
```

### 2. 재시도 제한이 있는 처리

```python
# 최대 재시도 횟수 설정
max_retries = 3

while True:
    stock_code = queue.get_next_stock()
    if not stock_code:
        break

    # 실패 횟수 확인
    failed_count = queue.get_failed_count(stock_code)

    if failed_count >= max_retries:
        print(f"스킵: {stock_code} (최대 재시도 초과)")
        continue

    try:
        # API 호출
        result = call_your_api(stock_code)
        queue.mark_success(stock_code)
    except Exception as e:
        # 실패 시 재시도
        queue.requeue_failed_stock(stock_code)
```

## StockAPIQueue 클래스 메서드

### add_stocks(stock_codes)
큐에 종목 목록 추가 (기존 큐는 초기화됨)

```python
stocks = ["005930", "000660", "035420"]
queue.add_stocks(stocks)
```

### get_next_stock()
큐에서 다음 종목 꺼내기 (FIFO)

```python
stock_code = queue.get_next_stock()
if stock_code:
    print(f"처리할 종목: {stock_code}")
```

### mark_success(stock_code)
성공한 종목 기록

```python
queue.mark_success("005930")
```

### requeue_failed_stock(stock_code)
실패한 종목을 큐 마지막에 다시 추가

```python
queue.requeue_failed_stock("005930")
```

### get_failed_count(stock_code)
특정 종목의 실패 횟수 조회

```python
failed_count = queue.get_failed_count("005930")
print(f"실패 횟수: {failed_count}")
```

### get_queue_size()
현재 큐에 남은 종목 수

```python
size = queue.get_queue_size()
print(f"대기 중인 종목: {size}개")
```

### get_statistics()
큐 통계 정보 반환

```python
stats = queue.get_statistics()
print(f"대기: {stats['queue_size']}개")
print(f"성공: {stats['success_count']}개")
print(f"실패 종목: {stats['failed_stocks']}")
```

### clear_all()
모든 큐 데이터 삭제

```python
queue.clear_all()
```

## Redis 키 구조

StockAPIQueue는 다음과 같은 Redis 키를 사용합니다:

```
{queue_name}              - List: 메인 큐 (FIFO)
{queue_name}:processing   - Set: 처리 중인 종목
{queue_name}:failed       - Hash: 종목별 실패 횟수
{queue_name}:success      - Set: 성공한 종목
```

## 실제 사용 예시

### 일일 배치 작업

```python
from redis_utils.stock_queue_example import StockAPIQueue
import requests

def call_stock_api(stock_code):
    """실제 API 호출"""
    response = requests.get(f"https://api.example.com/stock/{stock_code}")
    response.raise_for_status()
    return response.json()

def daily_batch_process():
    """일일 배치 작업"""
    queue = StockAPIQueue("daily_stock_batch")

    # 전체 종목 목록 로드
    all_stocks = load_all_stocks()  # 예: DB나 파일에서 로드
    queue.add_stocks(all_stocks)

    max_retries = 5

    while True:
        stock_code = queue.get_next_stock()
        if not stock_code:
            break

        failed_count = queue.get_failed_count(stock_code)
        if failed_count >= max_retries:
            print(f"[SKIP] {stock_code}: 최대 재시도 초과")
            continue

        try:
            result = call_stock_api(stock_code)
            queue.mark_success(stock_code)

            # 결과를 DB에 저장
            save_to_database(stock_code, result)

        except Exception as e:
            print(f"[ERROR] {stock_code}: {e}")
            queue.requeue_failed_stock(stock_code)

    # 최종 통계
    stats = queue.get_statistics()
    print(f"완료: 성공 {stats['success_count']}개, 실패 {len(stats['failed_stocks'])}개")

if __name__ == "__main__":
    daily_batch_process()
```

### 실시간 처리 (워커 프로세스)

```python
import time

def worker_process():
    """백그라운드 워커"""
    queue = StockAPIQueue("realtime_stock_queue")

    while True:
        stock_code = queue.get_next_stock()

        if not stock_code:
            # 큐가 비었으면 대기
            time.sleep(1)
            continue

        try:
            result = call_stock_api(stock_code)
            queue.mark_success(stock_code)
            process_result(result)
        except Exception as e:
            queue.requeue_failed_stock(stock_code)
```

## 테스트

예제를 실행하려면:

```bash
python redis_utils/stock_queue_example.py
```

이 명령어는 다음 3가지 예제를 실행합니다:
1. 기본 큐 사용
2. 재시도 제한이 있는 큐 처리
3. 일일 배치 작업 (전체 종목 처리)
