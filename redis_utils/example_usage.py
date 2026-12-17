import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from redis_utils import redis_client, cache, cache_result, session_manager


def example_basic_operations():
    """기본 Redis 작업 예제"""
    print("\n=== 기본 Redis 작업 ===")

    # 문자열 저장 및 조회
    cache.set("user:name", "홍길동", expire=60)
    name = cache.get("user:name")
    print(f"이름: {name}")

    # 숫자 증가/감소
    cache.set("visit_count", "0")
    cache.incr("visit_count")
    cache.incr("visit_count", 5)
    count = cache.get("visit_count")
    print(f"방문 횟수: {count}")

    # 키 존재 확인
    exists = cache.exists("user:name")
    print(f"user:name 존재: {exists > 0}")

    # TTL 확인
    ttl = cache.ttl("user:name")
    print(f"user:name 남은 시간: {ttl}초")


def example_json_operations():
    """JSON 데이터 작업 예제"""
    print("\n=== JSON 데이터 작업 ===")

    # 사용자 정보 저장
    user_data = {
        "id": 1,
        "name": "홍길동",
        "email": "hong@example.com",
        "age": 30
    }
    cache.set_json("user:1", user_data, expire=300)

    # 사용자 정보 조회
    user = cache.get_json("user:1")
    print(f"사용자 정보: {user}")

    # 리스트 저장
    stock_codes = ["005930", "000660", "035420"]
    cache.set_json("favorite_stocks", stock_codes)
    stocks = cache.get_json("favorite_stocks")
    print(f"관심 종목: {stocks}")


def example_hash_operations():
    """Hash 작업 예제"""
    print("\n=== Hash 작업 ===")

    # 주식 가격 정보 저장 (Hash 사용)
    cache.hset("stock:005930", "name", "삼성전자")
    cache.hset("stock:005930", "price", "70000")
    cache.hset("stock:005930", "volume", "10000000")

    # 특정 필드 조회
    price = cache.hget("stock:005930", "price")
    print(f"삼성전자 가격: {price}원")

    # 전체 정보 조회
    stock_info = cache.hgetall("stock:005930")
    print(f"삼성전자 전체 정보: {stock_info}")


def example_list_operations():
    """List 작업 예제"""
    print("\n=== List 작업 ===")

    # 최근 검색어 저장 (FIFO 큐)
    cache.lpush("recent_searches", "삼성전자")
    cache.lpush("recent_searches", "현대차")
    cache.lpush("recent_searches", "SK하이닉스")

    # 최근 검색어 조회 (최신 5개)
    searches = cache.lrange("recent_searches", 0, 4)
    print(f"최근 검색어: {searches}")

    # 가장 오래된 검색어 제거
    oldest = cache.rpop("recent_searches")
    print(f"제거된 검색어: {oldest}")


def example_set_operations():
    """Set 작업 예제"""
    print("\n=== Set 작업 ===")

    # 온라인 사용자 추가
    cache.sadd("online_users", "user1", "user2", "user3")

    # 사용자 확인
    is_online = cache.sismember("online_users", "user1")
    print(f"user1 온라인 여부: {is_online}")

    # 모든 온라인 사용자 조회
    users = cache.smembers("online_users")
    print(f"온라인 사용자: {users}")

    # 사용자 제거
    cache.srem("online_users", "user2")


@cache_result(expire=60, key_prefix="stock")
def get_stock_price(stock_code):
    """
    주식 가격 조회 (캐싱 데코레이터 사용)
    첫 호출 시 실제 API 호출, 이후 60초간 캐시된 데이터 반환
    """
    print(f"[API 호출] {stock_code} 가격 조회 중...")
    # 실제로는 여기서 API 호출
    return {"code": stock_code, "price": 70000, "change": "+500"}


def example_cache_decorator():
    """캐싱 데코레이터 예제"""
    print("\n=== 캐싱 데코레이터 ===")

    # 첫 호출: API 호출
    result1 = get_stock_price("005930")
    print(f"결과1: {result1}")

    # 두 번째 호출: 캐시에서 반환
    result2 = get_stock_price("005930")
    print(f"결과2: {result2}")


def example_session_management():
    """세션 관리 예제"""
    print("\n=== 세션 관리 ===")

    # 세션 생성
    session_data = {
        "user_id": "user123",
        "username": "홍길동",
        "role": "admin"
    }
    session_id = session_manager.create_session(session_data, expire=1800)
    print(f"세션 생성됨: {session_id}")

    # 세션 조회
    data = session_manager.get_session(session_id)
    print(f"세션 데이터: {data}")

    # 세션 업데이트
    session_manager.update_session(session_id, {"last_access": "2025-11-25 22:00:00"})
    updated_data = session_manager.get_session(session_id)
    print(f"업데이트된 세션: {updated_data}")

    # 세션 TTL 확인
    ttl = session_manager.get_ttl(session_id)
    print(f"세션 남은 시간: {ttl}초")

    # 세션 삭제
    session_manager.delete_session(session_id)
    print(f"세션 삭제됨")


def example_batch_operations():
    """대량 작업 예제"""
    print("\n=== 대량 작업 ===")

    # 여러 종목 정보 저장
    stocks = {
        "005930": {"name": "삼성전자", "price": 70000},
        "000660": {"name": "SK하이닉스", "price": 140000},
        "035420": {"name": "NAVER", "price": 230000}
    }

    for code, info in stocks.items():
        cache.set_json(f"stock:{code}", info, expire=300)

    # 패턴으로 키 조회
    stock_keys = cache.keys("stock:*")
    print(f"저장된 종목 수: {len(stock_keys)}")

    # 각 종목 정보 조회
    for key in stock_keys:
        data = cache.get_json(key)
        print(f"{key}: {data}")


def main():
    """메인 실행 함수"""
    try:
        print("Redis 연결 테스트...")
        if redis_client and redis_client.ping():
            print("Redis 연결 성공!")

            # 각 예제 실행
            example_basic_operations()
            example_json_operations()
            example_hash_operations()
            example_list_operations()
            example_set_operations()
            example_cache_decorator()
            example_session_management()
            example_batch_operations()

            print("\n모든 예제 완료!")

        else:
            print("Redis 연결 실패. .env 파일의 Redis 설정을 확인하세요.")

    except Exception as e:
        print(f"오류 발생: {e}")


if __name__ == "__main__":
    main()