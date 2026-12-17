import os
import ssl
import urllib
import zipfile

import pandas as pd

from batch_scripts.base_batch import BaseBatch


class KosdaqBatch(BaseBatch):
    def __init__(self):
        super().__init__()

    def download(self):
        self.logger.info(f"Start Download Kosdaq stock info")

        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE

        zip_file_path = self.base_dir / "kosdaq_code.zip"
        opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx))
        with opener.open("https://new.real.download.dws.co.kr/common/master/kosdaq_code.mst.zip") as resp, \
                open(zip_file_path, 'wb') as f:
            f.write(resp.read())

        with zipfile.ZipFile(zip_file_path) as zf:
            zf.extractall(self.base_dir)

        self.logger.info(f"End Download Kosdaq stock info")


    def conv_dataframe(self) -> pd.DataFrame:
        """
                로컬 코스닥 마스터 파일을 정제하여 DataFrame으로 반환합니다.
                """
        self.logger.info(f"Start Convert Dataframe Kospi stock info")
        file_name = os.path.join(self.base_dir, "kosdaq_code.mst")
        tmp_fil1 = os.path.join(self.base_dir, "kosdaq_code_part1.tmp")
        tmp_fil2 = os.path.join(self.base_dir, "kosdaq_code_part2.tmp")

        # 마스터 파일 분리 및 임시 파일 저장
        with open(tmp_fil1, mode="w", encoding='utf-8') as wf1, \
                open(tmp_fil2, mode="w", encoding='utf-8') as wf2, \
                open(file_name, mode="r", encoding='cp949') as f:
            for row in f:
                # Note: Part 2의 길이는 228바이트로 동일
                rf1 = row[0:len(row) - 228]
                rf1_1 = rf1[0:9].rstrip()
                rf1_2 = rf1[9:21].rstrip()
                rf1_3 = rf1[21:].strip()
                wf1.write(rf1_1 + ',' + rf1_2 + ',' + rf1_3 + '\n')
                rf2 = row[-228:]
                wf2.write(rf2)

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
        del df1, df2
        for path in (tmp_fil1, tmp_fil2):
            try:
                os.remove(path)
            except OSError:
                pass

        self.logger.info("End Convert Dataframe Kospi stock info")

        return df


    def save_to_db(self, df: pd.DataFrame):
        pass