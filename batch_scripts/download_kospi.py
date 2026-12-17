import math
import os
import sys
from dataclasses import dataclass, asdict
from typing import List, Optional
import logging

import pandas as pd
from sqlalchemy import text

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from batch_scripts.base_batch import BaseBatch
from common_utils.slack_utils import slack_send_msg
from db_utils.db_info import SELECT_KOSPI_BY_SHORT_CODE, INSERT_KOSPI_STOCK_INFO

SLACK_CHANNEL = "자동매매"


@dataclass
class KospiStockInfo:
    # Part 1: 기본 식별 정보
    short_code: str
    standard_code: str
    korean_name: str

    # Part 2: 상세 정보
    security_group_code: str
    market_cap_scale: str
    index_sector_large_category: str
    index_sector_medium_category: str
    index_sector_small_category: str
    venture_status: str
    low_liquidity: str
    krx_stock: str
    etp_type_code: str
    krx100_status: str
    krx_automobiles: str
    krx_semiconductors: str
    krx_bio: str
    krx_banks: str
    spac_status: str
    krx_energy_chemicals: str
    krx_steel: str
    short_term_overheating_code: str
    krx_media_telecom: str
    krx_construction: str
    cautionary_stock: str
    krx_securities: str
    krx_shipbuilding: str
    krx_sector_insurance: str
    krx_sector_transportation: str
    market_index_status: str
    reference_price: str
    trading_unit: str
    after_hours_trading_unit: str
    trading_halt: str
    delisting_trade: str
    administered_stock: str
    market_warning_code: str
    warning_notice: str
    unfaithful_disclosure: str
    backdoor_listing: str
    lockup_code: str
    par_value_change_code: str
    capital_increase_code: str
    margin_ratio: str
    credit_available: str
    credit_period: str
    previous_day_volume: str
    par_value: str
    listing_date: str
    listed_shares_thousands: str
    capital_stock: str
    fiscal_year_end_month: str
    ipo_price: str
    preferred_stock_code: str
    short_selling_overheating: str
    abnormal_surge: str
    krx300_status: str
    kospi200_status: str
    kospi100_status: str
    kospi50_status: str
    revenue: str
    operating_income: str
    ordinary_income: str
    net_income: str
    roe: str
    base_year_month: str
    market_cap: str
    group_company_code: str
    company_credit_limit_exceeded: str
    collateral_loan_available: str
    stock_loan_available: str


class KospiProcessor(BaseBatch):
    """KOSPI 마스터 파일(.mst)을 파싱하여 종목 정보를 추출하는 클래스"""

    def __init__(self):
        super().__init__()

    def convert_to_stock_list(self) -> List[KospiStockInfo]:
        """
        KOSPI 마스터 파일을 파싱하여 종목 정보 리스트 반환

        Returns:
            List[KospiStockInfo]: KOSPI 종목 정보 리스트
        """
        self.logger.info("======== KOSPI 마스터 파일 파싱 시작 ========")
        slack_send_msg("======== KOSPI 마스터 파일 파싱 시작 ========", SLACK_CHANNEL)

        file_name = os.path.join(self.base_dir, "kospi_code.mst")
        tmp_fil1 = os.path.join(self.base_dir, "kospi_code_part1.tmp")
        tmp_fil2 = os.path.join(self.base_dir, "kospi_code_part2.tmp")

        # 파일 분리
        self.logger.info(f"마스터 파일 분리 시작: {file_name}")
        self._split_master_file(file_name, tmp_fil1, tmp_fil2)
        self.logger.info("마스터 파일 분리 완료")

        # 데이터프레임 생성
        self.logger.info("Part1, Part2 데이터프레임 로드 시작")
        df1 = self._load_part1(tmp_fil1)
        df2 = self._load_part2(tmp_fil2)
        self.logger.info(f"Part1: {len(df1)}건, Part2: {len(df2)}건 로드 완료")

        # 병합 및 변환
        df = pd.merge(df1, df2, how='outer', left_index=True, right_index=True)
        self.logger.info(f"데이터프레임 병합 완료: 총 {len(df)}건")
        result = self._convert_to_stock_list(df)

        # 정리
        self._cleanup(df1, df2, df, tmp_fil1, tmp_fil2)

        self.logger.info(f"KOSPI 마스터 데이터 정제 완료: {len(result)}건")
        slack_send_msg(f"KOSPI 마스터 데이터 정제 완료: {len(result)}건", SLACK_CHANNEL)
        return result

    def _split_master_file(self, file_name: str, tmp_fil1: str, tmp_fil2: str):
        """마스터 파일을 Part1, Part2로 분리"""
        with open(tmp_fil1, mode="w", encoding='utf-8') as wf1, \
                open(tmp_fil2, mode="w", encoding='utf-8') as wf2, \
                open(file_name, mode="r", encoding='cp949') as f:
            for row in f:
                rf1 = row[0:len(row) - 228]
                rf1_1 = rf1[0:9].rstrip()
                rf1_2 = rf1[9:21].rstrip()
                rf1_3 = rf1[21:].strip()
                wf1.write(f"{rf1_1},{rf1_2},{rf1_3}\n")

                rf2 = row[-228:]
                wf2.write(rf2)

    def _load_part1(self, tmp_fil1: str) -> pd.DataFrame:
        """Part1 (기본 식별 정보) 로드"""
        part1_columns = ['short_code', 'standard_code', 'korean_name']
        return pd.read_csv(tmp_fil1, header=None, names=part1_columns, encoding='utf-8')

    def _load_part2(self, tmp_fil2: str) -> pd.DataFrame:
        """Part2 (상세 정보) 로드"""
        part2_columns = [
            'security_group_code', 'market_cap_scale', 'index_sector_large_category',
            'index_sector_medium_category', 'index_sector_small_category', 'venture_status',
            'low_liquidity', 'krx_stock', 'etp_type_code', 'krx100_status',
            'krx_automobiles', 'krx_semiconductors', 'krx_bio', 'krx_banks', 'spac_status',
            'krx_energy_chemicals', 'krx_steel', 'short_term_overheating_code', 'krx_media_telecom',
            'krx_construction', 'cautionary_stock', 'krx_securities', 'krx_shipbuilding',
            'krx_sector_insurance', 'krx_sector_transportation', 'market_index_status', 'reference_price',
            'trading_unit', 'after_hours_trading_unit', 'trading_halt', 'delisting_trade',
            'administered_stock', 'market_warning_code', 'warning_notice', 'unfaithful_disclosure',
            'backdoor_listing', 'lockup_code', 'par_value_change_code', 'capital_increase_code',
            'margin_ratio', 'credit_available', 'credit_period', 'previous_day_volume',
            'par_value', 'listing_date', 'listed_shares_thousands', 'capital_stock',
            'fiscal_year_end_month', 'ipo_price', 'preferred_stock_code', 'short_selling_overheating',
            'abnormal_surge', 'krx300_status',
            'kospi200_status', 'kospi100_status', 'kospi50_status',
            'revenue', 'operating_income', 'ordinary_income',
            'net_income', 'roe', 'base_year_month', 'market_cap', 'group_company_code',
            'company_credit_limit_exceeded', 'collateral_loan_available', 'stock_loan_available'
        ]

        field_specs = [
            2, 1, 4, 4, 4, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
            9, 5, 5, 1, 1, 1, 2, 1, 1, 1, 2, 2, 2, 3, 1, 3,
            12, 12, 8, 15, 21, 2, 7, 1, 1, 1,
            1,
            1, 1, 1,
            9, 9, 9, 5, 9, 8, 9, 2, 1, 1, 1, 1, 5
        ]

        return pd.read_fwf(tmp_fil2, widths=field_specs, names=part2_columns, encoding='utf-8')

    def _convert_to_stock_list(self, df: pd.DataFrame) -> List[KospiStockInfo]:
        """DataFrame을 KospiStockInfo 리스트로 변환"""
        return [KospiStockInfo(**row.to_dict()) for _, row in df.iterrows()]

    def _cleanup(self, df1, df2, df, tmp_fil1: str, tmp_fil2: str):
        """메모리 및 임시 파일 정리"""
        del df1, df2, df
        for path in (tmp_fil1, tmp_fil2):
            try:
                os.remove(path)
            except OSError:
                pass

    def save_to_db(self, stock_list: List[KospiStockInfo]):
        self.logger.info(f"======== KOSPI 종목 DB 저장 시작 (총 {len(stock_list)}건) ========")
        slack_send_msg(f"======== KOSPI 종목 DB 저장 시작 (총 {len(stock_list)}건) ========", SLACK_CHANNEL)
        insert_count = 0
        skip_count = 0
        error_count = 0

        with self.engine.begin() as conn:
            for stock in stock_list:
                try:
                    result = conn.execute(
                        text(SELECT_KOSPI_BY_SHORT_CODE),
                        {"short_code": stock.short_code}
                    )
                    if result.fetchone() is not None:
                        skip_count += 1
                        continue

                    params = {k: (None if isinstance(v, float) and math.isnan(v) else v)
                              for k, v in asdict(stock).items()}
                    conn.execute(text(INSERT_KOSPI_STOCK_INFO), params)
                    insert_count += 1
                    self.logger.info(f"KOSPI 종목 저장: {stock.short_code} ({stock.korean_name})")

                except Exception as e:
                    error_count += 1
                    self.logger.error(f"KOSPI 종목 저장 실패: {stock.short_code} ({stock.korean_name}) - {e}")
                    slack_send_msg(f"KOSPI 종목 저장 실패: {stock.short_code} ({stock.korean_name}) - {e}", SLACK_CHANNEL)

        summary = f"KOSPI DB 저장 완료: 신규={insert_count}, 스킵={skip_count}, 실패={error_count}"
        self.logger.info(summary)
        slack_send_msg(summary, SLACK_CHANNEL)


