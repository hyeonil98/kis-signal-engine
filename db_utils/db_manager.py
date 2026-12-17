import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from urllib.parse import quote_plus
from sqlalchemy import create_engine, text
from dotenv import load_dotenv
from common_utils.log_config import set_logging
import logging

# .env 파일 로드
load_dotenv()

# 환경 변수 검증
required_env_vars = ['DB_HOST', 'DB_USER', 'DB_PASSWORD', 'DB_NAME', 'DB_PORT']
missing_vars = [var for var in required_env_vars if not os.getenv(var)]
set_logging('trading')

if missing_vars:
    raise EnvironmentError(
        f"필수 환경 변수가 누락되었습니다: {', '.join(missing_vars)}\n"
        f".env 파일을 확인해주세요."
    )

# 데이터베이스 연결 정보
db_user = os.getenv("DB_USER")
db_password = quote_plus(os.getenv("DB_PASSWORD"))  # 특수문자 URL 인코딩
db_host = os.getenv("DB_HOST")
db_port = os.getenv("DB_PORT")
db_name = os.getenv("DB_NAME")

# 데이터베이스 연결 URL 생성
DATABASE_URL = f'mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}'

# SQLAlchemy Engine 생성
try:
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,  # 연결 유효성 자동 검사
        pool_recycle=3600,   # 1시간마다 연결 재생성
        echo=False           # SQL 쿼리 로깅 (디버깅 시 True로 변경)
    )

    # 연결 테스트
    with engine.connect() as conn:
        result = conn.execute(text("SELECT 1"))
        result.fetchone()

    logging.info(f"[OK] 데이터베이스 연결 성공: {os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}")

except Exception as e:
    logging.error(f"[ERROR] 데이터베이스 연결 실패: {e}")
    raise
