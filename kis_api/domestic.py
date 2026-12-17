"""[국내주식] KIS Open API

**이 파일은 생성됐다. 직접 고치지 말 것** — `python korea/kis_api/_generate.py` 가 다시 만든다.
원본은 KIS 공식 샘플 `korea/examples_llm/` 이다.
"""

from __future__ import annotations

from kis_api._client import KISOpenAPIBase



class DomesticStockAPI(KISOpenAPIBase):
    """[국내주식] KIS Open API — 157개. 메서드 이름은 KIS 공식 샘플의 함수명과 같다."""

    def compare_stocks(self, fid_cond_scr_div_code: str, fid_input_iscd: str) -> dict:
        """ELW 비교대상종목조회

        [국내주식] ELW시세

        GET `/uapi/elw/v1/quotations/compare-stocks`
        TR: FHKEW151701C0
        샘플: korea/examples_llm/elw/compare_stocks

        Args:
            fid_cond_scr_div_code: [필수] 조건화면분류코드
            fid_input_iscd: [필수] 입력종목코드
        """
        return self._call('elw.compare_stocks', {
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
        })

    def cond_search(self, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_rank_sort_cls_code: str, fid_input_cnt_1: str, fid_rank_sort_cls_code_2: str = '', fid_input_cnt_2: str = '', fid_rank_sort_cls_code_3: str = '', fid_input_cnt_3: str = '', fid_trgt_cls_code: str = '', fid_input_iscd: str = '', fid_unas_input_iscd: str = '', fid_mrkt_cls_code: str = '', fid_input_date_1: str = '', fid_input_date_2: str = '', fid_input_iscd_2: str = '', fid_etc_cls_code: str = '', fid_input_rmnn_dynu_1: str = '', fid_input_rmnn_dynu_2: str = '', fid_prpr_cnt1: str = '', fid_prpr_cnt2: str = '', fid_rsfl_rate1: str = '', fid_rsfl_rate2: str = '', fid_vol1: str = '', fid_vol2: str = '', fid_aply_rang_prc_1: str = '', fid_aply_rang_prc_2: str = '', fid_lvrg_val1: str = '', fid_lvrg_val2: str = '', fid_vol3: str = '', fid_vol4: str = '', fid_ints_vltl1: str = '', fid_ints_vltl2: str = '', fid_prmm_val1: str = '', fid_prmm_val2: str = '', fid_gear1: str = '', fid_gear2: str = '', fid_prls_qryr_rate1: str = '', fid_prls_qryr_rate2: str = '', fid_delta1: str = '', fid_delta2: str = '', fid_acpr1: str = '', fid_acpr2: str = '', fid_stck_cnvr_rate1: str = '', fid_stck_cnvr_rate2: str = '', fid_div_cls_code: str = '', fid_prit1: str = '', fid_prit2: str = '', fid_cfp1: str = '', fid_cfp2: str = '', fid_input_nmix_price_1: str = '', fid_input_nmix_price_2: str = '', fid_egea_val1: str = '', fid_egea_val2: str = '', fid_input_dvdn_ert: str = '', fid_input_hist_vltl: str = '', fid_theta1: str = '', fid_theta2: str = '') -> dict:
        """ELW 종목검색

        ELW 종목검색 API를 호출하여 조건에 맞는 ELW 종목 정보를 조회합니다.

        GET `/uapi/elw/v1/quotations/cond-search`
        TR: FHKEW15100000
        샘플: korea/examples_llm/elw/cond_search

        Args:
            fid_cond_mrkt_div_code: [필수] 조건시장분류코드 (필수)
            fid_cond_scr_div_code: [필수] 조건화면분류코드 (필수)
            fid_rank_sort_cls_code: [필수] 순위정렬구분코드 (필수)
            fid_input_cnt_1: [필수] 입력수1 (필수)
            fid_rank_sort_cls_code_2: 순위정렬구분코드2 (선택)
            fid_input_cnt_2: 입력수2 (선택)
            fid_rank_sort_cls_code_3: 순위정렬구분코드3 (선택)
            fid_input_cnt_3: 입력수3 (선택)
            fid_trgt_cls_code: 대상구분코드 (선택)
            fid_input_iscd: 입력종목코드 (선택 - 전체 허용)
            fid_unas_input_iscd: 기초자산입력종목코드 (선택)
            fid_mrkt_cls_code: 시장구분코드 (선택 - 전체 허용)
            fid_input_date_1: 입력날짜1 (선택 - 전체 허용)
            fid_input_date_2: 입력날짜2 (선택 - 전체 허용)
            fid_input_iscd_2: 입력종목코드2 (선택)
            fid_etc_cls_code: 기타구분코드 (선택 - 전체 허용)
            fid_input_rmnn_dynu_1: 입력잔존일수1 (선택 - 이상값)
            fid_input_rmnn_dynu_2: 입력잔존일수2 (선택 - 이하값)
            fid_prpr_cnt1: 현재가수1 (선택 - 이상값)
            fid_prpr_cnt2: 현재가수2 (선택 - 이하값)
            fid_rsfl_rate1: 등락비율1 (선택 - 이상값)
            fid_rsfl_rate2: 등락비율2 (선택 - 이하값)
            fid_vol1: 거래량1 (선택 - 이상값)
            fid_vol2: 거래량2 (선택 - 이하값)
            fid_aply_rang_prc_1: 적용범위가격1 (선택)
            fid_aply_rang_prc_2: 적용범위가격2 (선택)
            fid_lvrg_val1: 레버리지값1 (선택)
            fid_lvrg_val2: 레버리지값2 (선택)
            fid_vol3: 거래량3 (선택)
            fid_vol4: 거래량4 (선택)
            fid_ints_vltl1: 내재변동성1 (선택 - 이상값)
            fid_ints_vltl2: 내재변동성2 (선택 - 이하값)
            fid_prmm_val1: 프리미엄값1 (선택 - 이상값)
            fid_prmm_val2: 프리미엄값2 (선택 - 이하값)
            fid_gear1: 기어링1 (선택 - 이상값)
            fid_gear2: 기어링2 (선택 - 이하값)
            fid_prls_qryr_rate1: 손익분기비율1 (선택 - 이상값)
            fid_prls_qryr_rate2: 손익분기비율2 (선택 - 이하값)
            fid_delta1: 델타1 (선택 - 이상값)
            fid_delta2: 델타2 (선택 - 이하값)
            fid_acpr1: 행사가1 (선택)
            fid_acpr2: 행사가2 (선택)
            fid_stck_cnvr_rate1: 주식전환비율1 (선택 - 이상값)
            fid_stck_cnvr_rate2: 주식전환비율2 (선택 - 이하값)
            fid_div_cls_code: 분류구분코드 (선택)
            fid_prit1: 패리티1 (선택 - 이상값)
            fid_prit2: 패리티2 (선택 - 이하값)
            fid_cfp1: 자본지지점1 (선택 - 이상값)
            fid_cfp2: 자본지지점2 (선택 - 이하값)
            fid_input_nmix_price_1: 지수가격1 (선택 - 이상값)
            fid_input_nmix_price_2: 지수가격2 (선택 - 이하값)
            fid_egea_val1: E기어링값1 (선택 - 이상값)
            fid_egea_val2: E기어링값2 (선택 - 이하값)
            fid_input_dvdn_ert: 배당수익율 (선택 - 이상값)
            fid_input_hist_vltl: 역사적변동성 (선택 - 이하값)
            fid_theta1: 세타1 (선택 - 이상값)
            fid_theta2: 세타2 (선택 - 이하값)
        """
        return self._call('elw.cond_search', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_RANK_SORT_CLS_CODE': fid_rank_sort_cls_code,
            'FID_INPUT_CNT_1': fid_input_cnt_1,
            'FID_RANK_SORT_CLS_CODE_2': fid_rank_sort_cls_code_2,
            'FID_INPUT_CNT_2': fid_input_cnt_2,
            'FID_RANK_SORT_CLS_CODE_3': fid_rank_sort_cls_code_3,
            'FID_INPUT_CNT_3': fid_input_cnt_3,
            'FID_TRGT_CLS_CODE': fid_trgt_cls_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_UNAS_INPUT_ISCD': fid_unas_input_iscd,
            'FID_MRKT_CLS_CODE': fid_mrkt_cls_code,
            'FID_INPUT_DATE_1': fid_input_date_1,
            'FID_INPUT_DATE_2': fid_input_date_2,
            'FID_INPUT_ISCD_2': fid_input_iscd_2,
            'FID_ETC_CLS_CODE': fid_etc_cls_code,
            'FID_INPUT_RMNN_DYNU_1': fid_input_rmnn_dynu_1,
            'FID_INPUT_RMNN_DYNU_2': fid_input_rmnn_dynu_2,
            'FID_PRPR_CNT1': fid_prpr_cnt1,
            'FID_PRPR_CNT2': fid_prpr_cnt2,
            'FID_RSFL_RATE1': fid_rsfl_rate1,
            'FID_RSFL_RATE2': fid_rsfl_rate2,
            'FID_VOL1': fid_vol1,
            'FID_VOL2': fid_vol2,
            'FID_APLY_RANG_PRC_1': fid_aply_rang_prc_1,
            'FID_APLY_RANG_PRC_2': fid_aply_rang_prc_2,
            'FID_LVRG_VAL1': fid_lvrg_val1,
            'FID_LVRG_VAL2': fid_lvrg_val2,
            'FID_VOL3': fid_vol3,
            'FID_VOL4': fid_vol4,
            'FID_INTS_VLTL1': fid_ints_vltl1,
            'FID_INTS_VLTL2': fid_ints_vltl2,
            'FID_PRMM_VAL1': fid_prmm_val1,
            'FID_PRMM_VAL2': fid_prmm_val2,
            'FID_GEAR1': fid_gear1,
            'FID_GEAR2': fid_gear2,
            'FID_PRLS_QRYR_RATE1': fid_prls_qryr_rate1,
            'FID_PRLS_QRYR_RATE2': fid_prls_qryr_rate2,
            'FID_DELTA1': fid_delta1,
            'FID_DELTA2': fid_delta2,
            'FID_ACPR1': fid_acpr1,
            'FID_ACPR2': fid_acpr2,
            'FID_STCK_CNVR_RATE1': fid_stck_cnvr_rate1,
            'FID_STCK_CNVR_RATE2': fid_stck_cnvr_rate2,
            'FID_DIV_CLS_CODE': fid_div_cls_code,
            'FID_PRIT1': fid_prit1,
            'FID_PRIT2': fid_prit2,
            'FID_CFP1': fid_cfp1,
            'FID_CFP2': fid_cfp2,
            'FID_INPUT_NMIX_PRICE_1': fid_input_nmix_price_1,
            'FID_INPUT_NMIX_PRICE_2': fid_input_nmix_price_2,
            'FID_EGEA_VAL1': fid_egea_val1,
            'FID_EGEA_VAL2': fid_egea_val2,
            'FID_INPUT_DVDN_ERT': fid_input_dvdn_ert,
            'FID_INPUT_HIST_VLTL': fid_input_hist_vltl,
            'FID_THETA1': fid_theta1,
            'FID_THETA2': fid_theta2,
        })

    def expiration_stocks(self, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_input_date_1: str, fid_input_date_2: str, fid_div_cls_code: str, fid_etc_cls_code: str, fid_unas_input_iscd: str, fid_input_iscd_2: str, fid_blng_cls_code: str, fid_input_option_1: str) -> dict:
        """ELW 만기예정/만기종목

        [국내주식] ELW시세

        GET `/uapi/elw/v1/quotations/expiration-stocks`
        TR: FHKEW154700C0
        샘플: korea/examples_llm/elw/expiration_stocks

        Args:
            fid_cond_mrkt_div_code: [필수] 조건시장분류코드
            fid_cond_scr_div_code: [필수] 조건화면분류코드
            fid_input_date_1: [필수] 입력날짜1
            fid_input_date_2: [필수] 입력날짜2
            fid_div_cls_code: [필수] 분류구분코드
            fid_etc_cls_code: [필수] 기타구분코드
            fid_unas_input_iscd: [필수] 기초자산입력종목코드
            fid_input_iscd_2: [필수] 발행회사코드
            fid_blng_cls_code: [필수] 결제방법
            fid_input_option_1: [필수] 입력옵션1
        """
        return self._call('elw.expiration_stocks', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_INPUT_DATE_1': fid_input_date_1,
            'FID_INPUT_DATE_2': fid_input_date_2,
            'FID_DIV_CLS_CODE': fid_div_cls_code,
            'FID_ETC_CLS_CODE': fid_etc_cls_code,
            'FID_UNAS_INPUT_ISCD': fid_unas_input_iscd,
            'FID_INPUT_ISCD_2': fid_input_iscd_2,
            'FID_BLNG_CLS_CODE': fid_blng_cls_code,
            'FID_INPUT_OPTION_1': fid_input_option_1,
        })

    def indicator(self, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_unas_input_iscd: str, fid_input_iscd: str, fid_div_cls_code: str, fid_input_price_1: str, fid_input_price_2: str, fid_input_vol_1: str, fid_input_vol_2: str, fid_rank_sort_cls_code: str, fid_blng_cls_code: str) -> dict:
        """ELW 지표순위

        [국내주식] ELW시세

        GET `/uapi/elw/v1/ranking/indicator`
        TR: FHPEW02790000
        샘플: korea/examples_llm/elw/indicator

        Args:
            fid_cond_mrkt_div_code: [필수] 조건시장분류코드
            fid_cond_scr_div_code: [필수] 조건화면분류코드
            fid_unas_input_iscd: [필수] 기초자산입력종목코드
            fid_input_iscd: [필수] 발행사
            fid_div_cls_code: [필수] 콜풋구분코드
            fid_input_price_1: [필수] 가격(이상)
            fid_input_price_2: [필수] 가격(이하)
            fid_input_vol_1: [필수] 거래량(이상)
            fid_input_vol_2: [필수] 거래량(이하)
            fid_rank_sort_cls_code: [필수] 순위정렬구분코드
            fid_blng_cls_code: [필수] 결재방법
        """
        return self._call('elw.indicator', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_UNAS_INPUT_ISCD': fid_unas_input_iscd,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_DIV_CLS_CODE': fid_div_cls_code,
            'FID_INPUT_PRICE_1': fid_input_price_1,
            'FID_INPUT_PRICE_2': fid_input_price_2,
            'FID_INPUT_VOL_1': fid_input_vol_1,
            'FID_INPUT_VOL_2': fid_input_vol_2,
            'FID_RANK_SORT_CLS_CODE': fid_rank_sort_cls_code,
            'FID_BLNG_CLS_CODE': fid_blng_cls_code,
        })

    def indicator_trend_ccnl(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str) -> dict:
        """ELW 투자지표추이(체결)

        [국내주식] ELW시세

        GET `/uapi/elw/v1/quotations/indicator-trend-ccnl`
        TR: FHPEW02740100
        샘플: korea/examples_llm/elw/indicator_trend_ccnl

        Args:
            fid_cond_mrkt_div_code: [필수] 조건시장분류코드
            fid_input_iscd: [필수] 입력종목코드
        """
        return self._call('elw.indicator_trend_ccnl', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
        })

    def indicator_trend_daily(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str) -> dict:
        """ELW 투자지표추이(일별)

        [국내주식] ELW시세

        GET `/uapi/elw/v1/quotations/indicator-trend-daily`
        TR: FHPEW02740200
        샘플: korea/examples_llm/elw/indicator_trend_daily

        Args:
            fid_cond_mrkt_div_code: [필수] 시장 분류 코드 (예: 'W')
            fid_input_iscd: [필수] 종목코드 (6자리)
        """
        return self._call('elw.indicator_trend_daily', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
        })

    def indicator_trend_minute(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str, fid_hour_cls_code: str, fid_pw_data_incu_yn: str) -> dict:
        """ELW 투자지표추이(분별)

        [국내주식] ELW시세

        GET `/uapi/elw/v1/quotations/indicator-trend-minute`
        TR: FHPEW02740300
        샘플: korea/examples_llm/elw/indicator_trend_minute

        Args:
            fid_cond_mrkt_div_code: [필수] 조건시장분류코드
            fid_input_iscd: [필수] 입력종목코드
            fid_hour_cls_code: [필수] 시간구분코드
            fid_pw_data_incu_yn: [필수] 과거데이터 포함 여부
        """
        return self._call('elw.indicator_trend_minute', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_HOUR_CLS_CODE': fid_hour_cls_code,
            'FID_PW_DATA_INCU_YN': fid_pw_data_incu_yn,
        })

    def inquire_elw_price(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str) -> dict:
        """ELW 현재가 시세

        [국내주식] ELW시세

        GET `/uapi/domestic-stock/v1/quotations/inquire-elw-price`
        TR: FHKEW15010000
        샘플: korea/examples_llm/domestic_stock/inquire_elw_price

        Args:
            fid_cond_mrkt_div_code: [필수] FID 조건 시장 분류 코드
            fid_input_iscd: [필수] FID 입력 종목코드
        """
        return self._call('domestic_stock.inquire_elw_price', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
        })

    def lp_trade_trend(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str) -> dict:
        """ELW LP매매추이

        [국내주식] ELW시세

        GET `/uapi/elw/v1/quotations/lp-trade-trend`
        TR: FHPEW03760000
        샘플: korea/examples_llm/elw/lp_trade_trend

        Args:
            fid_cond_mrkt_div_code: [필수] 조건시장분류코드
            fid_input_iscd: [필수] 입력종목코드
        """
        return self._call('elw.lp_trade_trend', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
        })

    def newly_listed(self, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_div_cls_code: str, fid_unas_input_iscd: str, fid_input_iscd_2: str, fid_input_date_1: str, fid_blng_cls_code: str) -> dict:
        """ELW 신규상장종목

        [국내주식] ELW시세

        GET `/uapi/elw/v1/quotations/newly-listed`
        TR: FHKEW154800C0
        샘플: korea/examples_llm/elw/newly_listed

        Args:
            fid_cond_mrkt_div_code: [필수] 조건시장분류코드
            fid_cond_scr_div_code: [필수] 조건화면분류코드
            fid_div_cls_code: [필수] 분류구분코드
            fid_unas_input_iscd: [필수] 기초자산입력종목코드
            fid_input_iscd_2: [필수] 입력종목코드2
            fid_input_date_1: [필수] 입력날짜1
            fid_blng_cls_code: [필수] 결재방법
        """
        return self._call('elw.newly_listed', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_DIV_CLS_CODE': fid_div_cls_code,
            'FID_UNAS_INPUT_ISCD': fid_unas_input_iscd,
            'FID_INPUT_ISCD_2': fid_input_iscd_2,
            'FID_INPUT_DATE_1': fid_input_date_1,
            'FID_BLNG_CLS_CODE': fid_blng_cls_code,
        })

    def quick_change(self, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_unas_input_iscd: str, fid_input_iscd: str, fid_mrkt_cls_code: str, fid_input_price_1: str, fid_input_price_2: str, fid_input_vol_1: str, fid_input_vol_2: str, fid_hour_cls_code: str, fid_input_hour_1: str, fid_input_hour_2: str, fid_rank_sort_cls_code: str, fid_blng_cls_code: str) -> dict:
        """ELW 당일급변종목

        [국내주식] ELW시세

        GET `/uapi/elw/v1/ranking/quick-change`
        TR: FHPEW02870000
        샘플: korea/examples_llm/elw/quick_change

        Args:
            fid_cond_mrkt_div_code: [필수] 조건시장분류코드
            fid_cond_scr_div_code: [필수] 조건화면분류코드
            fid_unas_input_iscd: [필수] 기초자산입력종목코드
            fid_input_iscd: [필수] 발행사
            fid_mrkt_cls_code: [필수] 시장구분코드
            fid_input_price_1: [필수] 가격(이상)
            fid_input_price_2: [필수] 가격(이하)
            fid_input_vol_1: [필수] 거래량(이상)
            fid_input_vol_2: [필수] 거래량(이하)
            fid_hour_cls_code: [필수] 시간구분코드
            fid_input_hour_1: [필수] 입력 일 또는 분
            fid_input_hour_2: [필수] 기준시간(분 선택 시)
            fid_rank_sort_cls_code: [필수] 순위정렬구분코드
            fid_blng_cls_code: [필수] 결재방법
        """
        return self._call('elw.quick_change', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_UNAS_INPUT_ISCD': fid_unas_input_iscd,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_MRKT_CLS_CODE': fid_mrkt_cls_code,
            'FID_INPUT_PRICE_1': fid_input_price_1,
            'FID_INPUT_PRICE_2': fid_input_price_2,
            'FID_INPUT_VOL_1': fid_input_vol_1,
            'FID_INPUT_VOL_2': fid_input_vol_2,
            'FID_HOUR_CLS_CODE': fid_hour_cls_code,
            'FID_INPUT_HOUR_1': fid_input_hour_1,
            'FID_INPUT_HOUR_2': fid_input_hour_2,
            'FID_RANK_SORT_CLS_CODE': fid_rank_sort_cls_code,
            'FID_BLNG_CLS_CODE': fid_blng_cls_code,
        })

    def sensitivity(self, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_unas_input_iscd: str, fid_input_iscd: str, fid_div_cls_code: str, fid_input_price_1: str, fid_input_price_2: str, fid_input_vol_1: str, fid_input_vol_2: str, fid_rank_sort_cls_code: str, fid_input_rmnn_dynu_1: str, fid_input_date_1: str, fid_blng_cls_code: str) -> dict:
        """ELW 민감도 순위

        [국내주식] ELW시세

        GET `/uapi/elw/v1/ranking/sensitivity`
        TR: FHPEW02850000
        샘플: korea/examples_llm/elw/sensitivity

        Args:
            fid_cond_mrkt_div_code: [필수] 조건시장분류코드
            fid_cond_scr_div_code: [필수] 조건화면분류코드
            fid_unas_input_iscd: [필수] 기초자산입력종목코드
            fid_input_iscd: [필수] 입력종목코드
            fid_div_cls_code: [필수] 콜풋구분코드
            fid_input_price_1: [필수] 가격(이상)
            fid_input_price_2: [필수] 가격(이하)
            fid_input_vol_1: [필수] 거래량(이상)
            fid_input_vol_2: [필수] 거래량(이하)
            fid_rank_sort_cls_code: [필수] 순위정렬구분코드
            fid_input_rmnn_dynu_1: [필수] 잔존일수(이상)
            fid_input_date_1: [필수] 조회기준일
            fid_blng_cls_code: [필수] 결재방법
        """
        return self._call('elw.sensitivity', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_UNAS_INPUT_ISCD': fid_unas_input_iscd,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_DIV_CLS_CODE': fid_div_cls_code,
            'FID_INPUT_PRICE_1': fid_input_price_1,
            'FID_INPUT_PRICE_2': fid_input_price_2,
            'FID_INPUT_VOL_1': fid_input_vol_1,
            'FID_INPUT_VOL_2': fid_input_vol_2,
            'FID_RANK_SORT_CLS_CODE': fid_rank_sort_cls_code,
            'FID_INPUT_RMNN_DYNU_1': fid_input_rmnn_dynu_1,
            'FID_INPUT_DATE_1': fid_input_date_1,
            'FID_BLNG_CLS_CODE': fid_blng_cls_code,
        })

    def sensitivity_trend_ccnl(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str) -> dict:
        """ELW 민감도 추이(체결)

        [국내주식] ELW시세

        GET `/uapi/elw/v1/quotations/sensitivity-trend-ccnl`
        TR: FHPEW02830100
        샘플: korea/examples_llm/elw/sensitivity_trend_ccnl

        Args:
            fid_cond_mrkt_div_code: [필수] 조건시장분류코드
            fid_input_iscd: [필수] 입력종목코드
        """
        return self._call('elw.sensitivity_trend_ccnl', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
        })

    def sensitivity_trend_daily(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str) -> dict:
        """ELW 민감도 추이(일별)

        [국내주식] ELW시세

        GET `/uapi/elw/v1/quotations/sensitivity-trend-daily`
        TR: FHPEW02830200
        샘플: korea/examples_llm/elw/sensitivity_trend_daily

        Args:
            fid_cond_mrkt_div_code: [필수] 조건시장분류코드
            fid_input_iscd: [필수] 입력종목코드
        """
        return self._call('elw.sensitivity_trend_daily', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
        })

    def udrl_asset_list(self, fid_cond_scr_div_code: str, fid_rank_sort_cls_code: str, fid_input_iscd: str) -> dict:
        """ELW 기초자산 목록조회

        [국내주식] ELW시세

        GET `/uapi/elw/v1/quotations/udrl-asset-list`
        TR: FHKEW154100C0
        샘플: korea/examples_llm/elw/udrl_asset_list

        Args:
            fid_cond_scr_div_code: [필수] 조건화면분류코드
            fid_rank_sort_cls_code: [필수] 순위정렬구분코드
            fid_input_iscd: [필수] 입력종목코드
        """
        return self._call('elw.udrl_asset_list', {
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_RANK_SORT_CLS_CODE': fid_rank_sort_cls_code,
            'FID_INPUT_ISCD': fid_input_iscd,
        })

    def udrl_asset_price(self, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_mrkt_cls_code: str, fid_input_iscd: str, fid_unas_input_iscd: str, fid_vol_cnt: str, fid_trgt_exls_cls_code: str, fid_input_price_1: str, fid_input_price_2: str, fid_input_vol_1: str, fid_input_vol_2: str, fid_input_rmnn_dynu_1: str, fid_input_rmnn_dynu_2: str, fid_option: str, fid_input_option_1: str, fid_input_option_2: str) -> dict:
        """ELW 기초자산별 종목시세

        [국내주식] ELW시세

        GET `/uapi/elw/v1/quotations/udrl-asset-price`
        TR: FHKEW154101C0
        샘플: korea/examples_llm/elw/udrl_asset_price

        Args:
            fid_cond_mrkt_div_code: [필수] 조건시장분류코드
            fid_cond_scr_div_code: [필수] 조건화면분류코드
            fid_mrkt_cls_code: [필수] 시장구분코드
            fid_input_iscd: [필수] 입력종목코드
            fid_unas_input_iscd: [필수] 기초자산입력종목코드
            fid_vol_cnt: [필수] 거래량수
            fid_trgt_exls_cls_code: [필수] 대상제외구분코드
            fid_input_price_1: [필수] 입력가격1
            fid_input_price_2: [필수] 입력가격2
            fid_input_vol_1: [필수] 입력거래량1
            fid_input_vol_2: [필수] 입력거래량2
            fid_input_rmnn_dynu_1: [필수] 입력잔존일수1
            fid_input_rmnn_dynu_2: [필수] 입력잔존일수2
            fid_option: [필수] 옵션
            fid_input_option_1: [필수] 입력옵션1
            fid_input_option_2: [필수] 입력옵션2
        """
        return self._call('elw.udrl_asset_price', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_MRKT_CLS_CODE': fid_mrkt_cls_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_UNAS_INPUT_ISCD': fid_unas_input_iscd,
            'FID_VOL_CNT': fid_vol_cnt,
            'FID_TRGT_EXLS_CLS_CODE': fid_trgt_exls_cls_code,
            'FID_INPUT_PRICE_1': fid_input_price_1,
            'FID_INPUT_PRICE_2': fid_input_price_2,
            'FID_INPUT_VOL_1': fid_input_vol_1,
            'FID_INPUT_VOL_2': fid_input_vol_2,
            'FID_INPUT_RMNN_DYNU_1': fid_input_rmnn_dynu_1,
            'FID_INPUT_RMNN_DYNU_2': fid_input_rmnn_dynu_2,
            'FID_OPTION': fid_option,
            'FID_INPUT_OPTION_1': fid_input_option_1,
            'FID_INPUT_OPTION_2': fid_input_option_2,
        })

    def updown_rate(self, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_unas_input_iscd: str, fid_input_iscd: str, fid_input_rmnn_dynu_1: str, fid_div_cls_code: str, fid_input_price_1: str, fid_input_price_2: str, fid_input_vol_1: str, fid_input_vol_2: str, fid_input_date_1: str, fid_rank_sort_cls_code: str, fid_blng_cls_code: str, fid_input_date_2: str) -> dict:
        """ELW 상승률순위

        [국내주식] ELW시세

        GET `/uapi/elw/v1/ranking/updown-rate`
        TR: FHPEW02770000
        샘플: korea/examples_llm/elw/updown_rate

        Args:
            fid_cond_mrkt_div_code: [필수] 사용자권한정보
            fid_cond_scr_div_code: [필수] 거래소코드
            fid_unas_input_iscd: [필수] 상승율/하락율 구분
            fid_input_iscd: [필수] N일자값
            fid_input_rmnn_dynu_1: [필수] 거래량조건
            fid_div_cls_code: [필수] NEXT KEY BUFF
            fid_input_price_1: [필수] 사용자권한정보
            fid_input_price_2: [필수] 거래소코드
            fid_input_vol_1: [필수] 상승율/하락율 구분
            fid_input_vol_2: [필수] N일자값
            fid_input_date_1: [필수] 거래량조건
            fid_rank_sort_cls_code: [필수] NEXT KEY BUFF
            fid_blng_cls_code: [필수] 사용자권한정보
            fid_input_date_2: [필수] 거래소코드
        """
        return self._call('elw.updown_rate', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_UNAS_INPUT_ISCD': fid_unas_input_iscd,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_INPUT_RMNN_DYNU_1': fid_input_rmnn_dynu_1,
            'FID_DIV_CLS_CODE': fid_div_cls_code,
            'FID_INPUT_PRICE_1': fid_input_price_1,
            'FID_INPUT_PRICE_2': fid_input_price_2,
            'FID_INPUT_VOL_1': fid_input_vol_1,
            'FID_INPUT_VOL_2': fid_input_vol_2,
            'FID_INPUT_DATE_1': fid_input_date_1,
            'FID_RANK_SORT_CLS_CODE': fid_rank_sort_cls_code,
            'FID_BLNG_CLS_CODE': fid_blng_cls_code,
            'FID_INPUT_DATE_2': fid_input_date_2,
        })

    def volatility_trend_ccnl(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str) -> dict:
        """ELW 변동성추이(체결)

        [국내주식] ELW시세

        GET `/uapi/elw/v1/quotations/volatility-trend-ccnl`
        TR: FHPEW02840100
        샘플: korea/examples_llm/elw/volatility_trend_ccnl

        Args:
            fid_cond_mrkt_div_code: [필수] 조건시장분류코드
            fid_input_iscd: [필수] 입력종목코드
        """
        return self._call('elw.volatility_trend_ccnl', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
        })

    def volatility_trend_daily(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str) -> dict:
        """ELW 변동성추이(일별)

        [국내주식] ELW시세

        GET `/uapi/elw/v1/quotations/volatility-trend-daily`
        TR: FHPEW02840200
        샘플: korea/examples_llm/elw/volatility_trend_daily

        Args:
            fid_cond_mrkt_div_code: [필수] 조건시장분류코드
            fid_input_iscd: [필수] 입력종목코드
        """
        return self._call('elw.volatility_trend_daily', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
        })

    def volatility_trend_minute(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str, fid_hour_cls_code: str, fid_pw_data_incu_yn: str) -> dict:
        """ELW 변동성추이(분별)

        [국내주식] ELW시세

        GET `/uapi/elw/v1/quotations/volatility-trend-minute`
        TR: FHPEW02840300
        샘플: korea/examples_llm/elw/volatility_trend_minute

        Args:
            fid_cond_mrkt_div_code: [필수] 조건시장분류코드
            fid_input_iscd: [필수] 입력종목코드
            fid_hour_cls_code: [필수] 시간구분코드
            fid_pw_data_incu_yn: [필수] 과거데이터 포함 여부
        """
        return self._call('elw.volatility_trend_minute', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_HOUR_CLS_CODE': fid_hour_cls_code,
            'FID_PW_DATA_INCU_YN': fid_pw_data_incu_yn,
        })

    def volatility_trend_tick(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str) -> dict:
        """ELW 변동성추이(틱)

        [국내주식] ELW시세

        GET `/uapi/elw/v1/quotations/volatility-trend-tick`
        TR: FHPEW02840400
        샘플: korea/examples_llm/elw/volatility_trend_tick

        Args:
            fid_cond_mrkt_div_code: [필수] 조건시장분류코드
            fid_input_iscd: [필수] 입력종목코드
        """
        return self._call('elw.volatility_trend_tick', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
        })

    def elw_volume_rank(self, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_unas_input_iscd: str, fid_input_iscd: str, fid_input_rmnn_dynu_1: str, fid_div_cls_code: str, fid_input_price_1: str, fid_input_price_2: str, fid_input_vol_1: str, fid_input_vol_2: str, fid_input_date_1: str, fid_rank_sort_cls_code: str, fid_blng_cls_code: str, fid_input_iscd_2: str, fid_input_date_2: str) -> dict:
        """ELW 거래량순위

        [국내주식] ELW시세

        GET `/uapi/elw/v1/ranking/volume-rank`
        TR: FHPEW02780000
        샘플: korea/examples_llm/elw/volume_rank

        Args:
            fid_cond_mrkt_div_code: [필수] 조건시장분류코드
            fid_cond_scr_div_code: [필수] 조건화면분류코드
            fid_unas_input_iscd: [필수] 기초자산입력종목코드
            fid_input_iscd: [필수] 발행사
            fid_input_rmnn_dynu_1: [필수] 입력잔존일수
            fid_div_cls_code: [필수] 콜풋구분코드
            fid_input_price_1: [필수] 가격(이상)
            fid_input_price_2: [필수] 가격(이하)
            fid_input_vol_1: [필수] 거래량(이상)
            fid_input_vol_2: [필수] 거래량(이하)
            fid_input_date_1: [필수] 조회기준일
            fid_rank_sort_cls_code: [필수] 순위정렬구분코드
            fid_blng_cls_code: [필수] 소속구분코드
            fid_input_iscd_2: [필수] LP발행사
            fid_input_date_2: [필수] 만기일-최종거래일조회
        """
        return self._call('elw.volume_rank', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_UNAS_INPUT_ISCD': fid_unas_input_iscd,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_INPUT_RMNN_DYNU_1': fid_input_rmnn_dynu_1,
            'FID_DIV_CLS_CODE': fid_div_cls_code,
            'FID_INPUT_PRICE_1': fid_input_price_1,
            'FID_INPUT_PRICE_2': fid_input_price_2,
            'FID_INPUT_VOL_1': fid_input_vol_1,
            'FID_INPUT_VOL_2': fid_input_vol_2,
            'FID_INPUT_DATE_1': fid_input_date_1,
            'FID_RANK_SORT_CLS_CODE': fid_rank_sort_cls_code,
            'FID_BLNG_CLS_CODE': fid_blng_cls_code,
            'FID_INPUT_ISCD_2': fid_input_iscd_2,
            'FID_INPUT_DATE_2': fid_input_date_2,
        })

    def after_hour_balance(self, fid_input_price_1: str, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_rank_sort_cls_code: str, fid_div_cls_code: str, fid_input_iscd: str, fid_trgt_exls_cls_code: str, fid_trgt_cls_code: str, fid_vol_cnt: str, fid_input_price_2: str) -> dict:
        """국내주식 시간외잔량 순위

        [국내주식] 순위분석

        GET `/uapi/domestic-stock/v1/ranking/after-hour-balance`
        TR: FHPST01760000
        샘플: korea/examples_llm/domestic_stock/after_hour_balance

        Args:
            fid_input_price_1: [필수] 입력 가격1
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
            fid_cond_scr_div_code: [필수] 조건 화면 분류 코드
            fid_rank_sort_cls_code: [필수] 순위 정렬 구분 코드
            fid_div_cls_code: [필수] 분류 구분 코드
            fid_input_iscd: [필수] 입력 종목코드
            fid_trgt_exls_cls_code: [필수] 대상 제외 구분 코드
            fid_trgt_cls_code: [필수] 대상 구분 코드
            fid_vol_cnt: [필수] 거래량 수
            fid_input_price_2: [필수] 입력 가격2
        """
        return self._call('domestic_stock.after_hour_balance', {
            'fid_input_price_1': fid_input_price_1,
            'fid_cond_mrkt_div_code': fid_cond_mrkt_div_code,
            'fid_cond_scr_div_code': fid_cond_scr_div_code,
            'fid_rank_sort_cls_code': fid_rank_sort_cls_code,
            'fid_div_cls_code': fid_div_cls_code,
            'fid_input_iscd': fid_input_iscd,
            'fid_trgt_exls_cls_code': fid_trgt_exls_cls_code,
            'fid_trgt_cls_code': fid_trgt_cls_code,
            'fid_vol_cnt': fid_vol_cnt,
            'fid_input_price_2': fid_input_price_2,
        })

    def exp_closing_price(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str, fid_rank_sort_cls_code: str, fid_cond_scr_div_code: str, fid_blng_cls_code: str) -> dict:
        """국내주식 장마감 예상체결가

        국내주식 장마감 예상체결가 API입니다.

        GET `/uapi/domestic-stock/v1/quotations/exp-closing-price`
        TR: FHKST117300C0
        샘플: korea/examples_llm/domestic_stock/exp_closing_price

        Args:
            fid_cond_mrkt_div_code: [필수] 조건시장분류코드 (ex. J:주식)
            fid_input_iscd: [필수] 입력종목코드 (ex. 0000:전체, 0001:거래소, 1001:코스닥, 2001:코스피200, 4001: KRX100)
            fid_rank_sort_cls_code: [필수] 순위정렬구분코드 (ex. 0:전체, 1:상한가마감예상, 2:하한가마감예상, 3:직전대비상승률상위, 4:직전대비하락률상위)
            fid_cond_scr_div_code: [필수] 조건화면분류코드 (ex. 11173)
            fid_blng_cls_code: [필수] 소속구분코드 (ex. 0:전체, 1:종가범위연장)
        """
        return self._call('domestic_stock.exp_closing_price', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_RANK_SORT_CLS_CODE': fid_rank_sort_cls_code,
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_BLNG_CLS_CODE': fid_blng_cls_code,
        })

    def inquire_asking_price_exp_ccn(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str) -> dict:
        """주식현재가 호가/예상체결

        주식현재가 호가 예상체결 API입니다. 매수 매도 호가를 확인하실 수 있습니다. 실시간 데이터를 원하신다면 웹소켓 API를 활용하세요.

        GET `/uapi/domestic-stock/v1/quotations/inquire-asking-price-exp-ccn`
        TR: FHKST01010200
        샘플: korea/examples_llm/domestic_stock/inquire_asking_price_exp_ccn

        Args:
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드 (J:KRX, NX:NXT, UN:통합)
            fid_input_iscd: [필수] 입력 종목코드 (123456)
        """
        return self._call('domestic_stock.inquire_asking_price_exp_ccn', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
        })

    def inquire_ccnl(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str) -> dict:
        """주식현재가 체결

        국내현재가 체결 API 입니다. 종목의 체결 정보를 확인할 수 있습니다.

        GET `/uapi/domestic-stock/v1/quotations/inquire-ccnl`
        TR: FHKST01010300
        샘플: korea/examples_llm/domestic_stock/inquire_ccnl

        Args:
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드 (ex. J:KRX, NX:NXT, UN:통합)
            fid_input_iscd: [필수] 입력 종목코드 (ex. 123456)
        """
        return self._call('domestic_stock.inquire_ccnl', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
        })

    def inquire_component_stock_price(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str, fid_cond_scr_div_code: str) -> dict:
        """ETF 구성종목시세

        ETF 구성종목시세 API입니다.

        GET `/uapi/etfetn/v1/quotations/inquire-component-stock-price`
        TR: FHKST121600C0
        샘플: korea/examples_llm/etfetn/inquire_component_stock_price
        """
        return self._call('etfetn.inquire_component_stock_price', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
        })

    def inquire_daily_itemchartprice(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str, fid_input_date_1: str, fid_input_date_2: str, fid_period_div_code: str, fid_org_adj_prc: str) -> dict:
        """국내주식기간별시세(일/주/월/년)

        국내주식기간별시세(일/주/월/년) API입니다.

        GET `/uapi/domestic-stock/v1/quotations/inquire-daily-itemchartprice`
        TR: FHKST03010100
        샘플: korea/examples_llm/domestic_stock/inquire_daily_itemchartprice

        Args:
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
            fid_input_iscd: [필수] 입력 종목코드
            fid_input_date_1: [필수] 입력 날짜 1
            fid_input_date_2: [필수] 입력 날짜 2
            fid_period_div_code: [필수] 기간분류코드
            fid_org_adj_prc: [필수] 수정주가 원주가 가격 여부
        """
        return self._call('domestic_stock.inquire_daily_itemchartprice', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_INPUT_DATE_1': fid_input_date_1,
            'FID_INPUT_DATE_2': fid_input_date_2,
            'FID_PERIOD_DIV_CODE': fid_period_div_code,
            'FID_ORG_ADJ_PRC': fid_org_adj_prc,
        })

    def inquire_daily_overtimeprice(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str) -> dict:
        """주식현재가 시간외일자별주가

        주식현재가 시간외일자별주가 API입니다.  (최근일 30건만 조회 가능)

        GET `/uapi/domestic-stock/v1/quotations/inquire-daily-overtimeprice`
        TR: FHPST02320000
        샘플: korea/examples_llm/domestic_stock/inquire_daily_overtimeprice

        Args:
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드 (ex. J)
            fid_input_iscd: [필수] 입력 종목코드
        """
        return self._call('domestic_stock.inquire_daily_overtimeprice', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
        })

    def inquire_daily_price(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str, fid_period_div_code: str, fid_org_adj_prc: str) -> dict:
        """주식현재가 일자별

        주식현재가 일자별 API입니다. 일/주/월별 주가를 확인할 수 있으며 최근 30일(주,별)로 제한되어 있습니다.

        GET `/uapi/domestic-stock/v1/quotations/inquire-daily-price`
        TR: FHKST01010400
        샘플: korea/examples_llm/domestic_stock/inquire_daily_price

        Args:
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드 (ex. J:KRX, NX:NXT, UN:통합)
            fid_input_iscd: [필수] 입력 종목코드 (ex. 종목코드 (ex 005930 삼성전자))
            fid_period_div_code: [필수] 기간 분류 코드 (ex. D:(일)최근 30거래일, W:(주)최근 30주, M:(월)최근 30개월)
            fid_org_adj_prc: [필수] 수정주가 원주가 가격 (ex. 0:수정주가미반영, 1:수정주가반영, *수정주가는 액면분할/액면병합 등 권리 발생 시 과거 시세를 현재 주가에 맞게 보정한 가격)
        """
        return self._call('domestic_stock.inquire_daily_price', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_PERIOD_DIV_CODE': fid_period_div_code,
            'FID_ORG_ADJ_PRC': fid_org_adj_prc,
        })

    def inquire_investor(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str) -> dict:
        """주식현재가 투자자

        주식현재가 투자자 API입니다. 개인, 외국인, 기관 등 투자 정보를 확인할 수 있습니다.

        GET `/uapi/domestic-stock/v1/quotations/inquire-investor`
        TR: FHKST01010900
        샘플: korea/examples_llm/domestic_stock/inquire_investor

        Args:
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
            fid_input_iscd: [필수] 입력 종목코드
        """
        return self._call('domestic_stock.inquire_investor', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
        })

    def inquire_member(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str) -> dict:
        """주식현재가 회원사

        주식 현재가 회원사 API입니다. 회원사의 투자 정보를 확인할 수 있습니다.

        GET `/uapi/domestic-stock/v1/quotations/inquire-member`
        TR: FHKST01010600
        샘플: korea/examples_llm/domestic_stock/inquire_member

        Args:
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드 (ex. J:KRX)
            fid_input_iscd: [필수] 입력 종목코드 (ex. 123456)
        """
        return self._call('domestic_stock.inquire_member', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
        })

    def inquire_overtime_asking_price(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str) -> dict:
        """국내주식 시간외호가

        국내주식 시간외호가 API입니다.

        GET `/uapi/domestic-stock/v1/quotations/inquire-overtime-asking-price`
        TR: FHPST02300400
        샘플: korea/examples_llm/domestic_stock/inquire_overtime_asking_price

        Args:
            fid_cond_mrkt_div_code: [필수] 시장 분류 코드 (ex. J:주식)
            fid_input_iscd: [필수] 종목코드 (ex. 123456)
        """
        return self._call('domestic_stock.inquire_overtime_asking_price', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
        })

    def inquire_overtime_price(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str) -> dict:
        """국내주식 시간외현재가

        국내주식 시간외현재가 API입니다.

        GET `/uapi/domestic-stock/v1/quotations/inquire-overtime-price`
        TR: FHPST02300000
        샘플: korea/examples_llm/domestic_stock/inquire_overtime_price

        Args:
            fid_cond_mrkt_div_code: [필수] 시장 분류 코드 (ex. J: 주식)
            fid_input_iscd: [필수] 종목코드 (ex. 005930)
        """
        return self._call('domestic_stock.inquire_overtime_price', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
        })

    def inquire_price(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str) -> dict:
        """주식현재가 시세

        주식 현재가 시세 API입니다. 실시간 시세를 원하신다면 웹소켓 API를 활용하세요.

        GET `/uapi/domestic-stock/v1/quotations/inquire-price`
        TR: FHKST01010100
        샘플: korea/examples_llm/domestic_stock/inquire_price

        Args:
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드 (ex. J:KRX, NX:NXT, UN:통합)
            fid_input_iscd: [필수] 입력 종목코드 (ex. 종목코드 (ex 005930 삼성전자), ETN은 종목코드 6자리 앞에 Q 입력 필수)
        """
        return self._call('domestic_stock.inquire_price', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
        })

    def etfetn_inquire_price(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str) -> dict:
        """ETF/ETN 현재가

        ETF/ETN 현재가 API입니다.

        GET `/uapi/etfetn/v1/quotations/inquire-price`
        TR: FHPST02400000
        샘플: korea/examples_llm/etfetn/inquire_price

        Args:
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
            fid_input_iscd: [필수] 입력 종목코드
        """
        return self._call('etfetn.inquire_price', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
        })

    def inquire_price_2(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str) -> dict:
        """주식현재가 시세2

        주식현재가 시세2 API입니다.

        GET `/uapi/domestic-stock/v1/quotations/inquire-price-2`
        TR: FHPST01010000
        샘플: korea/examples_llm/domestic_stock/inquire_price_2

        Args:
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
            fid_input_iscd: [필수] 입력 종목코드
        """
        return self._call('domestic_stock.inquire_price_2', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
        })

    def inquire_time_dailychartprice(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str, fid_input_hour_1: str, fid_input_date_1: str, fid_pw_data_incu_yn: str = 'N', fid_fake_tick_incu_yn: str = '') -> dict:
        """주식일별분봉조회

        주식일별분봉조회 API입니다.

        GET `/uapi/domestic-stock/v1/quotations/inquire-time-dailychartprice`
        TR: FHKST03010230
        샘플: korea/examples_llm/domestic_stock/inquire_time_dailychartprice

        Args:
            fid_cond_mrkt_div_code: [필수] 시장 분류 코드
            fid_input_iscd: [필수] 종목코드
            fid_input_hour_1: [필수] 입력 시간1
            fid_input_date_1: [필수] 입력 날짜1
            fid_pw_data_incu_yn: 과거 데이터 포함 여부
            fid_fake_tick_incu_yn: 허봉 포함 여부
        """
        return self._call('domestic_stock.inquire_time_dailychartprice', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_INPUT_HOUR_1': fid_input_hour_1,
            'FID_INPUT_DATE_1': fid_input_date_1,
            'FID_PW_DATA_INCU_YN': fid_pw_data_incu_yn,
            'FID_FAKE_TICK_INCU_YN': fid_fake_tick_incu_yn,
        })

    def inquire_time_itemchartprice(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str, fid_input_hour_1: str, fid_pw_data_incu_yn: str, fid_etc_cls_code: str = '') -> dict:
        """주식당일분봉조회

        주식당일분봉조회 API입니다.

        GET `/uapi/domestic-stock/v1/quotations/inquire-time-itemchartprice`
        TR: FHKST03010200
        샘플: korea/examples_llm/domestic_stock/inquire_time_itemchartprice

        Args:
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드 (ex. J:KRX, NX:NXT, UN:통합)
            fid_input_iscd: [필수] 입력 종목코드 (ex. 123456)
            fid_input_hour_1: [필수] 입력 시간1 (ex. 입력시간)
            fid_pw_data_incu_yn: [필수] 과거 데이터 포함 여부
            fid_etc_cls_code: 기타 구분 코드
        """
        return self._call('domestic_stock.inquire_time_itemchartprice', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_INPUT_HOUR_1': fid_input_hour_1,
            'FID_PW_DATA_INCU_YN': fid_pw_data_incu_yn,
            'FID_ETC_CLS_CODE': fid_etc_cls_code,
        })

    def inquire_time_itemconclusion(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str, fid_input_hour_1: str) -> dict:
        """주식현재가 당일시간대별체결

        주식현재가 당일시간대별체결 API입니다.

        GET `/uapi/domestic-stock/v1/quotations/inquire-time-itemconclusion`
        TR: FHPST01060000
        샘플: korea/examples_llm/domestic_stock/inquire_time_itemconclusion

        Args:
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드 (ex. J:KRX, NX:NXT, UN:통합)
            fid_input_iscd: [필수] 입력 종목코드
            fid_input_hour_1: [필수] 입력 시간1
        """
        return self._call('domestic_stock.inquire_time_itemconclusion', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_INPUT_HOUR_1': fid_input_hour_1,
        })

    def inquire_time_overtimeconclusion(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str, fid_hour_cls_code: str) -> dict:
        """주식현재가 시간외시간별체결

        주식현재가 시간외시간별체결 API입니다.

        GET `/uapi/domestic-stock/v1/quotations/inquire-time-overtimeconclusion`
        TR: FHPST02310000
        샘플: korea/examples_llm/domestic_stock/inquire_time_overtimeconclusion

        Args:
            fid_cond_mrkt_div_code: [필수] 조건시장분류코드 (ex. J:주식/ETF/ETN)
            fid_input_iscd: [필수] 입력종목코드 (ex. 123456(ETN의 경우 Q로 시작 Q500001))
            fid_hour_cls_code: [필수] 적립금구분코드 (ex. 1: 시간외)
        """
        return self._call('domestic_stock.inquire_time_overtimeconclusion', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_HOUR_CLS_CODE': fid_hour_cls_code,
        })

    def nav_comparison_daily_trend(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str, fid_input_date_1: str, fid_input_date_2: str) -> dict:
        """NAV 비교추이(일)

        NAV 비교추이(일) API입니다.

        GET `/uapi/etfetn/v1/quotations/nav-comparison-daily-trend`
        TR: FHPST02440200
        샘플: korea/examples_llm/etfetn/nav_comparison_daily_trend

        Args:
            fid_cond_mrkt_div_code: [필수] 조건시장분류코드
            fid_input_iscd: [필수] 입력종목코드
            fid_input_date_1: [필수] 조회시작일자
            fid_input_date_2: [필수] 조회종료일자
        """
        return self._call('etfetn.nav_comparison_daily_trend', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_INPUT_DATE_1': fid_input_date_1,
            'FID_INPUT_DATE_2': fid_input_date_2,
        })

    def nav_comparison_time_trend(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str, fid_hour_cls_code: str) -> dict:
        """NAV 비교추이(분)

        NAV 비교추이(분) API입니다.

        GET `/uapi/etfetn/v1/quotations/nav-comparison-time-trend`
        TR: FHPST02440100
        샘플: korea/examples_llm/etfetn/nav_comparison_time_trend

        Args:
            fid_cond_mrkt_div_code: [필수] 조건시장분류코드 (ex. E)
            fid_input_iscd: [필수] 입력종목코드 (ex. 123456)
            fid_hour_cls_code: [필수] 시간구분코드 (ex. 60:1분,180:3분,...,7200:120분)
        """
        return self._call('etfetn.nav_comparison_time_trend', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_HOUR_CLS_CODE': fid_hour_cls_code,
        })

    def nav_comparison_trend(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str) -> dict:
        """NAV 비교추이(종목)

        NAV 비교추이(종목) API입니다.

        GET `/uapi/etfetn/v1/quotations/nav-comparison-trend`
        TR: FHPST02440000
        샘플: korea/examples_llm/etfetn/nav_comparison_trend

        Args:
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드 (ex. J)
            fid_input_iscd: [필수] 입력 종목코드
        """
        return self._call('etfetn.nav_comparison_trend', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
        })

    def quote_balance(self, fid_vol_cnt: str, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_input_iscd: str, fid_rank_sort_cls_code: str, fid_div_cls_code: str, fid_trgt_cls_code: str, fid_trgt_exls_cls_code: str, fid_input_price_1: str, fid_input_price_2: str) -> dict:
        """국내주식 호가잔량 순위

        [국내주식] 순위분석

        GET `/uapi/domestic-stock/v1/ranking/quote-balance`
        TR: FHPST01720000
        샘플: korea/examples_llm/domestic_stock/quote_balance

        Args:
            fid_vol_cnt: [필수] 거래량 수
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
            fid_cond_scr_div_code: [필수] 조건 화면 분류 코드
            fid_input_iscd: [필수] 입력 종목코드
            fid_rank_sort_cls_code: [필수] 순위 정렬 구분 코드
            fid_div_cls_code: [필수] 분류 구분 코드
            fid_trgt_cls_code: [필수] 대상 구분 코드
            fid_trgt_exls_cls_code: [필수] 대상 제외 구분 코드
            fid_input_price_1: [필수] 입력 가격1
            fid_input_price_2: [필수] 입력 가격2
        """
        return self._call('domestic_stock.quote_balance', {
            'fid_vol_cnt': fid_vol_cnt,
            'fid_cond_mrkt_div_code': fid_cond_mrkt_div_code,
            'fid_cond_scr_div_code': fid_cond_scr_div_code,
            'fid_input_iscd': fid_input_iscd,
            'fid_rank_sort_cls_code': fid_rank_sort_cls_code,
            'fid_div_cls_code': fid_div_cls_code,
            'fid_trgt_cls_code': fid_trgt_cls_code,
            'fid_trgt_exls_cls_code': fid_trgt_exls_cls_code,
            'fid_input_price_1': fid_input_price_1,
            'fid_input_price_2': fid_input_price_2,
        })

    def bulk_trans_num(self, fid_aply_rang_prc_2: str, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_input_iscd: str, fid_rank_sort_cls_code: str, fid_div_cls_code: str, fid_input_price_1: str, fid_aply_rang_prc_1: str, fid_input_iscd_2: str, fid_trgt_exls_cls_code: str, fid_trgt_cls_code: str, fid_vol_cnt: str) -> dict:
        """국내주식 대량체결건수 상위

        [국내주식] 순위분석

        GET `/uapi/domestic-stock/v1/ranking/bulk-trans-num`
        TR: FHKST190900C0
        샘플: korea/examples_llm/domestic_stock/bulk_trans_num

        Args:
            fid_aply_rang_prc_2: [필수] 적용 범위 가격2
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
            fid_cond_scr_div_code: [필수] 조건 화면 분류 코드
            fid_input_iscd: [필수] 입력 종목코드
            fid_rank_sort_cls_code: [필수] 순위 정렬 구분 코드
            fid_div_cls_code: [필수] 분류 구분 코드
            fid_input_price_1: [필수] 입력 가격1
            fid_aply_rang_prc_1: [필수] 적용 범위 가격1
            fid_input_iscd_2: [필수] 입력 종목코드2
            fid_trgt_exls_cls_code: [필수] 대상 제외 구분 코드
            fid_trgt_cls_code: [필수] 대상 구분 코드
            fid_vol_cnt: [필수] 거래량 수
        """
        return self._call('domestic_stock.bulk_trans_num', {
            'fid_aply_rang_prc_2': fid_aply_rang_prc_2,
            'fid_cond_mrkt_div_code': fid_cond_mrkt_div_code,
            'fid_cond_scr_div_code': fid_cond_scr_div_code,
            'fid_input_iscd': fid_input_iscd,
            'fid_rank_sort_cls_code': fid_rank_sort_cls_code,
            'fid_div_cls_code': fid_div_cls_code,
            'fid_input_price_1': fid_input_price_1,
            'fid_aply_rang_prc_1': fid_aply_rang_prc_1,
            'fid_input_iscd_2': fid_input_iscd_2,
            'fid_trgt_exls_cls_code': fid_trgt_exls_cls_code,
            'fid_trgt_cls_code': fid_trgt_cls_code,
            'fid_vol_cnt': fid_vol_cnt,
        })

    def credit_balance(self, fid_cond_scr_div_code: str, fid_input_iscd: str, fid_option: str, fid_cond_mrkt_div_code: str, fid_rank_sort_cls_code: str) -> dict:
        """국내주식 신용잔고 상위

        [국내주식] 순위분석

        GET `/uapi/domestic-stock/v1/ranking/credit-balance`
        TR: FHKST17010000
        샘플: korea/examples_llm/domestic_stock/credit_balance

        Args:
            fid_cond_scr_div_code: [필수] 조건 화면 분류 코드
            fid_input_iscd: [필수] 입력 종목코드
            fid_option: [필수] 증가율기간
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
            fid_rank_sort_cls_code: [필수] 순위 정렬 구분 코드
        """
        return self._call('domestic_stock.credit_balance', {
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_OPTION': fid_option,
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_RANK_SORT_CLS_CODE': fid_rank_sort_cls_code,
        })

    def disparity(self, fid_input_price_2: str, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_div_cls_code: str, fid_rank_sort_cls_code: str, fid_hour_cls_code: str, fid_input_iscd: str, fid_trgt_cls_code: str, fid_trgt_exls_cls_code: str, fid_input_price_1: str, fid_vol_cnt: str) -> dict:
        """국내주식 이격도 순위

        [국내주식] 순위분석

        GET `/uapi/domestic-stock/v1/ranking/disparity`
        TR: FHPST01780000
        샘플: korea/examples_llm/domestic_stock/disparity

        Args:
            fid_input_price_2: [필수] 입력 가격2
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
            fid_cond_scr_div_code: [필수] 조건 화면 분류 코드
            fid_div_cls_code: [필수] 분류 구분 코드
            fid_rank_sort_cls_code: [필수] 순위 정렬 구분 코드
            fid_hour_cls_code: [필수] 시간 구분 코드
            fid_input_iscd: [필수] 입력 종목코드
            fid_trgt_cls_code: [필수] 대상 구분 코드
            fid_trgt_exls_cls_code: [필수] 대상 제외 구분 코드
            fid_input_price_1: [필수] 입력 가격1
            fid_vol_cnt: [필수] 거래량 수
        """
        return self._call('domestic_stock.disparity', {
            'fid_input_price_2': fid_input_price_2,
            'fid_cond_mrkt_div_code': fid_cond_mrkt_div_code,
            'fid_cond_scr_div_code': fid_cond_scr_div_code,
            'fid_div_cls_code': fid_div_cls_code,
            'fid_rank_sort_cls_code': fid_rank_sort_cls_code,
            'fid_hour_cls_code': fid_hour_cls_code,
            'fid_input_iscd': fid_input_iscd,
            'fid_trgt_cls_code': fid_trgt_cls_code,
            'fid_trgt_exls_cls_code': fid_trgt_exls_cls_code,
            'fid_input_price_1': fid_input_price_1,
            'fid_vol_cnt': fid_vol_cnt,
        })

    def dividend_rate(self, cts_area: str, gb1: str, upjong: str, gb2: str, gb3: str, f_dt: str, t_dt: str, gb4: str) -> dict:
        """국내주식 배당률 상위

        [국내주식] 순위분석

        GET `/uapi/domestic-stock/v1/ranking/dividend-rate`
        TR: HHKDB13470100
        샘플: korea/examples_llm/domestic_stock/dividend_rate

        Args:
            cts_area: [필수] CTS_AREA
            gb1: [필수] KOSPI
            upjong: [필수] 업종구분
            gb2: [필수] 종목선택
            gb3: [필수] 배당구분
            f_dt: [필수] 기준일From
            t_dt: [필수] 기준일To
            gb4: [필수] 결산/중간배당
        """
        return self._call('domestic_stock.dividend_rate', {
            'CTS_AREA': cts_area,
            'GB1': gb1,
            'UPJONG': upjong,
            'GB2': gb2,
            'GB3': gb3,
            'F_DT': f_dt,
            'T_DT': t_dt,
            'GB4': gb4,
        })

    def exp_trans_updown(self, fid_rank_sort_cls_code: str, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_input_iscd: str, fid_div_cls_code: str, fid_aply_rang_prc_1: str, fid_vol_cnt: str, fid_pbmn: str, fid_blng_cls_code: str, fid_mkop_cls_code: str) -> dict:
        """국내주식 예상체결 상승_하락상위

        [국내주식] 순위분석

        GET `/uapi/domestic-stock/v1/ranking/exp-trans-updown`
        TR: FHPST01820000
        샘플: korea/examples_llm/domestic_stock/exp_trans_updown

        Args:
            fid_rank_sort_cls_code: [필수] 순위 정렬 구분 코드
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
            fid_cond_scr_div_code: [필수] 조건 화면 분류 코드
            fid_input_iscd: [필수] 입력 종목코드
            fid_div_cls_code: [필수] 분류 구분 코드
            fid_aply_rang_prc_1: [필수] 적용 범위 가격1
            fid_vol_cnt: [필수] 거래량 수
            fid_pbmn: [필수] 거래대금
            fid_blng_cls_code: [필수] 소속 구분 코드
            fid_mkop_cls_code: [필수] 장운영 구분 코드
        """
        return self._call('domestic_stock.exp_trans_updown', {
            'fid_rank_sort_cls_code': fid_rank_sort_cls_code,
            'fid_cond_mrkt_div_code': fid_cond_mrkt_div_code,
            'fid_cond_scr_div_code': fid_cond_scr_div_code,
            'fid_input_iscd': fid_input_iscd,
            'fid_div_cls_code': fid_div_cls_code,
            'fid_aply_rang_prc_1': fid_aply_rang_prc_1,
            'fid_vol_cnt': fid_vol_cnt,
            'fid_pbmn': fid_pbmn,
            'fid_blng_cls_code': fid_blng_cls_code,
            'fid_mkop_cls_code': fid_mkop_cls_code,
        })

    def finance_ratio(self, fid_trgt_cls_code: str, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_input_iscd: str, fid_div_cls_code: str, fid_input_price_1: str, fid_input_price_2: str, fid_vol_cnt: str, fid_input_option_1: str, fid_input_option_2: str, fid_rank_sort_cls_code: str, fid_blng_cls_code: str, fid_trgt_exls_cls_code: str) -> dict:
        """국내주식 재무비율 순위

        [국내주식] 순위분석

        GET `/uapi/domestic-stock/v1/ranking/finance-ratio`
        TR: FHPST01750000
        샘플: korea/examples_llm/domestic_stock/finance_ratio

        Args:
            fid_trgt_cls_code: [필수] 대상 구분 코드
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
            fid_cond_scr_div_code: [필수] 조건 화면 분류 코드
            fid_input_iscd: [필수] 입력 종목코드
            fid_div_cls_code: [필수] 분류 구분 코드
            fid_input_price_1: [필수] 입력 가격1
            fid_input_price_2: [필수] 입력 가격2
            fid_vol_cnt: [필수] 거래량 수
            fid_input_option_1: [필수] 입력 옵션1
            fid_input_option_2: [필수] 입력 옵션2
            fid_rank_sort_cls_code: [필수] 순위 정렬 구분 코드
            fid_blng_cls_code: [필수] 소속 구분 코드
            fid_trgt_exls_cls_code: [필수] 대상 제외 구분 코드
        """
        return self._call('domestic_stock.finance_ratio', {
            'fid_trgt_cls_code': fid_trgt_cls_code,
            'fid_cond_mrkt_div_code': fid_cond_mrkt_div_code,
            'fid_cond_scr_div_code': fid_cond_scr_div_code,
            'fid_input_iscd': fid_input_iscd,
            'fid_div_cls_code': fid_div_cls_code,
            'fid_input_price_1': fid_input_price_1,
            'fid_input_price_2': fid_input_price_2,
            'fid_vol_cnt': fid_vol_cnt,
            'fid_input_option_1': fid_input_option_1,
            'fid_input_option_2': fid_input_option_2,
            'fid_rank_sort_cls_code': fid_rank_sort_cls_code,
            'fid_blng_cls_code': fid_blng_cls_code,
            'fid_trgt_exls_cls_code': fid_trgt_exls_cls_code,
        })

    def fluctuation(self, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_input_iscd: str, fid_rank_sort_cls_code: str, fid_input_cnt_1: str, fid_prc_cls_code: str, fid_input_price_1: str, fid_input_price_2: str, fid_vol_cnt: str, fid_trgt_cls_code: str, fid_trgt_exls_cls_code: str, fid_div_cls_code: str, fid_rsfl_rate1: str, fid_rsfl_rate2: str) -> dict:
        """국내주식 등락률 순위

        [국내주식] 순위분석

        GET `/uapi/domestic-stock/v1/ranking/fluctuation`
        TR: FHPST01700000
        샘플: korea/examples_llm/domestic_stock/fluctuation

        Args:
            fid_cond_mrkt_div_code: [필수] 필수, 조건 시장 분류 코드
            fid_cond_scr_div_code: [필수] 필수, 조건 화면 분류 코드
            fid_input_iscd: [필수] 필수, 입력 종목코드
            fid_rank_sort_cls_code: [필수] 필수, 순위 정렬 구분 코드
            fid_input_cnt_1: [필수] 필수, 입력 수1
            fid_prc_cls_code: [필수] 필수, 가격 구분 코드
            fid_input_price_1: [필수] 필수, 입력 가격1
            fid_input_price_2: [필수] 필수, 입력 가격2
            fid_vol_cnt: [필수] 필수, 거래량 수
            fid_trgt_cls_code: [필수] 필수, 대상 구분 코드
            fid_trgt_exls_cls_code: [필수] 필수, 대상 제외 구분 코드
            fid_div_cls_code: [필수] 필수, 분류 구분 코드
            fid_rsfl_rate1: [필수] 필수, 등락 비율1
            fid_rsfl_rate2: [필수] 필수, 등락 비율2
        """
        return self._call('domestic_stock.fluctuation', {
            'fid_cond_mrkt_div_code': fid_cond_mrkt_div_code,
            'fid_cond_scr_div_code': fid_cond_scr_div_code,
            'fid_input_iscd': fid_input_iscd,
            'fid_rank_sort_cls_code': fid_rank_sort_cls_code,
            'fid_input_cnt_1': fid_input_cnt_1,
            'fid_prc_cls_code': fid_prc_cls_code,
            'fid_input_price_1': fid_input_price_1,
            'fid_input_price_2': fid_input_price_2,
            'fid_vol_cnt': fid_vol_cnt,
            'fid_trgt_cls_code': fid_trgt_cls_code,
            'fid_trgt_exls_cls_code': fid_trgt_exls_cls_code,
            'fid_div_cls_code': fid_div_cls_code,
            'fid_rsfl_rate1': fid_rsfl_rate1,
            'fid_rsfl_rate2': fid_rsfl_rate2,
        })

    def hts_top_view(self) -> dict:
        """HTS조회상위20종목

        [국내주식] 순위분석

        GET `/uapi/domestic-stock/v1/ranking/hts-top-view`
        TR: HHMCM000100C0
        샘플: korea/examples_llm/domestic_stock/hts_top_view
        """
        return self._call('domestic_stock.hts_top_view', {
            # 파라미터 없음
        })

    def market_cap(self, fid_input_price_2: str, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_div_cls_code: str, fid_input_iscd: str, fid_trgt_cls_code: str, fid_trgt_exls_cls_code: str, fid_input_price_1: str, fid_vol_cnt: str) -> dict:
        """국내주식 시가총액 상위

        [국내주식] 순위분석

        GET `/uapi/domestic-stock/v1/ranking/market-cap`
        TR: FHPST01740000
        샘플: korea/examples_llm/domestic_stock/market_cap

        Args:
            fid_input_price_2: [필수] 입력 가격2
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
            fid_cond_scr_div_code: [필수] 조건 화면 분류 코드
            fid_div_cls_code: [필수] 분류 구분 코드
            fid_input_iscd: [필수] 입력 종목코드
            fid_trgt_cls_code: [필수] 대상 구분 코드
            fid_trgt_exls_cls_code: [필수] 대상 제외 구분 코드
            fid_input_price_1: [필수] 입력 가격1
            fid_vol_cnt: [필수] 거래량 수
        """
        return self._call('domestic_stock.market_cap', {
            'fid_input_price_2': fid_input_price_2,
            'fid_cond_mrkt_div_code': fid_cond_mrkt_div_code,
            'fid_cond_scr_div_code': fid_cond_scr_div_code,
            'fid_div_cls_code': fid_div_cls_code,
            'fid_input_iscd': fid_input_iscd,
            'fid_trgt_cls_code': fid_trgt_cls_code,
            'fid_trgt_exls_cls_code': fid_trgt_exls_cls_code,
            'fid_input_price_1': fid_input_price_1,
            'fid_vol_cnt': fid_vol_cnt,
        })

    def market_value(self, fid_trgt_cls_code: str, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_input_iscd: str, fid_div_cls_code: str, fid_input_price_1: str, fid_input_price_2: str, fid_vol_cnt: str, fid_input_option_1: str, fid_input_option_2: str, fid_rank_sort_cls_code: str, fid_blng_cls_code: str, fid_trgt_exls_cls_code: str) -> dict:
        """국내주식 시장가치 순위

        [국내주식] 순위분석

        GET `/uapi/domestic-stock/v1/ranking/market-value`
        TR: FHPST01790000
        샘플: korea/examples_llm/domestic_stock/market_value

        Args:
            fid_trgt_cls_code: [필수] 대상 구분 코드
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
            fid_cond_scr_div_code: [필수] 조건 화면 분류 코드
            fid_input_iscd: [필수] 입력 종목코드
            fid_div_cls_code: [필수] 분류 구분 코드
            fid_input_price_1: [필수] 입력 가격1
            fid_input_price_2: [필수] 입력 가격2
            fid_vol_cnt: [필수] 거래량 수
            fid_input_option_1: [필수] 입력 옵션1
            fid_input_option_2: [필수] 입력 옵션2
            fid_rank_sort_cls_code: [필수] 순위 정렬 구분 코드
            fid_blng_cls_code: [필수] 소속 구분 코드
            fid_trgt_exls_cls_code: [필수] 대상 제외 구분 코드
        """
        return self._call('domestic_stock.market_value', {
            'fid_trgt_cls_code': fid_trgt_cls_code,
            'fid_cond_mrkt_div_code': fid_cond_mrkt_div_code,
            'fid_cond_scr_div_code': fid_cond_scr_div_code,
            'fid_input_iscd': fid_input_iscd,
            'fid_div_cls_code': fid_div_cls_code,
            'fid_input_price_1': fid_input_price_1,
            'fid_input_price_2': fid_input_price_2,
            'fid_vol_cnt': fid_vol_cnt,
            'fid_input_option_1': fid_input_option_1,
            'fid_input_option_2': fid_input_option_2,
            'fid_rank_sort_cls_code': fid_rank_sort_cls_code,
            'fid_blng_cls_code': fid_blng_cls_code,
            'fid_trgt_exls_cls_code': fid_trgt_exls_cls_code,
        })

    def near_new_highlow(self, fid_aply_rang_vol: str, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_div_cls_code: str, fid_input_cnt_1: str, fid_input_cnt_2: str, fid_prc_cls_code: str, fid_input_iscd: str, fid_trgt_cls_code: str, fid_trgt_exls_cls_code: str, fid_aply_rang_prc_1: str, fid_aply_rang_prc_2: str) -> dict:
        """국내주식 신고_신저근접종목 상위

        [국내주식] 순위분석

        GET `/uapi/domestic-stock/v1/ranking/near-new-highlow`
        TR: FHPST01870000
        샘플: korea/examples_llm/domestic_stock/near_new_highlow

        Args:
            fid_aply_rang_vol: [필수] 적용 범위 거래량
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
            fid_cond_scr_div_code: [필수] 조건 화면 분류 코드
            fid_div_cls_code: [필수] 분류 구분 코드
            fid_input_cnt_1: [필수] 입력 수1
            fid_input_cnt_2: [필수] 입력 수2
            fid_prc_cls_code: [필수] 가격 구분 코드
            fid_input_iscd: [필수] 입력 종목코드
            fid_trgt_cls_code: [필수] 대상 구분 코드
            fid_trgt_exls_cls_code: [필수] 대상 제외 구분 코드
            fid_aply_rang_prc_1: [필수] 적용 범위 가격1
            fid_aply_rang_prc_2: [필수] 적용 범위 가격2
        """
        return self._call('domestic_stock.near_new_highlow', {
            'fid_aply_rang_vol': fid_aply_rang_vol,
            'fid_cond_mrkt_div_code': fid_cond_mrkt_div_code,
            'fid_cond_scr_div_code': fid_cond_scr_div_code,
            'fid_div_cls_code': fid_div_cls_code,
            'fid_input_cnt_1': fid_input_cnt_1,
            'fid_input_cnt_2': fid_input_cnt_2,
            'fid_prc_cls_code': fid_prc_cls_code,
            'fid_input_iscd': fid_input_iscd,
            'fid_trgt_cls_code': fid_trgt_cls_code,
            'fid_trgt_exls_cls_code': fid_trgt_exls_cls_code,
            'fid_aply_rang_prc_1': fid_aply_rang_prc_1,
            'fid_aply_rang_prc_2': fid_aply_rang_prc_2,
        })

    def overtime_fluctuation(self, fid_cond_mrkt_div_code: str, fid_mrkt_cls_code: str, fid_cond_scr_div_code: str, fid_input_iscd: str, fid_div_cls_code: str, fid_input_price_1: str, fid_input_price_2: str, fid_vol_cnt: str, fid_trgt_cls_code: str, fid_trgt_exls_cls_code: str) -> dict:
        """국내주식 시간외등락율순위

        [국내주식] 순위분석

        GET `/uapi/domestic-stock/v1/ranking/overtime-fluctuation`
        TR: FHPST02340000
        샘플: korea/examples_llm/domestic_stock/overtime_fluctuation

        Args:
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
            fid_mrkt_cls_code: [필수] 시장 구분 코드
            fid_cond_scr_div_code: [필수] 조건 화면 분류 코드
            fid_input_iscd: [필수] 입력 종목코드
            fid_div_cls_code: [필수] 분류 구분 코드
            fid_input_price_1: [필수] 입력 가격1
            fid_input_price_2: [필수] 입력 가격2
            fid_vol_cnt: [필수] 거래량 수
            fid_trgt_cls_code: [필수] 대상 구분 코드
            fid_trgt_exls_cls_code: [필수] 대상 제외 구분 코드
        """
        return self._call('domestic_stock.overtime_fluctuation', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_MRKT_CLS_CODE': fid_mrkt_cls_code,
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_DIV_CLS_CODE': fid_div_cls_code,
            'FID_INPUT_PRICE_1': fid_input_price_1,
            'FID_INPUT_PRICE_2': fid_input_price_2,
            'FID_VOL_CNT': fid_vol_cnt,
            'FID_TRGT_CLS_CODE': fid_trgt_cls_code,
            'FID_TRGT_EXLS_CLS_CODE': fid_trgt_exls_cls_code,
        })

    def overtime_volume(self, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_input_iscd: str, fid_rank_sort_cls_code: str, fid_input_price_1: str, fid_input_price_2: str, fid_vol_cnt: str, fid_trgt_cls_code: str, fid_trgt_exls_cls_code: str) -> dict:
        """국내주식 시간외거래량순위

        [국내주식] 순위분석

        GET `/uapi/domestic-stock/v1/ranking/overtime-volume`
        TR: FHPST02350000
        샘플: korea/examples_llm/domestic_stock/overtime_volume

        Args:
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
            fid_cond_scr_div_code: [필수] 조건 화면 분류 코드
            fid_input_iscd: [필수] 입력 종목코드
            fid_rank_sort_cls_code: [필수] 순위 정렬 구분 코드
            fid_input_price_1: [필수] 입력 가격1
            fid_input_price_2: [필수] 입력 가격2
            fid_vol_cnt: [필수] 거래량 수
            fid_trgt_cls_code: [필수] 대상 구분 코드
            fid_trgt_exls_cls_code: [필수] 대상 제외 구분 코드
        """
        return self._call('domestic_stock.overtime_volume', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_RANK_SORT_CLS_CODE': fid_rank_sort_cls_code,
            'FID_INPUT_PRICE_1': fid_input_price_1,
            'FID_INPUT_PRICE_2': fid_input_price_2,
            'FID_VOL_CNT': fid_vol_cnt,
            'FID_TRGT_CLS_CODE': fid_trgt_cls_code,
            'FID_TRGT_EXLS_CLS_CODE': fid_trgt_exls_cls_code,
        })

    def prefer_disparate_ratio(self, fid_vol_cnt: str, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_div_cls_code: str, fid_input_iscd: str, fid_trgt_cls_code: str, fid_trgt_exls_cls_code: str, fid_input_price_1: str, fid_input_price_2: str) -> dict:
        """국내주식 우선주_괴리율 상위

        [국내주식] 순위분석

        GET `/uapi/domestic-stock/v1/ranking/prefer-disparate-ratio`
        TR: FHPST01770000
        샘플: korea/examples_llm/domestic_stock/prefer_disparate_ratio

        Args:
            fid_vol_cnt: [필수] 거래량 수
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
            fid_cond_scr_div_code: [필수] 조건 화면 분류 코드
            fid_div_cls_code: [필수] 분류 구분 코드
            fid_input_iscd: [필수] 입력 종목코드
            fid_trgt_cls_code: [필수] 대상 구분 코드
            fid_trgt_exls_cls_code: [필수] 대상 제외 구분 코드
            fid_input_price_1: [필수] 입력 가격1
            fid_input_price_2: [필수] 입력 가격2
        """
        return self._call('domestic_stock.prefer_disparate_ratio', {
            'fid_vol_cnt': fid_vol_cnt,
            'fid_cond_mrkt_div_code': fid_cond_mrkt_div_code,
            'fid_cond_scr_div_code': fid_cond_scr_div_code,
            'fid_div_cls_code': fid_div_cls_code,
            'fid_input_iscd': fid_input_iscd,
            'fid_trgt_cls_code': fid_trgt_cls_code,
            'fid_trgt_exls_cls_code': fid_trgt_exls_cls_code,
            'fid_input_price_1': fid_input_price_1,
            'fid_input_price_2': fid_input_price_2,
        })

    def profit_asset_index(self, fid_cond_mrkt_div_code: str, fid_trgt_cls_code: str, fid_cond_scr_div_code: str, fid_input_iscd: str, fid_div_cls_code: str, fid_input_price_1: str, fid_input_price_2: str, fid_vol_cnt: str, fid_input_option_1: str, fid_input_option_2: str, fid_rank_sort_cls_code: str, fid_blng_cls_code: str, fid_trgt_exls_cls_code: str) -> dict:
        """국내주식 수익자산지표 순위

        [국내주식] 순위분석

        GET `/uapi/domestic-stock/v1/ranking/profit-asset-index`
        TR: FHPST01730000
        샘플: korea/examples_llm/domestic_stock/profit_asset_index

        Args:
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
            fid_trgt_cls_code: [필수] 대상 구분 코드
            fid_cond_scr_div_code: [필수] 조건 화면 분류 코드
            fid_input_iscd: [필수] 입력 종목코드
            fid_div_cls_code: [필수] 분류 구분 코드
            fid_input_price_1: [필수] 입력 가격1
            fid_input_price_2: [필수] 입력 가격2
            fid_vol_cnt: [필수] 거래량 수
            fid_input_option_1: [필수] 입력 옵션1
            fid_input_option_2: [필수] 입력 옵션2
            fid_rank_sort_cls_code: [필수] 순위 정렬 구분 코드
            fid_blng_cls_code: [필수] 소속 구분 코드
            fid_trgt_exls_cls_code: [필수] 대상 제외 구분 코드
        """
        return self._call('domestic_stock.profit_asset_index', {
            'fid_cond_mrkt_div_code': fid_cond_mrkt_div_code,
            'fid_trgt_cls_code': fid_trgt_cls_code,
            'fid_cond_scr_div_code': fid_cond_scr_div_code,
            'fid_input_iscd': fid_input_iscd,
            'fid_div_cls_code': fid_div_cls_code,
            'fid_input_price_1': fid_input_price_1,
            'fid_input_price_2': fid_input_price_2,
            'fid_vol_cnt': fid_vol_cnt,
            'fid_input_option_1': fid_input_option_1,
            'fid_input_option_2': fid_input_option_2,
            'fid_rank_sort_cls_code': fid_rank_sort_cls_code,
            'fid_blng_cls_code': fid_blng_cls_code,
            'fid_trgt_exls_cls_code': fid_trgt_exls_cls_code,
        })

    def short_sale(self, fid_aply_rang_vol: str, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_input_iscd: str, fid_period_div_code: str, fid_input_cnt_1: str, fid_trgt_exls_cls_code: str, fid_trgt_cls_code: str, fid_aply_rang_prc_1: str, fid_aply_rang_prc_2: str) -> dict:
        """국내주식 공매도 상위종목

        [국내주식] 순위분석

        GET `/uapi/domestic-stock/v1/ranking/short-sale`
        TR: FHPST04820000
        샘플: korea/examples_llm/domestic_stock/short_sale

        Args:
            fid_aply_rang_vol: [필수] FID 적용 범위 거래량
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
            fid_cond_scr_div_code: [필수] 조건 화면 분류 코드
            fid_input_iscd: [필수] 입력 종목코드
            fid_period_div_code: [필수] 조회구분 (일/월)
            fid_input_cnt_1: [필수] 조회가간(일수)
            fid_trgt_exls_cls_code: [필수] 대상 제외 구분 코드
            fid_trgt_cls_code: [필수] FID 대상 구분 코드
            fid_aply_rang_prc_1: [필수] FID 적용 범위 가격1
            fid_aply_rang_prc_2: [필수] FID 적용 범위 가격2
        """
        return self._call('domestic_stock.short_sale', {
            'FID_APLY_RANG_VOL': fid_aply_rang_vol,
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_PERIOD_DIV_CODE': fid_period_div_code,
            'FID_INPUT_CNT_1': fid_input_cnt_1,
            'FID_TRGT_EXLS_CLS_CODE': fid_trgt_exls_cls_code,
            'FID_TRGT_CLS_CODE': fid_trgt_cls_code,
            'FID_APLY_RANG_PRC_1': fid_aply_rang_prc_1,
            'FID_APLY_RANG_PRC_2': fid_aply_rang_prc_2,
        })

    def top_interest_stock(self, fid_input_iscd_2: str, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_input_iscd: str, fid_trgt_cls_code: str, fid_trgt_exls_cls_code: str, fid_input_price_1: str, fid_input_price_2: str, fid_vol_cnt: str, fid_div_cls_code: str, fid_input_cnt_1: str) -> dict:
        """국내주식 관심종목등록 상위

        [국내주식] 순위분석

        GET `/uapi/domestic-stock/v1/ranking/top-interest-stock`
        TR: FHPST01800000
        샘플: korea/examples_llm/domestic_stock/top_interest_stock

        Args:
            fid_input_iscd_2: [필수] 입력 종목코드2
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
            fid_cond_scr_div_code: [필수] 조건 화면 분류 코드
            fid_input_iscd: [필수] 입력 종목코드
            fid_trgt_cls_code: [필수] 대상 구분 코드
            fid_trgt_exls_cls_code: [필수] 대상 제외 구분 코드
            fid_input_price_1: [필수] 입력 가격1
            fid_input_price_2: [필수] 입력 가격2
            fid_vol_cnt: [필수] 거래량 수
            fid_div_cls_code: [필수] 분류 구분 코드
            fid_input_cnt_1: [필수] 입력 수1
        """
        return self._call('domestic_stock.top_interest_stock', {
            'fid_input_iscd_2': fid_input_iscd_2,
            'fid_cond_mrkt_div_code': fid_cond_mrkt_div_code,
            'fid_cond_scr_div_code': fid_cond_scr_div_code,
            'fid_input_iscd': fid_input_iscd,
            'fid_trgt_cls_code': fid_trgt_cls_code,
            'fid_trgt_exls_cls_code': fid_trgt_exls_cls_code,
            'fid_input_price_1': fid_input_price_1,
            'fid_input_price_2': fid_input_price_2,
            'fid_vol_cnt': fid_vol_cnt,
            'fid_div_cls_code': fid_div_cls_code,
            'fid_input_cnt_1': fid_input_cnt_1,
        })

    def traded_by_company(self, fid_trgt_exls_cls_code: str, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_div_cls_code: str, fid_rank_sort_cls_code: str, fid_input_date_1: str, fid_input_date_2: str, fid_input_iscd: str, fid_trgt_cls_code: str, fid_aply_rang_vol: str, fid_aply_rang_prc_2: str, fid_aply_rang_prc_1: str) -> dict:
        """국내주식 당사매매종목 상위

        [국내주식] 순위분석

        GET `/uapi/domestic-stock/v1/ranking/traded-by-company`
        TR: FHPST01860000
        샘플: korea/examples_llm/domestic_stock/traded_by_company

        Args:
            fid_trgt_exls_cls_code: [필수] 대상 제외 구분 코드
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
            fid_cond_scr_div_code: [필수] 조건 화면 분류 코드
            fid_div_cls_code: [필수] 분류 구분 코드
            fid_rank_sort_cls_code: [필수] 순위 정렬 구분 코드
            fid_input_date_1: [필수] 입력 날짜1
            fid_input_date_2: [필수] 입력 날짜2
            fid_input_iscd: [필수] 입력 종목코드
            fid_trgt_cls_code: [필수] 대상 구분 코드
            fid_aply_rang_vol: [필수] 적용 범위 거래량
            fid_aply_rang_prc_2: [필수] 적용 범위 가격2
            fid_aply_rang_prc_1: [필수] 적용 범위 가격1
        """
        return self._call('domestic_stock.traded_by_company', {
            'fid_trgt_exls_cls_code': fid_trgt_exls_cls_code,
            'fid_cond_mrkt_div_code': fid_cond_mrkt_div_code,
            'fid_cond_scr_div_code': fid_cond_scr_div_code,
            'fid_div_cls_code': fid_div_cls_code,
            'fid_rank_sort_cls_code': fid_rank_sort_cls_code,
            'fid_input_date_1': fid_input_date_1,
            'fid_input_date_2': fid_input_date_2,
            'fid_input_iscd': fid_input_iscd,
            'fid_trgt_cls_code': fid_trgt_cls_code,
            'fid_aply_rang_vol': fid_aply_rang_vol,
            'fid_aply_rang_prc_2': fid_aply_rang_prc_2,
            'fid_aply_rang_prc_1': fid_aply_rang_prc_1,
        })

    def volume_power(self, fid_trgt_exls_cls_code: str, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_input_iscd: str, fid_div_cls_code: str, fid_input_price_1: str, fid_input_price_2: str, fid_vol_cnt: str, fid_trgt_cls_code: str) -> dict:
        """국내주식 체결강도 상위

        [국내주식] 순위분석

        GET `/uapi/domestic-stock/v1/ranking/volume-power`
        TR: FHPST01680000
        샘플: korea/examples_llm/domestic_stock/volume_power

        Args:
            fid_trgt_exls_cls_code: [필수] 대상 제외 구분 코드
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
            fid_cond_scr_div_code: [필수] 조건 화면 분류 코드
            fid_input_iscd: [필수] 입력 종목코드
            fid_div_cls_code: [필수] 분류 구분 코드
            fid_input_price_1: [필수] 입력 가격1
            fid_input_price_2: [필수] 입력 가격2
            fid_vol_cnt: [필수] 거래량 수
            fid_trgt_cls_code: [필수] 대상 구분 코드
        """
        return self._call('domestic_stock.volume_power', {
            'fid_trgt_exls_cls_code': fid_trgt_exls_cls_code,
            'fid_cond_mrkt_div_code': fid_cond_mrkt_div_code,
            'fid_cond_scr_div_code': fid_cond_scr_div_code,
            'fid_input_iscd': fid_input_iscd,
            'fid_div_cls_code': fid_div_cls_code,
            'fid_input_price_1': fid_input_price_1,
            'fid_input_price_2': fid_input_price_2,
            'fid_vol_cnt': fid_vol_cnt,
            'fid_trgt_cls_code': fid_trgt_cls_code,
        })

    def volume_rank(self, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_input_iscd: str, fid_div_cls_code: str, fid_blng_cls_code: str, fid_trgt_cls_code: str, fid_trgt_exls_cls_code: str, fid_input_price_1: str, fid_input_price_2: str, fid_vol_cnt: str, fid_input_date_1: str) -> dict:
        """거래량순위

        [국내주식] 순위분석

        GET `/uapi/domestic-stock/v1/quotations/volume-rank`
        TR: FHPST01710000
        샘플: korea/examples_llm/domestic_stock/volume_rank

        Args:
            fid_cond_mrkt_div_code: [필수] 필수, 조건 시장 분류 코드
            fid_cond_scr_div_code: [필수] 필수, 조건 화면 분류 코드
            fid_input_iscd: [필수] 필수, 입력 종목코드
            fid_div_cls_code: [필수] 필수, 분류 구분 코드
            fid_blng_cls_code: [필수] 필수, 소속 구분 코드
            fid_trgt_cls_code: [필수] 필수, 대상 구분 코드
            fid_trgt_exls_cls_code: [필수] 필수, 대상 제외 구분 코드
            fid_input_price_1: [필수] 필수, 입력 가격1
            fid_input_price_2: [필수] 필수, 입력 가격2
            fid_vol_cnt: [필수] 필수, 거래량 수
            fid_input_date_1: [필수] 필수, 입력 날짜1
        """
        return self._call('domestic_stock.volume_rank', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_DIV_CLS_CODE': fid_div_cls_code,
            'FID_BLNG_CLS_CODE': fid_blng_cls_code,
            'FID_TRGT_CLS_CODE': fid_trgt_cls_code,
            'FID_TRGT_EXLS_CLS_CODE': fid_trgt_exls_cls_code,
            'FID_INPUT_PRICE_1': fid_input_price_1,
            'FID_INPUT_PRICE_2': fid_input_price_2,
            'FID_VOL_CNT': fid_vol_cnt,
            'FID_INPUT_DATE_1': fid_input_date_1,
        })

    def capture_uplowprice(self, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_prc_cls_code: str, fid_div_cls_code: str, fid_input_iscd: str, fid_trgt_cls_code: str = '', fid_trgt_exls_cls_code: str = '', fid_input_price_1: str = '', fid_input_price_2: str = '', fid_vol_cnt: str = '') -> dict:
        """국내주식 상하한가 포착

        국내주식 상하한가 포착 API입니다.

        GET `/uapi/domestic-stock/v1/quotations/capture-uplowprice`
        TR: FHKST130000C0
        샘플: korea/examples_llm/domestic_stock/capture_uplowprice

        Args:
            fid_cond_mrkt_div_code: [필수] 조건시장분류코드 (ex. J:주식)
            fid_cond_scr_div_code: [필수] 조건화면분류코드 (ex. 11300)
            fid_prc_cls_code: [필수] 상하한가 구분코드 (ex. 0:상한가, 1:하한가)
            fid_div_cls_code: [필수]
            fid_input_iscd: [필수] 입력종목코드 (ex. 0000:전체, 0001:코스피, 1001:코스닥)
            fid_trgt_cls_code: 대상구분코드
            fid_trgt_exls_cls_code: 대상제외구분코드
            fid_input_price_1: 입력가격1
            fid_input_price_2: 입력가격2
            fid_vol_cnt: 거래량수
        """
        return self._call('domestic_stock.capture_uplowprice', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_PRC_CLS_CODE': fid_prc_cls_code,
            'FID_DIV_CLS_CODE': fid_div_cls_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_TRGT_CLS_CODE': fid_trgt_cls_code,
            'FID_TRGT_EXLS_CLS_CODE': fid_trgt_exls_cls_code,
            'FID_INPUT_PRICE_1': fid_input_price_1,
            'FID_INPUT_PRICE_2': fid_input_price_2,
            'FID_VOL_CNT': fid_vol_cnt,
        })

    def comp_program_trade_daily(self, fid_cond_mrkt_div_code: str, fid_mrkt_cls_code: str, fid_input_date_1: str = '', fid_input_date_2: str = '') -> dict:
        """프로그램매매 종합현황(일별)

        프로그램매매 종합현황(일별) API입니다.

        GET `/uapi/domestic-stock/v1/quotations/comp-program-trade-daily`
        TR: FHPPG04600001
        샘플: korea/examples_llm/domestic_stock/comp_program_trade_daily

        Args:
            fid_cond_mrkt_div_code: [필수] 조건시장분류코드 (ex. J:주식,NX:NXT,UN:통합)
            fid_mrkt_cls_code: [필수] 시장구분코드 (ex. K:코스피,Q:코스닥)
            fid_input_date_1: 검색시작일
            fid_input_date_2: 검색종료일
        """
        return self._call('domestic_stock.comp_program_trade_daily', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_MRKT_CLS_CODE': fid_mrkt_cls_code,
            'FID_INPUT_DATE_1': fid_input_date_1,
            'FID_INPUT_DATE_2': fid_input_date_2,
        })

    def comp_program_trade_today(self, fid_cond_mrkt_div_code: str, fid_mrkt_cls_code: str, fid_sctn_cls_code: str = '', fid_input_iscd: str = '', fid_cond_mrkt_div_code1: str = '', fid_input_hour_1: str = '') -> dict:
        """프로그램매매 종합현황(시간)

        프로그램매매 종합현황(시간) API입니다.

        GET `/uapi/domestic-stock/v1/quotations/comp-program-trade-today`
        TR: FHPPG04600101
        샘플: korea/examples_llm/domestic_stock/comp_program_trade_today

        Args:
            fid_cond_mrkt_div_code: [필수] 시장 구분 코드 (J:KRX,NX:NXT,UN:통합)
            fid_mrkt_cls_code: [필수] 시장구분코드 (K:코스피, Q:코스닥)
            fid_sctn_cls_code: 구간 구분 코드
            fid_input_iscd: 입력종목코드
            fid_cond_mrkt_div_code1: 시장분류코드
            fid_input_hour_1: 입력시간
        """
        return self._call('domestic_stock.comp_program_trade_today', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_MRKT_CLS_CODE': fid_mrkt_cls_code,
            'FID_SCTN_CLS_CODE': fid_sctn_cls_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_COND_MRKT_DIV_CODE1': fid_cond_mrkt_div_code1,
            'FID_INPUT_HOUR_1': fid_input_hour_1,
        })

    def daily_credit_balance(self, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_input_iscd: str, fid_input_date_1: str) -> dict:
        """국내주식 신용잔고 일별추이

        국내주식 신용잔고 일별추이 API입니다.

        GET `/uapi/domestic-stock/v1/quotations/daily-credit-balance`
        TR: FHPST04760000
        샘플: korea/examples_llm/domestic_stock/daily_credit_balance

        Args:
            fid_cond_mrkt_div_code: [필수] 시장 분류 코드
            fid_cond_scr_div_code: [필수] 화면 분류 코드
            fid_input_iscd: [필수] 종목코드
            fid_input_date_1: [필수] 결제일자
        """
        return self._call('domestic_stock.daily_credit_balance', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_INPUT_DATE_1': fid_input_date_1,
        })

    def daily_loan_trans(self, mrkt_div_cls_code: str, mksc_shrn_iscd: str, start_date: str = '', end_date: str = '', cts: str = '') -> dict:
        """종목별 일별 대차거래추이

        종목별 일별 대차거래추이 API입니다.

        GET `/uapi/domestic-stock/v1/quotations/daily-loan-trans`
        TR: HHPST074500C0
        샘플: korea/examples_llm/domestic_stock/daily_loan_trans

        Args:
            mrkt_div_cls_code: [필수] 조회구분 (ex. 1:코스피,2:코스닥,3:종목)
            mksc_shrn_iscd: [필수] 종목코드 (ex. 123456)
            start_date: 시작일자
            end_date: 종료일자
            cts: 이전조회KEY
        """
        return self._call('domestic_stock.daily_loan_trans', {
            'MRKT_DIV_CLS_CODE': mrkt_div_cls_code,
            'MKSC_SHRN_ISCD': mksc_shrn_iscd,
            'START_DATE': start_date,
            'END_DATE': end_date,
            'CTS': cts,
        })

    def daily_short_sale(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str, fid_input_date_1: str = '', fid_input_date_2: str = '') -> dict:
        """국내주식 공매도 일별추이

        국내주식 공매도 일별추이를 조회합니다.

        GET `/uapi/domestic-stock/v1/quotations/daily-short-sale`
        TR: FHPST04830000
        샘플: korea/examples_llm/domestic_stock/daily_short_sale

        Args:
            fid_cond_mrkt_div_code: [필수] 시장분류코드 (ex. J:주식)
            fid_input_iscd: [필수] 종목코드 (ex. 123456)
            fid_input_date_1: 시작일자
            fid_input_date_2: 종료일자
        """
        return self._call('domestic_stock.daily_short_sale', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_INPUT_DATE_1': fid_input_date_1,
            'FID_INPUT_DATE_2': fid_input_date_2,
        })

    def exp_price_trend(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str, fid_mkop_cls_code: str) -> dict:
        """국내주식 예상체결가 추이

        국내주식 예상체결가 추이 API입니다.

        GET `/uapi/domestic-stock/v1/quotations/exp-price-trend`
        TR: FHPST01810000
        샘플: korea/examples_llm/domestic_stock/exp_price_trend

        Args:
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드 (ex. J)
            fid_input_iscd: [필수] 입력 종목코드 (ex. 123456)
            fid_mkop_cls_code: [필수] (ex. 0:전체, 4:체결량 0 제외)
        """
        return self._call('domestic_stock.exp_price_trend', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_MKOP_CLS_CODE': fid_mkop_cls_code,
        })

    def foreign_institution_total(self, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_input_iscd: str, fid_div_cls_code: str, fid_rank_sort_cls_code: str, fid_etc_cls_code: str) -> dict:
        """국내기관_외국인 매매종목가집계

        국내기관_외국인 매매종목가집계 API입니다.

        GET `/uapi/domestic-stock/v1/quotations/foreign-institution-total`
        TR: FHPTJ04400000
        샘플: korea/examples_llm/domestic_stock/foreign_institution_total

        Args:
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
            fid_cond_scr_div_code: [필수] 조건화면분류코드
            fid_input_iscd: [필수] 입력 종목코드
            fid_div_cls_code: [필수] 분류구분코드
            fid_rank_sort_cls_code: [필수] 순위정렬구분코드
            fid_etc_cls_code: [필수] 기타구분정렬
        """
        return self._call('domestic_stock.foreign_institution_total', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_DIV_CLS_CODE': fid_div_cls_code,
            'FID_RANK_SORT_CLS_CODE': fid_rank_sort_cls_code,
            'FID_ETC_CLS_CODE': fid_etc_cls_code,
        })

    def frgnmem_pchs_trend(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str, fid_input_iscd_2: str) -> dict:
        """종목별 외국계 순매수추이

        종목별 외국계 순매수추이 API입니다.

        GET `/uapi/domestic-stock/v1/quotations/frgnmem-pchs-trend`
        TR: FHKST644400C0
        샘플: korea/examples_llm/domestic_stock/frgnmem_pchs_trend

        Args:
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드 (ex. J)
            fid_input_iscd: [필수] 입력 종목코드 (ex. 123456)
            fid_input_iscd_2: [필수] 입력 종목코드 (ex. 99999)
        """
        return self._call('domestic_stock.frgnmem_pchs_trend', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_INPUT_ISCD_2': fid_input_iscd_2,
        })

    def frgnmem_trade_estimate(self, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_input_iscd: str, fid_rank_sort_cls_code: str, fid_rank_sort_cls_code_2: str) -> dict:
        """외국계 매매종목 가집계

        외국계 매매종목 가집계 API입니다.

        GET `/uapi/domestic-stock/v1/quotations/frgnmem-trade-estimate`
        TR: FHKST644100C0
        샘플: korea/examples_llm/domestic_stock/frgnmem_trade_estimate
        """
        return self._call('domestic_stock.frgnmem_trade_estimate', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_RANK_SORT_CLS_CODE': fid_rank_sort_cls_code,
            'FID_RANK_SORT_CLS_CODE_2': fid_rank_sort_cls_code_2,
        })

    def frgnmem_trade_trend(self, fid_cond_scr_div_code: str, fid_cond_mrkt_div_code: str, fid_input_iscd: str, fid_input_iscd_2: str, fid_mrkt_cls_code: str, fid_vol_cnt: str) -> dict:
        """회원사 실시간 매매동향(틱)

        [국내주식] 시세분석

        GET `/uapi/domestic-stock/v1/quotations/frgnmem-trade-trend`
        TR: FHPST04320000
        샘플: korea/examples_llm/domestic_stock/frgnmem_trade_trend

        Args:
            fid_cond_scr_div_code: [필수] 화면분류코드
            fid_cond_mrkt_div_code: [필수] 조건시장구분코드
            fid_input_iscd: [필수] 종목코드
            fid_input_iscd_2: [필수] 회원사코드
            fid_mrkt_cls_code: [필수] 시장구분코드
            fid_vol_cnt: [필수] 거래량
        """
        return self._call('domestic_stock.frgnmem_trade_trend', {
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_INPUT_ISCD_2': fid_input_iscd_2,
            'FID_MRKT_CLS_CODE': fid_mrkt_cls_code,
            'FID_VOL_CNT': fid_vol_cnt,
        })

    def inquire_daily_trade_volume(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str, fid_period_div_code: str, fid_input_date_1: str = '', fid_input_date_2: str = '') -> dict:
        """종목별일별매수매도체결량

        종목별일별매수매도체결량 API입니다. 실전계좌의 경우, 한 번의 호출에 최대 100건까지 확인 가능합니다.

        GET `/uapi/domestic-stock/v1/quotations/inquire-daily-trade-volume`
        TR: FHKST03010800
        샘플: korea/examples_llm/domestic_stock/inquire_daily_trade_volume

        Args:
            fid_cond_mrkt_div_code: [필수] FID 조건 시장 분류 코드
            fid_input_iscd: [필수] FID 입력 종목코드
            fid_period_div_code: [필수] FID 기간 분류 코드
            fid_input_date_1: FID 입력 날짜1
            fid_input_date_2: FID 입력 날짜2
        """
        return self._call('domestic_stock.inquire_daily_trade_volume', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_PERIOD_DIV_CODE': fid_period_div_code,
            'FID_INPUT_DATE_1': fid_input_date_1,
            'FID_INPUT_DATE_2': fid_input_date_2,
        })

    def inquire_investor_daily_by_market(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str, fid_input_date_1: str, fid_input_iscd_1: str, fid_input_date_2: str, fid_input_iscd_2: str) -> dict:
        """시장별 투자자매매동향(일별)

        시장별 투자자매매동향(일별) API입니다.

        GET `/uapi/domestic-stock/v1/quotations/inquire-investor-daily-by-market`
        TR: FHPTJ04040000
        샘플: korea/examples_llm/domestic_stock/inquire_investor_daily_by_market

        Args:
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드 (ex. U:업종)
            fid_input_iscd: [필수] 입력 종목코드 (ex. 0001)
            fid_input_date_1: [필수] 입력 날짜1 (ex. 20250701)
            fid_input_iscd_1: [필수] 입력 종목코드 (ex. KSP:코스피, KSQ:코스닥)
            fid_input_date_2: [필수] 입력 날짜1과 동일날짜 입력
            fid_input_iscd_2: [필수] 입력 종목코드 (ex. 업종분류코드)
        """
        return self._call('domestic_stock.inquire_investor_daily_by_market', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_INPUT_DATE_1': fid_input_date_1,
            'FID_INPUT_ISCD_1': fid_input_iscd_1,
            'FID_INPUT_DATE_2': fid_input_date_2,
            'FID_INPUT_ISCD_2': fid_input_iscd_2,
        })

    def inquire_investor_time_by_market(self, fid_input_iscd: str, fid_input_iscd_2: str) -> dict:
        """시장별 투자자매매동향(시세)

        시장별 투자자매매동향(시세성) API입니다.

        GET `/uapi/domestic-stock/v1/quotations/inquire-investor-time-by-market`
        TR: FHPTJ04030000
        샘플: korea/examples_llm/domestic_stock/inquire_investor_time_by_market

        Args:
            fid_input_iscd: [필수] 시장구분
            fid_input_iscd_2: [필수] 업종구분
        """
        return self._call('domestic_stock.inquire_investor_time_by_market', {
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_INPUT_ISCD_2': fid_input_iscd_2,
        })

    def inquire_member_daily(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str, fid_input_iscd_2: str, fid_input_date_1: str, fid_input_date_2: str, fid_sctn_cls_code: str = '') -> dict:
        """주식현재가 회원사 종목매매동향

        주식현재가 회원사 종목매매동향 API입니다.

        GET `/uapi/domestic-stock/v1/quotations/inquire-member-daily`
        TR: FHPST04540000
        샘플: korea/examples_llm/domestic_stock/inquire_member_daily

        Args:
            fid_cond_mrkt_div_code: [필수] 조건시장분류코드 (ex. 주식J)
            fid_input_iscd: [필수] 입력종목코드 (ex. 123456)
            fid_input_iscd_2: [필수] 회원사코드 (ex. 회원사코드 FAQ 종목정보 다운로드(국내) > 회원사 참조)
            fid_input_date_1: [필수] 입력날짜1
            fid_input_date_2: [필수] 입력날짜2
            fid_sctn_cls_code: 데이터 순위 (초기값: "")
        """
        return self._call('domestic_stock.inquire_member_daily', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_INPUT_ISCD_2': fid_input_iscd_2,
            'FID_INPUT_DATE_1': fid_input_date_1,
            'FID_INPUT_DATE_2': fid_input_date_2,
            'FID_SCTN_CLS_CODE': fid_sctn_cls_code,
        })

    def intstock_grouplist(self, type: str, fid_etc_cls_code: str, user_id: str) -> dict:
        """관심종목 그룹조회

        관심종목 그룹조회 API입니다.

        GET `/uapi/domestic-stock/v1/quotations/intstock-grouplist`
        TR: HHKCM113004C7
        샘플: korea/examples_llm/domestic_stock/intstock_grouplist

        Args:
            type: [필수] 관심종목구분코드 (ex. 1)
            fid_etc_cls_code: [필수] FID 기타 구분 코드 (ex. 00)
            user_id: [필수] 사용자 ID
        """
        return self._call('domestic_stock.intstock_grouplist', {
            'TYPE': type,
            'FID_ETC_CLS_CODE': fid_etc_cls_code,
            'USER_ID': user_id,
        })

    def intstock_multprice(self, fid_cond_mrkt_div_code_1: str, fid_input_iscd_1: str) -> dict:
        """관심종목(멀티종목) 시세조회

        관심종목(멀티종목) 시세조회 API입니다.

        GET `/uapi/domestic-stock/v1/quotations/intstock-multprice`
        TR: FHKST11300006
        샘플: korea/examples_llm/domestic_stock/intstock_multprice

        Args:
            fid_cond_mrkt_div_code_1: [필수] 조건 시장 분류 코드1 (ex. J)
            fid_input_iscd_1: [필수] 입력 종목코드1 (ex. 123456)
        """
        return self._call('domestic_stock.intstock_multprice', {
            'FID_COND_MRKT_DIV_CODE_1': fid_cond_mrkt_div_code_1,
            'FID_INPUT_ISCD_1': fid_input_iscd_1,
        })

    def intstock_stocklist_by_group(self, type: str, user_id: str, inter_grp_code: str, fid_etc_cls_code: str, data_rank: str = '', inter_grp_name: str = '', hts_kor_isnm: str = '', cntg_cls_code: str = '') -> dict:
        """관심종목 그룹별 종목조회

        관심종목 그룹별 종목조회 API입니다.

        GET `/uapi/domestic-stock/v1/quotations/intstock-stocklist-by-group`
        TR: HHKCM113004C6
        샘플: korea/examples_llm/domestic_stock/intstock_stocklist_by_group

        Args:
            type: [필수] 관심종목구분코드 (ex. 1)
            user_id: [필수] 사용자 ID
            inter_grp_code: [필수] 관심 그룹 코드 (ex. 001)
            fid_etc_cls_code: [필수] 기타 구분 코드 (ex. 4)
            data_rank: 데이터 순위
            inter_grp_name: 관심 그룹 명
            hts_kor_isnm: HTS 한글 종목명
            cntg_cls_code: 체결 구분 코드
        """
        return self._call('domestic_stock.intstock_stocklist_by_group', {
            'TYPE': type,
            'USER_ID': user_id,
            'INTER_GRP_CODE': inter_grp_code,
            'FID_ETC_CLS_CODE': fid_etc_cls_code,
            'DATA_RANK': data_rank,
            'INTER_GRP_NAME': inter_grp_name,
            'HTS_KOR_ISNM': hts_kor_isnm,
            'CNTG_CLS_CODE': cntg_cls_code,
        })

    def investor_program_trade_today(self, mrkt_div_cls_code: str) -> dict:
        """프로그램매매 투자자매매동향(당일)

        프로그램매매 투자자매매동향(당일) API입니다.

        GET `/uapi/domestic-stock/v1/quotations/investor-program-trade-today`
        TR: HHPPG046600C1
        샘플: korea/examples_llm/domestic_stock/investor_program_trade_today

        Args:
            mrkt_div_cls_code: [필수] 시장 구분 코드 (ex. 1:코스피, 4:코스닥)
        """
        return self._call('domestic_stock.investor_program_trade_today', {
            'MRKT_DIV_CLS_CODE': mrkt_div_cls_code,
        })

    def investor_trade_by_stock_daily(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str, fid_input_date_1: str, fid_org_adj_prc: str, fid_etc_cls_code: str) -> dict:
        """종목별 투자자매매동향(일별)

        [국내주식] 시세분석

        GET `/uapi/domestic-stock/v1/quotations/investor-trade-by-stock-daily`
        TR: FHPTJ04160001
        샘플: korea/examples_llm/domestic_stock/investor_trade_by_stock_daily

        Args:
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
            fid_input_iscd: [필수] 입력 종목코드
            fid_input_date_1: [필수] 입력 날짜1
            fid_org_adj_prc: [필수] 수정주가 원주가 가격
            fid_etc_cls_code: [필수] 기타 구분 코드
        """
        return self._call('domestic_stock.investor_trade_by_stock_daily', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_INPUT_DATE_1': fid_input_date_1,
            'FID_ORG_ADJ_PRC': fid_org_adj_prc,
            'FID_ETC_CLS_CODE': fid_etc_cls_code,
        })

    def investor_trend_estimate(self, mksc_shrn_iscd: str) -> dict:
        """종목별 외인기관 추정가집계

        국내주식 종목별 외국인, 기관 추정가집계 API입니다.

        GET `/uapi/domestic-stock/v1/quotations/investor-trend-estimate`
        TR: HHPTJ04160200
        샘플: korea/examples_llm/domestic_stock/investor_trend_estimate

        Args:
            mksc_shrn_iscd: [필수] 종목코드 (ex. 123456)
        """
        return self._call('domestic_stock.investor_trend_estimate', {
            'MKSC_SHRN_ISCD': mksc_shrn_iscd,
        })

    def mktfunds(self, fid_input_date_1: str = '') -> dict:
        """국내 증시자금 종합

        국내 증시자금 종합 API입니다.

        GET `/uapi/domestic-stock/v1/quotations/mktfunds`
        TR: FHKST649100C0
        샘플: korea/examples_llm/domestic_stock/mktfunds
        """
        return self._call('domestic_stock.mktfunds', {
            'FID_INPUT_DATE_1': fid_input_date_1,
        })

    def overtime_exp_trans_fluct(self, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_input_iscd: str, fid_rank_sort_cls_code: str, fid_div_cls_code: str, fid_input_price_1: str = '', fid_input_price_2: str = '', fid_input_vol_1: str = '') -> dict:
        """국내주식 시간외예상체결등락률

        국내주식 시간외예상체결등락률 API입니다.

        GET `/uapi/domestic-stock/v1/ranking/overtime-exp-trans-fluct`
        TR: FHKST11860000
        샘플: korea/examples_llm/domestic_stock/overtime_exp_trans_fluct

        Args:
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드 (ex. J:주식)
            fid_cond_scr_div_code: [필수] 조건 화면 분류 코드 (ex. 11186)
            fid_input_iscd: [필수] 입력 종목코드 (ex. 0000:전체, 0001:코스피, 1001:코스닥)
            fid_rank_sort_cls_code: [필수] 순위 정렬 구분 코드 (ex. 0:상승률, 1:상승폭, 2:보합, 3:하락률, 4:하락폭)
            fid_div_cls_code: [필수] 분류 구분 코드 (ex. 0:전체, 1:관리종목, 2:투자주의, 3:투자경고, 4:투자위험예고, 5:투자위험, 6:보통주, 7:우선주)
            fid_input_price_1: 입력 가격1
            fid_input_price_2: 입력 가격2
            fid_input_vol_1: 입력 거래량
        """
        return self._call('domestic_stock.overtime_exp_trans_fluct', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_RANK_SORT_CLS_CODE': fid_rank_sort_cls_code,
            'FID_DIV_CLS_CODE': fid_div_cls_code,
            'FID_INPUT_PRICE_1': fid_input_price_1,
            'FID_INPUT_PRICE_2': fid_input_price_2,
            'FID_INPUT_VOL_1': fid_input_vol_1,
        })

    def pbar_tratio(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str, fid_cond_scr_div_code: str, fid_input_hour_1: str = '') -> dict:
        """국내주식 매물대/거래비중

        국내주식 매물대/거래비중 API입니다.

        GET `/uapi/domestic-stock/v1/quotations/pbar-tratio`
        TR: FHPST01130000
        샘플: korea/examples_llm/domestic_stock/pbar_tratio

        Args:
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드 (ex. J)
            fid_input_iscd: [필수] 입력 종목코드 (ex. 123456)
            fid_cond_scr_div_code: [필수] 조건화면분류코드 (ex. 20113)
            fid_input_hour_1: 입력시간 (기본값: "")
        """
        return self._call('domestic_stock.pbar_tratio', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_INPUT_HOUR_1': fid_input_hour_1,
        })

    def program_trade_by_stock(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str) -> dict:
        """종목별 프로그램매매추이(체결)

        국내주식 종목별 프로그램매매추이(체결) API입니다.

        GET `/uapi/domestic-stock/v1/quotations/program-trade-by-stock`
        TR: FHPPG04650101
        샘플: korea/examples_llm/domestic_stock/program_trade_by_stock

        Args:
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드 (ex. J:KRX,NX:NXT,UN:통합)
            fid_input_iscd: [필수] 종목코드 (ex. 123456)
        """
        return self._call('domestic_stock.program_trade_by_stock', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
        })

    def program_trade_by_stock_daily(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str, fid_input_date_1: str = '') -> dict:
        """종목별 프로그램매매추이(일별)

        국내주식 종목별 프로그램매매추이(일별) API입니다.

        GET `/uapi/domestic-stock/v1/quotations/program-trade-by-stock-daily`
        TR: FHPPG04650201
        샘플: korea/examples_llm/domestic_stock/program_trade_by_stock_daily

        Args:
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드 (ex. J:KRX,NX:NXT,UN:통합)
            fid_input_iscd: [필수] 입력 종목코드 (ex. 123456)
            fid_input_date_1: 입력날짜 (초기값: "")
        """
        return self._call('domestic_stock.program_trade_by_stock_daily', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_INPUT_DATE_1': fid_input_date_1,
        })

    def psearch_result(self, user_id: str, seq: str) -> dict:
        """종목조건검색조회

        HTS(efriend Plus) [0110] 조건검색에서 등록 및 서버저장한 나의 조건 목록을 확인할 수 있는 API입니다.

        GET `/uapi/domestic-stock/v1/quotations/psearch-result`
        TR: HHKST03900400
        샘플: korea/examples_llm/domestic_stock/psearch_result

        Args:
            user_id: [필수] 사용자 HTS ID
            seq: [필수] 사용자조건 키값
        """
        return self._call('domestic_stock.psearch_result', {
            'user_id': user_id,
            'seq': seq,
        })

    def psearch_title(self, user_id: str) -> dict:
        """종목조건검색 목록조회

        [국내주식] 시세분석 > 종목조건검색 목록조회[국내주식-038]

        GET `/uapi/domestic-stock/v1/quotations/psearch-title`
        TR: HHKST03900300
        샘플: korea/examples_llm/domestic_stock/psearch_title

        Args:
            user_id: [필수] 사용자 HTS ID (ex. U:업종)
        """
        return self._call('domestic_stock.psearch_title', {
            'user_id': user_id,
        })

    def tradprt_byamt(self, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_input_iscd: str) -> dict:
        """국내주식 체결금액별 매매비중

        국내주식 체결금액별 매매비중 API입니다.

        GET `/uapi/domestic-stock/v1/quotations/tradprt-byamt`
        TR: FHKST111900C0
        샘플: korea/examples_llm/domestic_stock/tradprt_byamt

        Args:
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드 (ex. J)
            fid_cond_scr_div_code: [필수] 조건화면분류코드 (ex. 11119)
            fid_input_iscd: [필수] 입력 종목코드 (ex. 123456)
        """
        return self._call('domestic_stock.tradprt_byamt', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
        })

    def chk_holiday(self, bass_dt: str, NK100: str = '', FK100: str = '') -> dict:
        """국내휴장일조회

        (★중요) 국내휴장일조회(TCA0903R) 서비스는 당사 원장서비스와 연관되어 있어

        GET `/uapi/domestic-stock/v1/quotations/chk-holiday`
        TR: CTCA0903R
        샘플: korea/examples_llm/domestic_stock/chk_holiday

        Args:
            bass_dt: [필수] 기준일자 (YYYYMMDD)
            NK100:
            FK100:
        """
        return self._call('domestic_stock.chk_holiday', {
            'BASS_DT': bass_dt,
            'CTX_AREA_NK': NK100,
            'CTX_AREA_FK': FK100,
        })

    def comp_interest(self, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_div_cls_code: str, fid_div_cls_code1: str) -> dict:
        """금리 종합(국내채권_금리)

        [국내주식] 업종/기타

        GET `/uapi/domestic-stock/v1/quotations/comp-interest`
        TR: FHPST07020000
        샘플: korea/examples_llm/domestic_stock/comp_interest

        Args:
            fid_cond_mrkt_div_code: [필수] 조건시장분류코드
            fid_cond_scr_div_code: [필수] 조건화면분류코드
            fid_div_cls_code: [필수] 분류구분코드
            fid_div_cls_code1: [필수] 분류구분코드
        """
        return self._call('domestic_stock.comp_interest', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_DIV_CLS_CODE': fid_div_cls_code,
            'FID_DIV_CLS_CODE1': fid_div_cls_code1,
        })

    def exp_index_trend(self, fid_mkop_cls_code: str, fid_input_hour_1: str, fid_input_iscd: str, fid_cond_mrkt_div_code: str) -> dict:
        """국내주식 예상체결지수 추이

        [국내주식] 업종/기타

        GET `/uapi/domestic-stock/v1/quotations/exp-index-trend`
        TR: FHPST01840000
        샘플: korea/examples_llm/domestic_stock/exp_index_trend

        Args:
            fid_mkop_cls_code: [필수] 장운영 구분 코드
            fid_input_hour_1: [필수] 입력 시간1
            fid_input_iscd: [필수] 입력 종목코드
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
        """
        return self._call('domestic_stock.exp_index_trend', {
            'FID_MKOP_CLS_CODE': fid_mkop_cls_code,
            'FID_INPUT_HOUR_1': fid_input_hour_1,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
        })

    def exp_total_index(self, fid_mrkt_cls_code: str, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_input_iscd: str, fid_mkop_cls_code: str) -> dict:
        """국내주식 예상체결 전체지수

        [국내주식] 업종/기타

        GET `/uapi/domestic-stock/v1/quotations/exp-total-index`
        TR: FHKUP11750000
        샘플: korea/examples_llm/domestic_stock/exp_total_index

        Args:
            fid_mrkt_cls_code: [필수] 시장 구분 코드
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
            fid_cond_scr_div_code: [필수] 조건 화면 분류 코드
            fid_input_iscd: [필수] 입력 종목코드
            fid_mkop_cls_code: [필수] 장운영 구분 코드
        """
        return self._call('domestic_stock.exp_total_index', {
            'fid_mrkt_cls_code': fid_mrkt_cls_code,
            'fid_cond_mrkt_div_code': fid_cond_mrkt_div_code,
            'fid_cond_scr_div_code': fid_cond_scr_div_code,
            'fid_input_iscd': fid_input_iscd,
            'fid_mkop_cls_code': fid_mkop_cls_code,
        })

    def inquire_daily_indexchartprice(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str, fid_input_date_1: str, fid_input_date_2: str, fid_period_div_code: str) -> dict:
        """국내주식업종기간별시세(일/주/월/년)

        [국내주식] 업종/기타

        GET `/uapi/domestic-stock/v1/quotations/inquire-daily-indexchartprice`
        TR: FHKUP03500100
        샘플: korea/examples_llm/domestic_stock/inquire_daily_indexchartprice

        Args:
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
            fid_input_iscd: [필수] 업종 상세코드
            fid_input_date_1: [필수] 조회 시작일자
            fid_input_date_2: [필수] 조회 종료일자
            fid_period_div_code: [필수] 기간분류코드
        """
        return self._call('domestic_stock.inquire_daily_indexchartprice', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_INPUT_DATE_1': fid_input_date_1,
            'FID_INPUT_DATE_2': fid_input_date_2,
            'FID_PERIOD_DIV_CODE': fid_period_div_code,
        })

    def inquire_index_category_price(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str, fid_cond_scr_div_code: str, fid_mrkt_cls_code: str, fid_blng_cls_code: str) -> dict:
        """국내업종 구분별전체시세

        [국내주식] 업종/기타

        GET `/uapi/domestic-stock/v1/quotations/inquire-index-category-price`
        TR: FHPUP02140000
        샘플: korea/examples_llm/domestic_stock/inquire_index_category_price

        Args:
            fid_cond_mrkt_div_code: [필수] FID 조건 시장 분류 코드
            fid_input_iscd: [필수] FID 입력 종목코드
            fid_cond_scr_div_code: [필수] FID 조건 화면 분류 코드
            fid_mrkt_cls_code: [필수] FID 시장 구분 코드
            fid_blng_cls_code: [필수] FID 소속 구분 코드
        """
        return self._call('domestic_stock.inquire_index_category_price', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_MRKT_CLS_CODE': fid_mrkt_cls_code,
            'FID_BLNG_CLS_CODE': fid_blng_cls_code,
        })

    def inquire_index_daily_price(self, fid_period_div_code: str, fid_cond_mrkt_div_code: str, fid_input_iscd: str, fid_input_date_1: str) -> dict:
        """국내업종 일자별지수

        [국내주식] 업종/기타

        GET `/uapi/domestic-stock/v1/quotations/inquire-index-daily-price`
        TR: FHPUP02120000
        샘플: korea/examples_llm/domestic_stock/inquire_index_daily_price

        Args:
            fid_period_div_code: [필수] FID 기간 분류 코드
            fid_cond_mrkt_div_code: [필수] FID 조건 시장 분류 코드
            fid_input_iscd: [필수] FID 입력 종목코드
            fid_input_date_1: [필수] FID 입력 날짜1
        """
        return self._call('domestic_stock.inquire_index_daily_price', {
            'FID_PERIOD_DIV_CODE': fid_period_div_code,
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_INPUT_DATE_1': fid_input_date_1,
        })

    def inquire_index_price(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str) -> dict:
        """국내업종 현재지수

        [국내주식] 업종/기타

        GET `/uapi/domestic-stock/v1/quotations/inquire-index-price`
        TR: FHPUP02100000
        샘플: korea/examples_llm/domestic_stock/inquire_index_price

        Args:
            fid_cond_mrkt_div_code: [필수] FID 조건 시장 분류 코드
            fid_input_iscd: [필수] FID 입력 종목코드
        """
        return self._call('domestic_stock.inquire_index_price', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
        })

    def inquire_index_tickprice(self, fid_input_iscd: str, fid_cond_mrkt_div_code: str) -> dict:
        """국내업종 시간별지수(초)

        [국내주식] 업종/기타

        GET `/uapi/domestic-stock/v1/quotations/inquire-index-tickprice`
        TR: FHPUP02110100
        샘플: korea/examples_llm/domestic_stock/inquire_index_tickprice

        Args:
            fid_input_iscd: [필수] 입력 종목코드
            fid_cond_mrkt_div_code: [필수] 시장 분류 코드
        """
        return self._call('domestic_stock.inquire_index_tickprice', {
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
        })

    def inquire_index_timeprice(self, fid_input_hour_1: str, fid_input_iscd: str, fid_cond_mrkt_div_code: str) -> dict:
        """국내업종 시간별지수(분)

        [국내주식] 업종/기타

        GET `/uapi/domestic-stock/v1/quotations/inquire-index-timeprice`
        TR: FHPUP02110200
        샘플: korea/examples_llm/domestic_stock/inquire_index_timeprice

        Args:
            fid_input_hour_1: [필수] ?입력 시간1
            fid_input_iscd: [필수] 입력 종목코드
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
        """
        return self._call('domestic_stock.inquire_index_timeprice', {
            'FID_INPUT_HOUR_1': fid_input_hour_1,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
        })

    def inquire_time_indexchartprice(self, fid_cond_mrkt_div_code: str, fid_etc_cls_code: str, fid_input_iscd: str, fid_input_hour_1: str, fid_pw_data_incu_yn: str) -> dict:
        """업종 분봉조회

        [국내주식] 업종/기타

        GET `/uapi/domestic-stock/v1/quotations/inquire-time-indexchartprice`
        TR: FHKUP03500200
        샘플: korea/examples_llm/domestic_stock/inquire_time_indexchartprice

        Args:
            fid_cond_mrkt_div_code: [필수] FID 조건 시장 분류 코드
            fid_etc_cls_code: [필수] FID 기타 구분 코드
            fid_input_iscd: [필수] FID 입력 종목코드
            fid_input_hour_1: [필수] FID 입력 시간1
            fid_pw_data_incu_yn: [필수] FID 과거 데이터 포함 여부
        """
        return self._call('domestic_stock.inquire_time_indexchartprice', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_ETC_CLS_CODE': fid_etc_cls_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_INPUT_HOUR_1': fid_input_hour_1,
            'FID_PW_DATA_INCU_YN': fid_pw_data_incu_yn,
        })

    def inquire_vi_status(self, fid_div_cls_code: str, fid_cond_scr_div_code: str, fid_mrkt_cls_code: str, fid_input_iscd: str, fid_rank_sort_cls_code: str, fid_input_date_1: str, fid_trgt_cls_code: str, fid_trgt_exls_cls_code: str) -> dict:
        """변동성완화장치(VI) 현황

        [국내주식] 업종/기타

        GET `/uapi/domestic-stock/v1/quotations/inquire-vi-status`
        TR: FHPST01390000
        샘플: korea/examples_llm/domestic_stock/inquire_vi_status

        Args:
            fid_div_cls_code: [필수] FID 분류 구분 코드
            fid_cond_scr_div_code: [필수] FID 조건 화면 분류 코드
            fid_mrkt_cls_code: [필수] FID 시장 구분 코드
            fid_input_iscd: [필수] FID 입력 종목코드
            fid_rank_sort_cls_code: [필수] FID 순위 정렬 구분 코드
            fid_input_date_1: [필수] FID 입력 날짜1
            fid_trgt_cls_code: [필수] FID 대상 구분 코드
            fid_trgt_exls_cls_code: [필수] FID 대상 제외 구분 코드
        """
        return self._call('domestic_stock.inquire_vi_status', {
            'FID_DIV_CLS_CODE': fid_div_cls_code,
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_MRKT_CLS_CODE': fid_mrkt_cls_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_RANK_SORT_CLS_CODE': fid_rank_sort_cls_code,
            'FID_INPUT_DATE_1': fid_input_date_1,
            'FID_TRGT_CLS_CODE': fid_trgt_cls_code,
            'FID_TRGT_EXLS_CLS_CODE': fid_trgt_exls_cls_code,
        })

    def market_time(self) -> dict:
        """국내선물 영업일조회

        국내선물 영업일조회 API입니다.

        GET `/uapi/domestic-stock/v1/quotations/market-time`
        TR: HHMCM000002C0
        샘플: korea/examples_llm/domestic_stock/market_time
        """
        return self._call('domestic_stock.market_time', {
            # 파라미터 없음
        })

    def news_title(self, fid_news_ofer_entp_code: str, fid_cond_mrkt_cls_code: str, fid_input_iscd: str, fid_titl_cntt: str, fid_input_date_1: str, fid_input_hour_1: str, fid_rank_sort_cls_code: str, fid_input_srno: str) -> dict:
        """종합 시황/공시(제목)

        [국내주식] 업종/기타

        GET `/uapi/domestic-stock/v1/quotations/news-title`
        TR: FHKST01011800
        샘플: korea/examples_llm/domestic_stock/news_title

        Args:
            fid_news_ofer_entp_code: [필수] 뉴스 제공 업체 코드
            fid_cond_mrkt_cls_code: [필수] 조건 시장 구분 코드
            fid_input_iscd: [필수] 입력 종목코드
            fid_titl_cntt: [필수] 제목 내용
            fid_input_date_1: [필수] 입력 날짜
            fid_input_hour_1: [필수] 입력 시간
            fid_rank_sort_cls_code: [필수] 순위 정렬 구분 코드
            fid_input_srno: [필수] 입력 일련번호
        """
        return self._call('domestic_stock.news_title', {
            'FID_NEWS_OFER_ENTP_CODE': fid_news_ofer_entp_code,
            'FID_COND_MRKT_CLS_CODE': fid_cond_mrkt_cls_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_TITL_CNTT': fid_titl_cntt,
            'FID_INPUT_DATE_1': fid_input_date_1,
            'FID_INPUT_HOUR_1': fid_input_hour_1,
            'FID_RANK_SORT_CLS_CODE': fid_rank_sort_cls_code,
            'FID_INPUT_SRNO': fid_input_srno,
        })

    def credit_by_company(self, fid_rank_sort_cls_code: str, fid_slct_yn: str, fid_input_iscd: str, fid_cond_scr_div_code: str, fid_cond_mrkt_div_code: str) -> dict:
        """국내주식 당사 신용가능종목

        [국내주식] 종목정보

        GET `/uapi/domestic-stock/v1/quotations/credit-by-company`
        TR: FHPST04770000
        샘플: korea/examples_llm/domestic_stock/credit_by_company

        Args:
            fid_rank_sort_cls_code: [필수] 순위 정렬 구분 코드
            fid_slct_yn: [필수] 선택 여부
            fid_input_iscd: [필수] 입력 종목코드
            fid_cond_scr_div_code: [필수] 조건 화면 분류 코드
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
        """
        return self._call('domestic_stock.credit_by_company', {
            'fid_rank_sort_cls_code': fid_rank_sort_cls_code,
            'fid_slct_yn': fid_slct_yn,
            'fid_input_iscd': fid_input_iscd,
            'fid_cond_scr_div_code': fid_cond_scr_div_code,
            'fid_cond_mrkt_div_code': fid_cond_mrkt_div_code,
        })

    def estimate_perform(self, sht_cd: str) -> dict:
        """국내주식 종목추정실적

        [국내주식] 종목정보

        GET `/uapi/domestic-stock/v1/quotations/estimate-perform`
        TR: HHKST668300C0
        샘플: korea/examples_llm/domestic_stock/estimate_perform

        Args:
            sht_cd: [필수] 종목코드
        """
        return self._call('domestic_stock.estimate_perform', {
            'SHT_CD': sht_cd,
        })

    def finance_balance_sheet(self, fid_div_cls_code: str, fid_cond_mrkt_div_code: str, fid_input_iscd: str) -> dict:
        """국내주식 대차대조표

        [국내주식] 종목정보

        GET `/uapi/domestic-stock/v1/finance/balance-sheet`
        TR: FHKST66430100
        샘플: korea/examples_llm/domestic_stock/finance_balance_sheet

        Args:
            fid_div_cls_code: [필수] 분류 구분 코드
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
            fid_input_iscd: [필수] 입력 종목코드
        """
        return self._call('domestic_stock.finance_balance_sheet', {
            'FID_DIV_CLS_CODE': fid_div_cls_code,
            'fid_cond_mrkt_div_code': fid_cond_mrkt_div_code,
            'fid_input_iscd': fid_input_iscd,
        })

    def finance_financial_ratio(self, fid_div_cls_code: str, fid_cond_mrkt_div_code: str, fid_input_iscd: str) -> dict:
        """국내주식 재무비율

        [국내주식] 종목정보

        GET `/uapi/domestic-stock/v1/finance/financial-ratio`
        TR: FHKST66430300
        샘플: korea/examples_llm/domestic_stock/finance_financial_ratio

        Args:
            fid_div_cls_code: [필수] 분류 구분 코드
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
            fid_input_iscd: [필수] 입력 종목코드
        """
        return self._call('domestic_stock.finance_financial_ratio', {
            'FID_DIV_CLS_CODE': fid_div_cls_code,
            'fid_cond_mrkt_div_code': fid_cond_mrkt_div_code,
            'fid_input_iscd': fid_input_iscd,
        })

    def finance_growth_ratio(self, fid_input_iscd: str, fid_div_cls_code: str, fid_cond_mrkt_div_code: str) -> dict:
        """국내주식 성장성비율

        [국내주식] 종목정보

        GET `/uapi/domestic-stock/v1/finance/growth-ratio`
        TR: FHKST66430800
        샘플: korea/examples_llm/domestic_stock/finance_growth_ratio

        Args:
            fid_input_iscd: [필수] 입력 종목코드
            fid_div_cls_code: [필수] 분류 구분 코드
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
        """
        return self._call('domestic_stock.finance_growth_ratio', {
            'fid_input_iscd': fid_input_iscd,
            'fid_div_cls_code': fid_div_cls_code,
            'fid_cond_mrkt_div_code': fid_cond_mrkt_div_code,
        })

    def finance_income_statement(self, fid_div_cls_code: str, fid_cond_mrkt_div_code: str, fid_input_iscd: str) -> dict:
        """국내주식 손익계산서

        국내주식 손익계산서 API를 호출하여 DataFrame으로 반환합니다.

        GET `/uapi/domestic-stock/v1/finance/income-statement`
        TR: FHKST66430200
        샘플: korea/examples_llm/domestic_stock/finance_income_statement

        Args:
            fid_div_cls_code: [필수] 분류 구분 코드
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
            fid_input_iscd: [필수] 입력 종목코드
        """
        return self._call('domestic_stock.finance_income_statement', {
            'FID_DIV_CLS_CODE': fid_div_cls_code,
            'fid_cond_mrkt_div_code': fid_cond_mrkt_div_code,
            'fid_input_iscd': fid_input_iscd,
        })

    def finance_other_major_ratios(self, fid_input_iscd: str, fid_div_cls_code: str, fid_cond_mrkt_div_code: str) -> dict:
        """국내주식 기타주요비율

        [국내주식] 종목정보

        GET `/uapi/domestic-stock/v1/finance/other-major-ratios`
        TR: FHKST66430500
        샘플: korea/examples_llm/domestic_stock/finance_other_major_ratios

        Args:
            fid_input_iscd: [필수] 입력 종목코드
            fid_div_cls_code: [필수] 분류 구분 코드
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
        """
        return self._call('domestic_stock.finance_other_major_ratios', {
            'fid_input_iscd': fid_input_iscd,
            'fid_div_cls_code': fid_div_cls_code,
            'fid_cond_mrkt_div_code': fid_cond_mrkt_div_code,
        })

    def finance_profit_ratio(self, fid_input_iscd: str, fid_div_cls_code: str, fid_cond_mrkt_div_code: str) -> dict:
        """국내주식 수익성비율

        [국내주식] 종목정보

        GET `/uapi/domestic-stock/v1/finance/profit-ratio`
        TR: FHKST66430400
        샘플: korea/examples_llm/domestic_stock/finance_profit_ratio

        Args:
            fid_input_iscd: [필수] 입력 종목코드
            fid_div_cls_code: [필수] 분류 구분 코드
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
        """
        return self._call('domestic_stock.finance_profit_ratio', {
            'fid_input_iscd': fid_input_iscd,
            'FID_DIV_CLS_CODE': fid_div_cls_code,
            'fid_cond_mrkt_div_code': fid_cond_mrkt_div_code,
        })

    def finance_stability_ratio(self, fid_input_iscd: str, fid_div_cls_code: str, fid_cond_mrkt_div_code: str) -> dict:
        """국내주식 안정성비율

        [국내주식] 종목정보

        GET `/uapi/domestic-stock/v1/finance/stability-ratio`
        TR: FHKST66430600
        샘플: korea/examples_llm/domestic_stock/finance_stability_ratio

        Args:
            fid_input_iscd: [필수] 입력 종목코드
            fid_div_cls_code: [필수] 분류 구분 코드
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
        """
        return self._call('domestic_stock.finance_stability_ratio', {
            'fid_input_iscd': fid_input_iscd,
            'fid_div_cls_code': fid_div_cls_code,
            'fid_cond_mrkt_div_code': fid_cond_mrkt_div_code,
        })

    def invest_opbysec(self, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_input_iscd: str, fid_div_cls_code: str, fid_input_date_1: str, fid_input_date_2: str) -> dict:
        """국내주식 증권사별 투자의견

        [국내주식] 종목정보

        GET `/uapi/domestic-stock/v1/quotations/invest-opbysec`
        TR: FHKST663400C0
        샘플: korea/examples_llm/domestic_stock/invest_opbysec

        Args:
            fid_cond_mrkt_div_code: [필수] 조건시장분류코드
            fid_cond_scr_div_code: [필수] 조건화면분류코드
            fid_input_iscd: [필수] 입력종목코드
            fid_div_cls_code: [필수] 분류구분코드
            fid_input_date_1: [필수] 입력날짜1
            fid_input_date_2: [필수] 입력날짜2
        """
        return self._call('domestic_stock.invest_opbysec', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_DIV_CLS_CODE': fid_div_cls_code,
            'FID_INPUT_DATE_1': fid_input_date_1,
            'FID_INPUT_DATE_2': fid_input_date_2,
        })

    def invest_opinion(self, fid_cond_mrkt_div_code: str, fid_cond_scr_div_code: str, fid_input_iscd: str, fid_input_date_1: str, fid_input_date_2: str) -> dict:
        """국내주식 종목투자의견

        [국내주식] 종목정보

        GET `/uapi/domestic-stock/v1/quotations/invest-opinion`
        TR: FHKST663300C0
        샘플: korea/examples_llm/domestic_stock/invest_opinion

        Args:
            fid_cond_mrkt_div_code: [필수] 조건시장분류코드
            fid_cond_scr_div_code: [필수] 조건화면분류코드
            fid_input_iscd: [필수] 입력종목코드
            fid_input_date_1: [필수] 입력날짜1
            fid_input_date_2: [필수] 입력날짜2
        """
        return self._call('domestic_stock.invest_opinion', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_INPUT_DATE_1': fid_input_date_1,
            'FID_INPUT_DATE_2': fid_input_date_2,
        })

    def ksdinfo_bonus_issue(self, cts: str, f_dt: str, t_dt: str, sht_cd: str) -> dict:
        """예탁원정보(무상증자일정)

        [국내주식] 종목정보

        GET `/uapi/domestic-stock/v1/ksdinfo/bonus-issue`
        TR: HHKDB669101C0
        샘플: korea/examples_llm/domestic_stock/ksdinfo_bonus_issue

        Args:
            cts: [필수] CTS
            f_dt: [필수] 조회일자From
            t_dt: [필수] 조회일자To
            sht_cd: [필수] 종목코드
        """
        return self._call('domestic_stock.ksdinfo_bonus_issue', {
            'CTS': cts,
            'F_DT': f_dt,
            'T_DT': t_dt,
            'SHT_CD': sht_cd,
        })

    def ksdinfo_cap_dcrs(self, cts: str, f_dt: str, t_dt: str, sht_cd: str) -> dict:
        """예탁원정보(자본감소일정)

        [국내주식] 종목정보

        GET `/uapi/domestic-stock/v1/ksdinfo/cap-dcrs`
        TR: HHKDB669106C0
        샘플: korea/examples_llm/domestic_stock/ksdinfo_cap_dcrs

        Args:
            cts: [필수] CTS
            f_dt: [필수] 조회일자From
            t_dt: [필수] 조회일자To
            sht_cd: [필수] 종목코드
        """
        return self._call('domestic_stock.ksdinfo_cap_dcrs', {
            'CTS': cts,
            'F_DT': f_dt,
            'T_DT': t_dt,
            'SHT_CD': sht_cd,
        })

    def ksdinfo_dividend(self, cts: str, gb1: str, f_dt: str, t_dt: str, sht_cd: str, high_gb: str) -> dict:
        """예탁원정보(배당일정)

        [국내주식] 종목정보

        GET `/uapi/domestic-stock/v1/ksdinfo/dividend`
        TR: HHKDB669102C0
        샘플: korea/examples_llm/domestic_stock/ksdinfo_dividend

        Args:
            cts: [필수] CTS
            gb1: [필수] 조회구분
            f_dt: [필수] 조회일자From
            t_dt: [필수] 조회일자To
            sht_cd: [필수] 종목코드
            high_gb: [필수] 고배당여부
        """
        return self._call('domestic_stock.ksdinfo_dividend', {
            'CTS': cts,
            'GB1': gb1,
            'F_DT': f_dt,
            'T_DT': t_dt,
            'SHT_CD': sht_cd,
            'HIGH_GB': high_gb,
        })

    def ksdinfo_forfeit(self, sht_cd: str, t_dt: str, f_dt: str, cts: str) -> dict:
        """예탁원정보(실권주일정)

        [국내주식] 종목정보

        GET `/uapi/domestic-stock/v1/ksdinfo/forfeit`
        TR: HHKDB669109C0
        샘플: korea/examples_llm/domestic_stock/ksdinfo_forfeit

        Args:
            sht_cd: [필수] 종목코드
            t_dt: [필수] 조회일자To
            f_dt: [필수] 조회일자From
            cts: [필수] CTS
        """
        return self._call('domestic_stock.ksdinfo_forfeit', {
            'SHT_CD': sht_cd,
            'T_DT': t_dt,
            'F_DT': f_dt,
            'CTS': cts,
        })

    def ksdinfo_list_info(self, sht_cd: str, t_dt: str, f_dt: str, cts: str) -> dict:
        """예탁원정보(상장정보일정)

        [국내주식] 종목정보

        GET `/uapi/domestic-stock/v1/ksdinfo/list-info`
        TR: HHKDB669107C0
        샘플: korea/examples_llm/domestic_stock/ksdinfo_list_info

        Args:
            sht_cd: [필수] 종목코드
            t_dt: [필수] 조회일자To
            f_dt: [필수] 조회일자From
            cts: [필수] CTS
        """
        return self._call('domestic_stock.ksdinfo_list_info', {
            'SHT_CD': sht_cd,
            'T_DT': t_dt,
            'F_DT': f_dt,
            'CTS': cts,
        })

    def ksdinfo_mand_deposit(self, t_dt: str, sht_cd: str, f_dt: str, cts: str) -> dict:
        """예탁원정보(의무예치일정)

        [국내주식] 종목정보

        GET `/uapi/domestic-stock/v1/ksdinfo/mand-deposit`
        TR: HHKDB669110C0
        샘플: korea/examples_llm/domestic_stock/ksdinfo_mand_deposit

        Args:
            t_dt: [필수] 조회일자To
            sht_cd: [필수] 종목코드
            f_dt: [필수] 조회일자From
            cts: [필수] CTS
        """
        return self._call('domestic_stock.ksdinfo_mand_deposit', {
            'T_DT': t_dt,
            'SHT_CD': sht_cd,
            'F_DT': f_dt,
            'CTS': cts,
        })

    def ksdinfo_merger_split(self, cts: str, f_dt: str, t_dt: str, sht_cd: str) -> dict:
        """예탁원정보(합병_분할일정)

        [국내주식] 종목정보

        GET `/uapi/domestic-stock/v1/ksdinfo/merger-split`
        TR: HHKDB669104C0
        샘플: korea/examples_llm/domestic_stock/ksdinfo_merger_split

        Args:
            cts: [필수] CTS
            f_dt: [필수] 조회일자From
            t_dt: [필수] 조회일자To
            sht_cd: [필수] 종목코드
        """
        return self._call('domestic_stock.ksdinfo_merger_split', {
            'CTS': cts,
            'F_DT': f_dt,
            'T_DT': t_dt,
            'SHT_CD': sht_cd,
        })

    def ksdinfo_paidin_capin(self, cts: str, gb1: str, f_dt: str, t_dt: str, sht_cd: str) -> dict:
        """예탁원정보(유상증자일정)

        [국내주식] 종목정보

        GET `/uapi/domestic-stock/v1/ksdinfo/paidin-capin`
        TR: HHKDB669100C0
        샘플: korea/examples_llm/domestic_stock/ksdinfo_paidin_capin

        Args:
            cts: [필수] CTS
            gb1: [필수] 조회구분
            f_dt: [필수] 조회일자From
            t_dt: [필수] 조회일자To
            sht_cd: [필수] 종목코드
        """
        return self._call('domestic_stock.ksdinfo_paidin_capin', {
            'CTS': cts,
            'GB1': gb1,
            'F_DT': f_dt,
            'T_DT': t_dt,
            'SHT_CD': sht_cd,
        })

    def ksdinfo_pub_offer(self, sht_cd: str, cts: str, f_dt: str, t_dt: str) -> dict:
        """예탁원정보(공모주청약일정)

        [국내주식] 종목정보

        GET `/uapi/domestic-stock/v1/ksdinfo/pub-offer`
        TR: HHKDB669108C0
        샘플: korea/examples_llm/domestic_stock/ksdinfo_pub_offer

        Args:
            sht_cd: [필수] 종목코드
            cts: [필수] CTS
            f_dt: [필수] 조회일자From
            t_dt: [필수] 조회일자To
        """
        return self._call('domestic_stock.ksdinfo_pub_offer', {
            'SHT_CD': sht_cd,
            'CTS': cts,
            'F_DT': f_dt,
            'T_DT': t_dt,
        })

    def ksdinfo_purreq(self, sht_cd: str, t_dt: str, f_dt: str, cts: str) -> dict:
        """예탁원정보(주식매수청구일정)

        [국내주식] 종목정보

        GET `/uapi/domestic-stock/v1/ksdinfo/purreq`
        TR: HHKDB669103C0
        샘플: korea/examples_llm/domestic_stock/ksdinfo_purreq

        Args:
            sht_cd: [필수] 종목코드
            t_dt: [필수] 조회일자To
            f_dt: [필수] 조회일자From
            cts: [필수] CTS
        """
        return self._call('domestic_stock.ksdinfo_purreq', {
            'SHT_CD': sht_cd,
            'T_DT': t_dt,
            'F_DT': f_dt,
            'CTS': cts,
        })

    def ksdinfo_rev_split(self, sht_cd: str, cts: str, f_dt: str, t_dt: str, market_gb: str) -> dict:
        """예탁원정보(액면교체일정)

        [국내주식] 종목정보

        GET `/uapi/domestic-stock/v1/ksdinfo/rev-split`
        TR: HHKDB669105C0
        샘플: korea/examples_llm/domestic_stock/ksdinfo_rev_split

        Args:
            sht_cd: [필수] 종목코드
            cts: [필수] CTS
            f_dt: [필수] 조회일자From
            t_dt: [필수] 조회일자To
            market_gb: [필수] 시장구분
        """
        return self._call('domestic_stock.ksdinfo_rev_split', {
            'SHT_CD': sht_cd,
            'CTS': cts,
            'F_DT': f_dt,
            'T_DT': t_dt,
            'MARKET_GB': market_gb,
        })

    def ksdinfo_sharehld_meet(self, cts: str, f_dt: str, t_dt: str, sht_cd: str) -> dict:
        """예탁원정보(주주총회일정)

        [국내주식] 종목정보

        GET `/uapi/domestic-stock/v1/ksdinfo/sharehld-meet`
        TR: HHKDB669111C0
        샘플: korea/examples_llm/domestic_stock/ksdinfo_sharehld_meet

        Args:
            cts: [필수] CTS
            f_dt: [필수] 조회일자From
            t_dt: [필수] 조회일자To
            sht_cd: [필수] 종목코드
        """
        return self._call('domestic_stock.ksdinfo_sharehld_meet', {
            'CTS': cts,
            'F_DT': f_dt,
            'T_DT': t_dt,
            'SHT_CD': sht_cd,
        })

    def lendable_by_company(self, excg_dvsn_cd: str, pdno: str, thco_stln_psbl_yn: str, inqr_dvsn_1: str, ctx_area_fk200: str, ctx_area_nk100: str) -> dict:
        """당사 대주가능 종목

        [국내주식] 종목정보

        GET `/uapi/domestic-stock/v1/quotations/lendable-by-company`
        TR: CTSC2702R
        샘플: korea/examples_llm/domestic_stock/lendable_by_company

        Args:
            excg_dvsn_cd: [필수] 거래소구분코드
            pdno: [필수] 상품번호
            thco_stln_psbl_yn: [필수] 당사대주가능여부
            inqr_dvsn_1: [필수] 조회구분1
            ctx_area_fk200: [필수] 연속조회검색조건200
            ctx_area_nk100: [필수] 연속조회키100
        """
        return self._call('domestic_stock.lendable_by_company', {
            'EXCG_DVSN_CD': excg_dvsn_cd,
            'PDNO': pdno,
            'THCO_STLN_PSBL_YN': thco_stln_psbl_yn,
            'INQR_DVSN_1': inqr_dvsn_1,
            'CTX_AREA_FK200': ctx_area_fk200,
            'CTX_AREA_NK100': ctx_area_nk100,
        })

    def search_info(self, pdno: str, prdt_type_cd: str) -> dict:
        """상품기본조회

        [국내주식] 종목정보

        GET `/uapi/domestic-stock/v1/quotations/search-info`
        TR: CTPF1604R
        샘플: korea/examples_llm/domestic_stock/search_info

        Args:
            pdno: [필수] 상품번호
            prdt_type_cd: [필수] 상품유형코드
        """
        return self._call('domestic_stock.search_info', {
            'PDNO': pdno,
            'PRDT_TYPE_CD': prdt_type_cd,
        })

    def search_stock_info(self, prdt_type_cd: str, pdno: str) -> dict:
        """주식기본조회

        [국내주식] 종목정보

        GET `/uapi/domestic-stock/v1/quotations/search-stock-info`
        TR: CTPF1002R
        샘플: korea/examples_llm/domestic_stock/search_stock_info

        Args:
            prdt_type_cd: [필수] 상품유형코드
            pdno: [필수] 상품번호
        """
        return self._call('domestic_stock.search_stock_info', {
            'PRDT_TYPE_CD': prdt_type_cd,
            'PDNO': pdno,
        })

    def inquire_account_balance(self, cano: str = '', acnt_prdt_cd: str = '', inqr_dvsn_1: str = '', bspr_bf_dt_aply_yn: str = '') -> dict:
        """투자계좌자산현황조회

        투자계좌자산현황조회 API입니다.

        GET `/uapi/domestic-stock/v1/trading/inquire-account-balance`
        TR: CTRP6548R
        샘플: korea/examples_llm/domestic_stock/inquire_account_balance

        Args:
            cano: 종합계좌번호 (ex. 12345678) (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (ex. 19 or 21) (비우면 .env 계좌)
            inqr_dvsn_1: 조회구분1
            bspr_bf_dt_aply_yn: 기준가이전일자적용여부
        """
        return self._call('domestic_stock.inquire_account_balance', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'INQR_DVSN_1': inqr_dvsn_1,
            'BSPR_BF_DT_APLY_YN': bspr_bf_dt_aply_yn,
        })

    def inquire_balance(self, afhr_flpr_yn: str, inqr_dvsn: str, unpr_dvsn: str, fund_sttl_icld_yn: str, fncg_amt_auto_rdpt_yn: str, prcs_dvsn: str, cano: str = '', acnt_prdt_cd: str = '', FK100: str = '', NK100: str = '') -> dict:
        """주식잔고조회

        주식 잔고조회 API입니다.

        GET `/uapi/domestic-stock/v1/trading/inquire-balance`
        TR: TTTC8434R / VTTC8434R
        샘플: korea/examples_llm/domestic_stock/inquire_balance

        Args:
            cano: 종합계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (비우면 .env 계좌)
            afhr_flpr_yn: [필수] 시간외단일가·거래소여부
            inqr_dvsn: [필수] 조회구분
            unpr_dvsn: [필수] 단가구분
            fund_sttl_icld_yn: [필수] 펀드결제분포함여부
            fncg_amt_auto_rdpt_yn: [필수] 융자금액자동상환여부
            prcs_dvsn: [필수] 처리구분
            FK100:
            NK100:
        """
        return self._call('domestic_stock.inquire_balance', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'AFHR_FLPR_YN': afhr_flpr_yn,
            'INQR_DVSN': inqr_dvsn,
            'UNPR_DVSN': unpr_dvsn,
            'FUND_STTL_ICLD_YN': fund_sttl_icld_yn,
            'FNCG_AMT_AUTO_RDPT_YN': fncg_amt_auto_rdpt_yn,
            'PRCS_DVSN': prcs_dvsn,
            'CTX_AREA_FK100': FK100,
            'CTX_AREA_NK100': NK100,
            'OFL_YN': '',
        })

    def inquire_balance_rlz_pl(self, afhr_flpr_yn: str, inqr_dvsn: str, unpr_dvsn: str, fund_sttl_icld_yn: str, fncg_amt_auto_rdpt_yn: str, prcs_dvsn: str, cano: str = '', acnt_prdt_cd: str = '', ofl_yn: str = '', cost_icld_yn: str = '', FK100: str = '', NK100: str = '') -> dict:
        """주식잔고조회_실현손익

        주식잔고조회_실현손익 API입니다.

        GET `/uapi/domestic-stock/v1/trading/inquire-balance-rlz-pl`
        TR: TTTC8494R
        샘플: korea/examples_llm/domestic_stock/inquire_balance_rlz_pl

        Args:
            cano: 종합계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (비우면 .env 계좌)
            afhr_flpr_yn: [필수] 시간외단일가여부
            inqr_dvsn: [필수] 조회구분
            unpr_dvsn: [필수] 단가구분
            fund_sttl_icld_yn: [필수] 펀드결제포함여부
            fncg_amt_auto_rdpt_yn: [필수] 융자금액자동상환여부
            prcs_dvsn: [필수] PRCS_DVSN
            ofl_yn: 오프라인여부
            cost_icld_yn: 비용포함여부
            FK100:
            NK100:
        """
        return self._call('domestic_stock.inquire_balance_rlz_pl', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'AFHR_FLPR_YN': afhr_flpr_yn,
            'INQR_DVSN': inqr_dvsn,
            'UNPR_DVSN': unpr_dvsn,
            'FUND_STTL_ICLD_YN': fund_sttl_icld_yn,
            'FNCG_AMT_AUTO_RDPT_YN': fncg_amt_auto_rdpt_yn,
            'PRCS_DVSN': prcs_dvsn,
            'OFL_YN': ofl_yn,
            'COST_ICLD_YN': cost_icld_yn,
            'CTX_AREA_FK100': FK100,
            'CTX_AREA_NK100': NK100,
        })

    def inquire_credit_psamount(self, pdno: str, ord_dvsn: str, crdt_type: str, cma_evlu_amt_icld_yn: str, ovrs_icld_yn: str, cano: str = '', acnt_prdt_cd: str = '', ord_unpr: str = '') -> dict:
        """신용매수가능조회

        신용매수가능조회 API입니다.

        GET `/uapi/domestic-stock/v1/trading/inquire-credit-psamount`
        TR: TTTC8909R
        샘플: korea/examples_llm/domestic_stock/inquire_credit_psamount

        Args:
            cano: 종합계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (비우면 .env 계좌)
            pdno: [필수] 종목코드
            ord_dvsn: [필수] 주문구분
            crdt_type: [필수] 신용유형
            cma_evlu_amt_icld_yn: [필수] CMA평가금액포함여부
            ovrs_icld_yn: [필수] 해외포함여부
            ord_unpr: 주문단가
        """
        return self._call('domestic_stock.inquire_credit_psamount', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'PDNO': pdno,
            'ORD_DVSN': ord_dvsn,
            'CRDT_TYPE': crdt_type,
            'CMA_EVLU_AMT_ICLD_YN': cma_evlu_amt_icld_yn,
            'OVRS_ICLD_YN': ovrs_icld_yn,
            'ORD_UNPR': ord_unpr,
        })

    def inquire_daily_ccld(self, pd_dv: str, inqr_strt_dt: str, inqr_end_dt: str, sll_buy_dvsn_cd: str, ccld_dvsn: str, inqr_dvsn: str, inqr_dvsn_3: str, cano: str = '', acnt_prdt_cd: str = '', pdno: str = '', ord_gno_brno: str = '', odno: str = '', inqr_dvsn_1: str = '', FK100: str = '', NK100: str = '') -> dict:
        """주식일별주문체결조회

        주식일별주문체결조회 API입니다.

        GET `/uapi/domestic-stock/v1/trading/inquire-daily-ccld`
        TR: CTSC9215R / TTTC0081R / VTSC9215R / VTTC0081R
        샘플: korea/examples_llm/domestic_stock/inquire_daily_ccld

        Args:
            pd_dv: [필수] 3개월이전이내구분 (before:이전, inner:이내)
            cano: 종합계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (비우면 .env 계좌)
            inqr_strt_dt: [필수] 조회시작일자
            inqr_end_dt: [필수] 조회종료일자
            sll_buy_dvsn_cd: [필수] 매도매수구분코드 (00 : 전체 / 01 : 매도 / 02 : 매수)
            ccld_dvsn: [필수] 체결구분 (00 전체 / 01 체결 / 02 미체결)
            inqr_dvsn: [필수] 조회구분 (00 역순 / 01 정순)
            inqr_dvsn_3: [필수] 조회구분3 (00 전체 / 01 현금 / 02 신용 / 03 담보 / 04 대주 / 05 대여 / 06 자기융자신규/상환 / 07 유통융자신규/상환)
            pdno: 상품번호
            ord_gno_brno: 주문채번지점번호
            odno: 주문번호 (주문시 한국투자증권 시스템에서 채번된 주문번호)
            inqr_dvsn_1: 조회구분1 (없음: 전체 / 1: ELW / 2: 프리보드)
            FK100:
            NK100:
        """
        return self._call('domestic_stock.inquire_daily_ccld', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'INQR_STRT_DT': inqr_strt_dt,
            'INQR_END_DT': inqr_end_dt,
            'SLL_BUY_DVSN_CD': sll_buy_dvsn_cd,
            'CCLD_DVSN': ccld_dvsn,
            'INQR_DVSN': inqr_dvsn,
            'INQR_DVSN_3': inqr_dvsn_3,
            'PDNO': pdno,
            'ORD_GNO_BRNO': ord_gno_brno,
            'ODNO': odno,
            'INQR_DVSN_1': inqr_dvsn_1,
            'CTX_AREA_FK100': FK100,
            'CTX_AREA_NK100': NK100,
        }, {'pd_dv': pd_dv})

    def inquire_period_profit(self, inqr_strt_dt: str, inqr_end_dt: str, sort_dvsn: str, inqr_dvsn: str, cblc_dvsn: str, cano: str = '', acnt_prdt_cd: str = '', pdno: str = '', NK100: str = '', FK100: str = '') -> dict:
        """기간별손익일별합산조회

        기간별손익일별합산조회 API입니다.

        GET `/uapi/domestic-stock/v1/trading/inquire-period-profit`
        TR: TTTC8708R
        샘플: korea/examples_llm/domestic_stock/inquire_period_profit

        Args:
            cano: 종합계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (비우면 .env 계좌)
            inqr_strt_dt: [필수] 조회시작일자
            inqr_end_dt: [필수] 조회종료일자
            sort_dvsn: [필수] 정렬구분 (ex. 00: 최근 순, 01: 과거 순, 02: 최근 순)
            inqr_dvsn: [필수] 조회구분 (ex. 00)
            cblc_dvsn: [필수] 잔고구분 (ex. 00: 전체)
            pdno: 상품번호
            NK100:
            FK100:
        """
        return self._call('domestic_stock.inquire_period_profit', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'INQR_STRT_DT': inqr_strt_dt,
            'INQR_END_DT': inqr_end_dt,
            'SORT_DVSN': sort_dvsn,
            'INQR_DVSN': inqr_dvsn,
            'CBLC_DVSN': cblc_dvsn,
            'PDNO': pdno,
            'CTX_AREA_NK100': NK100,
            'CTX_AREA_FK100': FK100,
        })

    def inquire_period_trade_profit(self, sort_dvsn: str, inqr_strt_dt: str, inqr_end_dt: str, cblc_dvsn: str, cano: str = '', acnt_prdt_cd: str = '', pdno: str = '', NK100: str = '', FK100: str = '') -> dict:
        """기간별매매손익현황조회

        기간별매매손익현황조회 API입니다.

        GET `/uapi/domestic-stock/v1/trading/inquire-period-trade-profit`
        TR: TTTC8715R
        샘플: korea/examples_llm/domestic_stock/inquire_period_trade_profit

        Args:
            cano: 종합계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (비우면 .env 계좌)
            sort_dvsn: [필수] 정렬구분 (00: 최근, 01:과거, 02:최근)
            inqr_strt_dt: [필수] 조회시작일자
            inqr_end_dt: [필수] 조회종료일자
            cblc_dvsn: [필수] 잔고구분 (00: 전체)
            pdno: 상품번호
            NK100:
            FK100:
        """
        return self._call('domestic_stock.inquire_period_trade_profit', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'SORT_DVSN': sort_dvsn,
            'INQR_STRT_DT': inqr_strt_dt,
            'INQR_END_DT': inqr_end_dt,
            'CBLC_DVSN': cblc_dvsn,
            'PDNO': pdno,
            'CTX_AREA_NK100': NK100,
            'CTX_AREA_FK100': FK100,
        })

    def inquire_psbl_order(self, pdno: str, ord_unpr: str, ord_dvsn: str, cma_evlu_amt_icld_yn: str, ovrs_icld_yn: str, cano: str = '', acnt_prdt_cd: str = '') -> dict:
        """매수가능조회

        매수가능 조회 API입니다.

        GET `/uapi/domestic-stock/v1/trading/inquire-psbl-order`
        TR: TTTC8908R / VTTC8908R
        샘플: korea/examples_llm/domestic_stock/inquire_psbl_order

        Args:
            cano: 종합계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (비우면 .env 계좌)
            pdno: [필수] 상품번호
            ord_unpr: [필수] 주문단가
            ord_dvsn: [필수] 주문구분
            cma_evlu_amt_icld_yn: [필수] CMA평가금액포함여부
            ovrs_icld_yn: [필수] 해외포함여부
        """
        return self._call('domestic_stock.inquire_psbl_order', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'PDNO': pdno,
            'ORD_UNPR': ord_unpr,
            'ORD_DVSN': ord_dvsn,
            'CMA_EVLU_AMT_ICLD_YN': cma_evlu_amt_icld_yn,
            'OVRS_ICLD_YN': ovrs_icld_yn,
        })

    def inquire_psbl_rvsecncl(self, inqr_dvsn_1: str, inqr_dvsn_2: str, cano: str = '', acnt_prdt_cd: str = '', FK100: str = '', NK100: str = '') -> dict:
        """주식정정취소가능주문조회

        주식정정취소가능주문조회 API입니다. 한 번의 호출에 최대 50건까지 확인 가능하며, 이후의 값은 연속조회를 통해 확인하실 수 있습니다.

        GET `/uapi/domestic-stock/v1/trading/inquire-psbl-rvsecncl`
        TR: TTTC0084R
        샘플: korea/examples_llm/domestic_stock/inquire_psbl_rvsecncl

        Args:
            cano: 종합계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (비우면 .env 계좌)
            inqr_dvsn_1: [필수] 조회구분1
            inqr_dvsn_2: [필수] 조회구분2
            FK100:
            NK100:
        """
        return self._call('domestic_stock.inquire_psbl_rvsecncl', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'INQR_DVSN_1': inqr_dvsn_1,
            'INQR_DVSN_2': inqr_dvsn_2,
            'CTX_AREA_FK100': FK100,
            'CTX_AREA_NK100': NK100,
        })

    def inquire_psbl_sell(self, pdno: str, cano: str = '', acnt_prdt_cd: str = '') -> dict:
        """매도가능수량조회

        [국내주식] 주문/계좌

        GET `/uapi/domestic-stock/v1/trading/inquire-psbl-sell`
        TR: TTTC8408R
        샘플: korea/examples_llm/domestic_stock/inquire_psbl_sell

        Args:
            cano: 종합계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (비우면 .env 계좌)
            pdno: [필수] 종목번호
        """
        return self._call('domestic_stock.inquire_psbl_sell', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'PDNO': pdno,
        })

    def intgr_margin(self, cma_evlu_amt_icld_yn: str, wcrc_frcr_dvsn_cd: str, fwex_ctrt_frcr_dvsn_cd: str, cano: str = '', acnt_prdt_cd: str = '') -> dict:
        """주식통합증거금 현황

        주식통합증거금 현황 API입니다.

        GET `/uapi/domestic-stock/v1/trading/intgr-margin`
        TR: TTTC0869R
        샘플: korea/examples_llm/domestic_stock/intgr_margin

        Args:
            cano: 종합계좌번호 (ex. 12345678) (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (ex. 01) (비우면 .env 계좌)
            cma_evlu_amt_icld_yn: [필수] CMA평가금액포함여부 (ex. Y: 포함, N: 미포함)
            wcrc_frcr_dvsn_cd: [필수] 원화외화구분코드 (ex. 01: 외화기준, 02: 원화기준)
            fwex_ctrt_frcr_dvsn_cd: [필수] 선도환계약외화구분코드 (ex. 01: 외화기준, 02: 원화기준)
        """
        return self._call('domestic_stock.intgr_margin', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'CMA_EVLU_AMT_ICLD_YN': cma_evlu_amt_icld_yn,
            'WCRC_FRCR_DVSN_CD': wcrc_frcr_dvsn_cd,
            'FWEX_CTRT_FRCR_DVSN_CD': fwex_ctrt_frcr_dvsn_cd,
        })

    def order_cash(self, ord_dv: str, pdno: str, ord_dvsn: str, ord_qty: str, ord_unpr: str, excg_id_dvsn_cd: str, cano: str = '', acnt_prdt_cd: str = '', sll_type: str = '', cndt_pric: str = '') -> dict:
        """주식주문(현금)

        국내주식주문(현금) API 입니다.

        POST `/uapi/domestic-stock/v1/trading/order-cash`
        TR: TTTC0011U / TTTC0012U / VTTC0011U / VTTC0012U
        샘플: korea/examples_llm/domestic_stock/order_cash

        Args:
            ord_dv: [필수] 매도매수구분 (buy:매수, sell:매도)
            cano: 종합계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (비우면 .env 계좌)
            pdno: [필수] 상품번호 (종목코드)
            ord_dvsn: [필수] 주문구분
            ord_qty: [필수] 주문수량
            ord_unpr: [필수] 주문단가
            excg_id_dvsn_cd: [필수] 거래소ID구분코드
            sll_type: 매도유형 (매도주문 시)
            cndt_pric: 조건가격
        """
        return self._call('domestic_stock.order_cash', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'PDNO': pdno,
            'ORD_DVSN': ord_dvsn,
            'ORD_QTY': ord_qty,
            'ORD_UNPR': ord_unpr,
            'EXCG_ID_DVSN_CD': excg_id_dvsn_cd,
            'SLL_TYPE': sll_type,
            'CNDT_PRIC': cndt_pric,
        }, {'ord_dv': ord_dv})

    def order_credit(self, ord_dv: str, pdno: str, crdt_type: str, loan_dt: str, ord_dvsn: str, ord_qty: str, ord_unpr: str, cano: str = '', acnt_prdt_cd: str = '') -> dict:
        """주식주문(신용)

        국내주식주문(신용) API입니다.

        POST `/uapi/domestic-stock/v1/trading/order-credit`
        TR: TTTC0051U / TTTC0052U
        샘플: korea/examples_llm/domestic_stock/order_credit

        Args:
            ord_dv: [필수] 매수매도구분 (buy:매수, sell:매도)
            cano: 종합계좌번호 (12345678) (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (01) (비우면 .env 계좌)
            pdno: [필수] 상품번호 (123456)
            crdt_type: [필수] 신용유형
            loan_dt: [필수] 대출일자
            ord_dvsn: [필수] 주문구분
            ord_qty: [필수] 주문수량
            ord_unpr: [필수] 주문단가
        """
        return self._call('domestic_stock.order_credit', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'PDNO': pdno,
            'CRDT_TYPE': crdt_type,
            'LOAN_DT': loan_dt,
            'ORD_DVSN': ord_dvsn,
            'ORD_QTY': ord_qty,
            'ORD_UNPR': ord_unpr,
        }, {'ord_dv': ord_dv})

    def order_resv(self, pdno: str, ord_qty: str, ord_unpr: str, sll_buy_dvsn_cd: str, ord_dvsn_cd: str, ord_objt_cblc_dvsn_cd: str, cano: str = '', acnt_prdt_cd: str = '') -> dict:
        """주식예약주문

        국내주식 예약주문 매수/매도 API 입니다.

        POST `/uapi/domestic-stock/v1/trading/order-resv`
        TR: CTSC0008U
        샘플: korea/examples_llm/domestic_stock/order_resv
        """
        return self._call('domestic_stock.order_resv', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'PDNO': pdno,
            'ORD_QTY': ord_qty,
            'ORD_UNPR': ord_unpr,
            'SLL_BUY_DVSN_CD': sll_buy_dvsn_cd,
            'ORD_DVSN_CD': ord_dvsn_cd,
            'ORD_OBJT_CBLC_DVSN_CD': ord_objt_cblc_dvsn_cd,
        })

    def order_resv_ccnl(self, rsvn_ord_ord_dt: str, rsvn_ord_end_dt: str, tmnl_mdia_kind_cd: str, prcs_dvsn_cd: str, cncl_yn: str, cano: str = '', acnt_prdt_cd: str = '', rsvn_ord_seq: str = '', pdno: str = '', sll_buy_dvsn_cd: str = '', FK200: str = '', NK200: str = '') -> dict:
        """주식예약주문조회

        국내예약주문 처리내역 조회 API 입니다.

        GET `/uapi/domestic-stock/v1/trading/order-resv-ccnl`
        TR: CTSC0004R
        샘플: korea/examples_llm/domestic_stock/order_resv_ccnl

        Args:
            rsvn_ord_ord_dt: [필수] 예약주문시작일자
            rsvn_ord_end_dt: [필수] 예약주문종료일자
            tmnl_mdia_kind_cd: [필수] 단말매체종류코드 (ex. 00)
            cano: 종합계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (ex. 01) (비우면 .env 계좌)
            prcs_dvsn_cd: [필수] 처리구분코드 (ex. 0)
            cncl_yn: [필수] 취소여부 (ex. Y)
            rsvn_ord_seq: 예약주문순번
            pdno: 상품번호 (ex. 005930)
            sll_buy_dvsn_cd: 매도매수구분코드 (ex. 01)
            FK200:
            NK200:
        """
        return self._call('domestic_stock.order_resv_ccnl', {
            'RSVN_ORD_ORD_DT': rsvn_ord_ord_dt,
            'RSVN_ORD_END_DT': rsvn_ord_end_dt,
            'TMNL_MDIA_KIND_CD': tmnl_mdia_kind_cd,
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'PRCS_DVSN_CD': prcs_dvsn_cd,
            'CNCL_YN': cncl_yn,
            'RSVN_ORD_SEQ': rsvn_ord_seq,
            'PDNO': pdno,
            'SLL_BUY_DVSN_CD': sll_buy_dvsn_cd,
            'CTX_AREA_FK200': FK200,
            'CTX_AREA_NK200': NK200,
        })

    def order_resv_rvsecncl(self, rsvn_ord_seq: str, rsvn_ord_orgno: str, rsvn_ord_ord_dt: str, ord_type: str, cano: str = '', acnt_prdt_cd: str = '') -> dict:
        """주식예약주문정정취소

        국내주식 예약주문 정정/취소 API 입니다.

        POST `/uapi/domestic-stock/v1/trading/order-resv-rvsecncl`
        TR: CTSC0009U / CTSC0013U
        샘플: korea/examples_llm/domestic_stock/order_resv_rvsecncl

        Args:
            cano: 종합계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (비우면 .env 계좌)
            rsvn_ord_seq: [필수] 예약주문순번
            rsvn_ord_orgno: [필수] 예약주문조직번호
            rsvn_ord_ord_dt: [필수] 예약주문주문일자
            ord_type: [필수] 주문구분 (ex. cancel:취소, modify:정정)
        """
        return self._call('domestic_stock.order_resv_rvsecncl', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'RSVN_ORD_SEQ': rsvn_ord_seq,
            'RSVN_ORD_ORGNO': rsvn_ord_orgno,
            'RSVN_ORD_ORD_DT': rsvn_ord_ord_dt,
        }, {'ord_type': ord_type})

    def order_rvsecncl(self, krx_fwdg_ord_orgno: str, orgn_odno: str, ord_dvsn: str, rvse_cncl_dvsn_cd: str, ord_qty: str, ord_unpr: str, qty_all_ord_yn: str, excg_id_dvsn_cd: str, cano: str = '', acnt_prdt_cd: str = '') -> dict:
        """주식주문(정정취소)

        주문 건에 대하여 정정 및 취소하는 API입니다. 단, 이미 체결된 건은 정정 및 취소가 불가합니다.

        POST `/uapi/domestic-stock/v1/trading/order-rvsecncl`
        TR: TTTC0013U / VTTC0013U
        샘플: korea/examples_llm/domestic_stock/order_rvsecncl

        Args:
            cano: 종합계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (비우면 .env 계좌)
            krx_fwdg_ord_orgno: [필수] 한국거래소전송주문조직번호
            orgn_odno: [필수] 원주문번호
            ord_dvsn: [필수] 주문구분
            rvse_cncl_dvsn_cd: [필수] 정정취소구분코드 (ex. 01:정정,02:취소)
            ord_qty: [필수] 주문수량
            ord_unpr: [필수] 주문단가
            qty_all_ord_yn: [필수] 잔량전부주문여부 (ex. Y:전량, N:일부)
            excg_id_dvsn_cd: [필수] 거래소ID구분코드 (ex. KRX: 한국거래소, NXT:대체거래소,SOR:SOR)
        """
        return self._call('domestic_stock.order_rvsecncl', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'KRX_FWDG_ORD_ORGNO': krx_fwdg_ord_orgno,
            'ORGN_ODNO': orgn_odno,
            'ORD_DVSN': ord_dvsn,
            'RVSE_CNCL_DVSN_CD': rvse_cncl_dvsn_cd,
            'ORD_QTY': ord_qty,
            'ORD_UNPR': ord_unpr,
            'QTY_ALL_ORD_YN': qty_all_ord_yn,
            'EXCG_ID_DVSN_CD': excg_id_dvsn_cd,
        })

    def pension_inquire_balance(self, acca_dvsn_cd: str, inqr_dvsn: str, cano: str = '', acnt_prdt_cd: str = '', FK100: str = '', NK100: str = '') -> dict:
        """퇴직연금 잔고조회

        주식, ETF, ETN만 조회 가능하며 펀드는 조회 불가합니다.

        GET `/uapi/domestic-stock/v1/trading/pension/inquire-balance`
        TR: TTTC2208R
        샘플: korea/examples_llm/domestic_stock/pension_inquire_balance

        Args:
            cano: 종합계좌번호 (ex. 12345678) (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (ex. 29) (비우면 .env 계좌)
            acca_dvsn_cd: [필수] 적립금구분코드 (ex. 00)
            inqr_dvsn: [필수] 조회구분 (ex. 00)
            FK100:
            NK100:
        """
        return self._call('domestic_stock.pension_inquire_balance', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'ACCA_DVSN_CD': acca_dvsn_cd,
            'INQR_DVSN': inqr_dvsn,
            'CTX_AREA_FK100': FK100,
            'CTX_AREA_NK100': NK100,
        })

    def pension_inquire_daily_ccld(self, user_dvsn_cd: str, sll_buy_dvsn_cd: str, ccld_nccs_dvsn: str, inqr_dvsn_3: str, cano: str = '', acnt_prdt_cd: str = '', FK100: str = '', NK100: str = '') -> dict:
        """퇴직연금 미체결내역

        [국내주식] 주문/계좌 > 퇴직연금 미체결내역[v1_국내주식-033]

        GET `/uapi/domestic-stock/v1/trading/pension/inquire-daily-ccld`
        TR: TTTC2201R
        샘플: korea/examples_llm/domestic_stock/pension_inquire_daily_ccld

        Args:
            cano: 종합계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (비우면 .env 계좌)
            user_dvsn_cd: [필수] 사용자구분코드
            sll_buy_dvsn_cd: [필수] 매도매수구분코드
            ccld_nccs_dvsn: [필수] 체결미체결구분
            inqr_dvsn_3: [필수] 조회구분3
            FK100:
            NK100:
        """
        return self._call('domestic_stock.pension_inquire_daily_ccld', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'USER_DVSN_CD': user_dvsn_cd,
            'SLL_BUY_DVSN_CD': sll_buy_dvsn_cd,
            'CCLD_NCCS_DVSN': ccld_nccs_dvsn,
            'INQR_DVSN_3': inqr_dvsn_3,
            'CTX_AREA_FK100': FK100,
            'CTX_AREA_NK100': NK100,
        })

    def pension_inquire_deposit(self, acca_dvsn_cd: str, cano: str = '', acnt_prdt_cd: str = '') -> dict:
        """퇴직연금 예수금조회

        ​※ 55번 계좌(DC가입자계좌)의 경우 해당 API 이용이 불가합니다.

        GET `/uapi/domestic-stock/v1/trading/pension/inquire-deposit`
        TR: TTTC0506R
        샘플: korea/examples_llm/domestic_stock/pension_inquire_deposit

        Args:
            cano: 종합계좌번호 (12345678) (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (29) (비우면 .env 계좌)
            acca_dvsn_cd: [필수] 적립금구분코드 (00)
        """
        return self._call('domestic_stock.pension_inquire_deposit', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'ACCA_DVSN_CD': acca_dvsn_cd,
        })

    def pension_inquire_present_balance(self, user_dvsn_cd: str, cano: str = '', acnt_prdt_cd: str = '', FK100: str = '', NK100: str = '') -> dict:
        """퇴직연금 체결기준잔고

        [국내주식] 주문/계좌 > 퇴직연금 체결기준잔고[v1_국내주식-032]

        GET `/uapi/domestic-stock/v1/trading/pension/inquire-present-balance`
        TR: TTTC2202R
        샘플: korea/examples_llm/domestic_stock/pension_inquire_present_balance

        Args:
            cano: 종합계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (비우면 .env 계좌)
            user_dvsn_cd: [필수] 상품번호
            FK100:
            NK100:
        """
        return self._call('domestic_stock.pension_inquire_present_balance', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'USER_DVSN_CD': user_dvsn_cd,
            'CTX_AREA_FK100': FK100,
            'CTX_AREA_NK100': NK100,
        })

    def pension_inquire_psbl_order(self, pdno: str, acca_dvsn_cd: str, cma_evlu_amt_icld_yn: str, ord_unpr: str, ord_dvsn: str, cano: str = '', acnt_prdt_cd: str = '') -> dict:
        """퇴직연금 매수가능조회

        [국내주식] 주문/계좌 > 퇴직연금 매수가능조회[v1_국내주식-034]

        GET `/uapi/domestic-stock/v1/trading/pension/inquire-psbl-order`
        TR: TTTC0503R
        샘플: korea/examples_llm/domestic_stock/pension_inquire_psbl_order

        Args:
            cano: 종합계좌번호 (ex. 12345678) (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (ex. 29) (비우면 .env 계좌)
            pdno: [필수] 상품번호 (ex. 123456)
            acca_dvsn_cd: [필수] 적립금구분코드 (ex. 00)
            cma_evlu_amt_icld_yn: [필수] CMA평가금액포함여부 (ex. Y:포함, N:미포함)
            ord_unpr: [필수] 주문단가
            ord_dvsn: [필수] 주문구분 (ex. 00: 지정가, 01: 시장가)
        """
        return self._call('domestic_stock.pension_inquire_psbl_order', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'PDNO': pdno,
            'ACCA_DVSN_CD': acca_dvsn_cd,
            'CMA_EVLU_AMT_ICLD_YN': cma_evlu_amt_icld_yn,
            'ORD_UNPR': ord_unpr,
            'ORD_DVSN': ord_dvsn,
        })

    def period_rights(self, inqr_dvsn: str, inqr_strt_dt: str, inqr_end_dt: str, cano: str = '', acnt_prdt_cd: str = '', cust_rncno25: str = '', hmid: str = '', rght_type_cd: str = '', pdno: str = '', prdt_type_cd: str = '', NK100: str = '', FK100: str = '') -> dict:
        """기간별계좌권리현황조회

        기간별계좌권리현황조회 API입니다.

        GET `/uapi/domestic-stock/v1/trading/period-rights`
        TR: CTRGA011R
        샘플: korea/examples_llm/domestic_stock/period_rights

        Args:
            inqr_dvsn: [필수] 조회구분 (ex. 03)
            cano: 종합계좌번호 (ex. 12345678) (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (ex. 01 or 22) (비우면 .env 계좌)
            inqr_strt_dt: [필수] 조회시작일자 (ex. 20250101)
            inqr_end_dt: [필수] 조회종료일자 (ex. 20250103)
            cust_rncno25: 고객실명확인번호25
            hmid: 홈넷ID
            rght_type_cd: 권리유형코드
            pdno: 상품번호
            prdt_type_cd: 상품유형코드
            NK100:
            FK100:
        """
        return self._call('domestic_stock.period_rights', {
            'INQR_DVSN': inqr_dvsn,
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'INQR_STRT_DT': inqr_strt_dt,
            'INQR_END_DT': inqr_end_dt,
            'CUST_RNCNO25': cust_rncno25,
            'HMID': hmid,
            'RGHT_TYPE_CD': rght_type_cd,
            'PDNO': pdno,
            'PRDT_TYPE_CD': prdt_type_cd,
            'CTX_AREA_NK100': NK100,
            'CTX_AREA_FK100': FK100,
        })
