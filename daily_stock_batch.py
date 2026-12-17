'''
    일일 주식 가격 수집 배치
    1. 일 배치 한국투자증권 종목 정보 다운로드후 redis 및 db 저장
    2. redis 탐색 및 완료 종목 삭제 
    3. 시간마다 반복하면서 완료 될때 까지 반복
'''

import sys, os, ssl
import requests, urllib, zipfile
import pandas as pd 
from dotenv import load_dotenv

load_dotenv()
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from common_utils.log_config import set_logging
from db_utils.db_manager import engine

class DailyStockBatch:
    def __init__(self):
        self.engine = engine
        self.stock_types = [
            "kospi", "kosdaq"
        ]
        self.base_dir = os.getenv("STOCK_FILE_PATH")
        self.logger = set_logging(log_type='trading')

    def start_batch(self):
        self.download_kosdaq()
        df = self.get_kosdaq_master_dataframe()
        print(f"df : {df}")

    def download_kospi(self):
        pass
    
    def download_kosdaq(self):
        print(f"Start Download Kospi stock info")
        self.logger.info(f"Start Download Kospi stock info")
        cwd = os.getcwd()
        ssl._create_default_https_context = ssl._create_unverified_context

        urllib.request.urlretrieve("https://new.real.download.dws.co.kr/common/master/kosdaq_code.mst.zip",
                                   self.base_dir + "/kosdaq_code.zip")

        os.chdir(self.base_dir)
        zip_file_path = os.path.join(self.base_dir, 'kosdaq_code.zip')
        kosdaq_zip = zipfile.ZipFile(zip_file_path)
        kosdaq_zip.extractall()

        kosdaq_zip.close()
        print(f"End Download Kospi stock info")
        self.logger.info(f"End Download Kospi stock info")


    def get_kosdaq_master_dataframe(self):
        """
        로컬 코스닥 마스터 파일을 정제하여 DataFrame으로 반환합니다.
        """
        self.logger.info(f"Start Convert Dataframe Kospi stock info")
        file_name = os.path.join(self.base_dir, "kosdaq_code.mst")
        tmp_fil1 = os.path.join(self.base_dir, "kosdaq_code_part1.tmp")
        tmp_fil2 = os.path.join(self.base_dir, "kosdaq_code_part2.tmp")

        wf1 = open(tmp_fil1, mode="w", encoding='utf-8')
        wf2 = open(tmp_fil2, mode="w", encoding='utf-8')

        # 마스터 파일 분리 및 임시 파일 저장
        with open(file_name, mode="r", encoding='cp949') as f:
            for row in f:
                # Note: Part 2의 길이는 228바이트로 동일
                rf1 = row[0:len(row) - 228]
                rf1_1 = rf1[0:9].rstrip()
                rf1_2 = rf1[9:21].rstrip()
                rf1_3 = rf1[21:].strip()
                wf1.write(rf1_1 + ',' + rf1_2 + ',' + rf1_3 + '\n')
                rf2 = row[-228:]
                wf2.write(rf2)

            wf1.close()
            wf2.close()

        # Part 1: 기본 식별 정보 (CSV)
        part1_columns = ['short_code', 'standard_code', 'korean_name']
        df1 = pd.read_csv(tmp_fil1, header=None, names=part1_columns, encoding='utf-8')

        # Part 2: 상세 정보 및 분류 (Fixed Width File)
        # KOSDAQ용 필드 구조 (총 63개 필드, 228바이트)

        field_specs = [
            2, 1, 4, 4, 4, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,  # 25개 = 35바이트
            9, 5, 5, 1, 1, 1, 2, 1, 1, 1, 2, 2, 2, 3, 1, 3, 12, 12, 8, 15, 21, 2, 7, 1, 1, 1,  # 26개 = 120바이트
            1, 9, 9, 9, 5, 9, 8, 9, 3, 1, 1, 9  # 12개 = 73바이트 (총 228바이트)
        ]

        part2_columns = [
            'security_group_code', 'market_cap_scale', 'index_sector_large_category',
            'index_sector_medium_category', 'index_sector_small_category', 'venture_status',
            'low_liquidity', 'krx_stock', 'etp_type_code', 'krx100_status',
            'krx_automobiles', 'krx_semiconductors', 'krx_bio', 'krx_banks', 'spac_status',
            'krx_energy_chemicals', 'krx_steel', 'short_term_overheating_code', 'krx_media_telecom',
            'krx_construction', 'cautionary_stock', 'krx_securities', 'krx_shipbuilding',
            'krx_sector_insurance', 'krx_sector_transportation',
            'kosdaq150_status', 'reference_price', 'trading_unit', 'after_hours_trading_unit', 'trading_halt',
            'delisting_trade', 'administered_stock', 'market_warning_code', 'warning_notice',
            'unfaithful_disclosure', 'backdoor_listing', 'lockup_code', 'par_value_change_code',
            'capital_increase_code', 'margin_ratio', 'credit_available', 'credit_period', 'previous_day_volume',
            'par_value', 'listing_date', 'listed_shares_thousands', 'capital_stock', 'fiscal_year_end_month',
            'ipo_price', 'preferred_stock_code',
            'short_selling_overheating', 'krx300_status', 'revenue', 'operating_income',
            'ordinary_income', 'net_income', 'roe', 'base_year_month', 'market_cap',
            'group_company_code', 'company_credit_limit_exceeded', 'collateral_loan_available', 'stock_loan_available'
        ]

        df2 = pd.read_fwf(tmp_fil2, widths=field_specs, names=part2_columns, encoding='utf-8')

        # 2개의 데이터프레임 병합
        df = pd.merge(df1, df2, how='outer', left_index=True, right_index=True)

        # 임시 파일 삭제
        del (df1)
        del (df2)
        os.remove(tmp_fil1)
        os.remove(tmp_fil2)

        self.logger.info("End Convert Dataframe Kospi stock info")

        return df

    def save_to_redis(self):
        pass

    def save_to_db(self):
        if self.type == 'kospi':
            pass
        elif self.type == 'kosdaq':
            pass


if __name__ == "__main__":
    daily_stock_batch = DailyStockBatch()
    daily_stock_batch.start_batch()
    
