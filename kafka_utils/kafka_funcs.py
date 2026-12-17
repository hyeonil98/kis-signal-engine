import datetime
import os
import time
from pathlib import Path

import requests
from kafka import KafkaConsumer, KafkaProducer
import json
from dotenv import load_dotenv
from kafka.errors import KafkaError
from sqlalchemy import text

from common_utils.log_config import set_logging
from common_utils.slack_utils import slack_send_msg
from db_utils.db_info import SELECT_KOSPI_SHORT_CODE, SELECT_KOSDAQ_SHORT_CODE, UPSERT_DAILY_STOCK, \
    UPSERT_DAILY_STOCK_PRICES
from db_utils.db_manager import engine

load_dotenv()
logger = set_logging('trading')

class KafkaProcessor:
    def __init__(self, topic_name: str, group_id: str):
        self.producer = KafkaProducer(
            bootstrap_servers=os.getenv('BROKER_SERVER'),
            value_serializer=lambda v: json.dumps(v).encode('utf-8')
        )
        self.consumer = KafkaConsumer(
            topic_name,
            bootstrap_servers=os.getenv('BROKER_SERVER'),
            group_id=group_id,
            auto_offset_reset='latest',  # 'earliest'로 설정하면 토픽의 가장 처음부터 메시지를 읽어옵니다.
            value_deserializer=lambda m: json.loads(m.decode('utf-8'))
        )
        self.topic_name = topic_name
        self.group_id = group_id
        self.engine = engine
        self.id = os.getenv("LOGIN_ID")
        self.appkey = os.getenv("APP_KEY")
        self.secretkey = os.getenv("SECRET_KEY")
        self.account = os.getenv("ACCOUNT_NUMBER")
        self.token_path = Path(__file__).parent / f"access_token.json"
        self.api_url = os.getenv("API_URL") + "/uapi/domestic-stock/v1/quotations/inquire-daily-itemchartprice"
        self.token_pub_url = os.getenv("API_URL") + "/oauth2/tokenP"
        self.tr_id = "FHKST03010100"
        self.engine = engine
        self.chart_data = None
        self.slack_channel_name = "자동매매"

    def create_consumer(self, messages: list):
        try:
            for message in messages:
                data = {'short_code': message, 'timestamp': time.time()}

                # 메시지를 지정된 토픽으로 전송
                future = self.producer.send(self.topic_name, value=data)

                # 전송 성공 여부 확인 (선택 사항)
                record_metadata = future.get(timeout=10)

                print(
                    f"➡️ 메시지 전송 성공: 토픽='{record_metadata.topic}', 파티션={record_metadata.partition}, 오프셋={record_metadata.offset}, 데이터={message}")
                time.sleep(0.1)  # 1초 간격으로 전송

            self.producer.flush()  # 남아있는 메시지를 모두 보냄
            print("✅ 메시지 전송 완료 및 Producer 종료.")
        except KafkaError as e:
            print(f"❌ Kafka 연결 또는 수신 오류 발생: {e}")
            print("💡 Kafka 서버(Broker)가 실행 중인지, 주소(localhost:9092)가 올바른지 확인해주세요.")

    def _progress(self):
        logger.info(f"======== 종목 가격 수집 배치를 시작합니다 ========")
        try:
            slack_send_msg(f"======== 종목 가격 수집 배치를 시작합니다 ========", self.slack_channel_name)
        except Exception as e:
            print(e)
        kospi_short_code_list = self.__get_kospi_short_code()
        # self.create_consumer(kospi_short_code_list)
        self.wait_until_queue_empty()
        # self.__start_batch(kospi_short_code_list)

        kosdaq_short_code_list = self.__get_kosdaq_short_code()
        # self.create_consumer(kosdaq_short_code_list)
        self.wait_until_queue_empty()

        logger.info(f"======== 종목 가격 수집 배치를 종료합니다 ========")
        slack_send_msg(f"======== 종목 가격 수집 배치를 종료합니다 ========", self.slack_channel_name)

    def wait_until_queue_empty(self, check_interval=5, max_wait_time=3600):
        """
        Kafka 큐가 빌 때까지 대기

        Args:
            check_interval: 확인 주기 (초)
            max_wait_time: 최대 대기 시간 (초)
        """
        start_time = time.time()

        while True:
            # 최대 대기 시간 체크
            elapsed_time = time.time() - start_time
            if elapsed_time > max_wait_time:
                logger.warning(f"최대 대기 시간 초과: {max_wait_time}초")
                break

            # Consumer lag 확인
            lag = self.get_consumer_lag()
            print(lag)
            time.sleep(check_interval)
            if lag == 0:
                print("모든 메시지 처리 완료")
                logger.info("모든 메시지 처리 완료")
                break

            print(f"남은 메시지: {lag}개, 대기 중... ({elapsed_time:.0f}초 경과)")
            logger.info(f"남은 메시지: {lag}개, 대기 중... ({elapsed_time:.0f}초 경과)")
            time.sleep(check_interval)

    def get_consumer_lag(self):
        """Consumer의 lag (처리되지 않은 메시지 수) 확인"""
        try:
            # 현재 할당된 파티션 가져오기
            partitions = self.consumer.assignment()

            if not partitions:
                logger.warning("할당된 파티션 없음")
                return 0

            total_lag = 0

            for partition in partitions:
                # 파티션의 마지막 오프셋
                end_offset = self.consumer.end_offsets([partition])[partition]

                # 현재 커밋된 오프셋
                committed = self.consumer.committed(partition)
                current_offset = committed if committed is not None else 0

                # Lag 계산
                lag = end_offset - current_offset
                total_lag += lag

                print(f"Partition {partition.partition}: lag={lag} (end={end_offset}, current={current_offset})")
                logger.debug(f"Partition {partition.partition}: lag={lag} (end={end_offset}, current={current_offset})")

            return total_lag

        except Exception as e:
            logger.error(f"Lag 확인 중 오류: {e}")
            return -1  # 오류 발생 시 -1 반환

    def _remove_expiration_token(self):
        logger.info(f"Removing expired token")
        token_list = [file for file in Path(__file__).parent.glob('*.json')]
        date_str = datetime.datetime.now().strftime('%Y%m%d')
        for token in token_list:
            if date_str not in token.name:
                os.remove(token)
                logger.info(f"Token removed from {token.name}")

    def __check_token(self):
        if not self.token_path.exists():
            self._remove_expiration_token()
            expired = self.__get_expiration()
            if expired is None: expired = (datetime.datetime.now() - datetime.timedelta(days=1)).strftime('%Y%m%d')
            now_str = datetime.datetime.now().strftime('%Y%m%d')
            if expired < now_str:
                self.__pub_token()
                logger.info(f"Token loaded from {self.token_path}")

    def __get_expiration(self):
        try:
            with open(self.token_path, "r") as f:
                json_data = json.load(f)
                return json_data["access_token_token_expired"]
        except Exception as e:
            return None

    def __pub_token(self):
        body = {
            "grant_type": "client_credentials",
            "appkey": self.appkey,
            "appsecret": self.secretkey
        }
        response = requests.post(url=self.token_pub_url, json=body)
        with open(self.token_path, "w") as f:
            json.dump(response.json(), f)


    def __get_kospi_short_code(self):
        logger.info(f"Getting kospi short code")
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text(SELECT_KOSPI_SHORT_CODE))
                rows = result.fetchall()

                # 결과를 리스트로 변환 (short_code만 추출)
                short_codes = [row[0] for row in rows]

                logger.info(f"KOSPI 종목 코드 {len(short_codes)}개 조회 완료")
                slack_send_msg(f"KOSPI 종목 코드 {len(short_codes)}개 조회 완료", self.slack_channel_name)
                return short_codes

        except Exception as e:
            logger.error(f"KOSPI 종목 코드 조회 실패: {e}")
            slack_send_msg(f"KOSPI 종목 코드 조회 실패: {e}", self.slack_channel_name)
            return []

    def __get_kosdaq_short_code(self):
        logger.info(f"Getting kospi short code")
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text(SELECT_KOSDAQ_SHORT_CODE))
                rows = result.fetchall()

                short_codes = [row[0] for row in rows]

                logger.info(f"KOSDAQ 종목 코드 {len(short_codes)}개 조회 완료")
                slack_send_msg(f"KOSDAQ 종목 코드 {len(short_codes)}개 조회 완료", self.slack_channel_name)
                return short_codes

        except Exception as e:
            logger.error(f"KOSDAQ 종목 코드 조회 실패: {e}")
            slack_send_msg(f"KOSDAQ 종목 코드 조회 실패: {e}", self.slack_channel_name)
            return []

    def __start_batch(self, _list: list):
        interval = 100
        for short_code in _list:
            logger.info(f"======== 종목 코드 {short_code} 가격 정보 조회를 시작합니다 ========")
            slack_send_msg(f"======== 종목 코드 {short_code} 가격 정보 조회를 시작합니다 ========", self.slack_channel_name)
            for i in range(100):
                self.__check_token()
                input_date_2 = datetime.datetime.now() - datetime.timedelta(days=interval * i)
                if i > 0:
                    input_date_2 = input_date_2 - datetime.timedelta(days=1)
                input_date_1 = input_date_2 - datetime.timedelta(days=interval - 1)
                logger.info(f"조회 범위 : {input_date_1} ~ {input_date_2}")
                slack_send_msg(f"조회 범위 : [{input_date_1.strftime('%Y%m%d')} ~ {input_date_2.strftime('%Y%m%d')}]",
                               self.slack_channel_name)

                data = self.__get_stock_chart_data(short_code, input_date_1.strftime('%Y%m%d'),
                                                   input_date_2.strftime('%Y%m%d'))
                time.sleep(3)
                self.chart_data = ChartData(data)

                output1_model = self.chart_data.output1_model(short_code)
                self.__save_output1(output1_model)

                logger.info(f"종목 명 : {output1_model.get("hts_kor_isnm")} | 종목 코드 {short_code} 조회 성공")
                slack_send_msg(f"종목 명 : {output1_model.get("hts_kor_isnm")} | 종목 코드 {short_code} 조회 성공",
                               self.slack_channel_name)

                if len(self.chart_data.get_output2()) == 0:
                    break

                output2_model = self.chart_data.output2_model(short_code)
                self.__save_output2(output2_model)

    def __get_stock_chart_data(self, short_code: str, input_date_1: str, input_date_2: str):
        logger.info(f"Getting stock chart data for {short_code}")
        access_token = self.__get_access_token()
        header = self.__get_stock_chart_header(access_token)
        data = None
        params = {
            "FID_COND_MRKT_DIV_CODE": "UN",
            "FID_INPUT_ISCD": short_code,
            "FID_INPUT_DATE_1": input_date_1,
            "FID_INPUT_DATE_2": input_date_2,
            "FID_PERIOD_DIV_CODE": "D",
            "FID_ORG_ADJ_PRC": "1"
        }
        response = requests.get(self.api_url, headers=header, params=params)
        if response.status_code == 200:
            data = response.json()
        else:
            logger.error(f"error getting stock chart data for {short_code} : {response.json()}")
        return data

    def __get_stock_chart_header(self, access_token: str):
        logger.info(f"Getting stock chart header")

        header = {
            "Content-Type": "application/json",
            "appkey": self.appkey,
            "appsecret": self.secretkey,
            "tr_id": self.tr_id,
            "authorization": f"Bearer {access_token}",
            "custtype": "P"
        }
        return header

    def __get_access_token(self):
        if not self.token_path.exists():
            self.__pub_token()
            logger.info(f"Token loaded from {self.token_path}")

        with open(self.token_path, "r") as f:
            token = json.load(f)
            return token["access_token"]

    def __pub_token(self):
        body = self.__get_pub_token_body()
        response = requests.post(url=self.token_pub_url, json=body)
        with open(self.token_path, "w") as f:
            json.dump(response.json(), f)

    def __get_pub_token_body(self):
        return {
            "grant_type": "client_credentials",
            "appkey": self.appkey,
            "appsecret": self.secretkey,
        }

    def __save_output1(self, output1):
        try:
            with self.engine.begin() as conn:  # begin()을 사용하면 자동 commit
                conn.execute(text(UPSERT_DAILY_STOCK), output1)

            logger.info(f"Successfully saved {len(output1)} records for output2")

        except Exception as e:
            logger.error(f"Error saving stock data output1: {e}")
            raise

    def __save_output2(self, output2):
        try:
            with self.engine.begin() as conn:  # begin()을 사용하면 자동 commit
                for record in output2:
                    conn.execute(text(UPSERT_DAILY_STOCK_PRICES), record)

            logger.info(f"Successfully saved {len(output2)} records for output2")

        except Exception as e:
            logger.error(f"Error saving stock data output2: {e}")
            raise

class ChartData:
    def __init__(self, data):
        self.output1 = data.get("output1")
        self.output2 = data.get("output2")

    def get_output1(self):
        return self.output1

    def get_output2(self):
        return self.output2

    def output1_model(self, short_code):
        """
        output1 데이터를 DB 저장용 모델로 변환합니다.

        Args:
            short_code (str): 종목 코드

        Returns:
            dict: DB 저장용 딕셔너리
        """
        return {
            "short_code": short_code,  # 종목 코드 추가
            "prdy_vrss": self.output1.get("prdy_vrss"),
            "prdy_vrss_sign": self.output1.get("prdy_vrss_sign"),
            "prdy_ctrt": self.output1.get("prdy_ctrt"),
            "stck_prdy_clpr": self.output1.get("stck_prdy_clpr"),
            "acml_vol": self.output1.get("acml_vol"),
            "acml_tr_pbmn": self.output1.get("acml_tr_pbmn"),
            "hts_kor_isnm": self.output1.get("hts_kor_isnm"),
            "stck_prpr": self.output1.get("stck_prpr"),
            "stck_shrn_iscd": self.output1.get("stck_shrn_iscd"),
            "prdy_vol": self.output1.get("prdy_vol"),
            "stck_mxpr": self.output1.get("stck_mxpr"),
            "stck_llam": self.output1.get("stck_llam"),
            "stck_oprc": self.output1.get("stck_oprc"),
            "stck_hgpr": self.output1.get("stck_hgpr"),
            "stck_lwpr": self.output1.get("stck_lwpr"),
            "stck_prdy_oprc": self.output1.get("stck_prdy_oprc"),
            "stck_prdy_hgpr": self.output1.get("stck_prdy_hgpr"),
            "stck_prdy_lwpr": self.output1.get("stck_prdy_lwpr"),
            "askp": self.output1.get("askp"),
            "bidp": self.output1.get("bidp"),
            "prdy_vrss_vol": self.output1.get("prdy_vrss_vol"),
            "vol_tnrt": self.output1.get("vol_tnrt"),
            "stck_fcam": self.output1.get("stck_fcam"),
            "lstn_stcn": self.output1.get("lstn_stcn"),
            "cpfn": self.output1.get("cpfn"),
            "hts_avls": self.output1.get("hts_avls"),
            "per": self.output1.get("per"),
            "eps": self.output1.get("eps"),
            "pbr": self.output1.get("pbr"),
            "itewhol_loan_rmnd_ratem": self.output1.get("itewhol_loan_rmnd_ratem"),
            "created_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

    def output2_model(self, short_code):
        result = []
        for data in self.output2:
            result.append({
                # 필수 키
                "short_code": short_code,
                "stck_bsop_date": data.get("stck_bsop_date"),  # 주식 영업 일자 (DATE)

                # 가격 및 거래 정보
                "stck_clpr": data.get("stck_clpr"),  # 종가 (INT)
                "stck_oprc": data.get("stck_oprc"),  # 시가 (INT)
                "stck_hgpr": data.get("stck_hgpr"),  # 고가 (INT)
                "stck_lwpr": data.get("stck_lwpr"),  # 저가 (INT)
                "acml_vol": data.get("acml_vol"),  # 누적 거래량 (BIGINT)
                "acml_tr_pbmn": data.get("acml_tr_pbmn"),  # 누적 거래 대금 (BIGINT)

                # 변동 및 정정 정보
                "flng_cls_code": data.get("flng_cls_code"),  # 변동성 완화 장치 발동 코드 (CHAR 2)
                "prtt_rate": data.get("prtt_rate"),  # 현재가 대비 등락률 (%) (DECIMAL)
                "mod_yn": data.get("mod_yn"),  # 수정 여부 (Y/N) (CHAR 1)
                "prdy_vrss_sign": data.get("prdy_vrss_sign"),  # 전일 대비 부호 (CHAR 1)
                "prdy_vrss": data.get("prdy_vrss"),  # 전일 대비 (절대값) (INT)
                "revl_issu_reas": data.get("revl_issu_reas"),  # 정정발표 사유 (VARCHAR 255)
                "created_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
        return result



if __name__ == '__main__':
    topic_name = 'batch_stock'
    group_id = 1
    producer = KafkaProcessor(topic_name=topic_name, group_id=group_id)
    producer._progress()