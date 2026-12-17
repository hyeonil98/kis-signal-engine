import json
import os
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Union, Dict, List

import redis
import requests
from dotenv import load_dotenv
from sqlalchemy import text

from common_utils.log_config import set_logging
from common_utils.slack_utils import slack_send_msg
from db_utils.db_info import CREATE_DAILY_STOCK, UPSERT_DAILY_STOCK, CREATE_DAILY_STOCK_PRICES, \
    UPSERT_DAILY_STOCK_PRICES, SELECT_KOSPI_SHORT_CODE, SELECT_KOSDAQ_SHORT_CODE
from db_utils.db_manager import engine

load_dotenv()

logger = set_logging('redis')

class RedisClient:
    """Redis 클라이언트 싱글톤 클래스"""
    _instance: Optional['RedisClient'] = None
    _redis_client: Optional[redis.Redis] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._redis_client is None:
            self._initialize_client()

    def _initialize_client(self):
        """Redis 클라이언트 초기화"""
        try:
            # 환경 변수에서 Redis 설정 가져오기
            redis_host = os.getenv('REDIS_HOST', 'localhost')
            redis_port = int(os.getenv('REDIS_PORT', 6379))
            redis_db = int(os.getenv('REDIS_DB', 0))
            redis_password = os.getenv('REDIS_PASSWORD', None)

            # Redis 연결 설정
            self._redis_client = redis.Redis(
                host=redis_host,
                port=redis_port,
                db=redis_db,
                password=redis_password,
                decode_responses=True,  # 자동으로 bytes를 str로 디코딩
                socket_connect_timeout=5,
                socket_timeout=5,
                retry_on_timeout=True,
                health_check_interval=30
            )

            # 연결 테스트
            self._redis_client.ping()
            logger.info(f"[OK] Redis 연결 성공: {redis_host}:{redis_port}/{redis_db}")

        except redis.ConnectionError as e:
            logger.error(f"[ERROR] Redis 연결 실패: {e}")
            raise
        except Exception as e:
            logger.error(f"[ERROR] Redis 초기화 중 오류 발생: {e}")
            raise

    @property
    def client(self) -> redis.Redis:
        if self._redis_client is None:
            self._initialize_client()
        return self._redis_client

    def ping(self) -> bool:
        try:
            return self._redis_client.ping()
        except Exception as e:
            logger.error(f"[ERROR] Redis ping 실패: {e}")
            return False

    def close(self):
        """Redis 연결 종료"""
        if self._redis_client:
            self._redis_client.close()
            logger.info("[INFO] Redis 연결 종료")

class BatchMonitor:
    def __init__(self):
        self.engine = engine
        self.slack_channel_name = "자동매매"


    def start(self) -> list:
        logger.info(f"======== 종목 가격 수집 배치를 시작합니다 ========")
        try:
            slack_send_msg(f"======== 종목 가격 수집 배치를 시작합니다 ========", self.slack_channel_name)
        except Exception as e:
            print(e)

        kospi_short_code_list = self.__get_kospi_short_code()
        kosdaq_short_code_list = self.__get_kosdaq_short_code()

        short_code_list = kospi_short_code_list + kosdaq_short_code_list
        return short_code_list


    def __get_kospi_short_code(self):
        logger.info(f"Getting kospi short code")
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text(SELECT_KOSPI_SHORT_CODE))
                rows = result.fetchall()[850:]

                # 결과를 리스트로 변환 (short_code만 추출)
                short_codes = [row[0] for row in rows]

                logger.info(f"KOSPI 종목 코드 {len(short_codes)}개 조회 완료")
                slack_send_msg(f"KOSPI 종목 코드 {len(short_codes)}개 조회 완료", self.slack_channel_name)
                return short_codes

        except Exception as e:
            logger.error(f"KOSPI 종목 코드 조회 실패: {e}")
            slack_send_msg(f"KOSPI 종목 코드 조회 실패: {e}", self.slack_channel_name)
            return []

    def __get_kosdaq_short_code(self):
        logger.info(f"Getting kospi short code")
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text(SELECT_KOSDAQ_SHORT_CODE))
                rows = result.fetchall()

                short_codes = [row[0] for row in rows]

                logger.info(f"KOSDAQ 종목 코드 {len(short_codes)}개 조회 완료")
                slack_send_msg(f"KOSDAQ 종목 코드 {len(short_codes)}개 조회 완료", self.slack_channel_name)
                return short_codes

        except Exception as e:
            logger.error(f"KOSDAQ 종목 코드 조회 실패: {e}")
            slack_send_msg(f"KOSDAQ 종목 코드 조회 실패: {e}", self.slack_channel_name)
            return []

class RedisCache:
    """Redis 캐싱 유틸리티 클래스"""

    def __init__(self, client=None):
        """
        RedisCache 초기화

        Args:
            client: Redis 클라이언트 인스턴스 (None이면 기본 클라이언트 사용)
        """
        self.client = client or redis_client

    # ============= 기본 CRUD 작업 =============

    def get(self, key: str) -> Optional[str]:
        """
        키에 해당하는 값 가져오기

        Args:
            key: Redis 키

        Returns:
            저장된 값 (없으면 None)
        """
        try:
            return self.client.get(key)
        except Exception as e:
            logger.error(f"[ERROR] Redis GET 실패 (key={key}): {e}")
            return None

    def set(self, key: str, value: str, expire: Optional[int] = None) -> bool:
        """
        키-값 저장

        Args:
            key: Redis 키
            value: 저장할 값
            expire: 만료 시간 (초 단위, None이면 만료 없음)

        Returns:
            성공 여부
        """
        try:
            if expire:
                return self.client.setex(key, expire, value)
            else:
                return self.client.set(key, value)
        except Exception as e:
            logger.error(f"[ERROR] Redis SET 실패 (key={key}): {e}")
            return False

    def delete(self, *keys: str) -> int:
        """
        하나 이상의 키 삭제

        Args:
            keys: 삭제할 키들

        Returns:
            삭제된 키 개수
        """
        try:
            return self.client.delete(*keys)
        except Exception as e:
            logger.error(f"[ERROR] Redis DELETE 실패 (keys={keys}): {e}")
            return 0

    def exists(self, *keys: str) -> int:
        """
        키 존재 여부 확인

        Args:
            keys: 확인할 키들

        Returns:
            존재하는 키 개수
        """
        try:
            return self.client.exists(*keys)
        except Exception as e:
            logger.error(f"[ERROR] Redis EXISTS 실패 (keys={keys}): {e}")
            return 0

    def expire(self, key: str, seconds: int) -> bool:
        """
        키의 만료 시간 설정

        Args:
            key: Redis 키
            seconds: 만료 시간 (초 단위)

        Returns:
            성공 여부
        """
        try:
            return self.client.expire(key, seconds)
        except Exception as e:
            logger.error(f"[ERROR] Redis EXPIRE 실패 (key={key}): {e}")
            return False

    def ttl(self, key: str) -> int:
        """
        키의 남은 만료 시간 조회

        Args:
            key: Redis 키

        Returns:
            남은 시간 (초), -1: 만료 없음, -2: 키 없음
        """
        try:
            return self.client.ttl(key)
        except Exception as e:
            logger.error(f"[ERROR] Redis TTL 실패 (key={key}): {e}")
            return -2

    # ============= JSON 데이터 처리 =============

    def get_json(self, key: str) -> Optional[Union[Dict, List]]:
        """
        JSON 형식으로 저장된 데이터 가져오기

        Args:
            key: Redis 키

        Returns:
            파싱된 JSON 데이터 (없으면 None)
        """
        try:
            value = self.client.get(key)
            if value:
                return json.loads(value)
            return None
        except json.JSONDecodeError as e:
            logger.error(f"[ERROR] JSON 파싱 실패 (key={key}): {e}")
            return None
        except Exception as e:
            logger.error(f"[ERROR] Redis GET_JSON 실패 (key={key}): {e}")
            return None

    def set_json(self, key: str, value: Union[Dict, List], expire: Optional[int] = None) -> bool:
        """
        JSON 형식으로 데이터 저장

        Args:
            key: Redis 키
            value: 저장할 데이터 (dict 또는 list)
            expire: 만료 시간 (초 단위, None이면 만료 없음)

        Returns:
            성공 여부
        """
        try:
            json_str = json.dumps(value, ensure_ascii=False)
            return self.set(key, json_str, expire)
        except Exception as e:
            logger.error(f"[ERROR] Redis SET_JSON 실패 (key={key}): {e}")
            return False

    # ============= Hash 작업 =============

    def hget(self, name: str, key: str) -> Optional[str]:
        """
        해시에서 특정 필드 값 가져오기

        Args:
            name: 해시 이름
            key: 필드 키

        Returns:
            필드 값 (없으면 None)
        """
        try:
            return self.client.hget(name, key)
        except Exception as e:
            logger.error(f"[ERROR] Redis HGET 실패 (name={name}, key={key}): {e}")
            return None

    def hset(self, name: str, key: str, value: str) -> int:
        """
        해시에 필드-값 저장

        Args:
            name: 해시 이름
            key: 필드 키
            value: 저장할 값

        Returns:
            추가된 필드 개수
        """
        try:
            return self.client.hset(name, key, value)
        except Exception as e:
            logger.error(f"[ERROR] Redis HSET 실패 (name={name}, key={key}): {e}")
            return 0

    def hgetall(self, name: str) -> Dict:
        """
        해시의 모든 필드-값 가져오기

        Args:
            name: 해시 이름

        Returns:
            필드-값 딕셔너리
        """
        try:
            return self.client.hgetall(name)
        except Exception as e:
            logger.error(f"[ERROR] Redis HGETALL 실패 (name={name}): {e}")
            return {}

    def hdel(self, name: str, *keys: str) -> int:
        """
        해시에서 필드 삭제

        Args:
            name: 해시 이름
            keys: 삭제할 필드 키들

        Returns:
            삭제된 필드 개수
        """
        try:
            return self.client.hdel(name, *keys)
        except Exception as e:
            logger.error(f"[ERROR] Redis HDEL 실패 (name={name}, keys={keys}): {e}")
            return 0

    # ============= List 작업 =============

    def lpush(self, name: str, *values: str) -> int:
        """
        리스트 왼쪽에 값 추가

        Args:
            name: 리스트 이름
            values: 추가할 값들

        Returns:
            리스트 길이
        """
        try:
            return self.client.lpush(name, *values)
        except Exception as e:
            logger.error(f"[ERROR] Redis LPUSH 실패 (name={name}): {e}")
            return 0

    def rpush(self, name: str, *values: str) -> int:
        """
        리스트 오른쪽에 값 추가

        Args:
            name: 리스트 이름
            values: 추가할 값들

        Returns:
            리스트 길이
        """
        try:
            return self.client.rpush(name, *values)
        except Exception as e:
            logger.error(f"[ERROR] Redis RPUSH 실패 (name={name}): {e}")
            return 0

    def lrange(self, name: str, start: int, end: int) -> List[str]:
        """
        리스트의 범위 내 값들 가져오기

        Args:
            name: 리스트 이름
            start: 시작 인덱스
            end: 종료 인덱스 (-1은 끝까지)

        Returns:
            값 리스트
        """
        try:
            return self.client.lrange(name, start, end)
        except Exception as e:
            logger.error(f"[ERROR] Redis LRANGE 실패 (name={name}): {e}")
            return []

    def lpop(self, name: str) -> Optional[str]:
        """
        리스트 왼쪽에서 값 제거 및 반환

        Args:
            name: 리스트 이름

        Returns:
            제거된 값 (없으면 None)
        """
        try:
            return self.client.lpop(name)
        except Exception as e:
            logger.error(f"[ERROR] Redis LPOP 실패 (name={name}): {e}")
            return None

    def rpop(self, name: str) -> Optional[str]:
        """
        리스트 오른쪽에서 값 제거 및 반환

        Args:
            name: 리스트 이름

        Returns:
            제거된 값 (없으면 None)
        """
        try:
            return self.client.rpop(name)
        except Exception as e:
            logger.error(f"[ERROR] Redis RPOP 실패 (name={name}): {e}")
            return None

    # ============= Set 작업 =============

    def sadd(self, name: str, *values: str) -> int:
        """
        Set에 값 추가

        Args:
            name: Set 이름
            values: 추가할 값들

        Returns:
            추가된 값 개수
        """
        try:
            return self.client.sadd(name, *values)
        except Exception as e:
            logger.error(f"[ERROR] Redis SADD 실패 (name={name}): {e}")
            return 0

    def smembers(self, name: str) -> set:
        """
        Set의 모든 멤버 가져오기

        Args:
            name: Set 이름

        Returns:
            멤버 집합
        """
        try:
            return self.client.smembers(name)
        except Exception as e:
            logger.error(f"[ERROR] Redis SMEMBERS 실패 (name={name}): {e}")
            return set()

    def sismember(self, name: str, value: str) -> bool:
        """
        Set에 값이 존재하는지 확인

        Args:
            name: Set 이름
            value: 확인할 값

        Returns:
            존재 여부
        """
        try:
            return self.client.sismember(name, value)
        except Exception as e:
            logger.error(f"[ERROR] Redis SISMEMBER 실패 (name={name}): {e}")
            return False

    def srem(self, name: str, *values: str) -> int:
        """
        Set에서 값 제거

        Args:
            name: Set 이름
            values: 제거할 값들

        Returns:
            제거된 값 개수
        """
        try:
            return self.client.srem(name, *values)
        except Exception as e:
            logger.error(f"[ERROR] Redis SREM 실패 (name={name}): {e}")
            return 0

    # ============= 유틸리티 함수 =============

    def incr(self, key: str, amount: int = 1) -> int:
        """
        키의 값을 증가

        Args:
            key: Redis 키
            amount: 증가량 (기본값: 1)

        Returns:
            증가 후 값
        """
        try:
            return self.client.incr(key, amount)
        except Exception as e:
            logger.error(f"[ERROR] Redis INCR 실패 (key={key}): {e}")
            return 0

    def decr(self, key: str, amount: int = 1) -> int:
        """
        키의 값을 감소

        Args:
            key: Redis 키
            amount: 감소량 (기본값: 1)

        Returns:
            감소 후 값
        """
        try:
            return self.client.decr(key, amount)
        except Exception as e:
            logger.error(f"[ERROR] Redis DECR 실패 (key={key}): {e}")
            return 0

    def keys(self, pattern: str = '*') -> List[str]:
        """
        패턴과 일치하는 모든 키 조회
        주의: 프로덕션 환경에서는 SCAN 사용 권장

        Args:
            pattern: 패턴 (기본값: '*')

        Returns:
            키 리스트
        """
        try:
            return self.client.keys(pattern)
        except Exception as e:
            logger.error(f"[ERROR] Redis KEYS 실패 (pattern={pattern}): {e}")
            return []

    def flushdb(self) -> bool:
        """
        현재 DB의 모든 키 삭제
        주의: 위험한 작업이므로 신중히 사용

        Returns:
            성공 여부
        """
        try:
            return self.client.flushdb()
        except Exception as e:
            logger.error(f"[ERROR] Redis FLUSHDB 실패: {e}")
            return False

if __name__ == "__main__":
    try:
        redis_client = RedisClient().client
    except Exception as e:
        logger.warning(f"[WARNING] Redis 클라이언트 초기화 실패: {e}")
        redis_client = None

    batch_monitor = BatchMonitor()
    stock_list = batch_monitor.start()
    cache = RedisCache()
    # for stock_code in stock_list:
    #     cache.set("stock_list", stock_code)
    print(cache.smembers("stock_list"))
