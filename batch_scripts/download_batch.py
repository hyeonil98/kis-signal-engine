import datetime
import os
import ssl
import sys
import urllib
import zipfile
import urllib.request

from sqlalchemy import text

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from db_utils.db_info import SELECT_MARKET_NAME, DELETE_DAILY_COLLECTION_STOCKS, INSERT_DAILY_COLLECTION_STOCKS
from common_utils.slack_utils import slack_send_msg
from batch_scripts.base_batch import BaseBatch
from batch_scripts.download_kosdaq import KosdaqProcessor
from batch_scripts.download_kospi import KospiProcessor

SLACK_CHANNEL = "자동매매"

MARKET_PROCESSORS = {
    'KOSDAQ': KosdaqProcessor,
    'KOSPI': KospiProcessor,
}


class DownloadBatch(BaseBatch):
    def __init__(self):
        super().__init__()

    def _notify(self, msg: str, level: str = "info", log: bool = True, slack: bool = True):
        if log:
            getattr(self.logger, level)(msg)
        if slack and self.slack_enabled:
            try:
                slack_send_msg(msg, SLACK_CHANNEL)
            except Exception as e:
                if log:
                    self.logger.warning(f"슬랙 전송 실패: {e}")

    def get_stock_market_data(self):
        self._notify("======== 마켓 정보 조회 시작 ========")
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text(SELECT_MARKET_NAME)).fetchall()
                self._notify(f"마켓 정보 {len(result)}건 조회 완료")
                return result
        except Exception as e:
            self._notify(f"마켓 정보 조회 실패: {e}", "error")
            return []

    def _download_and_extract(self, market: str) -> bool:
        zip_mst_file_name = market.lower() + "_code.mst.zip"
        zip_file_name = market.lower() + '_code.zip'

        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE

        download_url = "https://new.real.download.dws.co.kr/common/master/" + zip_mst_file_name
        download_path = self.base_dir / zip_file_name

        self._notify(f"{market} 마스터 파일 다운로드: {download_url}")

        try:
            opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx))
            with opener.open(download_url) as resp, open(download_path, 'wb') as f:
                f.write(resp.read())
            self._notify(f"{market} 마스터 파일 다운로드 완료")
        except Exception as e:
            self._notify(f"{market} 마스터 파일 다운로드 실패: {e}", "error")
            return False

        zip_file_path = self.base_dir / zip_file_name
        with zipfile.ZipFile(zip_file_path) as zf:
            zf.extractall(self.base_dir)
        self._notify(f"{market} 압축 해제 완료")
        return True

    def _save_collection_stocks(self, market: str, stock_list):
        with self.engine.begin() as conn:
            conn.execute(text(DELETE_DAILY_COLLECTION_STOCKS), {"stock_types": market})
            conn.execute(
                text(INSERT_DAILY_COLLECTION_STOCKS),
                [{"short_code": s.short_code, "korean_name": s.korean_name, "stock_types": market, "created_at": datetime.datetime.now()}
                 for s in stock_list]
            )
        self._notify(f"{market} 종목 {len(stock_list)}건 수집 대상 저장 완료")

    def download(self):
        self._notify("======== 종목 다운로드 배치 시작 ========")

        markets = self.get_stock_market_data()

        if not markets:
            self._notify("마켓 정보가 없습니다. 배치를 종료합니다.")
        else:
            for row in markets:
                market = str(row[0])
                self._notify(f"======== {market} 종목 다운로드 시작 ========")

                if not self._download_and_extract(market):
                    continue

                processor_cls = MARKET_PROCESSORS.get(market)
                if processor_cls is None:
                    self._notify(f"지원하지 않는 마켓: {market}", "error")
                    continue

                try:
                    parser = processor_cls()
                    stock_list = parser.convert_to_stock_list()
                    self._notify(f"{market} 종목 {len(stock_list)}건 파싱 완료")
                    parser.save_to_db(stock_list)
                    self._notify(f"======== {market} 종목 처리 완료 ========")

                    self._save_collection_stocks(market, stock_list)

                except Exception as e:
                    self._notify(f"{market} 종목 처리 실패: {e}", "error")
                    self.logger.error(f"{market} 종목 처리 실패", exc_info=True)

        self._notify("======== 종목 다운로드 배치 종료 ========")


if __name__ == "__main__":
    download_batch = DownloadBatch()
    download_batch.download()
