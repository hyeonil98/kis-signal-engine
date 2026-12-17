import logging
import os
import sys
from datetime import datetime
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler
from pathlib import Path
from typing import Optional
import json


class JsonFormatter(logging.Formatter):
    """JSON 형식 로그 포매터 (ELK 스택 연동용)"""

    def format(self, record):
        log_data = {
            'timestamp': datetime.utcnow().isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno,
            'message': record.getMessage(),
        }

        if record.exc_info:
            log_data['exception'] = self.formatException(record.exc_info)

        return json.dumps(log_data, ensure_ascii=False)


def _writable_log_dir(log_root: Path, log_type: str) -> Path:
    """쓸 수 있는 로그 디렉터리를 돌려준다. 못 쓰면 대체 경로로 비켜 간다.

    같은 배치를 root cron 과 우리 계정이 **둘 다** 돌리는 서버가 있다. root 가 먼저
    만들어 둔 디렉터리는 우리 계정도, 컨테이너 계정도 못 쓴다. 그러면
    `set_logging` 이 FATAL 을 찍고 **그 배치의 로그가 통째로 사라진다** —
    정작 무슨 일이 있었는지 알아야 할 때 아무것도 안 남는다(2026-09-13 실측).

    권한을 고치려면 sudo 가 필요한데 배포 계정엔 없다. 그래서 로깅 쪽이 비켜 간다.
    """
    primary = log_root / log_type
    try:
        primary.mkdir(parents=True, exist_ok=True)
        probe = primary / '.write_probe'
        probe.touch()
        probe.unlink()
        return primary
    except OSError:
        pass

    # 대체 경로: 같은 뿌리 아래 uid 를 붙여 충돌을 피한다
    try:
        uid = os.getuid()
    except AttributeError:      # 윈도우
        uid = 'local'
    fallback = log_root / f'{log_type}.u{uid}'
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback


class LoggerManager:
    """싱글톤 로거 관리자"""
    _instance = None
    _loggers = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def get_logger(
            self,
            log_type: str = 'trading',
            enable_console: bool = False,
            enable_json: bool = False,
            rotation_type: str = 'size'  # 'size' or 'time'
    ) -> logging.Logger:
        """
        로거 가져오기 또는 생성

        Args:
            log_type: 로그 타입
            enable_console: 콘솔 출력 여부
            enable_json: JSON 형식 사용 여부
            rotation_type: 로테이션 타입 ('size' or 'time')
        """
        if log_type in self._loggers:
            return self._loggers[log_type]

        logger = self._create_logger(log_type, enable_console, enable_json, rotation_type)
        self._loggers[log_type] = logger
        return logger

    def _create_logger(
            self,
            log_type: str,
            enable_console: bool,
            enable_json: bool,
            rotation_type: str
    ) -> logging.Logger:
        try:
            # log_path = os.getenv('LOG_PATH')
            log_path = Path(__file__).parent.parent / 'logs'
            if not log_path:
                raise ValueError("LOG_PATH 환경변수가 설정되지 않았습니다")

            base_dir = _writable_log_dir(Path(log_path), log_type)

            logger = logging.getLogger(log_type)
            logger.setLevel(logging.DEBUG)
            logger.propagate = False

            # 포매터 선택
            if enable_json:
                formatter = JsonFormatter()
                file_ext = 'json'
            else:
                formatter = logging.Formatter(
                    '%(asctime)s - %(levelname)s - [%(name)s] [%(filename)s:%(lineno)d] - %(message)s',
                    datefmt='%Y-%m-%d %H:%M:%S'
                )
                file_ext = 'log'

            # 로테이션 타입별 핸들러
            current_date = datetime.now().strftime('%Y%m%d')
            log_file = base_dir / f'{log_type}.{file_ext}'


            # 크기 기반 로테이션
            #
            # 예전엔 maxBytes 가 5GiB 였다(주석은 "30GB" 라고 적혀 있었는데 값과 안 맞았다).
            # backupCount=30 과 곱하면 **로거 하나당 155GiB**, 로거가 10개쯤이니 산술적으로
            # 디스크(468GB)를 넘긴다. 실제로 trading.log 가 2.4GB, minute_chart_batch.log 가
            # 750MB 까지 자랐고, 장애를 조사하려고 grep 한 번 돌리는 데 수 분이 걸렸다.
            #
            # 100MB × 10 = 로거당 1.1GB. 분봉 배치처럼 종목마다 여러 줄을 남기는 배치도
            # 하루치가 이 안에 들어오고, 그 이상 거슬러 볼 일은 거의 없다.
            file_handler = RotatingFileHandler(
                filename=str(log_file),
                maxBytes=100 * 1024 * 1024,   # 100MB
                backupCount=10,               # → 로거당 최대 약 1.1GB
                encoding='utf-8'
            )

            file_handler.setLevel(logging.DEBUG)
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)

            # 콘솔 핸들러
            if enable_console:
                console_handler = logging.StreamHandler(sys.stdout)
                console_handler.setLevel(logging.INFO)
                console_handler.setFormatter(formatter)
                logger.addHandler(console_handler)

            # DB 적재 (월별 샤드 tb_app_log_YYYYMM).
            #
            # 파일 핸들러는 **그대로 둔다.** DB 가 죽으면 로그도 같이 사라지는 구조를
            # 만들면 안 된다 — 정작 DB 장애를 조사할 때 아무것도 안 남는다.
            # 핸들러는 큐+백그라운드 스레드라 여기서 붙는 비용은 거의 없다.
            try:
                from common_utils.db_log_handler import attach_db_handler
                attach_db_handler(logger)
            except Exception as e:
                # 로깅을 세우다 실패해서 앱이 죽으면 안 된다
                print(f"[log_config] DB 로그 핸들러 연결 실패: {e}", file=sys.stderr)

            logger.info(f"Logger initialized - Type: {log_type}, JSON: {enable_json}, Rotation: {rotation_type}")
            return logger

        except Exception as e:
            return self._create_fallback_logger(log_type, e)

    def _create_fallback_logger(self, log_type: str, error: Exception) -> logging.Logger:
        """폴백 로거 생성"""
        error_msg = f"FATAL: Failed to set up logging for '{log_type}': {error}"
        print(error_msg, file=sys.stderr)

        fallback_logger = logging.getLogger(f'{log_type}_fallback')
        if not fallback_logger.handlers:
            console_handler = logging.StreamHandler(sys.stderr)
            console_handler.setFormatter(
                logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
            )
            fallback_logger.addHandler(console_handler)
            fallback_logger.setLevel(logging.WARNING)

        fallback_logger.error(error_msg)
        return fallback_logger


# 편의 함수
def set_logging(
        log_type: str = 'trading',
        enable_console: bool = False,
        enable_json: bool = False,
        rotation_type: str = 'size'
) -> logging.Logger:
    """로거 설정 (기존 함수와 호환)"""
    manager = LoggerManager()
    return manager.get_logger(log_type, enable_console, enable_json, rotation_type)


# 사용 예시
if __name__ == "__main__":
    # 일반 로거
    logger = set_logging('trading', enable_console=True)
    logger.info("Trading started")

