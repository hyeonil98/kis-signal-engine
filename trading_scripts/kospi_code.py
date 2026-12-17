'''코스피주식종목코드(kospi_code.mst) 정제 파이썬 파일'''
import logging
import sys
import urllib.request
import ssl
import zipfile
import os

# db_utils.db_manager에서 engine을 import합니다.
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from common_utils.slack_utils import slack_send_msg
from db_utils.db_manager import engine
from common_utils.log_config import set_logging
import pandas as pd
from sqlalchemy import text
from sqlalchemy.types import Integer, String
from dotenv import load_dotenv

load_dotenv()
logger = set_logging('trading')

class KospiCollector:
    def __init__(self):
        self.base_dir = os.getenv("STOCK_FILE_PATH")
        self.slack_channel_name = "자동매매"

    def _progress(self):
        logger.info(f"======== 코스피 종목 수집 배치를 시작합니다 ========")
        slack_send_msg(f"======== 코스피 종목 수집 배치를 시작합니다 ======== {self.base_dir}", self.slack_channel_name)
        logger.info("base_dir : "+self.base_dir)
        self.kospi_master_download()
        df = self.get_kospi_master_dataframe()
        self.__save_to_db(df)
        self.__save_to_excel(df)

        logger.info(f"======== 코스피 종목 수집 배치를 종료합니다 ========")
        slack_send_msg(f"======== 코스피 종목 수집 배치를 종료합니다 ========", self.slack_channel_name)

    def kospi_master_download(self, verbose=False):
        """
        코스피 마스터 파일을 다운로드하고 압축 해제합니다.
        """
        cwd = os.getcwd()
        if (verbose): print(f"current directory is {cwd}")
        # SSL 인증서 오류 방지
        ssl._create_default_https_context = ssl._create_unverified_context

        # 코스피 마스터 파일 다운로드
        urllib.request.urlretrieve("https://new.real.download.dws.co.kr/common/master/kospi_code.mst.zip",
                                   self.base_dir + "/kospi_code.zip")

        os.chdir(self.base_dir)
        if (verbose): print(f"change directory to {self.base_dir}")
        zip_file_path = os.path.join(self.base_dir, 'kospi_code.zip')
        kospi_zip = zipfile.ZipFile(zip_file_path)
        kospi_zip.extractall()

        kospi_zip.close()
        #
        # if os.path.exists("kospi_code.zip"):
        #     os.remove("kospi_code.zip")


    def get_kospi_master_dataframe(self):
        """
        로컬 코스피 마스터 파일을 정제하여 DataFrame으로 반환합니다.
        """
        file_name = os.path.join(self.base_dir, "kospi_code.mst")
        tmp_fil1 = os.path.join(self.base_dir, "kospi_code_part1.tmp")
        tmp_fil2 = os.path.join(self.base_dir, "kospi_code_part2.tmp")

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
        # KOSPI용 필드 구조 (총 64개 컬럼, 227바이트)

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

        # field_specs 조정: 총 227바이트, 67개 필드
        field_specs = [
            2, 1, 4, 4, 4, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,  # 24개 = 38바이트
            9, 5, 5, 1, 1, 1, 2, 1, 1, 1, 2, 2, 2, 3, 1, 3,  # 16개 = 40바이트 (총 78)
            12, 12, 8, 15, 21, 2, 7, 1, 1, 1,  # 10개 = 80바이트 (총 158)
            1,  # krx300_status = 1바이트 (총 159)
            1, 1, 1,  # kospi200/100/50 = 3바이트 (총 162)
            9, 9, 9, 5, 9, 8, 9, 2, 1, 1, 1, 1, 5   # 13개 = 69바이트 (총 227)
        ]

        # Final fix applied.

        df2 = pd.read_fwf(tmp_fil2, widths=field_specs, names=part2_columns, encoding='utf-8')

        # 2개의 데이터프레임 병합
        df = pd.merge(df1, df2, how='outer', left_index=True, right_index=True)

        # 임시 파일 삭제
        del (df1)
        del (df2)
        os.remove(tmp_fil1)
        os.remove(tmp_fil2)

        logger.info("Done: 코스피 마스터 데이터 정제 완료")
        slack_send_msg("Done: 코스피 마스터 데이터 정제 완료", self.slack_channel_name)

        return df

    def __save_to_db(self, df):
        """
        DataFrame을 DB에 Upsert 방식으로 저장합니다.
        short_code와 standard_code를 기준으로 중복을 판단합니다.
        """
        try:
            # DataFrame 복사 (원본 변경 방지)
            df_copy = df.copy()
            table_name = 'kospi_stock_info'
            temp_table_name = f'{table_name}_temp'

            with engine.begin() as conn:
                # 1. 임시 테이블에 새 데이터 저장
                # short_code와 standard_code를 VARCHAR로 명시
                dtype_dict = {
                    'short_code': String(20),
                    'standard_code': String(20)
                }
                df_copy.to_sql(
                    name=temp_table_name,
                    con=conn,
                    if_exists='replace',
                    index=False,
                    dtype=dtype_dict
                )

                # 2. 본 테이블이 존재하는지 확인
                result = conn.execute(text(f"""
                    SELECT COUNT(*)
                    FROM information_schema.tables
                    WHERE table_schema = DATABASE()
                    AND table_name = '{table_name}'
                """))
                table_exists = result.scalar() > 0

                if not table_exists:
                    # 테이블이 없으면 임시 테이블을 본 테이블로 이름 변경
                    conn.execute(text(f"RENAME TABLE {temp_table_name} TO {table_name}"))

                    # UNIQUE KEY 추가 (키 길이 명시)
                    conn.execute(text(f"""
                        ALTER TABLE {table_name}
                        ADD UNIQUE KEY uk_codes (short_code(20), standard_code(20))
                    """))

                    logger.info(f"DB 저장 완료: '{table_name}' 테이블 생성 및 {len(df_copy)}개 레코드 저장됨")
                else:
                    # 3. 기존 테이블의 컬럼 타입을 VARCHAR로 변경
                    try:
                        conn.execute(text(f"""
                            ALTER TABLE {table_name}
                            MODIFY COLUMN short_code VARCHAR(20),
                            MODIFY COLUMN standard_code VARCHAR(20)
                        """))
                        logger.info(f"컬럼 타입을 VARCHAR로 변경 완료")
                    except Exception as e:
                        logger.warning(f"컬럼 타입 변경 시도 중 에러 (이미 VARCHAR일 수 있음): {e}")

                    # 4. UNIQUE KEY 추가 (이미 있으면 무시)
                    try:
                        conn.execute(text(f"""
                            ALTER TABLE {table_name}
                            ADD UNIQUE KEY uk_codes (short_code(20), standard_code(20))
                        """))
                        logger.info(f"UNIQUE KEY 추가 완료")
                    except Exception as e:
                        logger.warning(f"UNIQUE KEY 추가 시도 중 에러 (이미 존재할 수 있음): {e}")

                    # 5. UPSERT 실행 (기존 레코드는 업데이트, 새 레코드는 삽입)
                    # 컬럼 목록 생성 (short_code, standard_code는 제외)
                    update_columns = [col for col in df_copy.columns if col not in ['short_code', 'standard_code']]
                    update_clause = ', '.join([f"{col}=VALUES({col})" for col in update_columns])

                    conn.execute(text(f"""
                        INSERT INTO {table_name}
                        SELECT * FROM {temp_table_name}
                        ON DUPLICATE KEY UPDATE {update_clause}
                    """))

                    # 임시 테이블 삭제
                    conn.execute(text(f"DROP TABLE IF EXISTS {temp_table_name}"))

                    logger.info(f"DB Upsert 완료: '{table_name}' 테이블에 {len(df_copy)}개 레코드 처리됨")

            slack_send_msg(f"DB 저장 완료: '{table_name}' 테이블에 {len(df_copy)}개 레코드 처리됨", self.slack_channel_name)
            print(f"DB 저장 완료: '{table_name}' 테이블에 {len(df_copy)}개 레코드 처리됨")

        except Exception as e:
            logger.error(f"DB 저장 실패: {e}")
            slack_send_msg(f"DB 저장 실패: {e}", self.slack_channel_name)
            print(f"DB 저장 실패: {e}")
            raise

    def __save_to_excel(self, df):
        """
        DataFrame을 엑셀 파일로 저장합니다.
        """
        try:
            output_path = os.path.join(self.base_dir, 'kospi_code.xlsx')
            df.to_excel(output_path, index=False)
            logger.info(f"엑셀 파일 저장 완료: {output_path}")
            slack_send_msg(f"엑셀 파일 저장 완료: {output_path}", self.slack_channel_name)
            print(f"엑셀 파일 저장 완료: {output_path}")
        except Exception as e:
            logger.error(f"엑셀 파일 저장 실패: {e}")
            slack_send_msg(f"엑셀 파일 저장 실패: {e}", self.slack_channel_name)
            print(f"엑셀 파일 저장 실패: {e}")
