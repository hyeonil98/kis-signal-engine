import uuid
import json
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
from redis_utils.redis_cache import RedisCache, logger


class RedisSessionManager:
    """Redis 기반 세션 관리자"""

    def __init__(self, cache: Optional[RedisCache] = None, session_prefix: str = "session"):
        """
        RedisSessionManager 초기화

        Args:
            cache: RedisCache 인스턴스 (None이면 새로 생성)
            session_prefix: 세션 키 접두사
        """
        self.cache = cache or RedisCache()
        self.session_prefix = session_prefix

    def _get_session_key(self, session_id: str) -> str:
        """세션 키 생성"""
        return f"{self.session_prefix}:{session_id}"

    def create_session(self, data: Dict[str, Any], expire: int = 3600) -> str:
        """
        새 세션 생성

        Args:
            data: 세션 데이터
            expire: 세션 만료 시간 (초 단위, 기본값: 1시간)

        Returns:
            생성된 세션 ID
        """
        try:
            # 고유한 세션 ID 생성
            session_id = str(uuid.uuid4())
            session_key = self._get_session_key(session_id)

            # 메타데이터 추가
            session_data = {
                "id": session_id,
                "created_at": datetime.now().isoformat(),
                "data": data
            }

            # Redis에 저장
            if self.cache.set_json(session_key, session_data, expire):
                logger.info(f"[INFO] 세션 생성 성공: {session_id}")
                return session_id
            else:
                raise Exception("세션 저장 실패")

        except Exception as e:
            logger.error(f"[ERROR] 세션 생성 실패: {e}")
            raise

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        세션 데이터 조회

        Args:
            session_id: 세션 ID

        Returns:
            세션 데이터 (없으면 None)
        """
        try:
            session_key = self._get_session_key(session_id)
            session_data = self.cache.get_json(session_key)

            if session_data:
                return session_data.get("data")
            return None

        except Exception as e:
            logger.error(f"[ERROR] 세션 조회 실패 (session_id={session_id}): {e}")
            return None

    def update_session(self, session_id: str, data: Dict[str, Any], extend_ttl: bool = True) -> bool:
        """
        세션 데이터 업데이트

        Args:
            session_id: 세션 ID
            data: 업데이트할 데이터 (기존 데이터와 병합됨)
            extend_ttl: TTL 연장 여부

        Returns:
            성공 여부
        """
        try:
            session_key = self._get_session_key(session_id)

            # 기존 세션 데이터 조회
            session_data = self.cache.get_json(session_key)
            if not session_data:
                logger.warning(f"[WARNING] 존재하지 않는 세션: {session_id}")
                return False

            # 데이터 병합
            session_data["data"].update(data)
            session_data["updated_at"] = datetime.now().isoformat()

            # TTL 확인
            ttl = self.cache.ttl(session_key)
            if ttl < 0:
                ttl = 3600  # 기본값: 1시간

            # 업데이트
            if self.cache.set_json(session_key, session_data, ttl if extend_ttl else None):
                logger.info(f"[INFO] 세션 업데이트 성공: {session_id}")
                return True
            return False

        except Exception as e:
            logger.error(f"[ERROR] 세션 업데이트 실패 (session_id={session_id}): {e}")
            return False

    def delete_session(self, session_id: str) -> bool:
        """
        세션 삭제

        Args:
            session_id: 세션 ID

        Returns:
            성공 여부 (삭제된 세션 개수 > 0)
        """
        try:
            session_key = self._get_session_key(session_id)
            deleted = self.cache.delete(session_key)

            if deleted > 0:
                logger.info(f"[INFO] 세션 삭제 성공: {session_id}")
                return True
            else:
                logger.warning(f"[WARNING] 존재하지 않는 세션: {session_id}")
                return False

        except Exception as e:
            logger.error(f"[ERROR] 세션 삭제 실패 (session_id={session_id}): {e}")
            return False

    def exists(self, session_id: str) -> bool:
        """
        세션 존재 여부 확인

        Args:
            session_id: 세션 ID

        Returns:
            존재 여부
        """
        try:
            session_key = self._get_session_key(session_id)
            return self.cache.exists(session_key) > 0
        except Exception as e:
            logger.error(f"[ERROR] 세션 존재 확인 실패 (session_id={session_id}): {e}")
            return False

    def extend_session(self, session_id: str, expire: int = 3600) -> bool:
        """
        세션 만료 시간 연장

        Args:
            session_id: 세션 ID
            expire: 새로운 만료 시간 (초 단위)

        Returns:
            성공 여부
        """
        try:
            session_key = self._get_session_key(session_id)

            if self.cache.expire(session_key, expire):
                logger.info(f"[INFO] 세션 TTL 연장 성공: {session_id} ({expire}초)")
                return True
            return False

        except Exception as e:
            logger.error(f"[ERROR] 세션 TTL 연장 실패 (session_id={session_id}): {e}")
            return False

    def get_ttl(self, session_id: str) -> int:
        """
        세션의 남은 만료 시간 조회

        Args:
            session_id: 세션 ID

        Returns:
            남은 시간 (초), -1: 만료 없음, -2: 세션 없음
        """
        try:
            session_key = self._get_session_key(session_id)
            return self.cache.ttl(session_key)
        except Exception as e:
            logger.error(f"[ERROR] 세션 TTL 조회 실패 (session_id={session_id}): {e}")
            return -2

    def clear_all_sessions(self) -> int:
        """
        모든 세션 삭제
        주의: 위험한 작업이므로 신중히 사용

        Returns:
            삭제된 세션 개수
        """
        try:
            pattern = f"{self.session_prefix}:*"
            session_keys = self.cache.keys(pattern)

            if session_keys:
                deleted = self.cache.delete(*session_keys)
                logger.info(f"[INFO] 전체 세션 삭제 완료: {deleted}개")
                return deleted
            return 0

        except Exception as e:
            logger.error(f"[ERROR] 전체 세션 삭제 실패: {e}")
            return 0


# 전역 RedisSessionManager 인스턴스
session_manager = RedisSessionManager()