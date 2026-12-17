"""[해외주식] KIS Open API

**이 파일은 생성됐다. 직접 고치지 말 것** — `python korea/kis_api/_generate.py` 가 다시 만든다.
원본은 KIS 공식 샘플 `korea/examples_llm/` 이다.
"""

from __future__ import annotations

from kis_api._client import KISOpenAPIBase



class OverseasStockAPI(KISOpenAPIBase):
    """[해외주식] KIS Open API — 46개. 메서드 이름은 KIS 공식 샘플의 함수명과 같다."""

    def countries_holiday(self, trad_dt: str, NK: str = '', FK: str = '') -> dict:
        """해외결제일자조회

        [해외주식] 기본시세

        GET `/uapi/overseas-stock/v1/quotations/countries-holiday`
        TR: CTOS5011R
        샘플: korea/examples_llm/overseas_stock/countries_holiday

        Args:
            trad_dt: [필수] 기준일자
            NK:
            FK:
        """
        return self._call('overseas_stock.countries_holiday', {
            'TRAD_DT': trad_dt,
            'CTX_AREA_NK': NK,
            'CTX_AREA_FK': FK,
        })

    def dailyprice(self, auth: str, excd: str, symb: str, gubn: str, bymd: str, modp: str) -> dict:
        """해외주식 기간별시세

        [해외주식] 기본시세

        GET `/uapi/overseas-price/v1/quotations/dailyprice`
        TR: HHDFS76240000
        샘플: korea/examples_llm/overseas_stock/dailyprice

        Args:
            auth: [필수] 사용자권한정보
            excd: [필수] 거래소코드
            symb: [필수] 종목코드
            gubn: [필수] 일/주/월구분
            bymd: [필수] 조회기준일자
            modp: [필수] 수정주가반영여부
        """
        return self._call('overseas_stock.dailyprice', {
            'AUTH': auth,
            'EXCD': excd,
            'SYMB': symb,
            'GUBN': gubn,
            'BYMD': bymd,
            'MODP': modp,
        })

    def industry_price(self, excd: str, auth: str = '') -> dict:
        """해외주식 업종별코드조회

        해외주식 업종별코드조회 API입니다.

        GET `/uapi/overseas-price/v1/quotations/industry-price`
        TR: HHDFS76370100
        샘플: korea/examples_llm/overseas_stock/industry_price

        Args:
            excd: [필수] 거래소명
            auth: 사용자권한정보
        """
        return self._call('overseas_stock.industry_price', {
            'EXCD': excd,
            'AUTH': auth,
        })

    def industry_theme(self, excd: str, icod: str, vol_rang: str, auth: str = '', keyb: str = '') -> dict:
        """해외주식 업종별시세

        해외주식 업종별시세 API입니다.

        GET `/uapi/overseas-price/v1/quotations/industry-theme`
        TR: HHDFS76370000
        샘플: korea/examples_llm/overseas_stock/industry_theme

        Args:
            excd: [필수] 거래소명 (ex. NYS:뉴욕, NAS:나스닥, AMS:아멕스, HKS:홍콩, SHS:상해, SZS:심천, HSX:호치민, HNX:하노이, TSE:도쿄)
            icod: [필수] 업종코드
            vol_rang: [필수] 거래량조건 (ex. 0:전체, 1:1백주이상, 2:1천주이상, 3:1만주이상, 4:10만주이상, 5:100만주이상, 6:1000만주이상)
            auth: 사용자권한정보
            keyb: NEXT KEY BUFF
        """
        return self._call('overseas_stock.industry_theme', {
            'EXCD': excd,
            'ICOD': icod,
            'VOL_RANG': vol_rang,
            'AUTH': auth,
            'KEYB': keyb,
        })

    def inquire_asking_price(self, auth: str, excd: str, symb: str) -> dict:
        """해외주식 현재가 1호가

        [해외주식] 기본시세

        GET `/uapi/overseas-price/v1/quotations/inquire-asking-price`
        TR: HHDFS76200100
        샘플: korea/examples_llm/overseas_stock/inquire_asking_price

        Args:
            auth: [필수] 사용자권한정보
            excd: [필수] 거래소코드
            symb: [필수] 종목코드
        """
        return self._call('overseas_stock.inquire_asking_price', {
            'AUTH': auth,
            'EXCD': excd,
            'SYMB': symb,
        })

    def inquire_daily_chartprice(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str, fid_input_date_1: str, fid_input_date_2: str, fid_period_div_code: str) -> dict:
        """해외주식 종목/지수/환율기간별시세(일/주/월/년)

        [해외주식] 기본시세

        GET `/uapi/overseas-price/v1/quotations/inquire-daily-chartprice`
        TR: FHKST03030100
        샘플: korea/examples_llm/overseas_stock/inquire_daily_chartprice

        Args:
            fid_cond_mrkt_div_code: [필수] FID 조건 시장 분류 코드
            fid_input_iscd: [필수] FID 입력 종목코드
            fid_input_date_1: [필수] FID 입력 날짜1
            fid_input_date_2: [필수] FID 입력 날짜2
            fid_period_div_code: [필수] FID 기간 분류 코드
        """
        return self._call('overseas_stock.inquire_daily_chartprice', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_INPUT_DATE_1': fid_input_date_1,
            'FID_INPUT_DATE_2': fid_input_date_2,
            'FID_PERIOD_DIV_CODE': fid_period_div_code,
        })

    def inquire_search(self, auth: str, excd: str, co_yn_pricecur: str, co_st_pricecur: str, co_en_pricecur: str, co_yn_rate: str, co_st_rate: str, co_en_rate: str, co_yn_valx: str, co_st_valx: str, co_en_valx: str, co_yn_shar: str, co_st_shar: str, co_en_shar: str, co_yn_volume: str, co_st_volume: str, co_en_volume: str, co_yn_amt: str, co_st_amt: str, co_en_amt: str, co_yn_eps: str, co_st_eps: str, co_en_eps: str, co_yn_per: str, co_st_per: str, co_en_per: str, keyb: str) -> dict:
        """해외주식조건검색

        [해외주식] 기본시세

        GET `/uapi/overseas-price/v1/quotations/inquire-search`
        TR: HHDFS76410000
        샘플: korea/examples_llm/overseas_stock/inquire_search

        Args:
            auth: [필수] 사용자권한정보
            excd: [필수] 거래소코드
            co_yn_pricecur: [필수] 현재가선택조건
            co_st_pricecur: [필수] 현재가시작범위가
            co_en_pricecur: [필수] 현재가끝범위가
            co_yn_rate: [필수] 등락율선택조건
            co_st_rate: [필수] 등락율시작율
            co_en_rate: [필수] 등락율끝율
            co_yn_valx: [필수] 시가총액선택조건
            co_st_valx: [필수] 시가총액시작액
            co_en_valx: [필수] 시가총액끝액
            co_yn_shar: [필수] 발행주식수선택조건
            co_st_shar: [필수] 발행주식시작수
            co_en_shar: [필수] 발행주식끝수
            co_yn_volume: [필수] 거래량선택조건
            co_st_volume: [필수] 거래량시작량
            co_en_volume: [필수] 거래량끝량
            co_yn_amt: [필수] 거래대금선택조건
            co_st_amt: [필수] 거래대금시작금
            co_en_amt: [필수] 거래대금끝금
            co_yn_eps: [필수] EPS선택조건
            co_st_eps: [필수] EPS시작
            co_en_eps: [필수] EPS끝
            co_yn_per: [필수] PER선택조건
            co_st_per: [필수] PER시작
            co_en_per: [필수] PER끝
            keyb: [필수] NEXT KEY BUFF
        """
        return self._call('overseas_stock.inquire_search', {
            'AUTH': auth,
            'EXCD': excd,
            'CO_YN_PRICECUR': co_yn_pricecur,
            'CO_ST_PRICECUR': co_st_pricecur,
            'CO_EN_PRICECUR': co_en_pricecur,
            'CO_YN_RATE': co_yn_rate,
            'CO_ST_RATE': co_st_rate,
            'CO_EN_RATE': co_en_rate,
            'CO_YN_VALX': co_yn_valx,
            'CO_ST_VALX': co_st_valx,
            'CO_EN_VALX': co_en_valx,
            'CO_YN_SHAR': co_yn_shar,
            'CO_ST_SHAR': co_st_shar,
            'CO_EN_SHAR': co_en_shar,
            'CO_YN_VOLUME': co_yn_volume,
            'CO_ST_VOLUME': co_st_volume,
            'CO_EN_VOLUME': co_en_volume,
            'CO_YN_AMT': co_yn_amt,
            'CO_ST_AMT': co_st_amt,
            'CO_EN_AMT': co_en_amt,
            'CO_YN_EPS': co_yn_eps,
            'CO_ST_EPS': co_st_eps,
            'CO_EN_EPS': co_en_eps,
            'CO_YN_PER': co_yn_per,
            'CO_ST_PER': co_st_per,
            'CO_EN_PER': co_en_per,
            'KEYB': keyb,
        })

    def inquire_time_indexchartprice(self, fid_cond_mrkt_div_code: str, fid_input_iscd: str, fid_hour_cls_code: str, fid_pw_data_incu_yn: str) -> dict:
        """해외지수분봉조회

        [해외주식] 기본시세

        GET `/uapi/overseas-price/v1/quotations/inquire-time-indexchartprice`
        TR: FHKST03030200
        샘플: korea/examples_llm/overseas_stock/inquire_time_indexchartprice

        Args:
            fid_cond_mrkt_div_code: [필수] 조건 시장 분류 코드
            fid_input_iscd: [필수] 입력 종목코드
            fid_hour_cls_code: [필수] 시간 구분 코드
            fid_pw_data_incu_yn: [필수] 과거 데이터 포함 여부
        """
        return self._call('overseas_stock.inquire_time_indexchartprice', {
            'FID_COND_MRKT_DIV_CODE': fid_cond_mrkt_div_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_HOUR_CLS_CODE': fid_hour_cls_code,
            'FID_PW_DATA_INCU_YN': fid_pw_data_incu_yn,
        })

    def inquire_time_itemchartprice(self, auth: str, excd: str, symb: str, nmin: str, pinc: str, next: str, nrec: str, fill: str, keyb: str) -> dict:
        """해외주식분봉조회

        [해외주식] 기본시세

        GET `/uapi/overseas-price/v1/quotations/inquire-time-itemchartprice`
        TR: HHDFS76950200
        샘플: korea/examples_llm/overseas_stock/inquire_time_itemchartprice

        Args:
            auth: [필수] 사용자권한정보
            excd: [필수] 거래소코드
            symb: [필수] 종목코드
            nmin: [필수] 분갭
            pinc: [필수] 전일포함여부
            next: [필수] 다음여부
            nrec: [필수] 요청갯수
            fill: [필수] 미체결채움구분
            keyb: [필수] NEXT KEY BUFF
        """
        return self._call('overseas_stock.inquire_time_itemchartprice', {
            'AUTH': auth,
            'EXCD': excd,
            'SYMB': symb,
            'NMIN': nmin,
            'PINC': pinc,
            'NEXT': next,
            'NREC': nrec,
            'FILL': fill,
            'KEYB': keyb,
        })

    def price(self, auth: str, excd: str, symb: str) -> dict:
        """해외주식 현재체결가

        [해외주식] 기본시세

        GET `/uapi/overseas-price/v1/quotations/price`
        TR: HHDFS00000300
        샘플: korea/examples_llm/overseas_stock/price

        Args:
            auth: [필수] 사용자권한정보
            excd: [필수] 거래소코드
            symb: [필수] 종목코드
        """
        return self._call('overseas_stock.price', {
            'AUTH': auth,
            'EXCD': excd,
            'SYMB': symb,
        })

    def price_detail(self, auth: str, excd: str, symb: str) -> dict:
        """해외주식 현재가상세

        [해외주식] 기본시세

        GET `/uapi/overseas-price/v1/quotations/price-detail`
        TR: HHDFS76200200
        샘플: korea/examples_llm/overseas_stock/price_detail

        Args:
            auth: [필수] 사용자권한정보
            excd: [필수] 거래소명
            symb: [필수] 종목코드
        """
        return self._call('overseas_stock.price_detail', {
            'AUTH': auth,
            'EXCD': excd,
            'SYMB': symb,
        })

    def quot_inquire_ccnl(self, excd: str, tday: str, symb: str, auth: str = '', keyb: str = '') -> dict:
        """해외주식 체결추이

        해외주식 체결추이 API입니다.

        GET `/uapi/overseas-price/v1/quotations/inquire-ccnl`
        TR: HHDFS76200300
        샘플: korea/examples_llm/overseas_stock/quot_inquire_ccnl

        Args:
            excd: [필수] 거래소명 (ex. NYS:뉴욕, NAS:나스닥, AMS:아멕스, HKS:홍콩, SHS:상해, SZS:심천, HSX:호치민, HNX:하노이, TSE:도쿄)
            tday: [필수] 당일전일구분 (ex. 0:전일, 1:당일)
            symb: [필수] 종목코드 (ex. 해외종목코드)
            auth: 사용자권한정보
            keyb: NEXT KEY BUFF
        """
        return self._call('overseas_stock.quot_inquire_ccnl', {
            'EXCD': excd,
            'TDAY': tday,
            'SYMB': symb,
            'AUTH': auth,
            'KEYB': keyb,
        })

    def search_info(self, prdt_type_cd: str, pdno: str) -> dict:
        """해외주식 상품기본정보

        [해외주식] 기본시세

        GET `/uapi/overseas-price/v1/quotations/search-info`
        TR: CTPF1702R
        샘플: korea/examples_llm/overseas_stock/search_info

        Args:
            prdt_type_cd: [필수] 상품유형코드
            pdno: [필수] 상품번호
        """
        return self._call('overseas_stock.search_info', {
            'PRDT_TYPE_CD': prdt_type_cd,
            'PDNO': pdno,
        })

    def brknews_title(self, fid_news_ofer_entp_code: str, fid_cond_scr_div_code: str, fid_cond_mrkt_cls_code: str = '', fid_input_iscd: str = '', fid_titl_cntt: str = '', fid_input_date_1: str = '', fid_input_hour_1: str = '', fid_rank_sort_cls_code: str = '', fid_input_srno: str = '') -> dict:
        """해외속보(제목)

        해외속보(제목) API입니다.

        GET `/uapi/overseas-price/v1/quotations/brknews-title`
        TR: FHKST01011801
        샘플: korea/examples_llm/overseas_stock/brknews_title

        Args:
            fid_news_ofer_entp_code: [필수] 뉴스제공업체코드 (ex. 0:전체조회)
            fid_cond_scr_div_code: [필수] 조건화면분류코드 (ex. 11801)
            fid_cond_mrkt_cls_code: 조건시장구분코드
            fid_input_iscd: 입력종목코드
            fid_titl_cntt: 제목내용
            fid_input_date_1: 입력날짜1
            fid_input_hour_1: 입력시간1
            fid_rank_sort_cls_code: 순위정렬구분코드
            fid_input_srno: 입력일련번호
        """
        return self._call('overseas_stock.brknews_title', {
            'FID_NEWS_OFER_ENTP_CODE': fid_news_ofer_entp_code,
            'FID_COND_SCR_DIV_CODE': fid_cond_scr_div_code,
            'FID_COND_MRKT_CLS_CODE': fid_cond_mrkt_cls_code,
            'FID_INPUT_ISCD': fid_input_iscd,
            'FID_TITL_CNTT': fid_titl_cntt,
            'FID_INPUT_DATE_1': fid_input_date_1,
            'FID_INPUT_HOUR_1': fid_input_hour_1,
            'FID_RANK_SORT_CLS_CODE': fid_rank_sort_cls_code,
            'FID_INPUT_SRNO': fid_input_srno,
        })

    def colable_by_company(self, pdno: str, natn_cd: str, inqr_sqn_dvsn: str, prdt_type_cd: str = '', inqr_strt_dt: str = '', inqr_end_dt: str = '', inqr_dvsn: str = '', rt_dvsn_cd: str = '', rt: str = '', loan_psbl_yn: str = '', FK100: str = '', NK100: str = '') -> dict:
        """당사 해외주식담보대출 가능 종목

        당사 해외주식담보대출 가능 종목 API입니다.

        GET `/uapi/overseas-price/v1/quotations/colable-by-company`
        TR: CTLN4050R
        샘플: korea/examples_llm/overseas_stock/colable_by_company

        Args:
            pdno: [필수] 상품번호
            natn_cd: [필수] 국가코드
            inqr_sqn_dvsn: [필수] 조회순서구분
            prdt_type_cd: 상품유형코드
            inqr_strt_dt: 조회시작일자
            inqr_end_dt: 조회종료일자
            inqr_dvsn: 조회구분
            rt_dvsn_cd: 비율구분코드
            rt: 비율
            loan_psbl_yn: 대출가능여부
            FK100:
            NK100:
        """
        return self._call('overseas_stock.colable_by_company', {
            'PDNO': pdno,
            'NATN_CD': natn_cd,
            'INQR_SQN_DVSN': inqr_sqn_dvsn,
            'PRDT_TYPE_CD': prdt_type_cd,
            'INQR_STRT_DT': inqr_strt_dt,
            'INQR_END_DT': inqr_end_dt,
            'INQR_DVSN': inqr_dvsn,
            'RT_DVSN_CD': rt_dvsn_cd,
            'RT': rt,
            'LOAN_PSBL_YN': loan_psbl_yn,
            'CTX_AREA_FK100': FK100,
            'CTX_AREA_NK100': NK100,
        })

    def market_cap(self, excd: str, vol_rang: str, keyb: str = '', auth: str = '') -> dict:
        """해외주식 시가총액순위

        해외주식 시가총액순위 조회 API를 호출하여 DataFrame으로 반환합니다.

        GET `/uapi/overseas-stock/v1/ranking/market-cap`
        TR: HHDFS76350100
        샘플: korea/examples_llm/overseas_stock/market_cap

        Args:
            excd: [필수] 거래소명
            vol_rang: [필수] 거래량조건
            keyb: NEXT KEY BUFF
            auth: 사용자권한정보
        """
        return self._call('overseas_stock.market_cap', {
            'EXCD': excd,
            'VOL_RANG': vol_rang,
            'KEYB': keyb,
            'AUTH': auth,
        })

    def new_highlow(self, excd: str, mixn: str, vol_rang: str, gubn: str, gubn2: str, keyb: str = '', auth: str = '') -> dict:
        """해외주식 신고/신저가

        [해외주식] 시세분석 > 해외주식 신고/신저가[해외주식-042]

        GET `/uapi/overseas-stock/v1/ranking/new-highlow`
        TR: HHDFS76300000
        샘플: korea/examples_llm/overseas_stock/new_highlow

        Args:
            excd: [필수] 거래소명 (ex. NYS:뉴욕, NAS:나스닥, AMS:아멕스, HKS:홍콩, SHS:상해, SZS:심천, HSX:호치민, HNX:하노이, TSE:도쿄)
            mixn: [필수] N분전콤보값 (ex. 0:1분전, 1:2분전, 2:3분전, 3:5분전, 4:10분전, 5:15분전, 6:20분전, 7:30분전, 8:60분전, 9:120분전)
            vol_rang: [필수] 거래량조건 (ex. 0:전체, 1:1백주이상, 2:1천주이상, 3:1만주이상, 4:10만주이상, 5:100만주이상, 6:1000만주이상)
            gubn: [필수] 신고/신저 구분 (ex. 0:신저,1:신고)
            gubn2: [필수] 일시돌파/돌파 구분 (ex. 0:일시돌파0, 1:돌파유지1)
            keyb: NEXT KEY BUFF
            auth: 사용자권한정보
        """
        return self._call('overseas_stock.new_highlow', {
            'EXCD': excd,
            'MIXN': mixn,
            'VOL_RANG': vol_rang,
            'GUBN': gubn,
            'GUBN2': gubn2,
            'KEYB': keyb,
            'AUTH': auth,
        })

    def news_title(self, info_gb: str = '', class_cd: str = '', nation_cd: str = '', exchange_cd: str = '', symb: str = '', data_dt: str = '', data_tm: str = '', cts: str = '') -> dict:
        """해외뉴스종합(제목)

        해외뉴스종합(제목) API입니다.

        GET `/uapi/overseas-price/v1/quotations/news-title`
        TR: HHPSTH60100C1
        샘플: korea/examples_llm/overseas_stock/news_title

        Args:
            info_gb: 뉴스구분
            class_cd: 중분류
            nation_cd: 국가코드 (ex. 공백:전체, CN:중국, HK:홍콩, US:미국)
            exchange_cd: 거래소코드
            symb: 종목코드
            data_dt: 조회일자
            data_tm: 조회시간
            cts: 다음키
        """
        return self._call('overseas_stock.news_title', {
            'INFO_GB': info_gb,
            'CLASS_CD': class_cd,
            'NATION_CD': nation_cd,
            'EXCHANGE_CD': exchange_cd,
            'SYMB': symb,
            'DATA_DT': data_dt,
            'DATA_TM': data_tm,
            'CTS': cts,
        })

    def period_rights(self, rght_type_cd: str, inqr_dvsn_cd: str, inqr_strt_dt: str, inqr_end_dt: str, pdno: str = '', prdt_type_cd: str = '', NK50: str = '', FK50: str = '') -> dict:
        """해외주식 기간별권리조회

        해외주식 기간별권리조회 API입니다.

        GET `/uapi/overseas-price/v1/quotations/period-rights`
        TR: CTRGT011R
        샘플: korea/examples_llm/overseas_stock/period_rights

        Args:
            rght_type_cd: [필수] 권리유형코드
            inqr_dvsn_cd: [필수] 조회구분코드
            inqr_strt_dt: [필수] 조회시작일자
            inqr_end_dt: [필수] 조회종료일자
            pdno: 상품번호
            prdt_type_cd: 상품유형코드
            NK50:
            FK50:
        """
        return self._call('overseas_stock.period_rights', {
            'RGHT_TYPE_CD': rght_type_cd,
            'INQR_DVSN_CD': inqr_dvsn_cd,
            'INQR_STRT_DT': inqr_strt_dt,
            'INQR_END_DT': inqr_end_dt,
            'PDNO': pdno,
            'PRDT_TYPE_CD': prdt_type_cd,
            'CTX_AREA_NK50': NK50,
            'CTX_AREA_FK50': FK50,
        })

    def price_fluct(self, excd: str, gubn: str, mixn: str, vol_rang: str, keyb: str = '', auth: str = '') -> dict:
        """해외주식 가격급등락

        [해외주식] 시세분석 > 해외주식 가격급등락[해외주식-038]

        GET `/uapi/overseas-stock/v1/ranking/price-fluct`
        TR: HHDFS76260000
        샘플: korea/examples_llm/overseas_stock/price_fluct

        Args:
            excd: [필수] 거래소명 (ex. NYS:뉴욕, NAS:나스닥, AMS:아멕스, HKS:홍콩, SHS:상해, SZS:심천, HSX:호치민, HNX:하노이, TSE:도쿄)
            gubn: [필수] 급등/급락구분 (ex. 0:급락, 1:급등)
            mixn: [필수] N분전콤보값 (ex. 0:1분전, 1:2분전, 2:3분전, 3:5분전, 4:10분전, 5:15분전, 6:20분전, 7:30분전, 8:60분전, 9:120분전)
            vol_rang: [필수] 거래량조건 (ex. 0:전체, 1:1백주이상, 2:1천주이상, 3:1만주이상, 4:10만주이상, 5:100만주이상, 6:1000만주이상)
            keyb: NEXT KEY BUFF
            auth: 사용자권한정보
        """
        return self._call('overseas_stock.price_fluct', {
            'EXCD': excd,
            'GUBN': gubn,
            'MIXN': mixn,
            'VOL_RANG': vol_rang,
            'KEYB': keyb,
            'AUTH': auth,
        })

    def rights_by_ice(self, ncod: str, symb: str, st_ymd: str = '', ed_ymd: str = '') -> dict:
        """해외주식 권리종합

        해외주식 권리종합 API입니다.

        GET `/uapi/overseas-price/v1/quotations/rights-by-ice`
        TR: HHDFS78330900
        샘플: korea/examples_llm/overseas_stock/rights_by_ice

        Args:
            ncod: [필수] 국가코드 (CN:중국,HK:홍콩,US:미국,JP:일본,VN:베트남)
            symb: [필수] 종목코드
            st_ymd: 일자시작일 (미입력시 3개월전)
            ed_ymd: 일자종료일 (미입력시 3개월후)
        """
        return self._call('overseas_stock.rights_by_ice', {
            'NCOD': ncod,
            'SYMB': symb,
            'ST_YMD': st_ymd,
            'ED_YMD': ed_ymd,
        })

    def trade_growth(self, excd: str, nday: str, vol_rang: str, auth: str = '', keyb: str = '') -> dict:
        """해외주식 거래증가율순위

        [해외주식] 기본시세 > 해외주식 거래증가율순위[해외주식-045]

        GET `/uapi/overseas-stock/v1/ranking/trade-growth`
        TR: HHDFS76330000
        샘플: korea/examples_llm/overseas_stock/trade_growth

        Args:
            excd: [필수] 거래소명 (ex. NYS:뉴욕, NAS:나스닥, AMS:아멕스, HKS:홍콩, SHS:상해, SZS:심천, HSX:호치민, HNX:하노이, TSE:도쿄)
            nday: [필수] N일자값 (ex. 0:당일, 1:2일, 2:3일, 3:5일, 4:10일, 5:20일전, 6:30일, 7:60일, 8:120일, 9:1년)
            vol_rang: [필수] 거래량조건 (ex. 0:전체, 1:1백주이상, 2:1천주이상, 3:1만주이상, 4:10만주이상, 5:100만주이상, 6:1000만주이상)
            auth: 사용자권한정보
            keyb: NEXT KEY BUFF
        """
        return self._call('overseas_stock.trade_growth', {
            'EXCD': excd,
            'NDAY': nday,
            'VOL_RANG': vol_rang,
            'AUTH': auth,
            'KEYB': keyb,
        })

    def trade_pbmn(self, excd: str, nday: str, vol_rang: str, auth: str = '', keyb: str = '', prc1: str = '', prc2: str = '') -> dict:
        """해외주식 거래대금순위

        해외주식 거래대금순위 API를 호출하여 DataFrame으로 반환합니다.

        GET `/uapi/overseas-stock/v1/ranking/trade-pbmn`
        TR: HHDFS76320010
        샘플: korea/examples_llm/overseas_stock/trade_pbmn

        Args:
            excd: [필수] 거래소명 (ex. NYS:뉴욕, NAS:나스닥, AMS:아멕스, HKS:홍콩, SHS:상해, SZS:심천, HSX:호치민, HNX:하노이, TSE:도쿄)
            nday: [필수] N일자값 (ex. 0:당일, 1:2일, 2:3일, 3:5일, 4:10일, 5:20일전, 6:30일, 7:60일, 8:120일, 9:1년)
            vol_rang: [필수] 거래량조건 (ex. 0:전체, 1:1백주이상, 2:1천주이상, 3:1만주이상, 4:10만주이상, 5:100만주이상, 6:1000만주이상)
            auth: 사용자권한정보
            keyb: NEXT KEY BUFF
            prc1: 현재가 필터범위 시작
            prc2: 현재가 필터범위 끝
        """
        return self._call('overseas_stock.trade_pbmn', {
            'EXCD': excd,
            'NDAY': nday,
            'VOL_RANG': vol_rang,
            'AUTH': auth,
            'KEYB': keyb,
            'PRC1': prc1,
            'PRC2': prc2,
        })

    def trade_turnover(self, excd: str, nday: str, vol_rang: str, keyb: str = '', auth: str = '') -> dict:
        """해외주식 거래회전율순위

        [해외주식] 시세분석 > 해외주식 거래회전율순위[해외주식-046]

        GET `/uapi/overseas-stock/v1/ranking/trade-turnover`
        TR: HHDFS76340000
        샘플: korea/examples_llm/overseas_stock/trade_turnover

        Args:
            excd: [필수] 거래소명
            nday: [필수] N분전콤보값
            vol_rang: [필수] 거래량조건
            keyb: NEXT KEY BUFF
            auth: 사용자권한정보
        """
        return self._call('overseas_stock.trade_turnover', {
            'EXCD': excd,
            'NDAY': nday,
            'VOL_RANG': vol_rang,
            'KEYB': keyb,
            'AUTH': auth,
        })

    def trade_vol(self, excd: str, nday: str, vol_rang: str, keyb: str = '', auth: str = '', prc1: str = '', prc2: str = '') -> dict:
        """해외주식 거래량순위

        [해외주식] 시세분석 > 해외주식 거래량순위[해외주식-043]

        GET `/uapi/overseas-stock/v1/ranking/trade-vol`
        TR: HHDFS76310010
        샘플: korea/examples_llm/overseas_stock/trade_vol

        Args:
            excd: [필수] 거래소명
            nday: [필수] N분전콤보값
            vol_rang: [필수] 거래량조건
            keyb: NEXT KEY BUFF
            auth: 사용자권한정보
            prc1: 가격 필터 시작
            prc2: 가격 필터 종료
        """
        return self._call('overseas_stock.trade_vol', {
            'EXCD': excd,
            'NDAY': nday,
            'VOL_RANG': vol_rang,
            'KEYB': keyb,
            'AUTH': auth,
            'PRC1': prc1,
            'PRC2': prc2,
        })

    def updown_rate(self, excd: str, nday: str, gubn: str, vol_rang: str, auth: str = '', keyb: str = '') -> dict:
        """해외주식 상승율/하락율

        해외주식 상승률/하락률 순위를 조회합니다.

        GET `/uapi/overseas-stock/v1/ranking/updown-rate`
        TR: HHDFS76290000
        샘플: korea/examples_llm/overseas_stock/updown_rate

        Args:
            excd: [필수] 거래소명
            nday: [필수] N일자값
            gubn: [필수] 상승율/하락율 구분
            vol_rang: [필수] 거래량조건
            auth: 사용자권한정보
            keyb: NEXT KEY BUFF
        """
        return self._call('overseas_stock.updown_rate', {
            'EXCD': excd,
            'NDAY': nday,
            'GUBN': gubn,
            'VOL_RANG': vol_rang,
            'AUTH': auth,
            'KEYB': keyb,
        })

    def volume_power(self, excd: str, nday: str, vol_rang: str, auth: str = '', keyb: str = '') -> dict:
        """해외주식 매수체결강도상위

        [해외주식] 시세분석 > 해외주식 매수체결강도상위[해외주식-040]

        GET `/uapi/overseas-stock/v1/ranking/volume-power`
        TR: HHDFS76280000
        샘플: korea/examples_llm/overseas_stock/volume_power

        Args:
            excd: [필수] 거래소명 (ex. NYS:뉴욕, NAS:나스닥, AMS:아멕스, HKS:홍콩, SHS:상해, SZS:심천, HSX:호치민, HNX:하노이, TSE:도쿄)
            nday: [필수] N일자값 (ex. 0:당일, 1:2일, 2:3일, 3:5일, 4:10일, 5:20일전, 6:30일, 7:60일, 8:120일, 9:1년)
            vol_rang: [필수] 거래량조건 (ex. 0:전체, 1:1백주이상, 2:1천주이상, 3:1만주이상, 4:10만주이상, 5:100만주이상, 6:1000만주이상)
            auth: 사용자권한정보
            keyb: NEXT KEY BUFF
        """
        return self._call('overseas_stock.volume_power', {
            'EXCD': excd,
            'NDAY': nday,
            'VOL_RANG': vol_rang,
            'AUTH': auth,
            'KEYB': keyb,
        })

    def volume_surge(self, excd: str, mixn: str, vol_rang: str, keyb: str = '', auth: str = '') -> dict:
        """해외주식 거래량급증

        [해외주식] 시세분석 > 해외주식 거래량급증[해외주식-039]

        GET `/uapi/overseas-stock/v1/ranking/volume-surge`
        TR: HHDFS76270000
        샘플: korea/examples_llm/overseas_stock/volume_surge

        Args:
            excd: [필수] 거래소명 (ex. NYS:뉴욕, NAS:나스닥, AMS:아멕스, HKS:홍콩, SHS:상해, SZS:심천, HSX:호치민, HNX:하노이, TSE:도쿄)
            mixn: [필수] N분전콤보값 (ex. 0:1분전, 1:2분전, 2:3분전, 3:5분전, 4:10분전, 5:15분전, 6:20분전, 7:30분전, 8:60분전, 9:120분전)
            vol_rang: [필수] 거래량조건 (ex. 0:전체, 1:1백주이상, 2:1천주이상, 3:1만주이상, 4:10만주이상, 5:100만주이상, 6:1000만주이상)
            keyb: NEXT KEY BUFF
            auth: 사용자권한정보
        """
        return self._call('overseas_stock.volume_surge', {
            'EXCD': excd,
            'MIXN': mixn,
            'VOL_RANG': vol_rang,
            'KEYB': keyb,
            'AUTH': auth,
        })

    def algo_ordno(self, trad_dt: str, cano: str = '', acnt_prdt_cd: str = '', FK200: str = '', NK200: str = '') -> dict:
        """해외주식 지정가주문번호조회

        TWAP, VWAP 주문에 대한 주문번호를 조회하는 API

        GET `/uapi/overseas-stock/v1/trading/algo-ordno`
        TR: TTTS6058R
        샘플: korea/examples_llm/overseas_stock/algo_ordno

        Args:
            cano: 종합계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (ex. 01) (비우면 .env 계좌)
            trad_dt: [필수] 거래일자
            FK200:
            NK200:
        """
        return self._call('overseas_stock.algo_ordno', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'TRAD_DT': trad_dt,
            'CTX_AREA_FK200': FK200,
            'CTX_AREA_NK200': NK200,
        })

    def daytime_order(self, order_dv: str, ovrs_excg_cd: str, pdno: str, ord_qty: str, ovrs_ord_unpr: str, ctac_tlno: str, mgco_aptm_odno: str, ord_svr_dvsn_cd: str, ord_dvsn: str, cano: str = '', acnt_prdt_cd: str = '') -> dict:
        """해외주식 미국주간주문

        [해외주식] 주문/계좌

        POST `/uapi/overseas-stock/v1/trading/daytime-order`
        TR: TTTS6036U / TTTS6037U
        샘플: korea/examples_llm/overseas_stock/daytime_order

        Args:
            order_dv: [필수] 주문구분 buy(매수) / sell(매도)
            cano: 종합계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (비우면 .env 계좌)
            ovrs_excg_cd: [필수] 해외거래소코드
            pdno: [필수] 상품번호
            ord_qty: [필수] 주문수량
            ovrs_ord_unpr: [필수] 해외주문단가
            ctac_tlno: [필수] 연락전화번호
            mgco_aptm_odno: [필수] 운용사지정주문번호
            ord_svr_dvsn_cd: [필수] 주문서버구분코드
            ord_dvsn: [필수] 주문구분
        """
        return self._call('overseas_stock.daytime_order', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'OVRS_EXCG_CD': ovrs_excg_cd,
            'PDNO': pdno,
            'ORD_QTY': ord_qty,
            'OVRS_ORD_UNPR': ovrs_ord_unpr,
            'CTAC_TLNO': ctac_tlno,
            'MGCO_APTM_ODNO': mgco_aptm_odno,
            'ORD_SVR_DVSN_CD': ord_svr_dvsn_cd,
            'ORD_DVSN': ord_dvsn,
        }, {'order_dv': order_dv})

    def daytime_order_rvsecncl(self, ovrs_excg_cd: str, pdno: str, orgn_odno: str, rvse_cncl_dvsn_cd: str, ord_qty: str, ovrs_ord_unpr: str, ctac_tlno: str, mgco_aptm_odno: str, ord_svr_dvsn_cd: str, cano: str = '', acnt_prdt_cd: str = '') -> dict:
        """해외주식 미국주간정정취소

        [해외주식] 주문/계좌

        POST `/uapi/overseas-stock/v1/trading/daytime-order-rvsecncl`
        TR: TTTS6038U
        샘플: korea/examples_llm/overseas_stock/daytime_order_rvsecncl

        Args:
            cano: 종합계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (비우면 .env 계좌)
            ovrs_excg_cd: [필수] 해외거래소코드
            pdno: [필수] 상품번호
            orgn_odno: [필수] 원주문번호
            rvse_cncl_dvsn_cd: [필수] 정정취소구분코드
            ord_qty: [필수] 주문수량
            ovrs_ord_unpr: [필수] 해외주문단가
            ctac_tlno: [필수] 연락전화번호
            mgco_aptm_odno: [필수] 운용사지정주문번호
            ord_svr_dvsn_cd: [필수] 주문서버구분코드
        """
        return self._call('overseas_stock.daytime_order_rvsecncl', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'OVRS_EXCG_CD': ovrs_excg_cd,
            'PDNO': pdno,
            'ORGN_ODNO': orgn_odno,
            'RVSE_CNCL_DVSN_CD': rvse_cncl_dvsn_cd,
            'ORD_QTY': ord_qty,
            'OVRS_ORD_UNPR': ovrs_ord_unpr,
            'CTAC_TLNO': ctac_tlno,
            'MGCO_APTM_ODNO': mgco_aptm_odno,
            'ORD_SVR_DVSN_CD': ord_svr_dvsn_cd,
        })

    def foreign_margin(self, cano: str = '', acnt_prdt_cd: str = '') -> dict:
        """해외증거금 통화별조회

        [해외주식] 주문/계좌

        GET `/uapi/overseas-stock/v1/trading/foreign-margin`
        TR: TTTC2101R
        샘플: korea/examples_llm/overseas_stock/foreign_margin

        Args:
            cano: 종합계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (비우면 .env 계좌)
        """
        return self._call('overseas_stock.foreign_margin', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
        })

    def inquire_algo_ccnl(self, cano: str = '', acnt_prdt_cd: str = '', ord_dt: str = '', ord_gno_brno: str = '', odno: str = '', ttlz_icld_yn: str = '', NK200: str = '', FK200: str = '') -> dict:
        """해외주식 지정가체결내역조회

        해외주식 TWAP, VWAP 주문에 대한 체결내역 조회 API로 지정가 주문번호조회 API를 수행 후 조회해야합니다

        GET `/uapi/overseas-stock/v1/trading/inquire-algo-ccnl`
        TR: TTTS6059R
        샘플: korea/examples_llm/overseas_stock/inquire_algo_ccnl

        Args:
            cano: 계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (ex. 01) (비우면 .env 계좌)
            ord_dt: 주문일자
            ord_gno_brno: 주문채번지점번호
            odno: 주문번호 (ex. 지정가주문번호 TTTC6058R에서 조회된 주문번호 입력)
            ttlz_icld_yn: 집계포함여부
            NK200:
            FK200:
        """
        return self._call('overseas_stock.inquire_algo_ccnl', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'ORD_DT': ord_dt,
            'ORD_GNO_BRNO': ord_gno_brno,
            'ODNO': odno,
            'TTLZ_ICLD_YN': ttlz_icld_yn,
            'CTX_AREA_NK200': NK200,
            'CTX_AREA_FK200': FK200,
        })

    def inquire_balance(self, ovrs_excg_cd: str, tr_crcy_cd: str, cano: str = '', acnt_prdt_cd: str = '', FK200: str = '', NK200: str = '') -> dict:
        """해외주식 잔고

        [해외주식] 주문/계좌

        GET `/uapi/overseas-stock/v1/trading/inquire-balance`
        TR: TTTS3012R / VTTS3012R
        샘플: korea/examples_llm/overseas_stock/inquire_balance

        Args:
            cano: 종합계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (비우면 .env 계좌)
            ovrs_excg_cd: [필수] 해외거래소코드
            tr_crcy_cd: [필수] 거래통화코드
            FK200:
            NK200:
        """
        return self._call('overseas_stock.inquire_balance', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'OVRS_EXCG_CD': ovrs_excg_cd,
            'TR_CRCY_CD': tr_crcy_cd,
            'CTX_AREA_FK200': FK200,
            'CTX_AREA_NK200': NK200,
        })

    def inquire_ccnl(self, pdno: str, ord_strt_dt: str, ord_end_dt: str, sll_buy_dvsn: str, ccld_nccs_dvsn: str, sort_sqn: str, ord_dt: str, ord_gno_brno: str, odno: str, cano: str = '', acnt_prdt_cd: str = '', ovrs_excg_cd: str = '', NK200: str = '', FK200: str = '') -> dict:
        """해외주식 주문체결내역

        [해외주식] 주문/계좌

        GET `/uapi/overseas-stock/v1/trading/inquire-ccnl`
        TR: TTTS3035R / VTTS3035R
        샘플: korea/examples_llm/overseas_stock/inquire_ccnl

        Args:
            cano: 종합계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (비우면 .env 계좌)
            pdno: [필수] 상품번호
            ord_strt_dt: [필수] 주문시작일자
            ord_end_dt: [필수] 주문종료일자
            sll_buy_dvsn: [필수] 매도매수구분
            ccld_nccs_dvsn: [필수] 체결미체결구분
            sort_sqn: [필수] 정렬순서
            ord_dt: [필수] 주문일자
            ord_gno_brno: [필수] 주문채번지점번호
            odno: [필수] 주문번호
            ovrs_excg_cd: 해외거래소코드
            NK200:
            FK200:
        """
        return self._call('overseas_stock.inquire_ccnl', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'PDNO': pdno,
            'ORD_STRT_DT': ord_strt_dt,
            'ORD_END_DT': ord_end_dt,
            'SLL_BUY_DVSN': sll_buy_dvsn,
            'CCLD_NCCS_DVSN': ccld_nccs_dvsn,
            'SORT_SQN': sort_sqn,
            'ORD_DT': ord_dt,
            'ORD_GNO_BRNO': ord_gno_brno,
            'ODNO': odno,
            'OVRS_EXCG_CD': ovrs_excg_cd,
            'CTX_AREA_NK200': NK200,
            'CTX_AREA_FK200': FK200,
        })

    def inquire_nccs(self, ovrs_excg_cd: str, sort_sqn: str, FK200: str, NK200: str, cano: str = '', acnt_prdt_cd: str = '') -> dict:
        """해외주식 미체결내역

        [해외주식] 주문/계좌

        GET `/uapi/overseas-stock/v1/trading/inquire-nccs`
        TR: TTTS3018R
        샘플: korea/examples_llm/overseas_stock/inquire_nccs

        Args:
            cano: 종합계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (비우면 .env 계좌)
            ovrs_excg_cd: [필수] 해외거래소코드
            sort_sqn: [필수] 정렬순서
            FK200: [필수]
            NK200: [필수]
        """
        return self._call('overseas_stock.inquire_nccs', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'OVRS_EXCG_CD': ovrs_excg_cd,
            'SORT_SQN': sort_sqn,
            'CTX_AREA_FK200': FK200,
            'CTX_AREA_NK200': NK200,
        })

    def inquire_paymt_stdr_balance(self, bass_dt: str, wcrc_frcr_dvsn_cd: str, inqr_dvsn_cd: str, cano: str = '', acnt_prdt_cd: str = '') -> dict:
        """해외주식 결제기준잔고

        [해외주식] 주문/계좌

        GET `/uapi/overseas-stock/v1/trading/inquire-paymt-stdr-balance`
        TR: CTRP6010R
        샘플: korea/examples_llm/overseas_stock/inquire_paymt_stdr_balance

        Args:
            cano: 종합계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (비우면 .env 계좌)
            bass_dt: [필수] 기준일자
            wcrc_frcr_dvsn_cd: [필수] 원화외화구분코드
            inqr_dvsn_cd: [필수] 조회구분코드
        """
        return self._call('overseas_stock.inquire_paymt_stdr_balance', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'BASS_DT': bass_dt,
            'WCRC_FRCR_DVSN_CD': wcrc_frcr_dvsn_cd,
            'INQR_DVSN_CD': inqr_dvsn_cd,
        })

    def inquire_period_profit(self, ovrs_excg_cd: str, natn_cd: str, crcy_cd: str, pdno: str, inqr_strt_dt: str, inqr_end_dt: str, wcrc_frcr_dvsn_cd: str, FK200: str, NK200: str, cano: str = '', acnt_prdt_cd: str = '') -> dict:
        """해외주식 기간손익

        [해외주식] 주문/계좌

        GET `/uapi/overseas-stock/v1/trading/inquire-period-profit`
        TR: TTTS3039R
        샘플: korea/examples_llm/overseas_stock/inquire_period_profit

        Args:
            cano: 종합계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (비우면 .env 계좌)
            ovrs_excg_cd: [필수] 해외거래소코드
            natn_cd: [필수] 국가코드
            crcy_cd: [필수] 통화코드
            pdno: [필수] 상품번호
            inqr_strt_dt: [필수] 조회시작일자
            inqr_end_dt: [필수] 조회종료일자
            wcrc_frcr_dvsn_cd: [필수] 원화외화구분코드
            FK200: [필수]
            NK200: [필수]
        """
        return self._call('overseas_stock.inquire_period_profit', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'OVRS_EXCG_CD': ovrs_excg_cd,
            'NATN_CD': natn_cd,
            'CRCY_CD': crcy_cd,
            'PDNO': pdno,
            'INQR_STRT_DT': inqr_strt_dt,
            'INQR_END_DT': inqr_end_dt,
            'WCRC_FRCR_DVSN_CD': wcrc_frcr_dvsn_cd,
            'CTX_AREA_FK200': FK200,
            'CTX_AREA_NK200': NK200,
        })

    def inquire_period_trans(self, erlm_strt_dt: str, erlm_end_dt: str, ovrs_excg_cd: str, pdno: str, sll_buy_dvsn_cd: str, loan_dvsn_cd: str, FK100: str, NK100: str, cano: str = '', acnt_prdt_cd: str = '') -> dict:
        """해외주식 일별거래내역

        [해외주식] 주문/계좌

        GET `/uapi/overseas-stock/v1/trading/inquire-period-trans`
        TR: CTOS4001R
        샘플: korea/examples_llm/overseas_stock/inquire_period_trans

        Args:
            cano: 종합계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (비우면 .env 계좌)
            erlm_strt_dt: [필수] 등록시작일자
            erlm_end_dt: [필수] 등록종료일자
            ovrs_excg_cd: [필수] 해외거래소코드
            pdno: [필수] 상품번호
            sll_buy_dvsn_cd: [필수] 매도매수구분코드
            loan_dvsn_cd: [필수] 대출구분코드
            FK100: [필수]
            NK100: [필수]
        """
        return self._call('overseas_stock.inquire_period_trans', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'ERLM_STRT_DT': erlm_strt_dt,
            'ERLM_END_DT': erlm_end_dt,
            'OVRS_EXCG_CD': ovrs_excg_cd,
            'PDNO': pdno,
            'SLL_BUY_DVSN_CD': sll_buy_dvsn_cd,
            'LOAN_DVSN_CD': loan_dvsn_cd,
            'CTX_AREA_FK100': FK100,
            'CTX_AREA_NK100': NK100,
        })

    def inquire_present_balance(self, wcrc_frcr_dvsn_cd: str, natn_cd: str, tr_mket_cd: str, inqr_dvsn_cd: str, cano: str = '', acnt_prdt_cd: str = '') -> dict:
        """해외주식 체결기준현재잔고

        [해외주식] 주문/계좌

        GET `/uapi/overseas-stock/v1/trading/inquire-present-balance`
        TR: CTRP6504R / VTRP6504R
        샘플: korea/examples_llm/overseas_stock/inquire_present_balance

        Args:
            cano: 종합계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (비우면 .env 계좌)
            wcrc_frcr_dvsn_cd: [필수] 원화외화구분코드
            natn_cd: [필수] 국가코드
            tr_mket_cd: [필수] 거래시장코드
            inqr_dvsn_cd: [필수] 조회구분코드
        """
        return self._call('overseas_stock.inquire_present_balance', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'WCRC_FRCR_DVSN_CD': wcrc_frcr_dvsn_cd,
            'NATN_CD': natn_cd,
            'TR_MKET_CD': tr_mket_cd,
            'INQR_DVSN_CD': inqr_dvsn_cd,
        })

    def inquire_psamount(self, ovrs_excg_cd: str, ovrs_ord_unpr: str, item_cd: str, cano: str = '', acnt_prdt_cd: str = '') -> dict:
        """해외주식 매수가능금액조회

        [해외주식] 주문/계좌

        GET `/uapi/overseas-stock/v1/trading/inquire-psamount`
        TR: TTTS3007R / VTTS3007R
        샘플: korea/examples_llm/overseas_stock/inquire_psamount

        Args:
            cano: 종합계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (비우면 .env 계좌)
            ovrs_excg_cd: [필수] 해외거래소코드
            ovrs_ord_unpr: [필수] 해외주문단가
            item_cd: [필수] 종목코드
        """
        return self._call('overseas_stock.inquire_psamount', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'OVRS_EXCG_CD': ovrs_excg_cd,
            'OVRS_ORD_UNPR': ovrs_ord_unpr,
            'ITEM_CD': item_cd,
        })

    def order(self, ovrs_excg_cd: str, pdno: str, ord_qty: str, ovrs_ord_unpr: str, ord_dv: str, ctac_tlno: str, mgco_aptm_odno: str, ord_svr_dvsn_cd: str, ord_dvsn: str, cano: str = '', acnt_prdt_cd: str = '') -> dict:
        """해외주식 주문

        [해외주식] 주문/계좌

        POST `/uapi/overseas-stock/v1/trading/order`
        TR: TTTS0202U / TTTS0304U / TTTS0305U / TTTS0307U / TTTS0308U / TTTS0310U / TTTS0311U / TTTS1001U / TTTS1002U / TTTS1005U / TTTT1002U / TTTT1006U
        샘플: korea/examples_llm/overseas_stock/order

        Args:
            cano: 종합계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (비우면 .env 계좌)
            ovrs_excg_cd: [필수] 해외거래소코드
            pdno: [필수] 상품번호
            ord_qty: [필수] 주문수량
            ovrs_ord_unpr: [필수] 해외주문단가
            ord_dv: [필수] 주문구분 (buy: 매수, sell: 매도)
            ctac_tlno: [필수] 연락전화번호
            mgco_aptm_odno: [필수] 운용사지정주문번호
            ord_svr_dvsn_cd: [필수] 주문서버구분코드
            ord_dvsn: [필수] 주문구분
        """
        return self._call('overseas_stock.order', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'OVRS_EXCG_CD': ovrs_excg_cd,
            'PDNO': pdno,
            'ORD_QTY': ord_qty,
            'OVRS_ORD_UNPR': ovrs_ord_unpr,
            'CTAC_TLNO': ctac_tlno,
            'MGCO_APTM_ODNO': mgco_aptm_odno,
            'ORD_SVR_DVSN_CD': ord_svr_dvsn_cd,
            'ORD_DVSN': ord_dvsn,
        }, {'ord_dv': ord_dv})

    def order_resv(self, ord_dv: str, pdno: str, ovrs_excg_cd: str, ft_ord_qty: str, ft_ord_unpr3: str, cano: str = '', acnt_prdt_cd: str = '') -> dict:
        """해외주식 예약주문접수

        미국거래소 운영시간 외 미국주식을 예약 매매하기 위한 API입니다.

        POST `/uapi/overseas-stock/v1/trading/order-resv`
        TR: TTTS3013U / TTTT3014U / TTTT3016U / VTTS3013U / VTTT3014U / VTTT3016U
        샘플: korea/examples_llm/overseas_stock/order_resv

        Args:
            ord_dv: [필수] 매도매수구분 (ex. usBuy:미국매수, usSell:미국매도, asia:아시아)
            cano: 종합계좌번호 (ex. 12345678) (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (ex. 01) (비우면 .env 계좌)
            pdno: [필수] 상품번호
            ovrs_excg_cd: [필수] 해외거래소코드 (ex. NASD:나스닥, NYSE:뉴욕, AMEX:아멕스, SEHK:홍콩, SHAA:상해, SZAA:심천, TKSE:일본, HASE:하노이, VNSE:호치민)
            ft_ord_qty: [필수] FT주문수량
            ft_ord_unpr3: [필수] FT주문단가3
        """
        return self._call('overseas_stock.order_resv', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'PDNO': pdno,
            'OVRS_EXCG_CD': ovrs_excg_cd,
            'FT_ORD_QTY': ft_ord_qty,
            'FT_ORD_UNPR3': ft_ord_unpr3,
        }, {'ord_dv': ord_dv})

    def order_resv_ccnl(self, nat_dv: str, rsvn_ord_rcit_dt: str, ovrs_rsvn_odno: str, cano: str = '', acnt_prdt_cd: str = '') -> dict:
        """해외주식 예약주문접수취소

        접수된 미국주식 예약주문을 취소하기 위한 API입니다.

        POST `/uapi/overseas-stock/v1/trading/order-resv-ccnl`
        TR: TTTT3017U / VTTT3017U
        샘플: korea/examples_llm/overseas_stock/order_resv_ccnl

        Args:
            nat_dv: [필수] 국가구분 (ex. us:미국)
            cano: 종합계좌번호 (ex. 12345678) (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (ex. 01) (비우면 .env 계좌)
            rsvn_ord_rcit_dt: [필수] 해외주문접수일자
            ovrs_rsvn_odno: [필수] 해외예약주문번호 (ex. 해외주식_예약주문접수 API Output ODNO(주문번호) 참고)
        """
        return self._call('overseas_stock.order_resv_ccnl', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'RSVN_ORD_RCIT_DT': rsvn_ord_rcit_dt,
            'OVRS_RSVN_ODNO': ovrs_rsvn_odno,
        }, {'nat_dv': nat_dv})

    def order_resv_list(self, nat_dv: str, inqr_strt_dt: str, inqr_end_dt: str, inqr_dvsn_cd: str, ovrs_excg_cd: str, cano: str = '', acnt_prdt_cd: str = '', prdt_type_cd: str = '', FK200: str = '', NK200: str = '') -> dict:
        """해외주식 예약주문조회

        해외주식 예약주문 조회 API입니다.

        GET `/uapi/overseas-stock/v1/trading/order-resv-list`
        TR: TTTS3014R / TTTT3039R
        샘플: korea/examples_llm/overseas_stock/order_resv_list

        Args:
            nat_dv: [필수] 국가구분코드
            cano: 종합계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (비우면 .env 계좌)
            inqr_strt_dt: [필수] 조회시작일자
            inqr_end_dt: [필수] 조회종료일자
            inqr_dvsn_cd: [필수] 조회구분코드
            ovrs_excg_cd: [필수] 해외거래소코드
            prdt_type_cd: 상품유형코드
            FK200:
            NK200:
        """
        return self._call('overseas_stock.order_resv_list', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'INQR_STRT_DT': inqr_strt_dt,
            'INQR_END_DT': inqr_end_dt,
            'INQR_DVSN_CD': inqr_dvsn_cd,
            'OVRS_EXCG_CD': ovrs_excg_cd,
            'PRDT_TYPE_CD': prdt_type_cd,
            'CTX_AREA_FK200': FK200,
            'CTX_AREA_NK200': NK200,
        }, {'nat_dv': nat_dv})

    def order_rvsecncl(self, ovrs_excg_cd: str, pdno: str, orgn_odno: str, rvse_cncl_dvsn_cd: str, ord_qty: str, ovrs_ord_unpr: str, mgco_aptm_odno: str, ord_svr_dvsn_cd: str, cano: str = '', acnt_prdt_cd: str = '') -> dict:
        """해외주식 정정취소주문

        [해외주식] 주문/계좌

        POST `/uapi/overseas-stock/v1/trading/order-rvsecncl`
        TR: TTTT1004U / VTTT1004U
        샘플: korea/examples_llm/overseas_stock/order_rvsecncl

        Args:
            cano: 종합계좌번호 (비우면 .env 계좌)
            acnt_prdt_cd: 계좌상품코드 (비우면 .env 계좌)
            ovrs_excg_cd: [필수] 해외거래소코드
            pdno: [필수] 상품번호
            orgn_odno: [필수] 원주문번호
            rvse_cncl_dvsn_cd: [필수] 정정취소구분코드
            ord_qty: [필수] 주문수량
            ovrs_ord_unpr: [필수] 해외주문단가
            mgco_aptm_odno: [필수] 운용사지정주문번호
            ord_svr_dvsn_cd: [필수] 주문서버구분코드
        """
        return self._call('overseas_stock.order_rvsecncl', {
            'CANO': cano,
            'ACNT_PRDT_CD': acnt_prdt_cd,
            'OVRS_EXCG_CD': ovrs_excg_cd,
            'PDNO': pdno,
            'ORGN_ODNO': orgn_odno,
            'RVSE_CNCL_DVSN_CD': rvse_cncl_dvsn_cd,
            'ORD_QTY': ord_qty,
            'OVRS_ORD_UNPR': ovrs_ord_unpr,
            'MGCO_APTM_ODNO': mgco_aptm_odno,
            'ORD_SVR_DVSN_CD': ord_svr_dvsn_cd,
        })
