import os
import sys
import redis
from typing import Optional
from dotenv import load_dotenv
from common_utils.log_config import set_logging

# .env 파일 로드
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
            logger.error(f"[ERROR] Redis 연결 실패: {e}", file=sys.stderr)
            raise
        except Exception as e:
            logger.error(f"[ERROR] Redis 초기화 중 오류 발생: {e}", file=sys.stderr)
            raise

    @property
    def client(self) -> redis.Redis:
        """Redis 클라이언트 반환"""
        if self._redis_client is None:
            self._initialize_client()
        return self._redis_client

    def ping(self) -> bool:
        """Redis 서버 연결 확인"""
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


# 전역 Redis 클라이언트 인스턴스
try:
    redis_client = RedisClient().client
except Exception as e:
    logger.warning(f"[WARNING] Redis 클라이언트 초기화 실패: {e}")
    redis_client = None