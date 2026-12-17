import os
import sys
from pathlib import Path

from dotenv import load_dotenv
import pandas as pd

from db_utils.db_manager import engine

load_dotenv()

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from common_utils.log_config import set_logging


# KIS API 유량 제한: 초당 최대 20건 (TR별 동일)
# 안전 마진 적용 → 초당 5건 (0.2초 간격)
KIS_API_SLEEP = 0.2


class BaseBatch:
    def __init__(self):
        self.base_dir = Path(__file__).parent.absolute() / 'files'
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.logger = set_logging(log_type='trading')
        self.engine = engine
        # run_batch.py(오케스트레이터)에서 False로 설정하면
        # 개별 배치의 _notify()가 Slack을 보내지 않음
        self.slack_enabled = True

    def download_stock_info(self):
        pass

    def conv_dataframe(self):
        pass

    def save_to_db(self, df: pd.DataFrame):
        pass