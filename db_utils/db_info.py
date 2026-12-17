KOSPI_TABLE = "tb_kospi_stock_info"
KOSDAQ_TABLE = "tb_kosdaq_stock_info"
FUTURES_TABLE = "tb_futures_info"
COLLECT_TABLE = "tb_collect_stock_list"
MARKET_TABLE = "tb_stock_info"

DAILY_STOCK_TABLE = "daily_stock_indicator"
DAILY_STOCK_PRICE_TABLE = "daily_stock_prices"

SELECT_MARKET_NAME : str = f"""
    SELECT market FROM {MARKET_TABLE}
"""

SELECT_KOSPI_SHORT_CODE : str = f"""
    SELECT short_code FROM {KOSPI_TABLE}
"""
SELECT_KOSDAQ_SHORT_CODE : str = f"""
    SELECT short_code FROM {KOSDAQ_TABLE}
"""

SELECT_KOSPI_BY_SHORT_CODE : str = f"""
    SELECT short_code FROM {KOSPI_TABLE} WHERE short_code = :short_code
"""

SELECT_KOSDAQ_BY_SHORT_CODE : str = f"""
    SELECT short_code FROM {KOSDAQ_TABLE} WHERE short_code = :short_code
"""

INSERT_KOSPI_STOCK_INFO : str = f"""
    INSERT INTO {KOSPI_TABLE} (
        short_code, standard_code, korean_name, security_group_code, market_cap_scale,
        index_sector_large_category, index_sector_medium_category, index_sector_small_category,
        venture_status, low_liquidity, krx_stock, etp_type_code, krx100_status,
        krx_automobiles, krx_semiconductors, krx_bio, krx_banks, spac_status,
        krx_energy_chemicals, krx_steel, short_term_overheating_code, krx_media_telecom,
        krx_construction, cautionary_stock, krx_securities, krx_shipbuilding,
        krx_sector_insurance, krx_sector_transportation, market_index_status, reference_price,
        trading_unit, after_hours_trading_unit, trading_halt, delisting_trade,
        administered_stock, market_warning_code, warning_notice, unfaithful_disclosure,
        backdoor_listing, lockup_code, par_value_change_code, capital_increase_code,
        margin_ratio, credit_available, credit_period, previous_day_volume,
        par_value, listing_date, listed_shares_thousands, capital_stock,
        fiscal_year_end_month, ipo_price, preferred_stock_code, short_selling_overheating,
        abnormal_surge, krx300_status, kospi200_status, kospi100_status, kospi50_status,
        revenue, operating_income, ordinary_income, net_income, roe, base_year_month,
        market_cap, group_company_code, company_credit_limit_exceeded,
        collateral_loan_available, stock_loan_available
    ) VALUES (
        :short_code, :standard_code, :korean_name, :security_group_code, :market_cap_scale,
        :index_sector_large_category, :index_sector_medium_category, :index_sector_small_category,
        :venture_status, :low_liquidity, :krx_stock, :etp_type_code, :krx100_status,
        :krx_automobiles, :krx_semiconductors, :krx_bio, :krx_banks, :spac_status,
        :krx_energy_chemicals, :krx_steel, :short_term_overheating_code, :krx_media_telecom,
        :krx_construction, :cautionary_stock, :krx_securities, :krx_shipbuilding,
        :krx_sector_insurance, :krx_sector_transportation, :market_index_status, :reference_price,
        :trading_unit, :after_hours_trading_unit, :trading_halt, :delisting_trade,
        :administered_stock, :market_warning_code, :warning_notice, :unfaithful_disclosure,
        :backdoor_listing, :lockup_code, :par_value_change_code, :capital_increase_code,
        :margin_ratio, :credit_available, :credit_period, :previous_day_volume,
        :par_value, :listing_date, :listed_shares_thousands, :capital_stock,
        :fiscal_year_end_month, :ipo_price, :preferred_stock_code, :short_selling_overheating,
        :abnormal_surge, :krx300_status, :kospi200_status, :kospi100_status, :kospi50_status,
        :revenue, :operating_income, :ordinary_income, :net_income, :roe, :base_year_month,
        :market_cap, :group_company_code, :company_credit_limit_exceeded,
        :collateral_loan_available, :stock_loan_available
    )
"""

INSERT_KOSDAQ_STOCK_INFO : str = f"""
    INSERT INTO {KOSDAQ_TABLE} (
        short_code, standard_code, korean_name, security_group_code, market_cap_scale,
        index_sector_large_category, index_sector_medium_category, index_sector_small_category,
        venture_status, low_liquidity, krx_stock, etp_type_code, krx100_status,
        krx_automobiles, krx_semiconductors, krx_bio, krx_banks, spac_status,
        krx_energy_chemicals, krx_steel, short_term_overheating_code, krx_media_telecom,
        krx_construction, cautionary_stock, krx_securities, krx_shipbuilding,
        krx_sector_insurance, krx_sector_transportation, kosdaq150_status, reference_price,
        trading_unit, after_hours_trading_unit, trading_halt, delisting_trade,
        administered_stock, market_warning_code, warning_notice, unfaithful_disclosure,
        backdoor_listing, lockup_code, par_value_change_code, capital_increase_code,
        margin_ratio, credit_available, credit_period, previous_day_volume,
        par_value, listing_date, listed_shares_thousands, capital_stock,
        fiscal_year_end_month, ipo_price, preferred_stock_code, short_selling_overheating,
        krx300_status, revenue, operating_income, ordinary_income, net_income, roe,
        base_year_month, market_cap, group_company_code, company_credit_limit_exceeded,
        collateral_loan_available, stock_loan_available
    ) VALUES (
        :short_code, :standard_code, :korean_name, :security_group_code, :market_cap_scale,
        :index_sector_large_category, :index_sector_medium_category, :index_sector_small_category,
        :venture_status, :low_liquidity, :krx_stock, :etp_type_code, :krx100_status,
        :krx_automobiles, :krx_semiconductors, :krx_bio, :krx_banks, :spac_status,
        :krx_energy_chemicals, :krx_steel, :short_term_overheating_code, :krx_media_telecom,
        :krx_construction, :cautionary_stock, :krx_securities, :krx_shipbuilding,
        :krx_sector_insurance, :krx_sector_transportation, :kosdaq150_status, :reference_price,
        :trading_unit, :after_hours_trading_unit, :trading_halt, :delisting_trade,
        :administered_stock, :market_warning_code, :warning_notice, :unfaithful_disclosure,
        :backdoor_listing, :lockup_code, :par_value_change_code, :capital_increase_code,
        :margin_ratio, :credit_available, :credit_period, :previous_day_volume,
        :par_value, :listing_date, :listed_shares_thousands, :capital_stock,
        :fiscal_year_end_month, :ipo_price, :preferred_stock_code, :short_selling_overheating,
        :krx300_status, :revenue, :operating_income, :ordinary_income, :net_income, :roe,
        :base_year_month, :market_cap, :group_company_code, :company_credit_limit_exceeded,
        :collateral_loan_available, :stock_loan_available
    )
"""
DAILY_COLLECTION_STOCKS_TABLE = "tb_daily_collection_stocks"

DELETE_DAILY_COLLECTION_STOCKS: str = f"""
    DELETE FROM {DAILY_COLLECTION_STOCKS_TABLE} WHERE stock_types = :stock_types
"""

INSERT_DAILY_COLLECTION_STOCKS: str = f"""
    INSERT INTO {DAILY_COLLECTION_STOCKS_TABLE} (short_code, korean_name, stock_types, is_collected_yn, created_at)
    VALUES (:short_code, :korean_name, :stock_types, 'N', :created_at)
"""

SELECT_UNCOLLECTED_STOCKS: str = f"""
    SELECT idx, short_code, korean_name, stock_types
    FROM {DAILY_COLLECTION_STOCKS_TABLE}
    WHERE DATE(created_at) = :target_date AND is_collected_yn = 'N'
"""
# ⚠ `CURDATE()` 를 쓰면 안 된다. **DB 서버는 UTC, 앱은 KST** 라 9시간이 어긋난다.
# download 단계는 앱 시각(KST)으로 created_at 을 적는데 CURDATE() 는 UTC 날짜라,
# KST 자정~오전 9시 사이에는 이 조건이 **한 건도 못 고른다.** 그런데 배치는
# "daily OK" 를 남긴다 — 조용한 거짓말이다(2026-09-13 00:10 에 실제로 겪었다).
# 평일 16:10 cron 은 두 날짜가 같아서 그동안 안 드러났을 뿐이다.
# → 날짜는 **앱에서 넘긴다.**

UPDATE_COLLECTED_STOCK: str = f"""
    UPDATE {DAILY_COLLECTION_STOCKS_TABLE} SET is_collected_yn = 'Y' WHERE idx = :idx
"""

SELECT_COLLECT_SHORT_CODE : str = f"""
    SELECT short_code FROM {COLLECT_TABLE}
"""

SELECT_FUTURES_BY_ITEM_CODE : str = f"""
    SELECT item_code FROM {FUTURES_TABLE} WHERE item_code = :item_code
"""

INSERT_FUTURES_INFO : str = f"""
    INSERT INTO {FUTURES_TABLE} (
        item_code, auto_order_yn, twap_order_yn, economic_index_order_yn,
        korean_name, exchange_code, item_type_code, item_type,
        display_decimal, calc_decimal, tick_size, tick_value,
        contract_size, price_notation, conversion_multiplier,
        most_traded_yn, nearest_month_yn, spread_yn, spread_leg1_yn, sub_exchange_code
    ) VALUES (
        :item_code, :auto_order_yn, :twap_order_yn, :economic_index_order_yn,
        :korean_name, :exchange_code, :item_type_code, :item_type,
        :display_decimal, :calc_decimal, :tick_size, :tick_value,
        :contract_size, :price_notation, :conversion_multiplier,
        :most_traded_yn, :nearest_month_yn, :spread_yn, :spread_leg1_yn, :sub_exchange_code
    )
"""

UPSERT_FUTURES_INFO: str = f"""
    INSERT INTO {FUTURES_TABLE} (
        item_code, auto_order_yn, twap_order_yn, economic_index_order_yn,
        korean_name, exchange_code, item_type_code, item_type,
        display_decimal, calc_decimal, tick_size, tick_value,
        contract_size, price_notation, conversion_multiplier,
        most_traded_yn, nearest_month_yn, spread_yn, spread_leg1_yn, sub_exchange_code
    ) VALUES (
        :item_code, :auto_order_yn, :twap_order_yn, :economic_index_order_yn,
        :korean_name, :exchange_code, :item_type_code, :item_type,
        :display_decimal, :calc_decimal, :tick_size, :tick_value,
        :contract_size, :price_notation, :conversion_multiplier,
        :most_traded_yn, :nearest_month_yn, :spread_yn, :spread_leg1_yn, :sub_exchange_code
    )
    ON DUPLICATE KEY UPDATE
        auto_order_yn           = VALUES(auto_order_yn),
        twap_order_yn           = VALUES(twap_order_yn),
        economic_index_order_yn = VALUES(economic_index_order_yn),
        korean_name             = VALUES(korean_name),
        exchange_code           = VALUES(exchange_code),
        item_type_code          = VALUES(item_type_code),
        item_type               = VALUES(item_type),
        display_decimal         = VALUES(display_decimal),
        calc_decimal            = VALUES(calc_decimal),
        tick_size               = VALUES(tick_size),
        tick_value              = VALUES(tick_value),
        contract_size           = VALUES(contract_size),
        price_notation          = VALUES(price_notation),
        conversion_multiplier   = VALUES(conversion_multiplier),
        most_traded_yn          = VALUES(most_traded_yn),
        nearest_month_yn        = VALUES(nearest_month_yn),
        spread_yn               = VALUES(spread_yn),
        spread_leg1_yn          = VALUES(spread_leg1_yn),
        sub_exchange_code       = VALUES(sub_exchange_code)
"""

CREATE_OVERSEAS_FUTURES_TABLE : str = f"""
    CREATE TABLE IF NOT EXISTS {FUTURES_TABLE} (
        idx         BIGINT NOT NULL AUTO_INCREMENT COMMENT '순번',
        item_code   VARCHAR(32) NOT NULL COMMENT '종목코드',
        auto_order_yn           CHAR(1) COMMENT '서버자동주문 가능 여부',
        twap_order_yn           CHAR(1) COMMENT '서버자동주문 TWAP 가능 여부',
        economic_index_order_yn CHAR(1) COMMENT '서버자동 경제지표 주문 가능 여부',
        korean_name VARCHAR(25) COMMENT '종목한글명',
        exchange_code       VARCHAR(10) COMMENT '거래소코드',
        item_type_code      VARCHAR(10) COMMENT '품목코드',
        item_type           VARCHAR(3)  COMMENT '품목종류',
        display_decimal     VARCHAR(5)  COMMENT '출력 소수점',
        calc_decimal        VARCHAR(5)  COMMENT '계산 소수점',
        tick_size           VARCHAR(14) COMMENT '틱사이즈',
        tick_value          VARCHAR(14) COMMENT '틱가치',
        contract_size       VARCHAR(10) COMMENT '계약크기',
        price_notation      VARCHAR(4)  COMMENT '가격표시진법',
        conversion_multiplier VARCHAR(10) COMMENT '환산승수',
        most_traded_yn      CHAR(1) COMMENT '최다월물여부 (1:최다월물)',
        nearest_month_yn    CHAR(1) COMMENT '최근월물여부 (1:최근월물)',
        spread_yn           CHAR(1) COMMENT '스프레드여부',
        spread_leg1_yn      CHAR(1) COMMENT '스프레드기준종목 LEG1 여부',
        sub_exchange_code   VARCHAR(3)  COMMENT '서브 거래소 코드',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '생성시간',
        PRIMARY KEY (idx),
        UNIQUE KEY uk_item_code (item_code)
    ) COMMENT='해외선물옵션 종목코드 마스터';
"""

SELECT_LAST_COLLECT_SHORT_CODE : str = f"""
    SELECT short_code, max(stck_bsop_date) AS 'stck_bsop_date'
    FROM {DAILY_STOCK_PRICE_TABLE}
    WHERE short_code = :short_code
    GROUP BY short_code;
"""

CREATE_DAILY_STOCK: str = f"""
    CREATE TABLE IF NOT EXISTS {DAILY_STOCK_TABLE} (
        idx BIGINT NOT NULL AUTO_INCREMENT COMMENT '순번 (기본 키)',
        short_code VARCHAR(10) NOT NULL UNIQUE COMMENT '종목코드 (10자리)',
        prdy_vrss INT COMMENT '전일 대비 (절대값)',
        prdy_vrss_sign CHAR(1) COMMENT '전일 대비 부호',
        prdy_ctrt DECIMAL(6, 2) COMMENT '전일 대비율 (%)',
        stck_prdy_clpr INT COMMENT '전일 종가/기준가',
        acml_vol BIGINT COMMENT '누적 거래량',
        acml_tr_pbmn BIGINT COMMENT '누적 거래대금',
        hts_kor_isnm VARCHAR(100) COMMENT '종목명',
        stck_prpr INT COMMENT '현재가',
        stck_shrn_iscd VARCHAR(10) COMMENT '종목 약식 코드',
        prdy_vol BIGINT COMMENT '전일 거래량',
        stck_mxpr INT COMMENT '상한가',
        stck_llam INT COMMENT '하한가',
        stck_oprc INT COMMENT '시가',
        stck_hgpr INT COMMENT '고가',
        stck_lwpr INT COMMENT '저가',
        stck_prdy_oprc INT COMMENT '전일 시가',
        stck_prdy_hgpr INT COMMENT '전일 고가',
        stck_prdy_lwpr INT COMMENT '전일 저가',
        askp INT COMMENT '매도호가',
        bidp INT COMMENT '매수호가',
        prdy_vrss_vol INT COMMENT '전일 대비 거래량 등락',
        vol_tnrt DECIMAL(6, 2) COMMENT '거래 회전율',
        stck_fcam INT COMMENT '액면가',
        lstn_stcn BIGINT COMMENT '상장 주식 수',
        cpfn BIGINT COMMENT '자본금',
        hts_avls BIGINT COMMENT '시가총액 (억)',
        per DECIMAL(6, 2) COMMENT 'PER',
        eps DECIMAL(10, 2) COMMENT 'EPS',
        pbr DECIMAL(5, 2) COMMENT 'PBR',
        itewhol_loan_rmnd_ratem DECIMAL(5, 2) COMMENT '신용융자 잔고 비율',
        created_at datetime COMMENT '생성시간',
        PRIMARY KEY (idx),
        UNIQUE KEY uk_short_code (short_code)
    );
"""

UPSERT_DAILY_STOCK: str = f"""
    INSERT INTO {DAILY_STOCK_TABLE} (
        short_code, prdy_vrss, prdy_vrss_sign, prdy_ctrt, stck_prdy_clpr,
        acml_vol, acml_tr_pbmn, hts_kor_isnm, stck_prpr, stck_shrn_iscd,
        prdy_vol, stck_mxpr, stck_llam, stck_oprc, stck_hgpr, stck_lwpr,
        stck_prdy_oprc, stck_prdy_hgpr, stck_prdy_lwpr, askp, bidp,
        prdy_vrss_vol, vol_tnrt, stck_fcam, lstn_stcn, cpfn, hts_avls,
        per, eps, pbr, itewhol_loan_rmnd_ratem, created_at
    )
    VALUES (
        :short_code, :prdy_vrss, :prdy_vrss_sign, :prdy_ctrt, :stck_prdy_clpr,
        :acml_vol, :acml_tr_pbmn, :hts_kor_isnm, :stck_prpr, :stck_shrn_iscd,
        :prdy_vol, :stck_mxpr, :stck_llam, :stck_oprc, :stck_hgpr, :stck_lwpr,
        :stck_prdy_oprc, :stck_prdy_hgpr, :stck_prdy_lwpr, :askp, :bidp,
        :prdy_vrss_vol, :vol_tnrt, :stck_fcam, :lstn_stcn, :cpfn, :hts_avls,
        :per, :eps, :pbr, :itewhol_loan_rmnd_ratem, :created_at
    )
    ON DUPLICATE KEY UPDATE
        prdy_vrss = VALUES(prdy_vrss),
        prdy_vrss_sign = VALUES(prdy_vrss_sign),
        prdy_ctrt = VALUES(prdy_ctrt),
        stck_prdy_clpr = VALUES(stck_prdy_clpr),
        acml_vol = VALUES(acml_vol),
        acml_tr_pbmn = VALUES(acml_tr_pbmn),
        hts_kor_isnm = VALUES(hts_kor_isnm),
        stck_prpr = VALUES(stck_prpr),
        stck_shrn_iscd = VALUES(stck_shrn_iscd),
        prdy_vol = VALUES(prdy_vol),
        stck_mxpr = VALUES(stck_mxpr),
        stck_llam = VALUES(stck_llam),
        stck_oprc = VALUES(stck_oprc),
        stck_hgpr = VALUES(stck_hgpr),
        stck_lwpr = VALUES(stck_lwpr),
        stck_prdy_oprc = VALUES(stck_prdy_oprc),
        stck_prdy_hgpr = VALUES(stck_prdy_hgpr),
        stck_prdy_lwpr = VALUES(stck_prdy_lwpr),
        askp = VALUES(askp),
        bidp = VALUES(bidp),
        prdy_vrss_vol = VALUES(prdy_vrss_vol),
        vol_tnrt = VALUES(vol_tnrt),
        stck_fcam = VALUES(stck_fcam),
        lstn_stcn = VALUES(lstn_stcn),
        cpfn = VALUES(cpfn),
        hts_avls = VALUES(hts_avls),
        per = VALUES(per),
        eps = VALUES(eps),
        pbr = VALUES(pbr),
        itewhol_loan_rmnd_ratem = VALUES(itewhol_loan_rmnd_ratem)
"""

CREATE_DAILY_STOCK_PRICES: str = f"""
CREATE TABLE IF NOT EXISTS {DAILY_STOCK_PRICE_TABLE} (
    idx BIGINT NOT NULL AUTO_INCREMENT COMMENT '순번 (기본 키)',
    short_code VARCHAR(10) NOT NULL COMMENT '종목코드 (10자리)',
    stck_bsop_date DATE NOT NULL COMMENT '주식 영업 일자 (YYYYMMDD)',
    stck_clpr INT COMMENT '종가',
    stck_oprc INT COMMENT '시가',
    stck_hgpr INT COMMENT '고가',
    stck_lwpr INT COMMENT '저가',
    acml_vol BIGINT COMMENT '누적 거래량',
    acml_tr_pbmn BIGINT COMMENT '누적 거래 대금',
    flng_cls_code CHAR(2) COMMENT '변동성 완화 장치(VI) 발동 구분 코드',
    prtt_rate DECIMAL(6, 2) COMMENT '현재가 대비 등락률 (%)', 
    mod_yn CHAR(1) COMMENT '수정 여부 (Y/N)',
    prdy_vrss_sign CHAR(1) COMMENT '전일 대비 부호',
    prdy_vrss INT COMMENT '전일 대비 (절대값)',
    revl_issu_reas VARCHAR(255) COMMENT '정정발표 사유',
    created_at datetime COMMENT '생성시간',
    PRIMARY KEY (idx),
    UNIQUE KEY uk_stock_date (short_code, stck_bsop_date) 
);
"""

UPSERT_DAILY_STOCK_PRICES: str = f"""
    INSERT INTO {DAILY_STOCK_PRICE_TABLE} (
        short_code, stck_bsop_date, stck_clpr, stck_oprc, stck_hgpr, stck_lwpr,
        acml_vol, acml_tr_pbmn, flng_cls_code, prtt_rate, mod_yn,
        prdy_vrss_sign, prdy_vrss, revl_issu_reas, created_at
    )
    VALUES (
        :short_code, :stck_bsop_date, :stck_clpr, :stck_oprc, :stck_hgpr, :stck_lwpr,
        :acml_vol, :acml_tr_pbmn, :flng_cls_code, :prtt_rate, :mod_yn,
        :prdy_vrss_sign, :prdy_vrss, :revl_issu_reas, :created_at
    )
    ON DUPLICATE KEY UPDATE
        stck_clpr      = VALUES(stck_clpr),
        stck_oprc      = VALUES(stck_oprc),
        stck_hgpr      = VALUES(stck_hgpr),
        stck_lwpr      = VALUES(stck_lwpr),
        acml_vol       = VALUES(acml_vol),
        acml_tr_pbmn   = VALUES(acml_tr_pbmn),
        flng_cls_code  = VALUES(flng_cls_code),
        prtt_rate      = VALUES(prtt_rate),
        mod_yn         = VALUES(mod_yn),
        prdy_vrss_sign = VALUES(prdy_vrss_sign),
        prdy_vrss      = VALUES(prdy_vrss),
        revl_issu_reas = VALUES(revl_issu_reas)
"""
# ⚠ UPDATE 절에 `= :파라미터` 를 쓰면 **여러 행을 한 번에 넣을 때 깨진다.**
# SQLAlchemy 2.x 는 executemany 를 다중행 VALUES 로 재작성하면서 바인드 이름을
# stck_clpr__0, __1 … 로 바꾸는데, UPDATE 절은 옛 이름 :stck_clpr 를 그대로 참조해
# MySQL 이 1064 문법 오류를 낸다. **한 행일 때만 통과**한다 — 그래서 output1(1행)은
# 저장되고 output2(수십 행)만 조용히 실패했다. 2026-03-30 ~ 2026-09-12, 다섯 달 반 동안
# 일봉이 한 행도 안 쌓였는데 배치는 매일 "성공" 을 보고했다.
# → 이 파일의 다른 UPSERT 9개처럼 **VALUES(칼럼)** 를 쓸 것. 새 행의 값을 그대로
#   가져오므로 의미도 더 정확하다.

SELECT_STOCK_DAILY_PRICE = f"""
        SELECT
            stck_bsop_date as date,
            stck_oprc as open,
            stck_hgpr as high,
            stck_lwpr as low,
            stck_clpr as close,
            acml_vol as volume,
            acml_tr_pbmn as value
        FROM {DAILY_STOCK_PRICE_TABLE}
        WHERE short_code = %s
        ORDER BY stck_bsop_date ASC
"""

# ── 기술적 지표 테이블 ──
TECHNICAL_INDICATORS_TABLE = "tb_technical_indicators"

CREATE_TECHNICAL_INDICATORS: str = f"""
    CREATE TABLE IF NOT EXISTS {TECHNICAL_INDICATORS_TABLE} (
        idx BIGINT NOT NULL AUTO_INCREMENT,
        short_code VARCHAR(10) NOT NULL COMMENT '종목코드',
        stck_bsop_date DATE NOT NULL COMMENT '영업일자',
        sma_5 DECIMAL(12,2) NULL COMMENT '5일 단순이동평균',
        sma_10 DECIMAL(12,2) NULL COMMENT '10일 단순이동평균',
        sma_20 DECIMAL(12,2) NULL COMMENT '20일 단순이동평균',
        sma_60 DECIMAL(12,2) NULL COMMENT '60일 단순이동평균',
        sma_120 DECIMAL(12,2) NULL COMMENT '120일 단순이동평균',
        sma_224 DECIMAL(12,2) NULL COMMENT '224일 단순이동평균',
        ma224_breakout TINYINT(1) DEFAULT 0 COMMENT '224일선 신선한 돌파 (당일 위 + 최근5일 아래)',
        ma224_breakout_pct DECIMAL(12,3) NULL COMMENT '224일선 돌파 폭 (%) — 224일선 대비 1000% 넘는 종목이 있어 (6,3) 으로는 1264 오버플로가 난다',
        ma224_slope DECIMAL(6,4) NULL COMMENT '224일선 기울기 5일 변화율 (%)',
        ema_12 DECIMAL(12,2) NULL COMMENT '12일 지수이동평균',
        ema_26 DECIMAL(12,2) NULL COMMENT '26일 지수이동평균',
        rsi_14 DECIMAL(5,2) NULL COMMENT '14일 RSI (0~100)',
        rsi_signal VARCHAR(10) NULL COMMENT 'RSI 신호 (OVERBOUGHT/OVERSOLD/NEUTRAL)',
        bb_upper_20 DECIMAL(12,2) NULL COMMENT '볼린저 상단 (20일, 2σ)',
        bb_middle_20 DECIMAL(12,2) NULL COMMENT '볼린저 중간 (20일)',
        bb_lower_20 DECIMAL(12,2) NULL COMMENT '볼린저 하단 (20일, 2σ)',
        bb_width DECIMAL(12,2) NULL COMMENT '볼린저 밴드 폭',
        bb_position DECIMAL(5,2) NULL COMMENT '볼린저 밴드 내 위치 (%)',
        macd_line DECIMAL(12,4) NULL COMMENT 'MACD 선',
        macd_signal DECIMAL(12,4) NULL COMMENT 'Signal 선 (MACD 9일 EMA)',
        macd_histogram DECIMAL(12,4) NULL COMMENT 'MACD 히스토그램',
        macd_cross VARCHAR(10) NULL COMMENT 'MACD 교차 (GOLDEN/DEATH/NONE)',
        stoch_k DECIMAL(5,2) NULL COMMENT 'Stochastic %K',
        stoch_d DECIMAL(5,2) NULL COMMENT 'Stochastic %D (3일 이동평균)',
        stoch_signal VARCHAR(10) NULL COMMENT '스토캐스틱 신호',
        volume_ma_5 BIGINT NULL COMMENT '5일 거래량 평균',
        volume_ma_20 BIGINT NULL COMMENT '20일 거래량 평균',
        volume_ratio DECIMAL(10,2) NULL COMMENT '당일거래량/평균거래량 비율',
        adx_14 DECIMAL(5,2) NULL COMMENT 'ADX (추세 강도)',
        cci_20 DECIMAL(8,2) NULL COMMENT 'CCI (변동성 지표)',
        -- 일목균형표
        ichimoku_tenkan DECIMAL(12,2) NULL COMMENT '전환선 (9일)',
        ichimoku_kijun DECIMAL(12,2) NULL COMMENT '기준선 (26일)',
        ichimoku_senkou_a DECIMAL(12,2) NULL COMMENT '선행스팬A',
        ichimoku_senkou_b DECIMAL(12,2) NULL COMMENT '선행스팬B',
        ichimoku_chikou DECIMAL(12,2) NULL COMMENT '후행스팬',
        cloud_top DECIMAL(12,2) NULL COMMENT '구름대 상단',
        cloud_bottom DECIMAL(12,2) NULL COMMENT '구름대 하단',
        ichimoku_tk_cross VARCHAR(10) NULL COMMENT '전환선/기준선 교차 (GOLDEN/DEATH)',
        price_vs_cloud VARCHAR(10) NULL COMMENT '가격 vs 구름대 (ABOVE/BELOW/IN_CLOUD)',
        cloud_color VARCHAR(10) NULL COMMENT '구름대 색상 (GREEN/RED)',
        cloud_thickness DECIMAL(10,2) NULL COMMENT '구름대 두께 (%)',
        -- 복합 패턴
        below_sma60_above_cloud TINYINT(1) DEFAULT 0 COMMENT '60일선 아래 + 구름대 위',
        below_sma20_above_cloud TINYINT(1) DEFAULT 0 COMMENT '20일선 아래 + 구름대 위',
        entering_cloud TINYINT(1) DEFAULT 0 COMMENT '구름대 진입',
        cloud_breakout_up TINYINT(1) DEFAULT 0 COMMENT '구름대 상향 돌파',
        cloud_breakout_down TINYINT(1) DEFAULT 0 COMMENT '구름대 하향 돌파',
        sangyaku_bullish TINYINT(1) DEFAULT 0 COMMENT '삼역호전 (강한 매수)',
        sangyaku_bearish TINYINT(1) DEFAULT 0 COMMENT '삼역역전 (강한 매도)',
        ma_aligned_above_cloud TINYINT(1) DEFAULT 0 COMMENT '이평선 정배열 + 구름대 위',
        ma_aligned_below_cloud TINYINT(1) DEFAULT 0 COMMENT '이평선 역배열 + 구름대 아래',
        sma60_breakout_near_cloud TINYINT(1) DEFAULT 0 COMMENT '60일선 돌파 + 구름대 근처',
        cloud_support_bounce TINYINT(1) DEFAULT 0 COMMENT '구름대 지지 반등',
        cloud_resistance_reject TINYINT(1) DEFAULT 0 COMMENT '구름대 저항 이탈',
        complex_pattern_score DECIMAL(5,2) NULL COMMENT '복합 패턴 점수',
        complex_signal VARCHAR(20) NULL COMMENT '복합 신호 (STRONG_BUY/BUY/SELL/STRONG_SELL)',
        calculated_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '계산시간',
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        PRIMARY KEY (idx),
        UNIQUE KEY uk_stock_date (short_code, stck_bsop_date),
        INDEX idx_date (stck_bsop_date),
        INDEX idx_rsi_signal (rsi_signal),
        INDEX idx_macd_cross (macd_cross),
        INDEX idx_price_vs_cloud (price_vs_cloud),
        INDEX idx_complex_signal (complex_signal),
        INDEX idx_below_sma60_above_cloud (below_sma60_above_cloud),
        INDEX idx_cloud_breakout (cloud_breakout_up, cloud_breakout_down),
        INDEX idx_ma224_breakout (ma224_breakout)
    ) COMMENT='기술적 지표 저장 테이블';
"""

UPSERT_TECHNICAL_INDICATORS: str = f"""
    INSERT INTO {TECHNICAL_INDICATORS_TABLE} (
        short_code, stck_bsop_date, sma_5, sma_10, sma_20, sma_60, sma_120,
        sma_224, ma224_breakout, ma224_breakout_pct, ma224_slope,
        ema_12, ema_26, rsi_14, rsi_signal, bb_upper_20, bb_middle_20, bb_lower_20,
        bb_width, bb_position, macd_line, macd_signal, macd_histogram, macd_cross,
        stoch_k, stoch_d, stoch_signal, volume_ma_5, volume_ma_20, volume_ratio,
        adx_14, cci_20,
        ichimoku_tenkan, ichimoku_kijun, ichimoku_senkou_a, ichimoku_senkou_b,
        ichimoku_chikou, cloud_top, cloud_bottom, ichimoku_tk_cross,
        price_vs_cloud, cloud_color, cloud_thickness,
        below_sma60_above_cloud, below_sma20_above_cloud, entering_cloud,
        cloud_breakout_up, cloud_breakout_down, sangyaku_bullish, sangyaku_bearish,
        ma_aligned_above_cloud, ma_aligned_below_cloud, sma60_breakout_near_cloud,
        cloud_support_bounce, cloud_resistance_reject,
        complex_pattern_score, complex_signal, calculated_at
    ) VALUES (
        :short_code, :stck_bsop_date, :sma_5, :sma_10, :sma_20, :sma_60, :sma_120,
        :sma_224, :ma224_breakout, :ma224_breakout_pct, :ma224_slope,
        :ema_12, :ema_26, :rsi_14, :rsi_signal, :bb_upper_20, :bb_middle_20, :bb_lower_20,
        :bb_width, :bb_position, :macd_line, :macd_signal, :macd_histogram, :macd_cross,
        :stoch_k, :stoch_d, :stoch_signal, :volume_ma_5, :volume_ma_20, :volume_ratio,
        :adx_14, :cci_20,
        :ichimoku_tenkan, :ichimoku_kijun, :ichimoku_senkou_a, :ichimoku_senkou_b,
        :ichimoku_chikou, :cloud_top, :cloud_bottom, :ichimoku_tk_cross,
        :price_vs_cloud, :cloud_color, :cloud_thickness,
        :below_sma60_above_cloud, :below_sma20_above_cloud, :entering_cloud,
        :cloud_breakout_up, :cloud_breakout_down, :sangyaku_bullish, :sangyaku_bearish,
        :ma_aligned_above_cloud, :ma_aligned_below_cloud, :sma60_breakout_near_cloud,
        :cloud_support_bounce, :cloud_resistance_reject,
        :complex_pattern_score, :complex_signal, :calculated_at
    )
    ON DUPLICATE KEY UPDATE
        sma_5 = VALUES(sma_5),
        sma_10 = VALUES(sma_10),
        sma_20 = VALUES(sma_20),
        sma_60 = VALUES(sma_60),
        sma_120 = VALUES(sma_120),
        sma_224 = VALUES(sma_224),
        ma224_breakout = VALUES(ma224_breakout),
        ma224_breakout_pct = VALUES(ma224_breakout_pct),
        ma224_slope = VALUES(ma224_slope),
        ema_12 = VALUES(ema_12),
        ema_26 = VALUES(ema_26),
        rsi_14 = VALUES(rsi_14),
        rsi_signal = VALUES(rsi_signal),
        bb_upper_20 = VALUES(bb_upper_20),
        bb_middle_20 = VALUES(bb_middle_20),
        bb_lower_20 = VALUES(bb_lower_20),
        bb_width = VALUES(bb_width),
        bb_position = VALUES(bb_position),
        macd_line = VALUES(macd_line),
        macd_signal = VALUES(macd_signal),
        macd_histogram = VALUES(macd_histogram),
        macd_cross = VALUES(macd_cross),
        stoch_k = VALUES(stoch_k),
        stoch_d = VALUES(stoch_d),
        stoch_signal = VALUES(stoch_signal),
        volume_ma_5 = VALUES(volume_ma_5),
        volume_ma_20 = VALUES(volume_ma_20),
        volume_ratio = VALUES(volume_ratio),
        adx_14 = VALUES(adx_14),
        cci_20 = VALUES(cci_20),
        ichimoku_tenkan = VALUES(ichimoku_tenkan),
        ichimoku_kijun = VALUES(ichimoku_kijun),
        ichimoku_senkou_a = VALUES(ichimoku_senkou_a),
        ichimoku_senkou_b = VALUES(ichimoku_senkou_b),
        ichimoku_chikou = VALUES(ichimoku_chikou),
        cloud_top = VALUES(cloud_top),
        cloud_bottom = VALUES(cloud_bottom),
        ichimoku_tk_cross = VALUES(ichimoku_tk_cross),
        price_vs_cloud = VALUES(price_vs_cloud),
        cloud_color = VALUES(cloud_color),
        cloud_thickness = VALUES(cloud_thickness),
        below_sma60_above_cloud = VALUES(below_sma60_above_cloud),
        below_sma20_above_cloud = VALUES(below_sma20_above_cloud),
        entering_cloud = VALUES(entering_cloud),
        cloud_breakout_up = VALUES(cloud_breakout_up),
        cloud_breakout_down = VALUES(cloud_breakout_down),
        sangyaku_bullish = VALUES(sangyaku_bullish),
        sangyaku_bearish = VALUES(sangyaku_bearish),
        ma_aligned_above_cloud = VALUES(ma_aligned_above_cloud),
        ma_aligned_below_cloud = VALUES(ma_aligned_below_cloud),
        sma60_breakout_near_cloud = VALUES(sma60_breakout_near_cloud),
        cloud_support_bounce = VALUES(cloud_support_bounce),
        cloud_resistance_reject = VALUES(cloud_resistance_reject),
        complex_pattern_score = VALUES(complex_pattern_score),
        complex_signal = VALUES(complex_signal),
        calculated_at = VALUES(calculated_at)
"""

SELECT_LAST_INDICATOR_DATE: str = f"""
    SELECT MAX(stck_bsop_date) as last_date
    FROM {TECHNICAL_INDICATORS_TABLE}
    WHERE short_code = :short_code
"""

# ── 캔들 패턴 테이블 ──
CANDLE_PATTERNS_TABLE = "tb_candle_patterns"

CREATE_CANDLE_PATTERNS: str = f"""
    CREATE TABLE IF NOT EXISTS {CANDLE_PATTERNS_TABLE} (
        idx BIGINT NOT NULL AUTO_INCREMENT,
        short_code VARCHAR(10) NOT NULL COMMENT '종목코드',
        stck_bsop_date DATE NOT NULL COMMENT '영업일자',
        candle_type VARCHAR(20) NULL COMMENT '캔들 타입 (BULLISH/BEARISH/DOJI)',
        body_size DECIMAL(5,2) NULL COMMENT '몸통 크기 (%)',
        upper_shadow DECIMAL(5,2) NULL COMMENT '윗꼬리 길이 (%)',
        lower_shadow DECIMAL(5,2) NULL COMMENT '아래꼬리 길이 (%)',
        is_doji TINYINT(1) DEFAULT 0 COMMENT '도지',
        is_hammer TINYINT(1) DEFAULT 0 COMMENT '해머 (상승 반전)',
        is_inverted_hammer TINYINT(1) DEFAULT 0 COMMENT '역망치 (상승 반전)',
        is_hanging_man TINYINT(1) DEFAULT 0 COMMENT '행잉맨 (하락 반전)',
        is_shooting_star TINYINT(1) DEFAULT 0 COMMENT '유성 (하락 반전)',
        is_marubozu_bullish TINYINT(1) DEFAULT 0 COMMENT '강세 대양봉',
        is_marubozu_bearish TINYINT(1) DEFAULT 0 COMMENT '약세 대음봉',
        is_spinning_top TINYINT(1) DEFAULT 0 COMMENT '팽이',
        is_bullish_engulfing TINYINT(1) DEFAULT 0 COMMENT '강세 장악형',
        is_bearish_engulfing TINYINT(1) DEFAULT 0 COMMENT '약세 장악형',
        is_piercing_line TINYINT(1) DEFAULT 0 COMMENT '관통형 (상승)',
        is_dark_cloud_cover TINYINT(1) DEFAULT 0 COMMENT '먹구름 (하락)',
        is_bullish_harami TINYINT(1) DEFAULT 0 COMMENT '강세 잉태형',
        is_bearish_harami TINYINT(1) DEFAULT 0 COMMENT '약세 잉태형',
        is_morning_star TINYINT(1) DEFAULT 0 COMMENT '샛별 (강력 상승)',
        is_evening_star TINYINT(1) DEFAULT 0 COMMENT '저녁별 (강력 하락)',
        is_three_white_soldiers TINYINT(1) DEFAULT 0 COMMENT '삼병 (강력 상승)',
        is_three_black_crows TINYINT(1) DEFAULT 0 COMMENT '흑삼병 (강력 하락)',
        pattern_score DECIMAL(3,2) NULL COMMENT '패턴 신뢰도 (0~1)',
        trend_before VARCHAR(10) NULL COMMENT '패턴 전 추세 (UPTREND/DOWNTREND/SIDEWAYS)',
        trade_signal VARCHAR(20) NULL COMMENT '매매 신호 (STRONG_BUY/BUY/HOLD/SELL/STRONG_SELL)',
        signal_strength INT NULL COMMENT '신호 강도 (1~5)',
        detected_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (idx),
        UNIQUE KEY uk_stock_date (short_code, stck_bsop_date),
        INDEX idx_date (stck_bsop_date),
        INDEX idx_trade_signal (trade_signal),
        INDEX idx_morning_star (is_morning_star),
        INDEX idx_evening_star (is_evening_star),
        INDEX idx_engulfing (is_bullish_engulfing, is_bearish_engulfing)
    ) COMMENT='캔들 패턴 인식 결과 저장';
"""

UPSERT_CANDLE_PATTERNS: str = f"""
    INSERT INTO {CANDLE_PATTERNS_TABLE} (
        short_code, stck_bsop_date, candle_type, body_size, upper_shadow, lower_shadow,
        is_doji, is_hammer, is_inverted_hammer, is_hanging_man, is_shooting_star,
        is_marubozu_bullish, is_marubozu_bearish, is_spinning_top,
        is_bullish_engulfing, is_bearish_engulfing, is_piercing_line, is_dark_cloud_cover,
        is_bullish_harami, is_bearish_harami, is_morning_star, is_evening_star,
        is_three_white_soldiers, is_three_black_crows,
        pattern_score, trend_before, trade_signal, signal_strength, detected_at
    ) VALUES (
        :short_code, :stck_bsop_date, :candle_type, :body_size, :upper_shadow, :lower_shadow,
        :is_doji, :is_hammer, :is_inverted_hammer, :is_hanging_man, :is_shooting_star,
        :is_marubozu_bullish, :is_marubozu_bearish, :is_spinning_top,
        :is_bullish_engulfing, :is_bearish_engulfing, :is_piercing_line, :is_dark_cloud_cover,
        :is_bullish_harami, :is_bearish_harami, :is_morning_star, :is_evening_star,
        :is_three_white_soldiers, :is_three_black_crows,
        :pattern_score, :trend_before, :trade_signal, :signal_strength, :detected_at
    )
    ON DUPLICATE KEY UPDATE
        candle_type = VALUES(candle_type),
        body_size = VALUES(body_size),
        upper_shadow = VALUES(upper_shadow),
        lower_shadow = VALUES(lower_shadow),
        is_doji = VALUES(is_doji),
        is_hammer = VALUES(is_hammer),
        is_inverted_hammer = VALUES(is_inverted_hammer),
        is_hanging_man = VALUES(is_hanging_man),
        is_shooting_star = VALUES(is_shooting_star),
        is_marubozu_bullish = VALUES(is_marubozu_bullish),
        is_marubozu_bearish = VALUES(is_marubozu_bearish),
        is_spinning_top = VALUES(is_spinning_top),
        is_bullish_engulfing = VALUES(is_bullish_engulfing),
        is_bearish_engulfing = VALUES(is_bearish_engulfing),
        is_piercing_line = VALUES(is_piercing_line),
        is_dark_cloud_cover = VALUES(is_dark_cloud_cover),
        is_bullish_harami = VALUES(is_bullish_harami),
        is_bearish_harami = VALUES(is_bearish_harami),
        is_morning_star = VALUES(is_morning_star),
        is_evening_star = VALUES(is_evening_star),
        is_three_white_soldiers = VALUES(is_three_white_soldiers),
        is_three_black_crows = VALUES(is_three_black_crows),
        pattern_score = VALUES(pattern_score),
        trend_before = VALUES(trend_before),
        trade_signal = VALUES(trade_signal),
        signal_strength = VALUES(signal_strength),
        detected_at = VALUES(detected_at)
"""

SELECT_LAST_PATTERN_DATE: str = f"""
    SELECT MAX(stck_bsop_date) as last_date
    FROM {CANDLE_PATTERNS_TABLE}
    WHERE short_code = :short_code
"""

# ── 시뮬레이션 거래 테이블 ──
SIMULATION_TRADES_TABLE = "tb_simulation_trades"

CREATE_SIMULATION_TRADES: str = f"""
    CREATE TABLE IF NOT EXISTS {SIMULATION_TRADES_TABLE} (
        trade_id BIGINT NOT NULL AUTO_INCREMENT COMMENT '거래 ID (기본 키)',
        trade_date DATE NOT NULL COMMENT '거래일자',
        short_code VARCHAR(10) NOT NULL COMMENT '종목코드',
        side VARCHAR(4) NOT NULL COMMENT '매매구분 (BUY/SELL)',
        quantity INT NOT NULL COMMENT '수량',
        price DECIMAL(12,2) NOT NULL COMMENT '거래가격',
        commission DECIMAL(12,2) DEFAULT 0 COMMENT '수수료',
        tax DECIMAL(12,2) DEFAULT 0 COMMENT '세금',
        slippage DECIMAL(12,2) DEFAULT 0 COMMENT '슬리피지',
        realized_pnl DECIMAL(14,2) DEFAULT 0 COMMENT '실현 손익',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '생성시간',
        PRIMARY KEY (trade_id),
        INDEX idx_trade_date (trade_date),
        INDEX idx_short_code (short_code),
        INDEX idx_side (side),
        INDEX idx_date_code (trade_date, short_code)
    ) COMMENT='시뮬레이션 거래 내역';
"""

UPSERT_SIMULATION_TRADE: str = f"""
    INSERT INTO {SIMULATION_TRADES_TABLE} (
        trade_date, short_code, side, quantity, price,
        commission, tax, slippage, realized_pnl, created_at
    ) VALUES (
        :trade_date, :short_code, :side, :quantity, :price,
        :commission, :tax, :slippage, :realized_pnl, :created_at
    )
"""

# ── 종목별 일봉 조회 (지표 계산용) ──
SELECT_STOCK_PRICES_FOR_ANALYSIS: str = f"""
    SELECT
        stck_bsop_date as date,
        stck_oprc as open,
        stck_hgpr as high,
        stck_lwpr as low,
        stck_clpr as close,
        acml_vol as volume
    FROM {DAILY_STOCK_PRICE_TABLE}
    WHERE short_code = :short_code
    ORDER BY stck_bsop_date ASC
"""

# ── 전체 종목코드 조회 ──
SELECT_ALL_STOCK_CODES: str = f"""
    SELECT DISTINCT short_code
    FROM {DAILY_STOCK_PRICE_TABLE}
    ORDER BY short_code
"""

# KOSPI + KOSDAQ 종목코드 조회
SELECT_ALL_STOCK_CODES_FROM_INFO: str = f"""
    SELECT short_code, korean_name, 'KOSPI' as market
    FROM {KOSPI_TABLE}
    WHERE short_code IS NOT NULL
    UNION ALL
    SELECT short_code, korean_name, 'KOSDAQ' as market
    FROM {KOSDAQ_TABLE}
    WHERE short_code IS NOT NULL
    ORDER BY short_code
"""

# KOSPI 종목코드만 조회
SELECT_KOSPI_STOCK_CODES: str = f"""
    SELECT short_code, korean_name
    FROM {KOSPI_TABLE}
    WHERE short_code IS NOT NULL
    ORDER BY short_code
"""

# KOSDAQ 종목코드만 조회
SELECT_KOSDAQ_STOCK_CODES: str = f"""
    SELECT short_code, korean_name
    FROM {KOSDAQ_TABLE}
    WHERE short_code IS NOT NULL
    ORDER BY short_code
"""

# ── 복합 패턴 조회 쿼리 ──

# 60일선 아래 + 구름대 위 종목 조회 (단기 조정 후 반등 가능)
SELECT_BELOW_SMA60_ABOVE_CLOUD: str = f"""
    SELECT
        t.short_code,
        k.korean_name,
        t.stck_bsop_date,
        p.stck_clpr as close_price,
        t.sma_60,
        t.cloud_top,
        t.cloud_bottom,
        t.rsi_14,
        t.complex_signal,
        t.complex_pattern_score
    FROM {TECHNICAL_INDICATORS_TABLE} t
    JOIN {DAILY_STOCK_PRICE_TABLE} p
        ON t.short_code = p.short_code AND t.stck_bsop_date = p.stck_bsop_date
    LEFT JOIN tb_kospi_stock_info k ON t.short_code = k.short_code
    WHERE t.below_sma60_above_cloud = 1
      AND t.stck_bsop_date = :target_date
    ORDER BY t.complex_pattern_score DESC
"""

# 구름대 상향 돌파 종목 조회 (강한 매수 신호)
SELECT_CLOUD_BREAKOUT_UP: str = f"""
    SELECT
        t.short_code,
        k.korean_name,
        t.stck_bsop_date,
        p.stck_clpr as close_price,
        t.cloud_top,
        t.ichimoku_tk_cross,
        t.complex_signal,
        t.complex_pattern_score
    FROM {TECHNICAL_INDICATORS_TABLE} t
    JOIN {DAILY_STOCK_PRICE_TABLE} p
        ON t.short_code = p.short_code AND t.stck_bsop_date = p.stck_bsop_date
    LEFT JOIN tb_kospi_stock_info k ON t.short_code = k.short_code
    WHERE t.cloud_breakout_up = 1
      AND t.stck_bsop_date = :target_date
    ORDER BY t.complex_pattern_score DESC
"""

# 삼역호전 (강한 매수) 종목 조회
SELECT_SANGYAKU_BULLISH: str = f"""
    SELECT
        t.short_code,
        k.korean_name,
        t.stck_bsop_date,
        p.stck_clpr as close_price,
        t.ichimoku_tenkan,
        t.ichimoku_kijun,
        t.cloud_top,
        t.complex_pattern_score
    FROM {TECHNICAL_INDICATORS_TABLE} t
    JOIN {DAILY_STOCK_PRICE_TABLE} p
        ON t.short_code = p.short_code AND t.stck_bsop_date = p.stck_bsop_date
    LEFT JOIN tb_kospi_stock_info k ON t.short_code = k.short_code
    WHERE t.sangyaku_bullish = 1
      AND t.stck_bsop_date = :target_date
    ORDER BY t.complex_pattern_score DESC
"""

# 이평선 정배열 + 구름대 위 종목 조회 (강한 상승 추세)
SELECT_MA_ALIGNED_ABOVE_CLOUD: str = f"""
    SELECT
        t.short_code,
        k.korean_name,
        t.stck_bsop_date,
        p.stck_clpr as close_price,
        t.sma_20,
        t.sma_60,
        t.sma_120,
        t.cloud_top,
        t.adx_14,
        t.rsi_14
    FROM {TECHNICAL_INDICATORS_TABLE} t
    JOIN {DAILY_STOCK_PRICE_TABLE} p
        ON t.short_code = p.short_code AND t.stck_bsop_date = p.stck_bsop_date
    LEFT JOIN tb_kospi_stock_info k ON t.short_code = k.short_code
    WHERE t.ma_aligned_above_cloud = 1
      AND t.stck_bsop_date = :target_date
    ORDER BY t.adx_14 DESC
"""

# 복합 신호 기반 매수 종목 조회
SELECT_COMPLEX_BUY_SIGNALS: str = f"""
    SELECT
        t.short_code,
        k.korean_name,
        t.stck_bsop_date,
        p.stck_clpr as close_price,
        t.complex_signal,
        t.complex_pattern_score,
        t.price_vs_cloud,
        t.ichimoku_tk_cross,
        t.rsi_14,
        t.macd_cross
    FROM {TECHNICAL_INDICATORS_TABLE} t
    JOIN {DAILY_STOCK_PRICE_TABLE} p
        ON t.short_code = p.short_code AND t.stck_bsop_date = p.stck_bsop_date
    LEFT JOIN tb_kospi_stock_info k ON t.short_code = k.short_code
    WHERE t.complex_signal IN ('STRONG_BUY', 'BUY')
      AND t.stck_bsop_date = :target_date
    ORDER BY
        CASE t.complex_signal
            WHEN 'STRONG_BUY' THEN 1
            WHEN 'BUY' THEN 2
        END,
        t.complex_pattern_score DESC
"""

# 구름대 지지 반등 종목 조회
SELECT_CLOUD_SUPPORT_BOUNCE: str = f"""
    SELECT
        t.short_code,
        k.korean_name,
        t.stck_bsop_date,
        p.stck_clpr as close_price,
        p.stck_lwpr as low_price,
        t.cloud_top,
        t.cloud_bottom,
        t.rsi_14,
        t.volume_ratio
    FROM {TECHNICAL_INDICATORS_TABLE} t
    JOIN {DAILY_STOCK_PRICE_TABLE} p
        ON t.short_code = p.short_code AND t.stck_bsop_date = p.stck_bsop_date
    LEFT JOIN tb_kospi_stock_info k ON t.short_code = k.short_code
    WHERE t.cloud_support_bounce = 1
      AND t.stck_bsop_date = :target_date
    ORDER BY t.volume_ratio DESC
"""

# ── 종가 베팅 전략 후보 조회 (KOSPI + KOSDAQ 통합, 거래대금 TOP 60 필터) ──
SELECT_CLOSING_PRICE_CANDIDATES: str = f"""
    SELECT
        t.short_code,
        COALESCE(k.korean_name, kd.korean_name) AS korean_name,
        CASE WHEN k.short_code IS NOT NULL THEN 'KOSPI' ELSE 'KOSDAQ' END AS market,
        p.stck_clpr       AS close_price,
        p.acml_vol        AS volume,
        p.acml_tr_pbmn    AS trading_value,
        tr.tr_rank        AS trading_value_rank,
        t.complex_signal,
        t.complex_pattern_score,
        t.rsi_14,
        t.macd_cross,
        t.volume_ratio,
        t.cloud_breakout_up,
        t.sangyaku_bullish,
        t.price_vs_cloud,
        t.ma_aligned_above_cloud,
        t.adx_14,
        cp.trade_signal        AS candle_signal,
        cp.is_morning_star,
        cp.is_three_white_soldiers,
        cp.is_bullish_engulfing,
        cp.signal_strength     AS candle_signal_strength
    FROM {TECHNICAL_INDICATORS_TABLE} t
    JOIN {DAILY_STOCK_PRICE_TABLE} p
        ON t.short_code = p.short_code AND t.stck_bsop_date = p.stck_bsop_date
    -- 거래대금 순위 서브쿼리 (당일 전체 종목 기준 TOP 60)
    JOIN (
        SELECT short_code,
               RANK() OVER (ORDER BY acml_tr_pbmn DESC) AS tr_rank
        FROM {DAILY_STOCK_PRICE_TABLE}
        WHERE stck_bsop_date = :target_date
          AND acml_tr_pbmn IS NOT NULL
          AND acml_tr_pbmn > 0
    ) tr ON p.short_code = tr.short_code AND tr.tr_rank <= 60
    LEFT JOIN {CANDLE_PATTERNS_TABLE} cp
        ON t.short_code = cp.short_code AND t.stck_bsop_date = cp.stck_bsop_date
    LEFT JOIN {KOSPI_TABLE}  k  ON t.short_code = k.short_code
    LEFT JOIN {KOSDAQ_TABLE} kd ON t.short_code = kd.short_code
    WHERE t.stck_bsop_date = :target_date
      AND t.complex_signal IN ('STRONG_BUY', 'BUY')
      AND (k.short_code IS NOT NULL OR kd.short_code IS NOT NULL)
    ORDER BY tr.tr_rank ASC, t.complex_pattern_score DESC
"""

# ── 백테스트용 쿼리 ──

# 백테스트 기간 내 영업일 목록 조회
SELECT_TRADING_DATES: str = f"""
    SELECT DISTINCT stck_bsop_date
    FROM {DAILY_STOCK_PRICE_TABLE}
    WHERE stck_bsop_date BETWEEN :start_date AND :end_date
    ORDER BY stck_bsop_date ASC
"""

# 특정 종목의 다음 영업일 OHLCV 조회 (매도 시뮬레이션용)
SELECT_NEXT_DAY_PRICE: str = f"""
    SELECT
        stck_bsop_date AS date,
        stck_oprc      AS open,
        stck_hgpr      AS high,
        stck_lwpr      AS low,
        stck_clpr      AS close
    FROM {DAILY_STOCK_PRICE_TABLE}
    WHERE short_code = :short_code
      AND stck_bsop_date > :base_date
    ORDER BY stck_bsop_date ASC
    LIMIT 1
"""

# ── 실시간 매매 테이블 ──
LIVE_TRADES_TABLE = "tb_live_trades"

CREATE_LIVE_TRADES: str = f"""
    CREATE TABLE IF NOT EXISTS {LIVE_TRADES_TABLE} (
        idx             BIGINT NOT NULL AUTO_INCREMENT COMMENT '순번',
        strategy_id     VARCHAR(64) NULL COMMENT '전략 id',
        trade_date      DATE NOT NULL COMMENT '매매일자',
        short_code      VARCHAR(10) NOT NULL COMMENT '종목코드',
        korean_name     VARCHAR(100) COMMENT '종목명',
        market          VARCHAR(10) COMMENT '시장구분(KOSPI/KOSDAQ)',
        trade_type      VARCHAR(4) NOT NULL COMMENT '매매구분(BUY/SELL)',
        order_qty       INT NOT NULL DEFAULT 0 COMMENT '주문수량',
        filled_qty      INT NULL COMMENT '매수 체결수량',
        order_price     INT NOT NULL DEFAULT 0 COMMENT '주문가격(기준가)',
        buy_fill_price  INT NULL COMMENT '매수 평균체결가',
        target_price    INT DEFAULT 0 COMMENT '목표가',
        stop_price      INT DEFAULT 0 COMMENT '손절가',
        executed_price  INT DEFAULT 0 COMMENT '매도 체결가',
        order_id        VARCHAR(50) COMMENT 'KIS 매수 주문번호',
        sell_order_id   VARCHAR(50) NULL COMMENT 'KIS 매도 주문번호',
        status          VARCHAR(20) DEFAULT 'PENDING' COMMENT '상태(ORDERED/SELLING/EXECUTED/DRY_RUN/FAILED)',
        sell_reason     VARCHAR(20) COMMENT '청산사유(TARGET/STOP/TIME_CLOSE/MANUAL)',
        profit_loss     DECIMAL(14,2) DEFAULT 0 COMMENT '실현손익(원)',
        profit_loss_pct DECIMAL(8,4) DEFAULT 0 COMMENT '수익률(%)',
        strategy_score  INT DEFAULT 0 COMMENT '전략 스코어',
        created_at      DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '생성시간',
        updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '수정시간',
        PRIMARY KEY (idx),
        INDEX idx_trade_date (trade_date),
        INDEX idx_short_code (short_code),
        INDEX idx_order_id (order_id),
        INDEX idx_status (status)
    ) COMMENT='종가베팅 실시간 매매 내역';
"""
# 이 테이블에 **쓰는 곳은 trading-agent 의 전략 실행기뿐**이다 (agent/strategy/ledger.py).
# 여기(trading-api)는 화면용으로 읽기만 한다. 칼럼을 바꾸면 그쪽 SQL 도 같이 고칠 것.
# 기존 DB 는 db_utils/migrations/05_strategy_handoff.sql 로 칼럼을 추가한다.

# 아직 청산되지 않은 포지션 전부 (당일 매수분 포함)
SELECT_OPEN_LIVE_POSITIONS: str = f"""
    SELECT
        idx, strategy_id, trade_date, short_code, korean_name, market,
        order_qty, filled_qty, order_price, buy_fill_price, target_price, stop_price,
        order_id, status, strategy_score, created_at
    FROM {LIVE_TRADES_TABLE}
    WHERE trade_type = 'BUY'
      AND status IN ('ORDERED', 'DRY_RUN', 'SELLING')
      AND sell_reason IS NULL
    ORDER BY trade_date, strategy_score DESC
"""

# ── 전략 후보 테이블 (trading-api 가 쓰고 trading-agent 가 읽는다) ──
STRATEGY_PICKS_TABLE = "tb_strategy_picks"

CREATE_STRATEGY_PICKS: str = f"""
    CREATE TABLE IF NOT EXISTS {STRATEGY_PICKS_TABLE} (
        idx           BIGINT       NOT NULL AUTO_INCREMENT,
        strategy_id   VARCHAR(64)  NOT NULL COMMENT '전략 id (tb_strategy_configs)',
        trade_date    DATE         NOT NULL COMMENT '매수할 날 (오늘)',
        signal_date   DATE         NOT NULL COMMENT '후보를 고른 지표 날짜 (직전 영업일)',
        rank_no       INT          NOT NULL COMMENT '선정 순위 (1부터)',
        short_code    VARCHAR(10)  NOT NULL,
        korean_name   VARCHAR(100),
        market        VARCHAR(10),
        ref_price     INT          NOT NULL DEFAULT 0 COMMENT 'signal_date 종가 (참고용)',
        score         DECIMAL(10,2) NOT NULL DEFAULT 0,
        target_rate   DECIMAL(8,4) NOT NULL COMMENT '목표 수익률 (0.10 = +10%)',
        stop_rate     DECIMAL(8,4) NOT NULL COMMENT '손절 수익률 (-0.03 = -3%)',
        created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (idx),
        UNIQUE KEY uk_strategy_date_code (strategy_id, trade_date, short_code),
        INDEX idx_trade_date (trade_date)
    ) COMMENT='전략별 당일 매수 후보 (trading-api 가 쓰고 trading-agent 가 읽는다)';
"""

# 같은 날 다시 돌리면 그 전략의 그날 후보를 통째로 바꾼다 (지우고 넣기, 한 트랜잭션).
DELETE_STRATEGY_PICKS: str = f"""
    DELETE FROM {STRATEGY_PICKS_TABLE}
    WHERE strategy_id = :strategy_id AND trade_date = :trade_date
"""

INSERT_STRATEGY_PICK: str = f"""
    INSERT INTO {STRATEGY_PICKS_TABLE} (
        strategy_id, trade_date, signal_date, rank_no, short_code, korean_name, market,
        ref_price, score, target_rate, stop_rate
    ) VALUES (
        :strategy_id, :trade_date, :signal_date, :rank_no, :short_code, :korean_name, :market,
        :ref_price, :score, :target_rate, :stop_rate
    )
"""

SELECT_STRATEGY_PICKS_BY_DATE: str = f"""
    SELECT strategy_id, trade_date, signal_date, rank_no, short_code, korean_name, market,
           ref_price, score, target_rate, stop_rate, created_at
    FROM {STRATEGY_PICKS_TABLE}
    WHERE trade_date = :trade_date
    ORDER BY strategy_id, rank_no
"""

# 지표 테이블에 그 날짜 행이 있는가 (후보 선정 전 최신성 확인)
COUNT_INDICATORS_ON_DATE: str = f"""
    SELECT COUNT(*) AS n FROM {TECHNICAL_INDICATORS_TABLE} WHERE stck_bsop_date = :d
"""

SELECT_LIVE_TRADE_HISTORY: str = f"""
    SELECT
        idx, trade_date, short_code, korean_name, market,
        order_price, executed_price, order_qty,
        profit_loss, profit_loss_pct, sell_reason,
        status, strategy_score, created_at
    FROM {LIVE_TRADES_TABLE}
    WHERE trade_type = 'BUY'
    ORDER BY trade_date DESC, created_at DESC
    LIMIT :limit
"""

# ── 분봉 테이블 ──
MINUTE_CANDLES_TABLE = "tb_minute_candles"

# ── 분봉 테이블 (2026-09-12 재설계) ────────────────────────────────────────
#
# PK 가 `idx AUTO_INCREMENT` 였다. 그러면 행이 '수집한 순서'로 디스크에 깔리는데,
# 조회는 100% (short_code, date) 또는 (date) 로 들어온다. 그래서 매 조회가
# 보조 인덱스를 탄 뒤 PK 로 되돌아가 행을 하나씩 랜덤 읽기 했다 — 가장 느린 쿼리
# (하루치 전 종목 집계) 소요의 95% 가 그 비용이었다.
#
# PK 를 (날짜, 종목, 시각) 으로 바꾸면 같은 날짜의 180만 행이 물리적으로 연속 배치된다.
# 덤으로 uk_code_date_hour 가 없어졌다 — PK 가 유일성을 떠맡으므로 6.5GB 짜리
# 인덱스를 통째로 덜어냈다(UPSERT 의 ON DUPLICATE KEY 는 이제 PK 로 걸린다).
#
# 그리고 PK 에 stck_bsop_date 가 들어가야만 이 컬럼으로 파티션을 만들 수 있다 —
# MySQL 이 "파티션 함수의 모든 컬럼은 PK 에 포함되어야 한다"를 강제한다(ERROR 1503).
# 즉 PK 재설계와 파티셔닝은 한 작업이다.
#
# 파티션은 월별이다. 하루 180만 행 × 20영업일 = 월 3,600만 행 / 약 5.3GB 로
# InnoDB 가 다루기 좋은 크기다. 오래된 분봉은 DROP PARTITION 한 줄로 즉시 지우고
# 디스크도 즉시 회수한다 (DELETE 면 수천만 행에 수 시간, 디스크는 회수도 안 된다).
#
# ※ 여기 적힌 파티션은 '초기 생성용'이다. 이후로는
#   db_utils/migrations/partition_maintenance.py 가 REORGANIZE PARTITION 으로
#   다음 달 파티션을 붙인다. pmax 가 있으면 ADD PARTITION 이 안 되기 때문이다(ERROR 1481).
CREATE_MINUTE_CANDLES: str = f"""
    CREATE TABLE IF NOT EXISTS {MINUTE_CANDLES_TABLE} (
        short_code      VARCHAR(10) NOT NULL COMMENT '종목코드',
        stck_bsop_date  DATE NOT NULL COMMENT '영업일자',
        stck_cntg_hour  VARCHAR(6) NOT NULL COMMENT '체결시간 (HHMMSS)',
        stck_oprc       INT COMMENT '시가',
        stck_hgpr       INT COMMENT '고가',
        stck_lwpr       INT COMMENT '저가',
        stck_clpr       INT COMMENT '종가(체결가)',
        cntg_vol        BIGINT COMMENT '체결량 (해당 분봉)',
        acml_vol        BIGINT COMMENT '누적 거래량',
        acml_tr_pbmn    BIGINT COMMENT '누적 거래대금',
        prdy_vrss_sign  CHAR(1) COMMENT '전일 대비 부호',
        prdy_vrss       INT COMMENT '전일 대비',
        created_at      DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '생성시간',
        PRIMARY KEY (stck_bsop_date, short_code, stck_cntg_hour),
        INDEX idx_code_date (short_code, stck_bsop_date)
    ) COMMENT='주식 분봉 (월별 파티션)'
    PARTITION BY RANGE COLUMNS(stck_bsop_date) (
        PARTITION p202603 VALUES LESS THAN ('2026-04-01'),
        PARTITION p202604 VALUES LESS THAN ('2026-05-01'),
        PARTITION p202605 VALUES LESS THAN ('2026-06-01'),
        PARTITION p202606 VALUES LESS THAN ('2026-07-01'),
        PARTITION p202607 VALUES LESS THAN ('2026-08-01'),
        PARTITION p202608 VALUES LESS THAN ('2026-09-01'),
        PARTITION p202609 VALUES LESS THAN ('2026-10-01'),
        PARTITION p202610 VALUES LESS THAN ('2026-11-01'),
        PARTITION p202611 VALUES LESS THAN ('2026-12-01'),
        PARTITION p202612 VALUES LESS THAN ('2027-01-01'),
        PARTITION pmax    VALUES LESS THAN (MAXVALUE)
    );
"""

UPSERT_MINUTE_CANDLE: str = f"""
    INSERT INTO {MINUTE_CANDLES_TABLE} (
        short_code, stck_bsop_date, stck_cntg_hour,
        stck_oprc, stck_hgpr, stck_lwpr, stck_clpr,
        cntg_vol, acml_vol, acml_tr_pbmn,
        prdy_vrss_sign, prdy_vrss, created_at
    ) VALUES (
        :short_code, :stck_bsop_date, :stck_cntg_hour,
        :stck_oprc, :stck_hgpr, :stck_lwpr, :stck_clpr,
        :cntg_vol, :acml_vol, :acml_tr_pbmn,
        :prdy_vrss_sign, :prdy_vrss, :created_at
    )
    ON DUPLICATE KEY UPDATE
        stck_oprc      = VALUES(stck_oprc),
        stck_hgpr      = VALUES(stck_hgpr),
        stck_lwpr      = VALUES(stck_lwpr),
        stck_clpr      = VALUES(stck_clpr),
        cntg_vol       = VALUES(cntg_vol),
        acml_vol       = VALUES(acml_vol),
        acml_tr_pbmn   = VALUES(acml_tr_pbmn),
        prdy_vrss_sign = VALUES(prdy_vrss_sign),
        prdy_vrss      = VALUES(prdy_vrss)
"""

SELECT_LAST_MINUTE_CANDLE: str = f"""
    SELECT stck_cntg_hour
    FROM {MINUTE_CANDLES_TABLE}
    WHERE short_code = :short_code
      AND stck_bsop_date = :trade_date
    ORDER BY stck_cntg_hour DESC
    LIMIT 1
"""

# ── 볼린저 상단 돌파 + 거래량 급등 전략 후보 조회 ──
# 조건: 일봉 종가 > 볼린저 상단(20일, 2σ) AND 일봉 거래량 ≥ 20일 평균 3배
SELECT_BB_VOLUME_CANDIDATES: str = f"""
    SELECT
        t.short_code,
        COALESCE(k.korean_name, kd.korean_name) AS korean_name,
        CASE WHEN k.short_code IS NOT NULL THEN 'KOSPI' ELSE 'KOSDAQ' END AS market,
        p.stck_clpr       AS close_price,
        p.acml_vol        AS volume,
        p.acml_tr_pbmn    AS trading_value,
        tr.tr_rank        AS trading_value_rank,
        t.bb_upper_20,
        t.bb_middle_20,
        t.bb_lower_20,
        t.bb_width,
        t.bb_position,
        t.volume_ratio,
        t.rsi_14,
        t.macd_cross,
        t.adx_14,
        t.complex_signal,
        t.complex_pattern_score
    FROM {TECHNICAL_INDICATORS_TABLE} t
    JOIN {DAILY_STOCK_PRICE_TABLE} p
        ON t.short_code = p.short_code AND t.stck_bsop_date = p.stck_bsop_date
    -- 거래대금 순위 (당일 전체 기준 TOP 100)
    JOIN (
        SELECT short_code,
               RANK() OVER (ORDER BY acml_tr_pbmn DESC) AS tr_rank
        FROM {DAILY_STOCK_PRICE_TABLE}
        WHERE stck_bsop_date = :target_date
          AND acml_tr_pbmn IS NOT NULL
          AND acml_tr_pbmn > 0
    ) tr ON p.short_code = tr.short_code AND tr.tr_rank <= 100
    LEFT JOIN {KOSPI_TABLE}  k  ON t.short_code = k.short_code
    LEFT JOIN {KOSDAQ_TABLE} kd ON t.short_code = kd.short_code
    WHERE t.stck_bsop_date = :target_date
      AND p.stck_clpr > t.bb_upper_20          -- 볼린저 상단 돌파
      -- volume_ratio 는 퍼센트로 적재된다(100 = 20일 평균). 3배 = 300.
      -- 3.0 으로 비교하면 거의 모든 종목이 통과해 '거래량 3배' 필터가 사라진다.
      AND t.volume_ratio >= 300               -- 거래량 3배 이상 (300% )
      AND t.bb_upper_20 IS NOT NULL
      AND (k.short_code IS NOT NULL OR kd.short_code IS NOT NULL)
    ORDER BY t.volume_ratio DESC, tr.tr_rank ASC
"""

# 장마감 1시간 전(13:50~14:50) 거래량이 이전 시간대 시간당 평균의 3배 이상인 종목 확인
# 분봉 데이터(tb_minute_candles)를 사용한 실시간 거래량 급등 필터
# :short_codes 는 Python 측에서 IN 절로 동적 구성
SELECT_LAST_HOUR_VOLUME_SURGE: str = f"""
    SELECT
        short_code,
        SUM(CASE WHEN stck_cntg_hour >= '135000' THEN cntg_vol ELSE 0 END)  AS last_hour_vol,
        SUM(CASE WHEN stck_cntg_hour <  '135000' THEN cntg_vol ELSE 0 END)
            / NULLIF(
                TIMESTAMPDIFF(
                    MINUTE,
                    STR_TO_DATE(MIN(CASE WHEN stck_cntg_hour < '135000'
                                        THEN stck_cntg_hour END), '%H%i%s'),
                    STR_TO_DATE('135000', '%H%i%s')
                ) / 60.0,
                0
              )                                                               AS per_hour_avg_vol
    FROM {MINUTE_CANDLES_TABLE}
    WHERE stck_bsop_date = :trade_date
      AND stck_cntg_hour BETWEEN '090000' AND '145959'
    GROUP BY short_code
    HAVING last_hour_vol IS NOT NULL
       AND per_hour_avg_vol IS NOT NULL
       AND last_hour_vol >= per_hour_avg_vol * :surge_ratio
"""

# ── 백테스트 결과 통합 테이블 (멀티전략 비교용) ──
BACKTEST_RESULTS_TABLE = "tb_backtest_results"

CREATE_BACKTEST_RESULTS: str = f"""
    CREATE TABLE IF NOT EXISTS {BACKTEST_RESULTS_TABLE} (
        idx            BIGINT NOT NULL AUTO_INCREMENT COMMENT '순번',
        strategy_id    VARCHAR(50) NOT NULL COMMENT '전략 ID (scoring / bb_volume / ...)',
        buy_date       DATE NOT NULL COMMENT '매수일',
        sell_date      DATE COMMENT '매도일',
        short_code     VARCHAR(10) NOT NULL COMMENT '종목코드',
        korean_name    VARCHAR(100) COMMENT '종목명',
        market         VARCHAR(10) COMMENT '시장(KOSPI/KOSDAQ)',
        buy_price      DECIMAL(12,2) NOT NULL COMMENT '매수가',
        exit_price     DECIMAL(12,2) COMMENT '청산가',
        exit_type      VARCHAR(20) COMMENT '청산유형(TARGET/TARGET_GAP/STOP/STOP_GAP/CLOSE/GROUP_SELL)',
        strategy_score DECIMAL(5,2) COMMENT '전략 점수',
        gross_pnl      DECIMAL(14,2) COMMENT '세전 손익 (원)',
        net_pnl        DECIMAL(14,2) COMMENT '세후 손익 (원)',
        pnl_rate       DECIMAL(8,4) COMMENT '수익률 (%)',
        commission     DECIMAL(12,2) COMMENT '수수료',
        tax            DECIMAL(12,2) COMMENT '증권거래세',
        created_at     DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '생성시간',
        PRIMARY KEY (idx),
        UNIQUE KEY uk_strategy_date_code (strategy_id, buy_date, short_code),
        INDEX idx_strategy_id (strategy_id),
        INDEX idx_buy_date (buy_date),
        INDEX idx_short_code (short_code),
        INDEX idx_exit_type (exit_type)
    ) COMMENT='멀티전략 백테스트 결과 통합 테이블';
"""

INSERT_BACKTEST_RESULT: str = f"""
    INSERT INTO {BACKTEST_RESULTS_TABLE} (
        strategy_id, buy_date, sell_date, short_code, korean_name, market,
        buy_price, exit_price, exit_type, strategy_score,
        gross_pnl, net_pnl, pnl_rate, commission, tax, created_at
    ) VALUES (
        :strategy_id, :buy_date, :sell_date, :short_code, :korean_name, :market,
        :buy_price, :exit_price, :exit_type, :strategy_score,
        :gross_pnl, :net_pnl, :pnl_rate, :commission, :tax, :created_at
    )
    ON DUPLICATE KEY UPDATE
        sell_date      = VALUES(sell_date),
        exit_price     = VALUES(exit_price),
        exit_type      = VALUES(exit_type),
        strategy_score = VALUES(strategy_score),
        gross_pnl      = VALUES(gross_pnl),
        net_pnl        = VALUES(net_pnl),
        pnl_rate       = VALUES(pnl_rate),
        commission     = VALUES(commission),
        tax            = VALUES(tax)
"""

SELECT_BACKTEST_RESULTS_SUMMARY: str = f"""
    SELECT
        strategy_id,
        COUNT(*)                                                              AS total_trades,
        SUM(CASE WHEN net_pnl > 0 THEN 1 ELSE 0 END)                        AS wins,
        SUM(CASE WHEN net_pnl <= 0 THEN 1 ELSE 0 END)                       AS losses,
        ROUND(SUM(CASE WHEN net_pnl > 0 THEN 1 ELSE 0 END) / COUNT(*) * 100, 1) AS win_rate,
        ROUND(AVG(pnl_rate), 2)                                              AS avg_pnl_rate,
        ROUND(MAX(pnl_rate), 2)                                              AS max_pnl_rate,
        ROUND(MIN(pnl_rate), 2)                                              AS min_pnl_rate,
        ROUND(SUM(net_pnl), 0)                                               AS total_net_pnl,
        MIN(buy_date)                                                         AS from_date,
        MAX(buy_date)                                                         AS to_date
    FROM {BACKTEST_RESULTS_TABLE}
    WHERE buy_date BETWEEN :start_date AND :end_date
    GROUP BY strategy_id
    ORDER BY avg_pnl_rate DESC
"""
# ── 커스텀 전략 설정 테이블 ──
STRATEGY_CONFIGS_TABLE = "tb_strategy_configs"

CREATE_STRATEGY_CONFIGS: str = f"""
    CREATE TABLE IF NOT EXISTS {STRATEGY_CONFIGS_TABLE} (
        idx              BIGINT       NOT NULL AUTO_INCREMENT COMMENT '순번',
        strategy_id      VARCHAR(50)  NOT NULL COMMENT '전략 고유 ID',
        strategy_name    VARCHAR(100) NOT NULL COMMENT '전략명',
        description      TEXT         NULL     COMMENT '전략 설명',
        config_json      JSON         NOT NULL COMMENT '조건 설정 JSON',
        target_profit_rate DECIMAL(6,4) NOT NULL DEFAULT 0.0500 COMMENT '목표 수익률',
        stop_loss_rate   DECIMAL(6,4) NOT NULL DEFAULT -0.0200 COMMENT '손절 비율',
        target_count     INT          NOT NULL DEFAULT 5        COMMENT '최대 선정 종목 수',
        min_score        DECIMAL(5,2) NOT NULL DEFAULT 5.0      COMMENT '최소 진입 점수',
        tr_rank_limit    INT          NOT NULL DEFAULT 100       COMMENT '거래대금 순위 상한',
        is_active        TINYINT(1)   NOT NULL DEFAULT 1        COMMENT '활성화 여부',
        created_at       DATETIME     DEFAULT CURRENT_TIMESTAMP COMMENT '생성시간',
        updated_at       DATETIME     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '수정시간',
        PRIMARY KEY (idx),
        UNIQUE KEY uk_strategy_id (strategy_id),
        INDEX idx_is_active (is_active),
        INDEX idx_created_at (created_at DESC)
    ) COMMENT='커스텀 전략 설정 저장';
"""

INSERT_STRATEGY_CONFIG: str = f"""
    INSERT INTO {STRATEGY_CONFIGS_TABLE}
        (strategy_id, strategy_name, description, config_json,
         target_profit_rate, stop_loss_rate, target_count, min_score, tr_rank_limit)
    VALUES
        (:strategy_id, :strategy_name, :description, :config_json,
         :target_profit_rate, :stop_loss_rate, :target_count, :min_score, :tr_rank_limit)
    ON DUPLICATE KEY UPDATE
        strategy_name      = VALUES(strategy_name),
        description        = VALUES(description),
        config_json        = VALUES(config_json),
        target_profit_rate = VALUES(target_profit_rate),
        stop_loss_rate     = VALUES(stop_loss_rate),
        target_count       = VALUES(target_count),
        min_score          = VALUES(min_score),
        tr_rank_limit      = VALUES(tr_rank_limit),
        is_active          = 1,
        updated_at         = NOW()
"""

SELECT_ALL_STRATEGY_CONFIGS: str = f"""
    SELECT idx, strategy_id, strategy_name, description, config_json,
           target_profit_rate, stop_loss_rate, target_count, min_score,
           tr_rank_limit, is_active, created_at, updated_at
    FROM {STRATEGY_CONFIGS_TABLE}
    WHERE is_active = 1
    ORDER BY created_at DESC
"""

SELECT_STRATEGY_CONFIG_BY_ID: str = f"""
    SELECT idx, strategy_id, strategy_name, description, config_json,
           target_profit_rate, stop_loss_rate, target_count, min_score,
           tr_rank_limit, is_active, created_at, updated_at
    FROM {STRATEGY_CONFIGS_TABLE}
    WHERE strategy_id = :strategy_id AND is_active = 1
"""

DELETE_STRATEGY_CONFIG: str = f"""
    UPDATE {STRATEGY_CONFIGS_TABLE}
    SET is_active = 0, updated_at = NOW()
    WHERE strategy_id = :strategy_id
"""

SELECT_LATEST_INDICATOR_DATE: str = f"""
    SELECT MAX(stck_bsop_date) AS last_date
    FROM {TECHNICAL_INDICATORS_TABLE}
"""

# ── 차트 조회 SQL ──────────────────────────────────────────────

SELECT_CHART_DATA: str = f"""
    SELECT
        p.stck_bsop_date,
        p.stck_oprc       AS open_price,
        p.stck_hgpr       AS high_price,
        p.stck_lwpr       AS low_price,
        p.stck_clpr       AS close_price,
        p.acml_vol        AS volume,
        p.prtt_rate       AS change_rate,
        p.prdy_vrss       AS change_val,
        -- 볼린저
        t.bb_upper_20, t.bb_middle_20, t.bb_lower_20,
        t.bb_width, t.bb_position,
        -- 이동평균
        t.sma_20, t.sma_60, t.sma_224,
        -- RSI
        t.rsi_14, t.rsi_signal,
        -- MACD
        t.macd_line, t.macd_signal, t.macd_histogram,
        -- 스토캐스틱
        t.stoch_k, t.stoch_d, t.stoch_signal,
        -- 일목균형표
        t.cloud_top, t.cloud_bottom,
        -- 복합 신호
        t.complex_signal, t.complex_pattern_score,
        -- ADX / CCI
        t.adx_14, t.cci_20,
        -- 캔들 패턴
        cp.trade_signal      AS candle_signal,
        cp.signal_strength,
        cp.is_morning_star, cp.is_three_white_soldiers,
        cp.is_bullish_engulfing, cp.is_hammer, cp.is_inverted_hammer
    FROM {DAILY_STOCK_PRICE_TABLE} p
    LEFT JOIN {TECHNICAL_INDICATORS_TABLE} t
        ON p.short_code = t.short_code AND p.stck_bsop_date = t.stck_bsop_date
    LEFT JOIN {CANDLE_PATTERNS_TABLE} cp
        ON p.short_code = cp.short_code AND p.stck_bsop_date = cp.stck_bsop_date
    WHERE p.short_code = :short_code
      AND p.stck_bsop_date BETWEEN :start_date AND :end_date
    ORDER BY p.stck_bsop_date ASC
"""

SELECT_CHART_STOCK_INFO: str = f"""
    SELECT
        COALESCE(k.korean_name, kd.korean_name) AS korean_name,
        CASE WHEN k.short_code IS NOT NULL THEN 'KOSPI' ELSE 'KOSDAQ' END AS market
    FROM (SELECT :short_code AS sc) AS s
    LEFT JOIN {KOSPI_TABLE}  k  ON k.short_code  = s.sc
    LEFT JOIN {KOSDAQ_TABLE} kd ON kd.short_code = s.sc
    LIMIT 1
"""

SELECT_STOCK_SEARCH: str = f"""
    SELECT * FROM (
        SELECT short_code, korean_name, 'KOSPI' AS market
        FROM {KOSPI_TABLE}
        WHERE korean_name LIKE :q OR short_code LIKE :q
        UNION ALL
        SELECT short_code, korean_name, 'KOSDAQ' AS market
        FROM {KOSDAQ_TABLE}
        WHERE korean_name LIKE :q OR short_code LIKE :q
    ) u
    ORDER BY
        -- 가나다순으로 두면 '삼성' 을 쳤을 때 '1Q 삼성전자선물…', 'ACE 삼성그룹…'
        -- 같은 ETF 가 앞을 차지하고 **정작 삼성전자가 안 보인다.**
        -- 정확히 일치 → 앞에서 시작 → 그 밖 순으로, 같은 등급이면 짧은 이름부터.
        CASE WHEN u.korean_name = :raw OR u.short_code = :raw THEN 0
             WHEN u.korean_name LIKE :prefix OR u.short_code LIKE :prefix THEN 1
             ELSE 2 END,
        CHAR_LENGTH(u.korean_name),
        u.korean_name
    LIMIT 20
"""

# ── 성과 분석 쿼리 ──────────────────────────────────────────────

SELECT_ANALYTICS_SUMMARY: str = f"""
    SELECT
        COUNT(*)                                                                     AS total_trades,
        SUM(CASE WHEN profit_loss_pct > 0 THEN 1 ELSE 0 END)                       AS win_count,
        SUM(CASE WHEN profit_loss_pct <= 0 THEN 1 ELSE 0 END)                      AS loss_count,
        COALESCE(SUM(profit_loss), 0)                                               AS total_pnl,
        COALESCE(AVG(profit_loss_pct), 0)                                           AS avg_pct,
        COALESCE(MAX(profit_loss_pct), 0)                                           AS best_pct,
        COALESCE(MIN(profit_loss_pct), 0)                                           AS worst_pct,
        COALESCE(AVG(CASE WHEN profit_loss_pct > 0 THEN profit_loss_pct END), 0)   AS avg_win_pct,
        COALESCE(AVG(CASE WHEN profit_loss_pct <= 0 THEN profit_loss_pct END), 0)  AS avg_loss_pct
    FROM {LIVE_TRADES_TABLE}
    WHERE trade_type = 'BUY'
      AND status IN ('EXECUTED', 'DRY_RUN')
      AND trade_date BETWEEN :start_date AND :end_date
"""

SELECT_ANALYTICS_DAILY: str = f"""
    SELECT
        trade_date,
        COUNT(*)                                                AS trade_count,
        SUM(CASE WHEN profit_loss_pct > 0 THEN 1 ELSE 0 END)  AS win_count,
        COALESCE(SUM(profit_loss), 0)                           AS daily_pnl,
        COALESCE(AVG(profit_loss_pct), 0)                       AS avg_pct
    FROM {LIVE_TRADES_TABLE}
    WHERE trade_type = 'BUY'
      AND status IN ('EXECUTED', 'DRY_RUN')
      AND trade_date BETWEEN :start_date AND :end_date
    GROUP BY trade_date
    ORDER BY trade_date ASC
"""

SELECT_ANALYTICS_BY_REASON: str = f"""
    SELECT
        COALESCE(sell_reason, 'UNKNOWN')  AS sell_reason,
        COUNT(*)                           AS cnt,
        COALESCE(SUM(profit_loss), 0)      AS total_pnl,
        COALESCE(AVG(profit_loss_pct), 0)  AS avg_pct
    FROM {LIVE_TRADES_TABLE}
    WHERE trade_type = 'BUY'
      AND status IN ('EXECUTED', 'DRY_RUN')
      AND trade_date BETWEEN :start_date AND :end_date
    GROUP BY sell_reason
    ORDER BY cnt DESC
"""

SELECT_ANALYTICS_MONTHLY: str = f"""
    SELECT
        DATE_FORMAT(trade_date, '%Y-%m')                        AS month,
        COUNT(*)                                                AS trade_count,
        SUM(CASE WHEN profit_loss_pct > 0 THEN 1 ELSE 0 END)  AS win_count,
        COALESCE(SUM(profit_loss), 0)                           AS monthly_pnl,
        COALESCE(AVG(profit_loss_pct), 0)                       AS avg_pct
    FROM {LIVE_TRADES_TABLE}
    WHERE trade_type = 'BUY'
      AND status IN ('EXECUTED', 'DRY_RUN')
      AND trade_date BETWEEN :start_date AND :end_date
    GROUP BY month
    ORDER BY month ASC
"""

SELECT_ANALYTICS_TOP_STOCKS: str = f"""
    SELECT
        short_code, korean_name,
        COUNT(*)                                                AS trade_count,
        SUM(CASE WHEN profit_loss_pct > 0 THEN 1 ELSE 0 END)  AS win_count,
        COALESCE(SUM(profit_loss), 0)                           AS total_pnl,
        COALESCE(AVG(profit_loss_pct), 0)                       AS avg_pct
    FROM {LIVE_TRADES_TABLE}
    WHERE trade_type = 'BUY'
      AND status IN ('EXECUTED', 'DRY_RUN')
      AND trade_date BETWEEN :start_date AND :end_date
    GROUP BY short_code, korean_name
    HAVING trade_count >= 1
    ORDER BY total_pnl DESC
    LIMIT 30
"""

# ── 스크리너 쿼리 ───────────────────────────────────────────────

SELECT_SCREENER: str = f"""
    SELECT
        p.short_code,
        COALESCE(k.korean_name, kd.korean_name)                         AS korean_name,
        CASE WHEN k.short_code IS NOT NULL THEN 'KOSPI' ELSE 'KOSDAQ' END AS market,
        p.stck_clpr                                                      AS close_price,
        p.prtt_rate                                                      AS change_rate,
        t.rsi_14,
        t.macd_line,
        t.macd_signal,
        t.macd_histogram,
        t.bb_position,
        t.sma_20,
        t.sma_60,
        t.stoch_k,
        t.stoch_d,
        t.complex_signal,
        t.complex_pattern_score                                          AS score
    FROM {DAILY_STOCK_PRICE_TABLE} p
    JOIN {TECHNICAL_INDICATORS_TABLE} t
        ON p.short_code = t.short_code AND p.stck_bsop_date = t.stck_bsop_date
    LEFT JOIN {KOSPI_TABLE}  k  ON k.short_code  = p.short_code
    LEFT JOIN {KOSDAQ_TABLE} kd ON kd.short_code = p.short_code
    WHERE p.stck_bsop_date = :base_date
      AND (:market    = 'ALL'  OR (CASE WHEN k.short_code IS NOT NULL THEN 'KOSPI' ELSE 'KOSDAQ' END) = :market)
      AND (:rsi_min   IS NULL  OR t.rsi_14 >= :rsi_min)
      AND (:rsi_max   IS NULL  OR t.rsi_14 <= :rsi_max)
      AND (:score_min IS NULL  OR t.complex_pattern_score >= :score_min)
      AND (:signal    = 'ALL'  OR t.complex_signal = :signal)
    ORDER BY t.complex_pattern_score DESC
    LIMIT 200
"""

SELECT_SCREENER_LATEST_DATE: str = f"""
    SELECT MAX(stck_bsop_date) AS latest_date
    FROM {TECHNICAL_INDICATORS_TABLE}
"""

# ── 해외선물 현재가 테이블 ──
FUTURES_PRICE_TABLE = "tb_futures_price"

CREATE_FUTURES_PRICE: str = f"""
    CREATE TABLE IF NOT EXISTS {FUTURES_PRICE_TABLE} (
        idx              BIGINT       NOT NULL AUTO_INCREMENT COMMENT '순번',
        item_code        VARCHAR(32)  NOT NULL COMMENT '종목코드',
        korean_name      VARCHAR(50)  NULL     COMMENT '종목한글명',
        exchange_code    VARCHAR(10)  NULL     COMMENT '거래소코드',
        proc_date        VARCHAR(8)   NULL     COMMENT '최종처리일자 (YYYYMMDD)',
        proc_time        VARCHAR(6)   NULL     COMMENT '최종처리시각 (HHMMSS)',
        open_price       DECIMAL(20,6) NULL    COMMENT '시가',
        high_price       DECIMAL(20,6) NULL    COMMENT '고가',
        low_price        DECIMAL(20,6) NULL    COMMENT '저가',
        last_price       DECIMAL(20,6) NULL    COMMENT '현재가(종가)',
        prev_price       DECIMAL(20,6) NULL    COMMENT '전일종가',
        sttl_price       DECIMAL(20,6) NULL    COMMENT '정산가',
        prev_diff_flag   VARCHAR(2)   NULL     COMMENT '전일대비구분',
        prev_diff_price  DECIMAL(20,6) NULL    COMMENT '전일대비가격',
        prev_diff_rate   DECIMAL(10,4) NULL    COMMENT '전일대비율(%)',
        vol              BIGINT       NULL     COMMENT '누적거래수량',
        last_qntt        BIGINT       NULL     COMMENT '체결량',
        bid_price        DECIMAL(20,6) NULL    COMMENT '매수1호가',
        bid_qntt         BIGINT       NULL     COMMENT '매수1수량',
        ask_price        DECIMAL(20,6) NULL    COMMENT '매도1호가',
        ask_qntt         BIGINT       NULL     COMMENT '매도1수량',
        tot_bid_qntt     BIGINT       NULL     COMMENT '총매수잔량',
        tot_ask_qntt     BIGINT       NULL     COMMENT '총매도잔량',
        trst_mgn         DECIMAL(20,6) NULL    COMMENT '증거금',
        tick_size        DECIMAL(20,6) NULL    COMMENT '틱사이즈',
        crc_cd           VARCHAR(10)  NULL     COMMENT '거래통화',
        expr_date        VARCHAR(8)   NULL     COMMENT '만기일',
        trd_to_date      VARCHAR(8)   NULL     COMMENT '최종거래일',
        remn_cnt         INT          NULL     COMMENT '잔존일수',
        open_date        VARCHAR(8)   NULL     COMMENT '장개시일자',
        open_time        VARCHAR(6)   NULL     COMMENT '장개시시각',
        close_date       VARCHAR(8)   NULL     COMMENT '장종료일자',
        close_time       VARCHAR(6)   NULL     COMMENT '장종료시각',
        sbsnsdate        VARCHAR(8)   NULL     COMMENT '영업일자',
        collected_at     DATETIME     DEFAULT CURRENT_TIMESTAMP COMMENT '수집시간',
        PRIMARY KEY (idx),
        UNIQUE KEY uk_item_proc (item_code, proc_date, proc_time),
        INDEX idx_proc_date (proc_date),
        INDEX idx_item_code (item_code),
        INDEX idx_collected_at (collected_at)
    ) COMMENT='해외선물 현재가 수집 테이블';
"""

UPSERT_FUTURES_PRICE: str = f"""
    INSERT INTO {FUTURES_PRICE_TABLE} (
        item_code, korean_name, exchange_code,
        proc_date, proc_time, open_price, high_price, low_price, last_price,
        prev_price, sttl_price, prev_diff_flag, prev_diff_price, prev_diff_rate,
        vol, last_qntt, bid_price, bid_qntt, ask_price, ask_qntt,
        tot_bid_qntt, tot_ask_qntt, trst_mgn, tick_size, crc_cd,
        expr_date, trd_to_date, remn_cnt,
        open_date, open_time, close_date, close_time, sbsnsdate, collected_at
    ) VALUES (
        :item_code, :korean_name, :exchange_code,
        :proc_date, :proc_time, :open_price, :high_price, :low_price, :last_price,
        :prev_price, :sttl_price, :prev_diff_flag, :prev_diff_price, :prev_diff_rate,
        :vol, :last_qntt, :bid_price, :bid_qntt, :ask_price, :ask_qntt,
        :tot_bid_qntt, :tot_ask_qntt, :trst_mgn, :tick_size, :crc_cd,
        :expr_date, :trd_to_date, :remn_cnt,
        :open_date, :open_time, :close_date, :close_time, :sbsnsdate, :collected_at
    )
    ON DUPLICATE KEY UPDATE
        korean_name      = VALUES(korean_name),
        exchange_code    = VALUES(exchange_code),
        open_price       = VALUES(open_price),
        high_price       = VALUES(high_price),
        low_price        = VALUES(low_price),
        last_price       = VALUES(last_price),
        prev_price       = VALUES(prev_price),
        sttl_price       = VALUES(sttl_price),
        prev_diff_flag   = VALUES(prev_diff_flag),
        prev_diff_price  = VALUES(prev_diff_price),
        prev_diff_rate   = VALUES(prev_diff_rate),
        vol              = VALUES(vol),
        last_qntt        = VALUES(last_qntt),
        bid_price        = VALUES(bid_price),
        bid_qntt         = VALUES(bid_qntt),
        ask_price        = VALUES(ask_price),
        ask_qntt         = VALUES(ask_qntt),
        tot_bid_qntt     = VALUES(tot_bid_qntt),
        tot_ask_qntt     = VALUES(tot_ask_qntt),
        trst_mgn         = VALUES(trst_mgn),
        tick_size        = VALUES(tick_size),
        crc_cd           = VALUES(crc_cd),
        expr_date        = VALUES(expr_date),
        trd_to_date      = VALUES(trd_to_date),
        remn_cnt         = VALUES(remn_cnt),
        open_date        = VALUES(open_date),
        open_time        = VALUES(open_time),
        close_date       = VALUES(close_date),
        close_time       = VALUES(close_time),
        sbsnsdate        = VALUES(sbsnsdate),
        collected_at     = VALUES(collected_at)
"""

SELECT_FUTURES_PRICE_LATEST: str = f"""
    SELECT
        fp.item_code, fp.korean_name, fp.exchange_code,
        fp.proc_date, fp.proc_time,
        fp.open_price, fp.high_price, fp.low_price, fp.last_price,
        fp.prev_price, fp.sttl_price,
        fp.prev_diff_flag, fp.prev_diff_price, fp.prev_diff_rate,
        fp.vol, fp.bid_price, fp.bid_qntt, fp.ask_price, fp.ask_qntt,
        fp.trst_mgn, fp.tick_size, fp.crc_cd,
        fp.expr_date, fp.trd_to_date, fp.remn_cnt,
        fp.collected_at
    FROM {FUTURES_PRICE_TABLE} fp
    INNER JOIN (
        SELECT item_code, MAX(collected_at) AS max_at
        FROM {FUTURES_PRICE_TABLE}
        GROUP BY item_code
    ) latest ON fp.item_code = latest.item_code AND fp.collected_at = latest.max_at
    ORDER BY fp.exchange_code, fp.item_code
"""

SELECT_FUTURES_FOR_BATCH: str = f"""
    SELECT item_code, korean_name, exchange_code
    FROM {FUTURES_TABLE}
    WHERE most_traded_yn = '1'
    ORDER BY exchange_code, item_code
"""

# ──────────────────────────────────────────────────────────────
# 해외옵션 종목 마스터 (focode.mst / fostkcode.mst)
# focode.mst    = 해외지수옵션   → tb_overseas_index_options_info
# fostkcode.mst = 해외주식옵션   → tb_overseas_stock_options_info
# 두 파일의 바이트 레이아웃은 동일 (해외옵션정보.h / 해외주식옵션정보.h 참조)
# ──────────────────────────────────────────────────────────────

# 해외지수옵션 (focode.mst)
INDEX_OPTIONS_TABLE = "tb_overseas_index_options_info"

CREATE_INDEX_OPTIONS_TABLE: str = f"""
    CREATE TABLE IF NOT EXISTS {INDEX_OPTIONS_TABLE} (
        idx                     BIGINT NOT NULL AUTO_INCREMENT COMMENT '순번',
        item_code               VARCHAR(32) NOT NULL COMMENT '종목코드 (UNIQ-KEY)',
        auto_order_yn           CHAR(1)     COMMENT '서버자동주문 가능 여부',
        twap_order_yn           CHAR(1)     COMMENT 'TWAP 주문 가능 여부',
        economic_index_order_yn CHAR(1)     COMMENT '경제지표 주문 가능 여부',
        sub_exchange_code       VARCHAR(2)  COMMENT '서브 거래소 코드',
        korean_name             VARCHAR(100) COMMENT '종목한글명',
        exchange_code           VARCHAR(10) COMMENT '거래소코드',
        item_type_code          VARCHAR(10) COMMENT '품목코드',
        item_type               VARCHAR(3)  COMMENT '품목종류(1:지수옵션 2:주식옵션M 3:통화옵션 4:금리옵션 5:주식옵션W)',
        display_decimal         VARCHAR(5)  COMMENT '출력 소수점',
        calc_decimal            VARCHAR(5)  COMMENT '계산 소수점',
        tick_size               VARCHAR(14) COMMENT '틱사이즈',
        tick_value              VARCHAR(14) COMMENT '틱가치',
        contract_size           VARCHAR(10) COMMENT '계약크기',
        price_notation          VARCHAR(4)  COMMENT '가격표시진법',
        conversion_multiplier   VARCHAR(10) COMMENT '환산승수',
        option_symbol           CHAR(1)     COMMENT '옵션구분 C:콜 P:풋',
        strike_price            VARCHAR(20) COMMENT '행사가',
        underlying_instr        VARCHAR(10) COMMENT '기초자산코드',
        underlying_asset        VARCHAR(32) COMMENT '기초자산명',
        reference_asset         VARCHAR(32) COMMENT '참조자산 Index명',
        inc_tick_price          VARCHAR(19) COMMENT '틱사이즈변경가',
        inc_tick_size           VARCHAR(5)  COMMENT '틱사이즈변경',
        `year_month`            VARCHAR(6)  COMMENT '연월',
        atm_flag                CHAR(1)     COMMENT 'A:ATM I:ITM O:OTM',
        near_flag               CHAR(1)     COMMENT '최근월물여부 0:원월물 1:최근월물',
        created_at              DATETIME    DEFAULT CURRENT_TIMESTAMP,
        updated_at              DATETIME    DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        PRIMARY KEY (idx),
        UNIQUE KEY uk_item_code (item_code)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='해외지수옵션 종목 마스터'
"""

UPSERT_INDEX_OPTIONS: str = f"""
    INSERT INTO {INDEX_OPTIONS_TABLE} (
        item_code, auto_order_yn, twap_order_yn, economic_index_order_yn,
        sub_exchange_code, korean_name, exchange_code, item_type_code, item_type,
        display_decimal, calc_decimal, tick_size, tick_value, contract_size,
        price_notation, conversion_multiplier, option_symbol, strike_price,
        underlying_instr, underlying_asset, reference_asset,
        inc_tick_price, inc_tick_size, `year_month`, atm_flag, near_flag
    ) VALUES (
        :item_code, :auto_order_yn, :twap_order_yn, :economic_index_order_yn,
        :sub_exchange_code, :korean_name, :exchange_code, :item_type_code, :item_type,
        :display_decimal, :calc_decimal, :tick_size, :tick_value, :contract_size,
        :price_notation, :conversion_multiplier, :option_symbol, :strike_price,
        :underlying_instr, :underlying_asset, :reference_asset,
        :inc_tick_price, :inc_tick_size, :year_month, :atm_flag, :near_flag
    )
    ON DUPLICATE KEY UPDATE
        auto_order_yn           = VALUES(auto_order_yn),
        twap_order_yn           = VALUES(twap_order_yn),
        economic_index_order_yn = VALUES(economic_index_order_yn),
        sub_exchange_code       = VALUES(sub_exchange_code),
        korean_name             = VALUES(korean_name),
        exchange_code           = VALUES(exchange_code),
        item_type_code          = VALUES(item_type_code),
        item_type               = VALUES(item_type),
        display_decimal         = VALUES(display_decimal),
        calc_decimal            = VALUES(calc_decimal),
        tick_size               = VALUES(tick_size),
        tick_value              = VALUES(tick_value),
        contract_size           = VALUES(contract_size),
        price_notation          = VALUES(price_notation),
        conversion_multiplier   = VALUES(conversion_multiplier),
        option_symbol           = VALUES(option_symbol),
        strike_price            = VALUES(strike_price),
        underlying_instr        = VALUES(underlying_instr),
        underlying_asset        = VALUES(underlying_asset),
        reference_asset         = VALUES(reference_asset),
        inc_tick_price          = VALUES(inc_tick_price),
        inc_tick_size           = VALUES(inc_tick_size),
        `year_month`            = VALUES(`year_month`),
        atm_flag                = VALUES(atm_flag),
        near_flag               = VALUES(near_flag)
"""

# 해외주식옵션 (fostkcode.mst) — 레이아웃 동일, 테이블명만 다름
STOCK_OPTIONS_TABLE = "tb_overseas_stock_options_info"

CREATE_STOCK_OPTIONS_TABLE: str = CREATE_INDEX_OPTIONS_TABLE.replace(
    INDEX_OPTIONS_TABLE, STOCK_OPTIONS_TABLE
).replace("해외지수옵션", "해외주식옵션")

UPSERT_STOCK_OPTIONS: str = UPSERT_INDEX_OPTIONS.replace(INDEX_OPTIONS_TABLE, STOCK_OPTIONS_TABLE)

SELECT_NEAR_INDEX_OPTIONS: str = f"""
    SELECT item_code, korean_name, exchange_code, option_symbol, strike_price, `year_month`
    FROM {INDEX_OPTIONS_TABLE}
    WHERE near_flag = '1'
    ORDER BY exchange_code, option_symbol, strike_price
"""

SELECT_NEAR_STOCK_OPTIONS: str = f"""
    SELECT item_code, korean_name, exchange_code, option_symbol, strike_price, `year_month`
    FROM {STOCK_OPTIONS_TABLE}
    WHERE near_flag = '1'
    ORDER BY exchange_code, option_symbol, strike_price
"""

# ──────────────────────────────────────────────────────────────
# 해외선물 분봉 (inquire-time-futurechartprice)
# KIS TR_ID: HHDFC55020000 (inquire-time-futurechartprice)
# ──────────────────────────────────────────────────────────────

FUTURES_MINUTE_TABLE = "tb_futures_minute_candles"

CREATE_FUTURES_MINUTE_TABLE: str = f"""
    CREATE TABLE IF NOT EXISTS {FUTURES_MINUTE_TABLE} (
        idx          BIGINT NOT NULL AUTO_INCREMENT COMMENT '순번',
        item_code    VARCHAR(32) NOT NULL COMMENT '종목코드',
        trade_date   CHAR(8)     NOT NULL COMMENT '거래일자 YYYYMMDD',
        trade_time   CHAR(6)     NOT NULL COMMENT '거래시간 HHmmss',
        open_price   DECIMAL(20,6) COMMENT '시가',
        high_price   DECIMAL(20,6) COMMENT '고가',
        low_price    DECIMAL(20,6) COMMENT '저가',
        close_price  DECIMAL(20,6) COMMENT '종가',
        volume       BIGINT        COMMENT '거래량',
        acml_volume  BIGINT        COMMENT '누적거래량',
        collected_at DATETIME     DEFAULT CURRENT_TIMESTAMP COMMENT '수집일시',
        PRIMARY KEY (idx),
        UNIQUE KEY uk_item_time (item_code, trade_date, trade_time)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='해외선물 분봉'
"""

UPSERT_FUTURES_MINUTE: str = f"""
    INSERT INTO {FUTURES_MINUTE_TABLE}
        (item_code, trade_date, trade_time,
         open_price, high_price, low_price, close_price,
         volume, acml_volume, collected_at)
    VALUES
        (:item_code, :trade_date, :trade_time,
         :open_price, :high_price, :low_price, :close_price,
         :volume, :acml_volume, :collected_at)
    ON DUPLICATE KEY UPDATE
        open_price   = VALUES(open_price),
        high_price   = VALUES(high_price),
        low_price    = VALUES(low_price),
        close_price  = VALUES(close_price),
        volume       = VALUES(volume),
        acml_volume  = VALUES(acml_volume),
        collected_at = VALUES(collected_at)
"""

SELECT_FUTURES_MINUTE_LATEST: str = f"""
    SELECT trade_date, trade_time
    FROM {FUTURES_MINUTE_TABLE}
    WHERE item_code = :item_code
    ORDER BY trade_date DESC, trade_time DESC
    LIMIT 1
"""

# ──────────────────────────────────────────────────────────────
# 매매내역 (tb_trade_history)
#
# 설계 원칙:
#   - 매수-매도 한 쌍을 한 행으로 관리 (tb_live_trades와 달리)
#   - 매수 시 INSERT(status=HOLDING) → 매도 시 UPDATE(status=CLOSED)
#   - 수수료·세금 포함 순손익(net_pnl) 계산
#   - LIVE / DRY_RUN / BACKTEST 모드 구분
# ──────────────────────────────────────────────────────────────

TRADE_HISTORY_TABLE = "tb_trade_history"

CREATE_TRADE_HISTORY: str = f"""
    CREATE TABLE IF NOT EXISTS {TRADE_HISTORY_TABLE} (
        trade_id        BIGINT       NOT NULL AUTO_INCREMENT COMMENT '매매 ID (PK)',
        account_no      VARCHAR(20)  COMMENT '계좌번호',
        short_code      VARCHAR(10)  NOT NULL COMMENT '종목코드',
        korean_name     VARCHAR(100) COMMENT '종목명',
        market          VARCHAR(10)  COMMENT '시장구분 KOSPI/KOSDAQ',
        strategy_name   VARCHAR(50)  COMMENT '전략명',
        strategy_score  INT          DEFAULT 0 COMMENT '전략 스코어',

        -- 매수
        buy_date        DATE         NOT NULL COMMENT '매수일자',
        buy_time        VARCHAR(6)   COMMENT '매수시간 HHmmss',
        buy_order_id    VARCHAR(50)  COMMENT '매수 KIS 주문번호',
        buy_order_qty   INT          NOT NULL DEFAULT 0 COMMENT '매수주문수량',
        buy_order_price DECIMAL(14,2) DEFAULT 0 COMMENT '매수주문가(기준가)',
        buy_exec_price  DECIMAL(14,2) DEFAULT 0 COMMENT '매수체결가',
        buy_exec_qty    INT          DEFAULT 0 COMMENT '매수체결수량',
        buy_amount      DECIMAL(18,2) DEFAULT 0 COMMENT '매수금액 (체결가 x 수량)',
        buy_commission  DECIMAL(12,2) DEFAULT 0 COMMENT '매수 수수료',

        -- 목표/손절
        target_price    DECIMAL(14,2) DEFAULT 0 COMMENT '목표가',
        stop_price      DECIMAL(14,2) DEFAULT 0 COMMENT '손절가',

        -- 매도
        sell_date       DATE         COMMENT '매도일자',
        sell_time       VARCHAR(6)   COMMENT '매도시간 HHmmss',
        sell_order_id   VARCHAR(50)  COMMENT '매도 KIS 주문번호',
        sell_order_qty  INT          DEFAULT 0 COMMENT '매도주문수량',
        sell_exec_price DECIMAL(14,2) DEFAULT 0 COMMENT '매도체결가',
        sell_exec_qty   INT          DEFAULT 0 COMMENT '매도체결수량',
        sell_amount     DECIMAL(18,2) DEFAULT 0 COMMENT '매도금액',
        sell_commission DECIMAL(12,2) DEFAULT 0 COMMENT '매도 수수료',
        sell_tax        DECIMAL(12,2) DEFAULT 0 COMMENT '매도 세금 (증권거래세+농특세)',
        sell_reason     VARCHAR(20)  COMMENT '청산사유 TARGET/STOP/TIME_CLOSE/MANUAL',

        -- 손익
        gross_pnl       DECIMAL(16,2) DEFAULT 0 COMMENT '총손익 (매도금액-매수금액)',
        net_pnl         DECIMAL(16,2) DEFAULT 0 COMMENT '순손익 (gross-수수료-세금)',
        pnl_pct         DECIMAL(8,4)  DEFAULT 0 COMMENT '수익률(%)',
        holding_days    INT           DEFAULT 0 COMMENT '보유일수',

        -- 상태
        status          VARCHAR(20)  DEFAULT 'HOLDING'  COMMENT '상태 HOLDING/CLOSED/CANCELLED',
        trade_mode      VARCHAR(10)  DEFAULT 'LIVE'     COMMENT '거래모드 LIVE/DRY_RUN/BACKTEST',
        memo            VARCHAR(200) COMMENT '비고',

        created_at      DATETIME     DEFAULT CURRENT_TIMESTAMP     COMMENT '생성시간',
        updated_at      DATETIME     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '수정시간',

        PRIMARY KEY (trade_id),
        INDEX idx_buy_date    (buy_date),
        INDEX idx_sell_date   (sell_date),
        INDEX idx_short_code  (short_code),
        INDEX idx_status      (status),
        INDEX idx_trade_mode  (trade_mode),
        INDEX idx_strategy    (strategy_name),
        INDEX idx_buy_order   (buy_order_id),
        INDEX idx_sell_order  (sell_order_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='매매내역 (매수-매도 쌍)'
"""

# ── 매수 시 INSERT ──
INSERT_TRADE_BUY: str = f"""
    INSERT INTO {TRADE_HISTORY_TABLE} (
        account_no, short_code, korean_name, market,
        strategy_name, strategy_score,
        buy_date, buy_time, buy_order_id,
        buy_order_qty, buy_order_price, buy_exec_price, buy_exec_qty,
        buy_amount, buy_commission,
        target_price, stop_price,
        status, trade_mode, memo
    ) VALUES (
        :account_no, :short_code, :korean_name, :market,
        :strategy_name, :strategy_score,
        :buy_date, :buy_time, :buy_order_id,
        :buy_order_qty, :buy_order_price, :buy_exec_price, :buy_exec_qty,
        :buy_amount, :buy_commission,
        :target_price, :stop_price,
        :status, :trade_mode, :memo
    )
"""

# ── 매도 시 UPDATE ──
UPDATE_TRADE_SELL: str = f"""
    UPDATE {TRADE_HISTORY_TABLE}
    SET
        sell_date       = :sell_date,
        sell_time       = :sell_time,
        sell_order_id   = :sell_order_id,
        sell_order_qty  = :sell_order_qty,
        sell_exec_price = :sell_exec_price,
        sell_exec_qty   = :sell_exec_qty,
        sell_amount     = :sell_amount,
        sell_commission = :sell_commission,
        sell_tax        = :sell_tax,
        sell_reason     = :sell_reason,
        gross_pnl       = :gross_pnl,
        net_pnl         = :net_pnl,
        pnl_pct         = :pnl_pct,
        holding_days    = :holding_days,
        status          = 'CLOSED',
        updated_at      = NOW()
    WHERE trade_id = :trade_id
"""

# ── 보유 중 종목 조회 ──
SELECT_HOLDING_TRADES: str = f"""
    SELECT
        trade_id, account_no, short_code, korean_name, market,
        strategy_name, strategy_score,
        buy_date, buy_time, buy_exec_price, buy_exec_qty, buy_amount,
        target_price, stop_price, trade_mode
    FROM {TRADE_HISTORY_TABLE}
    WHERE status = 'HOLDING'
      AND trade_mode = :trade_mode
    ORDER BY buy_date DESC, buy_time DESC
"""

# ── 오늘 매매내역 조회 ──
SELECT_TODAY_TRADES: str = f"""
    SELECT
        trade_id, short_code, korean_name, market,
        strategy_name, strategy_score,
        buy_date, buy_exec_price, buy_exec_qty, buy_amount, buy_commission,
        target_price, stop_price,
        sell_date, sell_exec_price, sell_reason,
        gross_pnl, net_pnl, pnl_pct, holding_days,
        status, trade_mode
    FROM {TRADE_HISTORY_TABLE}
    WHERE (buy_date = :trade_date OR sell_date = :trade_date)
      AND trade_mode = :trade_mode
    ORDER BY buy_date DESC, trade_id DESC
"""

# ── 기간별 손익 요약 ──
SELECT_TRADE_PNL_SUMMARY: str = f"""
    SELECT
        COUNT(*)                          AS total_trades,
        SUM(CASE WHEN net_pnl > 0 THEN 1 ELSE 0 END) AS win_count,
        SUM(CASE WHEN net_pnl <= 0 THEN 1 ELSE 0 END) AS lose_count,
        ROUND(SUM(net_pnl), 2)           AS total_net_pnl,
        ROUND(AVG(net_pnl), 2)           AS avg_net_pnl,
        ROUND(MAX(net_pnl), 2)           AS max_profit,
        ROUND(MIN(net_pnl), 2)           AS max_loss,
        ROUND(AVG(pnl_pct), 4)           AS avg_pnl_pct,
        ROUND(AVG(holding_days), 1)      AS avg_holding_days,
        ROUND(
            SUM(CASE WHEN net_pnl > 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2
        )                                AS win_rate_pct
    FROM {TRADE_HISTORY_TABLE}
    WHERE status = 'CLOSED'
      AND trade_mode = :trade_mode
      AND sell_date BETWEEN :from_date AND :to_date
"""

# ── 종목별 손익 요약 ──
SELECT_TRADE_PNL_BY_STOCK: str = f"""
    SELECT
        short_code, korean_name,
        COUNT(*)                 AS trade_count,
        ROUND(SUM(net_pnl), 2)  AS total_net_pnl,
        ROUND(AVG(pnl_pct), 4)  AS avg_pnl_pct,
        SUM(CASE WHEN net_pnl > 0 THEN 1 ELSE 0 END) AS win_count
    FROM {TRADE_HISTORY_TABLE}
    WHERE status = 'CLOSED'
      AND trade_mode = :trade_mode
      AND sell_date BETWEEN :from_date AND :to_date
    GROUP BY short_code, korean_name
    ORDER BY total_net_pnl DESC
"""

# ── trade_id로 단건 조회 ──
SELECT_TRADE_BY_ID: str = f"""
    SELECT * FROM {TRADE_HISTORY_TABLE}
    WHERE trade_id = :trade_id
"""

# ── buy_order_id로 조회 (체결 콜백용) ──
SELECT_TRADE_BY_BUY_ORDER: str = f"""
    SELECT trade_id, short_code, korean_name, buy_exec_price, buy_exec_qty,
           buy_amount, target_price, stop_price, status
    FROM {TRADE_HISTORY_TABLE}
    WHERE buy_order_id = :buy_order_id
      AND status = 'HOLDING'
    LIMIT 1
"""

# ── 기간별 매매내역 리스트 (웹 UI용) ──
SELECT_TRADE_HISTORY_LIST: str = f"""
    SELECT
        trade_id, short_code, korean_name, market,
        strategy_name, strategy_score,
        buy_date, buy_time, buy_exec_price, buy_exec_qty, buy_amount, buy_commission,
        target_price, stop_price,
        sell_date, sell_time, sell_exec_price, sell_exec_qty, sell_amount,
        sell_reason,
        gross_pnl, net_pnl, pnl_pct, holding_days,
        status, trade_mode, memo, created_at
    FROM {TRADE_HISTORY_TABLE}
    WHERE trade_mode = :trade_mode
      AND (:from_date IS NULL OR buy_date >= :from_date)
      AND (:to_date IS NULL OR buy_date <= :to_date)
      AND (:status IS NULL OR status = :status)
    ORDER BY buy_date DESC, trade_id DESC
    LIMIT :limit OFFSET :offset
"""

# ── 종목 조회 페이지 SQL ──────────────────────────────────────────

SELECT_STOCKS_LIST: str = f"""
    SELECT
        s.short_code,
        s.korean_name,
        s.market,
        s.sector,
        s.market_cap,
        s.market_cap_scale,
        s.listing_date,
        p.stck_clpr      AS close_price,
        p.prdy_vrss_sign AS change_sign,
        p.prtt_rate      AS change_rate,
        p.acml_vol       AS volume,
        p.acml_tr_pbmn   AS trading_value,
        t.rsi_14,
        t.complex_signal
    FROM (
        SELECT short_code, korean_name, 'KOSPI' AS market,
               index_sector_medium_category AS sector,
               market_cap, market_cap_scale, listing_date
        FROM {KOSPI_TABLE}
        WHERE short_code IS NOT NULL
        UNION ALL
        SELECT short_code, korean_name, 'KOSDAQ' AS market,
               index_sector_medium_category AS sector,
               market_cap, market_cap_scale, listing_date
        FROM {KOSDAQ_TABLE}
        WHERE short_code IS NOT NULL
    ) s
    LEFT JOIN {DAILY_STOCK_PRICE_TABLE} p
        ON s.short_code = p.short_code AND p.stck_bsop_date = :base_date
    LEFT JOIN {TECHNICAL_INDICATORS_TABLE} t
        ON s.short_code = t.short_code AND t.stck_bsop_date = :base_date
    WHERE (:q IS NULL OR s.korean_name LIKE :q OR s.short_code LIKE :q)
      AND (:market = 'ALL' OR s.market = :market)
      AND (:sector IS NULL OR s.sector = :sector)
"""
# 예전엔 여기에 `LIMIT 3000` 이 박혀 있었다. 호출부(web/app.py)는 전체를 받아
# `total = len(rows)` 로 세고 파이썬에서 페이징하므로, **이 LIMIT 은 total 까지
# 3000 으로 만들어 버린다.** 실제 종목은 4,608 건이라 화면은 1,608 건을 보여주지
# 않으면서 "전체 3000건" 이라고 말하고 있었다 — 잘림을 알아챌 단서가 응답 어디에도
# 없었다. 여기에 상한을 두려면 반드시 별도의 COUNT 로 total 을 따로 세야 한다.

SELECT_STOCK_DETAIL: str = f"""
    SELECT
        s.short_code,
        s.korean_name,
        s.market,
        s.sector_large,
        s.sector_medium,
        s.sector_small,
        s.market_cap,
        s.market_cap_scale,
        s.listing_date,
        s.listed_shares,
        s.capital_stock,
        s.par_value,
        s.ipo_price,
        s.revenue,
        s.operating_income,
        s.ordinary_income,
        s.net_income,
        s.roe,
        s.base_year_month,
        s.fiscal_year_end_month,
        p.stck_clpr      AS close_price,
        p.stck_oprc      AS open_price,
        p.stck_hgpr      AS high_price,
        p.stck_lwpr      AS low_price,
        p.prdy_vrss      AS price_change,
        p.prdy_vrss_sign AS change_sign,
        p.prtt_rate      AS change_rate,
        p.acml_vol       AS volume,
        p.acml_tr_pbmn   AS trading_value,
        p.stck_bsop_date AS price_date,
        t.rsi_14, t.rsi_signal,
        t.macd_cross,
        t.macd_line, t.macd_signal AS macd_sig_line, t.macd_histogram,
        t.bb_position, t.bb_upper_20, t.bb_lower_20, t.bb_middle_20,
        t.sma_20, t.sma_60, t.sma_120,
        t.complex_signal, t.complex_pattern_score,
        t.price_vs_cloud, t.volume_ratio, t.adx_14,
        t.stoch_k, t.stoch_d,
        cp.trade_signal  AS candle_signal,
        cp.candle_type,
        cp.signal_strength AS candle_strength
    FROM (
        SELECT short_code, korean_name, 'KOSPI' AS market,
               index_sector_large_category AS sector_large,
               index_sector_medium_category AS sector_medium,
               index_sector_small_category AS sector_small,
               market_cap, market_cap_scale, listing_date,
               listed_shares_thousands AS listed_shares,
               capital_stock, par_value, ipo_price,
               revenue, operating_income, ordinary_income, net_income, roe,
               base_year_month, fiscal_year_end_month
        FROM {KOSPI_TABLE}
        WHERE short_code = :short_code
        UNION ALL
        SELECT short_code, korean_name, 'KOSDAQ' AS market,
               index_sector_large_category AS sector_large,
               index_sector_medium_category AS sector_medium,
               index_sector_small_category AS sector_small,
               market_cap, market_cap_scale, listing_date,
               listed_shares_thousands AS listed_shares,
               capital_stock, par_value, ipo_price,
               revenue, operating_income, ordinary_income, net_income, roe,
               base_year_month, fiscal_year_end_month
        FROM {KOSDAQ_TABLE}
        WHERE short_code = :short_code
    ) s
    LEFT JOIN {DAILY_STOCK_PRICE_TABLE} p
        ON s.short_code = p.short_code
        AND p.stck_bsop_date = (
            SELECT MAX(stck_bsop_date)
            FROM {DAILY_STOCK_PRICE_TABLE}
            WHERE short_code = :short_code
        )
    LEFT JOIN {TECHNICAL_INDICATORS_TABLE} t
        ON s.short_code = t.short_code AND t.stck_bsop_date = p.stck_bsop_date
    LEFT JOIN {CANDLE_PATTERNS_TABLE} cp
        ON s.short_code = cp.short_code AND cp.stck_bsop_date = p.stck_bsop_date
    LIMIT 1
"""

SELECT_STOCK_SECTORS: str = f"""
    SELECT DISTINCT sector
    FROM (
        SELECT index_sector_medium_category AS sector
        FROM {KOSPI_TABLE}
        WHERE index_sector_medium_category IS NOT NULL
          AND index_sector_medium_category != ''
        UNION
        SELECT index_sector_medium_category AS sector
        FROM {KOSDAQ_TABLE}
        WHERE index_sector_medium_category IS NOT NULL
          AND index_sector_medium_category != ''
    ) s
    WHERE sector IS NOT NULL AND sector != ''
    ORDER BY sector
"""

# ── 배치 실행 이력 테이블 ──────────────────────────────────────────
BATCH_RUN_LOG_TABLE = "tb_batch_run_log"

CREATE_BATCH_RUN_LOG: str = f"""
    CREATE TABLE IF NOT EXISTS {BATCH_RUN_LOG_TABLE} (
        idx           BIGINT       NOT NULL AUTO_INCREMENT COMMENT '순번',
        run_id        VARCHAR(40)  NOT NULL COMMENT '실행 그룹 ID',
        step          VARCHAR(30)  NOT NULL COMMENT '배치 단계명',
        status        VARCHAR(10)  NOT NULL COMMENT 'OK/FAIL/SKIP',
        detail        TEXT         NULL     COMMENT '결과 상세',
        triggered_by  VARCHAR(20)  NOT NULL DEFAULT 'cron' COMMENT '실행 주체 (web/cron)',
        started_at    DATETIME     NOT NULL COMMENT '단계 시작 시각',
        finished_at   DATETIME     NULL     COMMENT '단계 종료 시각',
        elapsed_sec   DECIMAL(10,2) NULL    COMMENT '소요 시간(초)',
        created_at    DATETIME     DEFAULT CURRENT_TIMESTAMP COMMENT '기록 생성시간',
        PRIMARY KEY (idx),
        INDEX idx_run_id (run_id),
        INDEX idx_started_at (started_at DESC)
    ) COMMENT='종합 배치 실행 이력';
"""

INSERT_BATCH_RUN_STEP: str = f"""
    INSERT INTO {BATCH_RUN_LOG_TABLE}
        (run_id, step, status, detail, triggered_by, started_at, finished_at, elapsed_sec)
    VALUES
        (:run_id, :step, :status, :detail, :triggered_by, :started_at, :finished_at, :elapsed_sec)
"""

SELECT_BATCH_RUN_HISTORY: str = f"""
    SELECT
        run_id,
        MIN(triggered_by)  AS triggered_by,
        MIN(started_at)    AS started_at,
        MAX(finished_at)   AS finished_at,
        COUNT(*)                                  AS total_steps,
        SUM(CASE WHEN status = 'OK'   THEN 1 ELSE 0 END) AS ok_count,
        SUM(CASE WHEN status = 'FAIL' THEN 1 ELSE 0 END) AS fail_count,
        SUM(CASE WHEN status = 'SKIP' THEN 1 ELSE 0 END) AS skip_count,
        GROUP_CONCAT(step ORDER BY idx SEPARATOR ',') AS steps
    FROM {BATCH_RUN_LOG_TABLE}
    GROUP BY run_id
    ORDER BY MIN(started_at) DESC
    LIMIT :limit
"""

SELECT_BATCH_RUN_STEPS: str = f"""
    SELECT step, status, detail, triggered_by, started_at, finished_at, elapsed_sec
    FROM {BATCH_RUN_LOG_TABLE}
    WHERE run_id = :run_id
    ORDER BY idx ASC
"""

# ── 백테스트 실행 이력 ──────────────────────────────────────────
#
# 거래 내역(tb_backtest_results)은 dry_run=False 일 때만 남는다. 그런데 화면에서 돌리는
# 백테스트는 기본이 dry_run=True 라 **결과가 프로세스 메모리에만** 있었다.
# 컨테이너를 재시작하면 사라지고, 전략끼리 비교할 방법도 없었다(실제로 방금 겪었다).
# 여기서는 **실행 요약 한 줄**만 남긴다 — 가볍고, 비교에는 그거면 된다.
BACKTEST_RUNS_TABLE = "tb_backtest_runs"

CREATE_BACKTEST_RUNS: str = f"""
    CREATE TABLE IF NOT EXISTS {BACKTEST_RUNS_TABLE} (
        idx             BIGINT       NOT NULL AUTO_INCREMENT COMMENT '순번',
        strategy_id     VARCHAR(60)  NOT NULL COMMENT '전략 ID',
        strategy_name   VARCHAR(120) NULL     COMMENT '전략 이름(당시)',
        start_date      DATE         NOT NULL COMMENT '백테스트 시작일',
        end_date        DATE         NOT NULL COMMENT '백테스트 종료일',
        dry_run         TINYINT(1)   NOT NULL DEFAULT 1 COMMENT 'DB 저장 없이 돌렸는가',
        total_trades    INT          NULL     COMMENT '거래 수',
        win_rate        DECIMAL(5,2) NULL     COMMENT '승률(%)',
        avg_pnl_rate    DECIMAL(8,3) NULL     COMMENT '거래당 평균 손익률(%)',
        total_pnl       DECIMAL(18,2) NULL    COMMENT '순손익 합계(1주 기준)',
        max_drawdown    DECIMAL(18,2) NULL    COMMENT '최대 낙폭',
        config_json     TEXT         NULL     COMMENT '실행 당시 전략 설정',
        elapsed_sec     DECIMAL(10,2) NULL    COMMENT '소요 시간(초)',
        created_at      DATETIME     NOT NULL COMMENT '실행 시각',
        PRIMARY KEY (idx),
        KEY idx_strategy_created (strategy_id, created_at)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='백테스트 실행 요약'
"""

INSERT_BACKTEST_RUN: str = f"""
    INSERT INTO {BACKTEST_RUNS_TABLE} (
        strategy_id, strategy_name, start_date, end_date, dry_run,
        total_trades, win_rate, avg_pnl_rate, total_pnl, max_drawdown,
        config_json, elapsed_sec, created_at
    ) VALUES (
        :strategy_id, :strategy_name, :start_date, :end_date, :dry_run,
        :total_trades, :win_rate, :avg_pnl_rate, :total_pnl, :max_drawdown,
        :config_json, :elapsed_sec, :created_at
    )
"""

SELECT_BACKTEST_RUNS: str = f"""
    SELECT idx, strategy_id, strategy_name, start_date, end_date, dry_run,
           total_trades, win_rate, avg_pnl_rate, total_pnl, max_drawdown,
           elapsed_sec, created_at
    FROM {BACKTEST_RUNS_TABLE}
    ORDER BY created_at DESC
    LIMIT :limit
"""


# ════════════════════════════════════════════════════════════════
#  미국주식 (나스닥 · 뉴욕 · 아멕스)
# ════════════════════════════════════════════════════════════════
#
# 왜 국내 표(daily_stock_prices)를 같이 쓰지 않는가
# ------------------------------------------------
# 국내 표의 키는 `short_code`(6자리 숫자) 하나다. 미국은 **같은 심볼이 거래소마다**
# 있을 수 있어 거래소코드가 키에 들어가야 한다. 통화도 다르고(USD), 가격에 소수점이
# 있어 국내 표의 INT 컬럼에 넣으면 값이 잘린다. 그래서 표를 나눈다.
#
# 왜 샤딩하지 않는가 (`_YYYYMM`)
# ------------------------------
# 전략이 224일 이동평균·52주 신고가를 본다. 월별로 쪼개면 그 한 번의 조회가
# 12~13개 표의 UNION 이 되고, 인덱스는 샤드마다 따로 타므로 옵티마이저가 정렬을
# 통합 단계에서 다시 한다. 파티션과 달리 프루닝도 못 받는다. 로그처럼 "최근 것만
# 보고 오래된 건 통째로 버리는" 표가 아니면 샤딩은 손해다.
# (판단 근거는 db_utils/shard_utils.py 머리말)

US_STOCK_INFO_TABLE   = "tb_us_stock_info"
US_DAILY_PRICE_TABLE  = "us_daily_prices"

# 수집 대상 거래소. KIS 마스터 파일명({val}mst.cod) 과 API 의 EXCD 가 다르다 —
# 마스터는 'nas', API 는 'NAS'. 주간거래(BAQ/BAY/BAA)는 일봉 수집에 쓰지 않는다.
US_EXCHANGES = {
    "NAS": {"master": "nas", "name": "나스닥"},
    "NYS": {"master": "nys", "name": "뉴욕"},
    "AMS": {"master": "ams", "name": "아멕스"},
}

CREATE_US_STOCK_INFO: str = f"""
    CREATE TABLE IF NOT EXISTS {US_STOCK_INFO_TABLE} (
        idx              BIGINT       NOT NULL AUTO_INCREMENT COMMENT '순번',
        exchange_code    VARCHAR(10)  NOT NULL COMMENT '거래소코드 (NAS/NYS/AMS)',
        symbol           VARCHAR(20)  NOT NULL COMMENT '종목 심볼 (AAPL)',
        realtime_symbol  VARCHAR(30)  NULL     COMMENT '실시간 심볼 (DNASAAPL)',
        national_code    VARCHAR(10)  NULL     COMMENT '국가코드',
        exchange_id      VARCHAR(10)  NULL     COMMENT '거래소 ID',
        exchange_name    VARCHAR(60)  NULL     COMMENT '거래소명',
        korean_name      VARCHAR(120) NULL     COMMENT '종목 한글명',
        english_name     VARCHAR(160) NULL     COMMENT '종목 영문명',
        security_type    VARCHAR(4)   NULL     COMMENT '1:지수 2:주식 3:ETP(ETF) 4:워런트',
        currency         VARCHAR(10)  NULL     COMMENT '통화 (USD)',
        float_position   VARCHAR(4)   NULL     COMMENT '소수점 자릿수',
        data_type        VARCHAR(4)   NULL     COMMENT '데이터 타입',
        base_price       DECIMAL(20,6) NULL    COMMENT '기준가',
        bid_order_size   VARCHAR(20)  NULL     COMMENT '매수 주문 단위',
        ask_order_size   VARCHAR(20)  NULL     COMMENT '매도 주문 단위',
        market_start_time VARCHAR(8)  NULL     COMMENT '장 시작 (HHMM, 현지)',
        market_end_time  VARCHAR(8)   NULL     COMMENT '장 종료 (HHMM, 현지)',
        dr_yn            VARCHAR(4)   NULL     COMMENT 'DR 여부',
        dr_country       VARCHAR(10)  NULL     COMMENT 'DR 국가코드',
        industry_code    VARCHAR(20)  NULL     COMMENT '업종분류코드',
        index_member_yn  VARCHAR(4)   NULL     COMMENT '지수구성종목 존재 여부',
        tick_size_type   VARCHAR(10)  NULL     COMMENT 'Tick size type',
        category_code    VARCHAR(10)  NULL     COMMENT '001:ETF 002:ETN 003:ETC 004:기타',
        is_active        TINYINT(1)   NOT NULL DEFAULT 1 COMMENT '최근 마스터에 존재하는가',
        -- 이 배치 실행에서 마스터에 보였는가를 재는 기준. **앱이 직접 넣는다.**
        -- created_at/updated_at 은 MySQL 이 찍어서 UTC 인데 앱은 KST 라, 둘을 비교하면
        -- 9시간 차이 때문에 전 종목이 '사라진 종목' 으로 판정된다(2026-09-15 실측).
        -- 게다가 ON DUPLICATE KEY UPDATE 는 값이 안 바뀌면 updated_at 을 안 건드린다.
        last_seen_at     DATETIME     NOT NULL COMMENT '이 종목이 마지막으로 마스터에 보인 배치 시각',
        created_at       DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '최초 등록',
        updated_at       DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
                                      ON UPDATE CURRENT_TIMESTAMP COMMENT '최종 갱신',
        PRIMARY KEY (idx),
        UNIQUE KEY uk_excd_symbol (exchange_code, symbol),
        KEY idx_symbol (symbol),
        KEY idx_type_active (security_type, is_active)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='미국주식 종목 마스터'
"""

UPSERT_US_STOCK_INFO: str = f"""
    INSERT INTO {US_STOCK_INFO_TABLE} (
        exchange_code, symbol, realtime_symbol, national_code, exchange_id, exchange_name,
        korean_name, english_name, security_type, currency, float_position, data_type,
        base_price, bid_order_size, ask_order_size, market_start_time, market_end_time,
        dr_yn, dr_country, industry_code, index_member_yn, tick_size_type, category_code,
        last_seen_at, is_active
    ) VALUES (
        :exchange_code, :symbol, :realtime_symbol, :national_code, :exchange_id, :exchange_name,
        :korean_name, :english_name, :security_type, :currency, :float_position, :data_type,
        :base_price, :bid_order_size, :ask_order_size, :market_start_time, :market_end_time,
        :dr_yn, :dr_country, :industry_code, :index_member_yn, :tick_size_type, :category_code,
        :last_seen_at, 1
    )
    ON DUPLICATE KEY UPDATE
        realtime_symbol   = VALUES(realtime_symbol),
        national_code     = VALUES(national_code),
        exchange_id       = VALUES(exchange_id),
        exchange_name     = VALUES(exchange_name),
        korean_name       = VALUES(korean_name),
        english_name      = VALUES(english_name),
        security_type     = VALUES(security_type),
        currency          = VALUES(currency),
        float_position    = VALUES(float_position),
        data_type         = VALUES(data_type),
        base_price        = VALUES(base_price),
        bid_order_size    = VALUES(bid_order_size),
        ask_order_size    = VALUES(ask_order_size),
        market_start_time = VALUES(market_start_time),
        market_end_time   = VALUES(market_end_time),
        dr_yn             = VALUES(dr_yn),
        dr_country        = VALUES(dr_country),
        industry_code     = VALUES(industry_code),
        index_member_yn   = VALUES(index_member_yn),
        tick_size_type    = VALUES(tick_size_type),
        category_code     = VALUES(category_code),
        last_seen_at      = VALUES(last_seen_at),
        is_active         = 1
"""

# 마스터에서 사라진 종목을 지우지 않고 is_active=0 으로 내린다.
# 상장폐지 종목의 과거 일봉은 백테스트에 필요하다 — 지우면 생존편향이 생긴다.
DEACTIVATE_MISSING_US_STOCKS: str = f"""
    UPDATE {US_STOCK_INFO_TABLE}
       SET is_active = 0
     WHERE exchange_code = :exchange_code
       AND last_seen_at < :last_seen_at
       AND is_active = 1
"""

# 기존 표에 last_seen_at 이 없을 때만 붙인다.
# MySQL 은 `ADD COLUMN IF NOT EXISTS` 를 안 받는다(그건 MariaDB 다). 그래서
# information_schema 를 먼저 보고 필요할 때만 친다.
HAS_COLUMN: str = """
    SELECT COUNT(*) FROM information_schema.columns
    WHERE table_schema = DATABASE() AND table_name = :table AND column_name = :column
"""

ADD_US_LAST_SEEN_COLUMN: str = f"""
    ALTER TABLE {US_STOCK_INFO_TABLE}
        ADD COLUMN last_seen_at DATETIME NOT NULL DEFAULT '1970-01-01 00:00:00'
        COMMENT '이 종목이 마지막으로 마스터에 보인 배치 시각' AFTER is_active
"""

CREATE_US_DAILY_PRICES: str = f"""
    CREATE TABLE IF NOT EXISTS {US_DAILY_PRICE_TABLE} (
        idx           BIGINT        NOT NULL AUTO_INCREMENT COMMENT '순번',
        exchange_code VARCHAR(10)   NOT NULL COMMENT '거래소코드 (NAS/NYS/AMS)',
        symbol        VARCHAR(20)   NOT NULL COMMENT '종목 심볼',
        trade_date    DATE          NOT NULL COMMENT '현지 거래일 (미국 동부 기준)',
        open_price    DECIMAL(20,6) NULL     COMMENT '시가',
        high_price    DECIMAL(20,6) NULL     COMMENT '고가',
        low_price     DECIMAL(20,6) NULL     COMMENT '저가',
        close_price   DECIMAL(20,6) NOT NULL COMMENT '종가',
        volume        BIGINT        NULL     COMMENT '거래량(주)',
        amount        DECIMAL(28,4) NULL     COMMENT '거래대금',
        change_rate   DECIMAL(10,4) NULL     COMMENT '전일 대비 등락률(%)',
        currency      VARCHAR(10)   NULL     DEFAULT 'USD' COMMENT '통화',
        created_at    DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '적재 시각',
        PRIMARY KEY (idx),
        UNIQUE KEY uk_excd_symbol_date (exchange_code, symbol, trade_date),
        KEY idx_symbol_date (symbol, trade_date),
        KEY idx_trade_date (trade_date)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='미국주식 일봉'
"""

UPSERT_US_DAILY_PRICE: str = f"""
    INSERT INTO {US_DAILY_PRICE_TABLE} (
        exchange_code, symbol, trade_date,
        open_price, high_price, low_price, close_price,
        volume, amount, change_rate, currency
    ) VALUES (
        :exchange_code, :symbol, :trade_date,
        :open_price, :high_price, :low_price, :close_price,
        :volume, :amount, :change_rate, :currency
    )
    ON DUPLICATE KEY UPDATE
        open_price  = VALUES(open_price),
        high_price  = VALUES(high_price),
        low_price   = VALUES(low_price),
        close_price = VALUES(close_price),
        volume      = VALUES(volume),
        amount      = VALUES(amount),
        change_rate = VALUES(change_rate)
"""

# 수집 대상 종목. 보통주(security_type='2')만 본다 —
# ETF/ETN/워런트는 전략이 보는 지표(거래량 급증·신고가)의 의미가 다르다.
SELECT_US_TARGET_STOCKS: str = f"""
    SELECT exchange_code, symbol, english_name, korean_name
    FROM   {US_STOCK_INFO_TABLE}
    WHERE  is_active = 1
      AND  security_type = '2'
      AND  (:exchange_code IS NULL OR exchange_code = :exchange_code)
    ORDER  BY exchange_code, symbol
"""

# 종목별 마지막 수집일. 있으면 그 다음 거래일부터, 없으면 이력을 처음부터 긁는다.
SELECT_US_LAST_TRADE_DATE: str = f"""
    SELECT exchange_code, symbol, MAX(trade_date) AS last_date
    FROM   {US_DAILY_PRICE_TABLE}
    GROUP  BY exchange_code, symbol
"""

# 전략이 쓰는 조회: 기준일 이전 N거래일치 일봉을 종목별로.
SELECT_US_DAILY_WINDOW: str = f"""
    SELECT p.exchange_code, p.symbol, p.trade_date,
           p.open_price, p.high_price, p.low_price, p.close_price,
           p.volume, p.amount, p.change_rate,
           i.english_name, i.korean_name
    FROM   {US_DAILY_PRICE_TABLE} p
    JOIN   {US_STOCK_INFO_TABLE}  i
      ON   i.exchange_code = p.exchange_code AND i.symbol = p.symbol
    WHERE  p.trade_date BETWEEN :start_date AND :end_date
      AND  i.is_active = 1
      AND  i.security_type = '2'
      AND  (:exchange_code IS NULL OR p.exchange_code = :exchange_code)
    ORDER  BY p.exchange_code, p.symbol, p.trade_date
"""


# 미국 전략이 쓰는 조회.
#
# 두 단계로 나눈 이유: 미국은 종목이 7,000개다. 252거래일 창을 전 종목에 대해
# 끌어오면 176만 행이 파이썬으로 넘어온다. 기준일 하루치로 **유동성 문턱을 먼저**
# 통과한 종목만 창을 뜬다. 문턱은 뒤 단계에서 어차피 다시 걸리므로 결과는 같고,
# 넘어오는 행 수만 한 자릿수 줄어든다.
SELECT_US_LIQUID_SYMBOLS: str = f"""
    SELECT p.exchange_code, p.symbol
    FROM   {US_DAILY_PRICE_TABLE} p
    JOIN   {US_STOCK_INFO_TABLE}  i
      ON   i.exchange_code = p.exchange_code AND i.symbol = p.symbol
    WHERE  p.trade_date  = :target_date
      AND  i.is_active   = 1
      AND  i.security_type = '2'
      AND  p.close_price >= :min_price
      AND  IFNULL(p.amount, p.close_price * IFNULL(p.volume, 0)) >= :min_amount
      AND  (:exchange_code IS NULL OR p.exchange_code = :exchange_code)
"""

# 위에서 고른 종목의 지표 계산용 창. 심볼 목록은 호출부에서 IN 절로 넣는다.
SELECT_US_DAILY_WINDOW_FOR: str = f"""
    SELECT p.exchange_code, p.symbol, p.trade_date,
           p.open_price, p.high_price, p.low_price, p.close_price,
           p.volume, p.amount,
           i.english_name, i.korean_name
    FROM   {US_DAILY_PRICE_TABLE} p
    JOIN   {US_STOCK_INFO_TABLE}  i
      ON   i.exchange_code = p.exchange_code AND i.symbol = p.symbol
    WHERE  p.trade_date BETWEEN :start_date AND :target_date
      AND  p.symbol IN :symbols
      -- (거래소, 심볼) 쌍 대신 심볼만 거는 이유: MySQL 은 행 값 IN 에
      -- 인덱스를 잘 못 태운다. 심볼만 걸면 idx_symbol_date 를 그대로 타고,
      -- 같은 심볼이 두 거래소에 있는 드문 경우는 호출부에서 걸러 낸다.
    ORDER  BY p.exchange_code, p.symbol, p.trade_date
"""

# 백테스트 전용 조회 — 기간 전체를 **한 번에** 읽는다.
#
# 왜 따로 두나: 거래일마다 400일 창을 다시 읽으면 창이 거의 겹치는데도 280번을
# 다시 읽는다. 실측으로 13개월 백테스트가 2.5시간이었다. 한 번 읽어 지표를 한 번
# 계산하고 날짜는 메모리에서 훑으면 같은 일이 몇 분이다.
#
# 먼저 후보 심볼을 좁히는 이유: 미국은 종목이 6,600개다. 전부 550일치를 들면
# 360만 행이 파이썬으로 넘어온다. 기간 중 **한 번이라도** 유동성 문턱을 넘은
# 종목만 봐도 결과는 같다 — 못 넘은 종목은 어느 날짜에서도 후보가 못 되기 때문이다.
SELECT_US_BACKTEST_SYMBOLS: str = f"""
    SELECT p.symbol
    FROM   {US_DAILY_PRICE_TABLE} p
    JOIN   {US_STOCK_INFO_TABLE}  i
      ON   i.exchange_code = p.exchange_code AND i.symbol = p.symbol
    WHERE  p.trade_date BETWEEN :start_date AND :end_date
      -- **`is_active` 로 거르지 않는다.** 상장폐지 종목을 빼면 생존편향이 생긴다 —
      -- 2025년에 유동성·모멘텀 조건을 통과했지만 지금은 상장폐지된 종목이
      -- 통째로 사라져 수익률이 위로 부풀려진다. 과거 일봉을 지우지 않고 남겨 둔
      -- 이유가 바로 이것인데(db_info 의 DEACTIVATE_MISSING_US_STOCKS 주석),
      -- 백테스트에서 다시 걸러 내면 그 조치가 무의미해진다.
      -- 실시간 신호(SELECT_US_LIQUID_SYMBOLS)는 반대로 반드시 걸러야 한다 —
      -- 지금 못 사는 종목을 추천하면 안 되기 때문이다.
      AND  i.security_type = '2'
      AND  (:exchange_code IS NULL OR p.exchange_code = :exchange_code)
    GROUP  BY p.symbol
    HAVING MAX(IFNULL(p.amount, p.close_price * IFNULL(p.volume, 0))) >= :min_amount
       AND MAX(p.close_price) >= :min_price
"""

# 백테스트 전용 창 — **이름 컬럼을 안 가져온다.**
#
# 왜 따로 두나: 10년치를 올리면 수천만 행이다. 그때 메모리를 잡아먹는 건 숫자가
# 아니라 **문자열 컬럼**이다. pandas 에서 object dtype 한 칸은 행당 60바이트쯤
# 쓰는데, 종목명 두 개면 그것만으로 숫자 전체보다 무거워진다.
# 백테스트는 이름을 안 쓴다(화면에만 필요하다). 그래서 뺀다.
SELECT_US_BACKTEST_WINDOW: str = f"""
    SELECT p.exchange_code, p.symbol, p.trade_date,
           p.open_price, p.high_price, p.low_price, p.close_price,
           p.volume, p.amount
    FROM   {US_DAILY_PRICE_TABLE} p
    WHERE  p.trade_date BETWEEN :start_date AND :target_date
      AND  p.symbol IN :symbols
"""

# 백테스트가 쓰는, 진입 이후 N거래일의 가격.
SELECT_US_FORWARD_PRICES: str = f"""
    SELECT exchange_code, symbol, trade_date,
           open_price, high_price, low_price, close_price
    FROM   {US_DAILY_PRICE_TABLE}
    WHERE  trade_date >  :entry_date
      AND  trade_date <= :max_date
      AND  symbol IN :symbols
    ORDER  BY exchange_code, symbol, trade_date
"""

# 미국 일봉이 실제로 있는 거래일 목록 (백테스트 기간 순회용)
SELECT_US_TRADE_DATES: str = f"""
    SELECT DISTINCT trade_date
    FROM   {US_DAILY_PRICE_TABLE}
    WHERE  trade_date BETWEEN :start_date AND :end_date
    ORDER  BY trade_date
"""


# ── 미국주식 화면이 쓰는 조회 ───────────────────────────────────

SELECT_US_SUMMARY: str = f"""
    SELECT
        (SELECT COUNT(*) FROM {US_STOCK_INFO_TABLE})                              AS symbols_total,
        (SELECT COUNT(*) FROM {US_STOCK_INFO_TABLE}
          WHERE is_active = 1 AND security_type = '2')                            AS symbols_active,
        (SELECT COUNT(*) FROM {US_DAILY_PRICE_TABLE})                             AS price_rows,
        (SELECT COUNT(DISTINCT symbol) FROM {US_DAILY_PRICE_TABLE})               AS price_symbols,
        (SELECT MIN(trade_date) FROM {US_DAILY_PRICE_TABLE})                      AS first_date,
        (SELECT MAX(trade_date) FROM {US_DAILY_PRICE_TABLE})                      AS last_date
"""

SELECT_US_SUMMARY_BY_EXCHANGE: str = f"""
    SELECT i.exchange_code,
           COUNT(*)                                                   AS symbols,
           SUM(CASE WHEN i.security_type = '2' AND i.is_active = 1
                    THEN 1 ELSE 0 END)                                AS common_active,
           (SELECT COUNT(DISTINCT p.symbol) FROM {US_DAILY_PRICE_TABLE} p
             WHERE p.exchange_code = i.exchange_code)                 AS with_prices
    FROM   {US_STOCK_INFO_TABLE} i
    GROUP  BY i.exchange_code
    ORDER  BY i.exchange_code
"""

# 종목 검색. 심볼과 영문명 둘 다 본다 — 심볼을 외우고 있는 경우가 드물다.
#
# **파생 테이블로 집계하지 않는다.** 처음엔 일봉 전체를 GROUP BY 한 결과를 LEFT JOIN
# 했는데, 검색어가 세 종목만 맞아도 서브쿼리는 **전 종목의 전 일봉**을 집계했다.
# 게다가 마지막 종가를 GROUP_CONCAT 으로 뽑느라 종목당 수천 행을 문자열로 이어 붙였다.
# 340만 행에서 4.95초였고, 전 이력(10년+)을 채우면 20초를 넘는다 — 화면 하나가
# DB 를 그만큼 붙잡는다.
#
# 상관 서브쿼리로 바꾸면 **화면에 실제로 나갈 종목만** 집계한다. `idx_symbol_date`
# (symbol, trade_date) 를 그대로 타므로 종목당 밀리초다.
# 정렬을 i.symbol 만으로 둔 것도 같은 이유 — 집계값으로 정렬하면 LIMIT 전에
# 전부 계산해야 한다.
SELECT_US_STOCK_SEARCH: str = f"""
    SELECT i.exchange_code, i.symbol, i.english_name, i.korean_name,
           i.security_type, i.is_active,
           (SELECT MAX(p.trade_date) FROM {US_DAILY_PRICE_TABLE} p
             WHERE p.exchange_code = i.exchange_code AND p.symbol = i.symbol
           ) AS last_date,
           (SELECT p.close_price FROM {US_DAILY_PRICE_TABLE} p
             WHERE p.exchange_code = i.exchange_code AND p.symbol = i.symbol
             ORDER BY p.trade_date DESC LIMIT 1
           ) AS last_close,
           (SELECT COUNT(*) FROM {US_DAILY_PRICE_TABLE} p
             WHERE p.exchange_code = i.exchange_code AND p.symbol = i.symbol
           ) AS rows_cnt
    FROM   {US_STOCK_INFO_TABLE} i
    WHERE  (:q IS NULL OR i.symbol LIKE :q OR i.english_name LIKE :q)
      AND  (:exchange_code IS NULL OR i.exchange_code = :exchange_code)
      AND  (:active_only = 0 OR (i.is_active = 1 AND i.security_type = '2'))
    ORDER  BY i.symbol
    LIMIT  :limit
"""

SELECT_US_SYMBOL_PRICES: str = f"""
    SELECT trade_date, open_price, high_price, low_price, close_price,
           volume, amount, change_rate
    FROM   {US_DAILY_PRICE_TABLE}
    WHERE  symbol = :symbol
      AND  (:exchange_code IS NULL OR exchange_code = :exchange_code)
    ORDER  BY trade_date DESC
    LIMIT  :limit
"""

# 수집 구멍 점검 — 아예 없거나 · 이력이 짧거나 · 최근이 끊긴 종목.
#
# 왜 세 가지를 다 보나: 전략은 셋을 **구분하지 못한다.** 지표가 252거래일을
# 요구하므로 이력이 짧은 종목은 NaN 이 되어 "조건 미달" 과 똑같이 조용히 빠진다.
# 실제로 겪은 두 경우 —
#   · 첫 전수 수집에서 74종목이 일시적 오류로 통째로 비었다
#   · AAPL 은 앞서 200일만 시험 수집해 둔 탓에 136행뿐이었는데, 전수 수집은
#     그걸 '기존 종목' 으로 보고 앞으로만 채워서 짧은 이력이 그대로 남았다
# 그래서 rows_cnt 문턱을 같이 본다.
SELECT_US_COLLECTION_GAPS: str = f"""
    SELECT i.exchange_code, i.symbol, i.english_name,
           IFNULL(p.rows_cnt, 0) AS rows_cnt, p.last_date,
           CASE WHEN p.rows_cnt IS NULL           THEN 'MISSING'
                WHEN p.rows_cnt < :min_rows        THEN 'SHORT'
                ELSE 'STALE' END                  AS gap_kind
    FROM   {US_STOCK_INFO_TABLE} i
    LEFT   JOIN (
        SELECT exchange_code, symbol, COUNT(*) AS rows_cnt, MAX(trade_date) AS last_date
        FROM   {US_DAILY_PRICE_TABLE}
        GROUP  BY exchange_code, symbol
    ) p ON p.exchange_code = i.exchange_code AND p.symbol = i.symbol
    WHERE  i.is_active = 1
      AND  i.security_type = '2'
      AND  (p.rows_cnt IS NULL
            OR p.rows_cnt < :min_rows
            OR p.last_date < :stale_before)
    ORDER  BY (p.rows_cnt IS NULL) DESC, p.rows_cnt ASC, p.last_date ASC
    LIMIT  :limit
"""


# ════════════════════════════════════════════════════════════════
#  애플리케이션 로그 (월별 샤딩: tb_app_log_YYYYMM)
# ════════════════════════════════════════════════════════════════
#
# 왜 DB 인가: 로그가 지금까지 **서버 파일 안에만** 있었다. 배치가 왜 0행을 처리하고
# OK 를 냈는지 보려면 ssh 로 들어가 100MB 짜리 파일을 grep 해야 했고, 컨테이너로
# 옮긴 뒤로는 uid 충돌로 로그가 통째로 사라지는 일까지 있었다(log_config 주석 참고).
#
# 왜 샤딩인가: 로그는 이 저장소에서 **샤딩이 정말 맞는 유일한 모양**이다.
#   · append-only — 과거 행을 고칠 일이 없다
#   · 조회가 최근에 몰린다 — 대개 한 샤드 안에서 끝난다
#   · 버릴 땐 통째로 — `DROP TABLE tb_app_log_202603` 이면 디스크가 즉시 돌아온다
# 파티션으로도 되지만 로그는 보관 기간이 짧고 표가 통짜로 커질 이유가 없어
# DDL 이 가벼운 테이블 샤딩이 낫다. (분봉은 반대라 파티션을 썼다)
APP_LOG_TABLE_BASE = "tb_app_log"

# shard_utils.ensure_shard() 가 {table} 을 채운다.
CREATE_APP_LOG_SHARD: str = """
    CREATE TABLE IF NOT EXISTS `{table}` (
        idx        BIGINT       NOT NULL AUTO_INCREMENT COMMENT '순번',
        logged_at  DATETIME(3)  NOT NULL COMMENT '기록 시각 (앱 기준 KST)',
        level      VARCHAR(10)  NOT NULL COMMENT 'DEBUG/INFO/WARNING/ERROR/CRITICAL',
        log_type   VARCHAR(40)  NOT NULL COMMENT '로거 이름 (배치명 등)',
        source     VARCHAR(120) NULL     COMMENT '파일:줄 (module.py:120)',
        func       VARCHAR(120) NULL     COMMENT '함수명',
        message    TEXT         NOT NULL COMMENT '로그 본문',
        exception  MEDIUMTEXT   NULL     COMMENT '트레이스백',
        run_id     VARCHAR(40)  NULL     COMMENT '배치 실행 그룹 ID',
        host       VARCHAR(60)  NULL     COMMENT '기록한 호스트',
        pid        INT          NULL     COMMENT '프로세스 ID',
        PRIMARY KEY (idx),
        KEY idx_logged_at (logged_at),
        KEY idx_type_logged (log_type, logged_at),
        KEY idx_level_logged (level, logged_at)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='애플리케이션 로그 (월별 샤드)'
"""

# shard_utils 로 샤드명을 정한 뒤 {table} 을 채워 쓴다.
INSERT_APP_LOG: str = """
    INSERT INTO `{table}`
        (logged_at, level, log_type, source, func, message, exception, run_id, host, pid)
    VALUES
        (:logged_at, :level, :log_type, :source, :func, :message, :exception, :run_id, :host, :pid)
"""


# 로그 조회 — 샤드를 가로질러 읽는다.
#
# 샤드 이름이 달마다 다르므로 완성된 SQL 을 여기 둘 수 없다. 대신 **조각**만 두고
# `shard_utils.union_select()` 가 실재하는 샤드에만 붙인다.
# (없는 샤드를 조회하면 파티션과 달리 에러다 — shard_utils 머리말의 함정 2)
#
# ORDER BY 대상 컬럼은 반드시 SELECT 목록에 있어야 한다. UNION 결과를 파생 테이블로
# 감싸기 때문에, 목록에 없는 컬럼으로 정렬하면 MySQL 이 거절한다.
APP_LOG_COLUMNS: str = (
    "idx, logged_at, level, log_type, source, func, message, exception, "
    "run_id, host, pid"
)

# 조건 조각. 호출부가 필요한 것만 골라 AND 로 잇는다.
APP_LOG_FILTERS: dict = {
    "since":    "logged_at >= :since",
    "until":    "logged_at <= :until",
    "level":    "level = :level",
    # 레벨 이상만 — 문자열 비교가 아니라 순위로 봐야 한다(WARNING < ERROR).
    "min_level": "FIELD(level,'DEBUG','INFO','WARNING','ERROR','CRITICAL') "
                 ">= FIELD(:min_level,'DEBUG','INFO','WARNING','ERROR','CRITICAL')",
    "log_type": "log_type = :log_type",
    "run_id":   "run_id = :run_id",
    "host":     "host = :host",
    # LIKE 는 인덱스를 못 타지만, 날짜 조건이 먼저 범위를 좁힌 뒤라 감당된다.
    "q":        "message LIKE :q",
}

# 화면의 필터 드롭다운을 채우는 값들.
#
# **DB 에서 집계한다.** 처음엔 행을 끌어와 파이썬에서 셌는데, 그러면 상한(10만 행)에
# 걸리는 순간 집계 숫자가 조용히 틀려진다 — "INFO 100,000건" 이 실제로는 130만 건일
# 수 있고, 화면은 그걸 사실처럼 보여 준다. 틀린 숫자는 없는 숫자보다 나쁘다.
#
# `{col}` 자리에 log_type / level / host 를 넣고, shard_utils.union_select 로
# 실재하는 샤드에만 붙인 뒤 바깥에서 한 번 더 합친다(샤드마다 따로 세어지므로).
APP_LOG_FACET_SQL: str = """
    SELECT `{col}` AS k, COUNT(*) AS n
    FROM   `{{table}}`
    {{where}}
    GROUP  BY `{col}`
"""

# 허용된 집계 대상만 받는다. 컬럼명이 문자열로 SQL 에 들어가는 자리라,
# 목록 밖의 값이 오면 거절해야 한다.
APP_LOG_FACET_COLUMNS: tuple = ("log_type", "level", "host")


# ── KIS 데이터 수집 (batch_scripts/kis_data_batch.py) ─────────────────────────
# 신규 표는 idx AUTO_INCREMENT + UNIQUE 대신 **자연키 PK** 를 쓴다 — 인덱스가 하나 준다.
# 보조 인덱스는 쓰는 쿼리가 있는 것만 둔다 (주석에 그 쿼리를 적는다).
KIS_INVESTOR_DAILY_TABLE = "tb_kis_investor_daily"
KIS_SNAPSHOT_TABLE = "tb_kis_snapshot"

CREATE_KIS_INVESTOR_DAILY: str = f"""
    CREATE TABLE IF NOT EXISTS {KIS_INVESTOR_DAILY_TABLE} (
        short_code VARCHAR(10) NOT NULL COMMENT '종목코드',
        trade_date DATE        NOT NULL COMMENT '영업일',
        frgn_ntby_qty         BIGINT NULL,
        frgn_reg_ntby_qty     BIGINT NULL,
        frgn_nreg_ntby_qty    BIGINT NULL,
        prsn_ntby_qty         BIGINT NULL,
        orgn_ntby_qty         BIGINT NULL,
        scrt_ntby_qty         BIGINT NULL,
        ivtr_ntby_qty         BIGINT NULL,
        pe_fund_ntby_vol      BIGINT NULL,
        bank_ntby_qty         BIGINT NULL,
        insu_ntby_qty         BIGINT NULL,
        mrbn_ntby_qty         BIGINT NULL,
        fund_ntby_qty         BIGINT NULL,
        etc_ntby_qty          BIGINT NULL,
        etc_corp_ntby_vol     BIGINT NULL,
        etc_orgt_ntby_vol     BIGINT NULL,
        frgn_ntby_tr_pbmn     BIGINT NULL,
        frgn_reg_ntby_pbmn    BIGINT NULL,
        frgn_nreg_ntby_pbmn   BIGINT NULL,
        prsn_ntby_tr_pbmn     BIGINT NULL,
        orgn_ntby_tr_pbmn     BIGINT NULL,
        scrt_ntby_tr_pbmn     BIGINT NULL,
        ivtr_ntby_tr_pbmn     BIGINT NULL,
        pe_fund_ntby_tr_pbmn  BIGINT NULL,
        bank_ntby_tr_pbmn     BIGINT NULL,
        insu_ntby_tr_pbmn     BIGINT NULL,
        mrbn_ntby_tr_pbmn     BIGINT NULL,
        fund_ntby_tr_pbmn     BIGINT NULL,
        etc_ntby_tr_pbmn      BIGINT NULL,
        etc_corp_ntby_tr_pbmn BIGINT NULL,
        etc_orgt_ntby_tr_pbmn BIGINT NULL,
        frgn_seln_vol         BIGINT NULL,
        frgn_shnu_vol         BIGINT NULL,
        frgn_seln_tr_pbmn     BIGINT NULL,
        frgn_shnu_tr_pbmn     BIGINT NULL,
        fetched_at DATETIME    NOT NULL COMMENT '수집 시각 (KST, 앱 계산)',
        PRIMARY KEY (short_code, trade_date),
        -- 당일 횡단면 조회(trade_date 동등 조건 + 정렬), MAX(trade_date) 신선도 확인
        KEY idx_trade_date (trade_date)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
      COMMENT='KIS 종목별 투자자 매매동향(일별) — investor_trade_by_stock_daily'
"""

UPSERT_KIS_INVESTOR_DAILY: str = f"""
    INSERT INTO {KIS_INVESTOR_DAILY_TABLE} (short_code, trade_date, frgn_ntby_qty, frgn_reg_ntby_qty, frgn_nreg_ntby_qty, prsn_ntby_qty, orgn_ntby_qty, scrt_ntby_qty, ivtr_ntby_qty, pe_fund_ntby_vol, bank_ntby_qty, insu_ntby_qty, mrbn_ntby_qty, fund_ntby_qty, etc_ntby_qty, etc_corp_ntby_vol, etc_orgt_ntby_vol, frgn_ntby_tr_pbmn, frgn_reg_ntby_pbmn, frgn_nreg_ntby_pbmn, prsn_ntby_tr_pbmn, orgn_ntby_tr_pbmn, scrt_ntby_tr_pbmn, ivtr_ntby_tr_pbmn, pe_fund_ntby_tr_pbmn, bank_ntby_tr_pbmn, insu_ntby_tr_pbmn, mrbn_ntby_tr_pbmn, fund_ntby_tr_pbmn, etc_ntby_tr_pbmn, etc_corp_ntby_tr_pbmn, etc_orgt_ntby_tr_pbmn, frgn_seln_vol, frgn_shnu_vol, frgn_seln_tr_pbmn, frgn_shnu_tr_pbmn, fetched_at)
    VALUES (:short_code, :trade_date, :frgn_ntby_qty, :frgn_reg_ntby_qty, :frgn_nreg_ntby_qty, :prsn_ntby_qty, :orgn_ntby_qty, :scrt_ntby_qty, :ivtr_ntby_qty, :pe_fund_ntby_vol, :bank_ntby_qty, :insu_ntby_qty, :mrbn_ntby_qty, :fund_ntby_qty, :etc_ntby_qty, :etc_corp_ntby_vol, :etc_orgt_ntby_vol, :frgn_ntby_tr_pbmn, :frgn_reg_ntby_pbmn, :frgn_nreg_ntby_pbmn, :prsn_ntby_tr_pbmn, :orgn_ntby_tr_pbmn, :scrt_ntby_tr_pbmn, :ivtr_ntby_tr_pbmn, :pe_fund_ntby_tr_pbmn, :bank_ntby_tr_pbmn, :insu_ntby_tr_pbmn, :mrbn_ntby_tr_pbmn, :fund_ntby_tr_pbmn, :etc_ntby_tr_pbmn, :etc_corp_ntby_tr_pbmn, :etc_orgt_ntby_tr_pbmn, :frgn_seln_vol, :frgn_shnu_vol, :frgn_seln_tr_pbmn, :frgn_shnu_tr_pbmn, :fetched_at)
    ON DUPLICATE KEY UPDATE
        frgn_ntby_qty         = VALUES(frgn_ntby_qty),
        frgn_reg_ntby_qty     = VALUES(frgn_reg_ntby_qty),
        frgn_nreg_ntby_qty    = VALUES(frgn_nreg_ntby_qty),
        prsn_ntby_qty         = VALUES(prsn_ntby_qty),
        orgn_ntby_qty         = VALUES(orgn_ntby_qty),
        scrt_ntby_qty         = VALUES(scrt_ntby_qty),
        ivtr_ntby_qty         = VALUES(ivtr_ntby_qty),
        pe_fund_ntby_vol      = VALUES(pe_fund_ntby_vol),
        bank_ntby_qty         = VALUES(bank_ntby_qty),
        insu_ntby_qty         = VALUES(insu_ntby_qty),
        mrbn_ntby_qty         = VALUES(mrbn_ntby_qty),
        fund_ntby_qty         = VALUES(fund_ntby_qty),
        etc_ntby_qty          = VALUES(etc_ntby_qty),
        etc_corp_ntby_vol     = VALUES(etc_corp_ntby_vol),
        etc_orgt_ntby_vol     = VALUES(etc_orgt_ntby_vol),
        frgn_ntby_tr_pbmn     = VALUES(frgn_ntby_tr_pbmn),
        frgn_reg_ntby_pbmn    = VALUES(frgn_reg_ntby_pbmn),
        frgn_nreg_ntby_pbmn   = VALUES(frgn_nreg_ntby_pbmn),
        prsn_ntby_tr_pbmn     = VALUES(prsn_ntby_tr_pbmn),
        orgn_ntby_tr_pbmn     = VALUES(orgn_ntby_tr_pbmn),
        scrt_ntby_tr_pbmn     = VALUES(scrt_ntby_tr_pbmn),
        ivtr_ntby_tr_pbmn     = VALUES(ivtr_ntby_tr_pbmn),
        pe_fund_ntby_tr_pbmn  = VALUES(pe_fund_ntby_tr_pbmn),
        bank_ntby_tr_pbmn     = VALUES(bank_ntby_tr_pbmn),
        insu_ntby_tr_pbmn     = VALUES(insu_ntby_tr_pbmn),
        mrbn_ntby_tr_pbmn     = VALUES(mrbn_ntby_tr_pbmn),
        fund_ntby_tr_pbmn     = VALUES(fund_ntby_tr_pbmn),
        etc_ntby_tr_pbmn      = VALUES(etc_ntby_tr_pbmn),
        etc_corp_ntby_tr_pbmn = VALUES(etc_corp_ntby_tr_pbmn),
        etc_orgt_ntby_tr_pbmn = VALUES(etc_orgt_ntby_tr_pbmn),
        frgn_seln_vol         = VALUES(frgn_seln_vol),
        frgn_shnu_vol         = VALUES(frgn_shnu_vol),
        frgn_seln_tr_pbmn     = VALUES(frgn_seln_tr_pbmn),
        frgn_shnu_tr_pbmn     = VALUES(frgn_shnu_tr_pbmn),
        fetched_at            = VALUES(fetched_at)
"""

CREATE_KIS_SNAPSHOT: str = f"""
    CREATE TABLE IF NOT EXISTS {KIS_SNAPSHOT_TABLE} (
        api_key      VARCHAR(64)  NOT NULL COMMENT 'KIS API 키 (카탈로그 method 명)',
        scope_code   VARCHAR(16)  NOT NULL DEFAULT '' COMMENT '종목/업종/거래소, 시장전체는 빈 값',
        base_date    DATE         NOT NULL COMMENT '데이터 기준일',
        variant      VARCHAR(32)  NOT NULL DEFAULT '' COMMENT '파라미터 변형 (예: KSP/KSQ)',
        payload      JSON         NOT NULL COMMENT '응답 행 원문 (기준일 필드 제외)',
        payload_hash BINARY(20)   NOT NULL COMMENT 'payload SHA-1 — 바뀐 것만 갱신',
        fetched_at   DATETIME     NOT NULL COMMENT '수집 시각 (KST, 앱 계산)',
        -- (api_key, scope_code, base_date) 접두사가 특정일 조회·시계열 조회를 모두 받는다
        PRIMARY KEY (api_key, scope_code, base_date, variant),
        -- 보관 정책(kis_retention)의 날짜 범위 삭제가 풀스캔하지 않게
        KEY idx_base_date (base_date)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
      -- JSON 원문이라 압축률이 높다 (실측 139MB -> 39MB)
      ROW_FORMAT=COMPRESSED KEY_BLOCK_SIZE=8
      COMMENT='KIS 범용 스냅샷 — 시장 전체·순위·업종 등 JSON 보관'
"""

UPSERT_KIS_SNAPSHOT: str = f"""
    INSERT INTO {KIS_SNAPSHOT_TABLE}
        (api_key, scope_code, base_date, variant, payload, payload_hash, fetched_at)
    VALUES (:api_key, :scope_code, :base_date, :variant, :payload, :payload_hash, :fetched_at)
    ON DUPLICATE KEY UPDATE
        -- 내용이 같으면 fetched_at 도 그대로 둔다 (언제 마지막으로 바뀌었는지 보존)
        fetched_at   = IF(payload_hash = VALUES(payload_hash), fetched_at, VALUES(fetched_at)),
        payload      = VALUES(payload),
        payload_hash = VALUES(payload_hash)
"""

# 수집 대상: 기준일에 일봉이 들어온 종목 (daily 배치와 같은 범위). idx_date 를 탄다.
SELECT_KIS_UNIVERSE: str = f"""
    SELECT DISTINCT short_code FROM {DAILY_STOCK_PRICE_TABLE}
    WHERE stck_bsop_date = :base_date
    ORDER BY short_code
"""

# 기준일 = 일봉이 마지막으로 들어온 영업일 (휴장일 자동 회피). idx_date 로 즉답.
SELECT_KIS_BASE_DATE: str = f"""
    SELECT MAX(stck_bsop_date) FROM {DAILY_STOCK_PRICE_TABLE}
"""

# 재실행 시 이미 받은 종목 건너뛰기
SELECT_KIS_COLLECTED_CODES: str = f"""
    SELECT short_code FROM {KIS_INVESTOR_DAILY_TABLE} WHERE trade_date = :base_date
"""

# ── KIS generic per-instrument steps: who to iterate ─────────────────────────
# Liquidity first: the per-instrument APIs cost one call each, so daily runs take the
# top :n by traded value and the weekly run passes a very large :n.
# ETF/ETN codes (security group EF/EN) are excluded here and listed by the next query.
SELECT_KIS_TOP_STOCKS: str = f"""
    SELECT d.short_code FROM {DAILY_STOCK_PRICE_TABLE} d
    LEFT JOIN {KOSPI_TABLE} i ON i.short_code = d.short_code
    WHERE d.stck_bsop_date = :base_date
      AND (i.security_group_code IS NULL OR i.security_group_code NOT IN ('EF', 'EN'))
    ORDER BY d.acml_tr_pbmn DESC
    LIMIT :n
"""

SELECT_KIS_TOP_ETFS: str = f"""
    SELECT d.short_code FROM {DAILY_STOCK_PRICE_TABLE} d
    JOIN {KOSPI_TABLE} i ON i.short_code = d.short_code
    WHERE d.stck_bsop_date = :base_date AND i.security_group_code IN ('EF', 'EN')
    ORDER BY d.acml_tr_pbmn DESC
    LIMIT :n
"""

# Latest US session in our own daily table (KIS has no cheap US universe call).
# The caller checks :max_age so a stalled us_daily does not silently feed stale names.
SELECT_KIS_TOP_US: str = f"""
    SELECT exchange_code, symbol, trade_date FROM {US_DAILY_PRICE_TABLE}
    WHERE trade_date = (SELECT MAX(trade_date) FROM {US_DAILY_PRICE_TABLE})
      AND exchange_code IN :exchanges
    ORDER BY amount DESC
    LIMIT :n
"""

# ELW has no master table here; the elw.volume_rank snapshot that kis_all_market stored
# for the same base date lists the most traded ELWs, in rank order.
SELECT_KIS_TOP_ELWS: str = f"""
    SELECT jt.code FROM {KIS_SNAPSHOT_TABLE} s,
         JSON_TABLE(s.payload, '$.output[*]'
                    COLUMNS (rn FOR ORDINALITY, code VARCHAR(16) PATH '$.elw_shrn_iscd')) jt
    WHERE s.api_key = 'elw.volume_rank' AND s.scope_code = '' AND s.base_date = :base_date
      AND jt.code IS NOT NULL
    GROUP BY jt.code
    ORDER BY MIN(jt.rn)
    LIMIT :n
"""

# ── tb_kis_snapshot 보관 정책 (batch_scripts/kis_retention.py) ─────────────────
# market_scopes = 시장 단위 행의 scope_code ('' 와 미국 거래소 코드). expanding bind 로 넘긴다.

# 종목별 행: daily_cutoff 이전 ~ weekly_cutoff 이후 구간은 주(ISO, YEARWEEK mode 3 — 연말연초
# 한 주가 쪼개지지 않는다)마다 마지막 기준일만 남긴다.
_KIS_WEEK_KEEP: str = f"""
    JOIN (
        SELECT api_key, scope_code, variant,
               YEARWEEK(base_date, 3) AS wk, MAX(base_date) AS keep_date
        FROM {KIS_SNAPSHOT_TABLE}
        WHERE base_date >= :weekly_cutoff AND base_date < :daily_cutoff
          AND scope_code NOT IN :market_scopes
        -- GROUP BY 때문에 파생 테이블이 먼저 구체화된다. 그래서 같은 테이블을 지우는
        -- 다중 테이블 DELETE 가 ERROR 1093 없이 돈다 — GROUP BY 를 빼면 깨진다.
        GROUP BY api_key, scope_code, variant, wk
    ) k ON s.api_key = k.api_key AND s.scope_code = k.scope_code
       AND s.variant = k.variant AND YEARWEEK(s.base_date, 3) = k.wk
    WHERE s.base_date < k.keep_date
      AND s.base_date >= :weekly_cutoff AND s.base_date < :daily_cutoff
      AND s.scope_code NOT IN :market_scopes
"""
THIN_KIS_SNAPSHOT_WEEKLY: str = f"DELETE s FROM {KIS_SNAPSHOT_TABLE} s {_KIS_WEEK_KEEP}"
COUNT_KIS_SNAPSHOT_THIN: str = f"SELECT COUNT(*) FROM {KIS_SNAPSHOT_TABLE} s {_KIS_WEEK_KEEP}"

_KIS_EXPIRED_TARGET: str = (
    "WHERE base_date < :weekly_cutoff AND scope_code NOT IN :market_scopes"
)
_KIS_EXPIRED_MARKET: str = "WHERE base_date < :market_cutoff AND scope_code IN :market_scopes"
# 만료 삭제는 LIMIT 단위로 반복·커밋한다 — cron 이 오래 멈췄다 돌 때 거대 트랜잭션 방지.
DELETE_KIS_SNAPSHOT_EXPIRED_TARGET: str = (
    f"DELETE FROM {KIS_SNAPSHOT_TABLE} {_KIS_EXPIRED_TARGET} LIMIT :chunk"
)
DELETE_KIS_SNAPSHOT_EXPIRED_MARKET: str = (
    f"DELETE FROM {KIS_SNAPSHOT_TABLE} {_KIS_EXPIRED_MARKET} LIMIT :chunk"
)
COUNT_KIS_SNAPSHOT_EXPIRED_TARGET: str = (
    f"SELECT COUNT(*) FROM {KIS_SNAPSHOT_TABLE} {_KIS_EXPIRED_TARGET}"
)
COUNT_KIS_SNAPSHOT_EXPIRED_MARKET: str = (
    f"SELECT COUNT(*) FROM {KIS_SNAPSHOT_TABLE} {_KIS_EXPIRED_MARKET}"
)


# ── KIS 피처 표 (batch_scripts/kis_features.py 가 만든 행) ─────────────────────────
# 원천 API 마다 좁은 표를 하나씩 둔다. 소스마다 "언제 알 수 있는지"와 수집 시각이 달라서
# 넓은 표 하나로 합치면 행마다 알 수 있는 시점이 섞인다. 분석은 v_kis_stock_daily_features 로 본다.
# 공통 규칙
#   fetched_at    이 값을 가져온 수집 시각. 더 늦게 가져온 값만 덮어쓴다 (정정 반영)
#   first_seen_at 처음 본 시각 (옛 스냅샷을 늦게 replay 하면 더 이른 값으로). 공개 지연 측정용 —
#                 백필로 들어온 행은 백필 시각이라 지연 측정에 쓰지 않는다
KIS_CREDIT_DAILY_TABLE = "tb_kis_credit_daily"
KIS_SHORT_SALE_DAILY_TABLE = "tb_kis_short_sale_daily"
KIS_PROGRAM_TRADE_DAILY_TABLE = "tb_kis_program_trade_daily"
KIS_INVEST_OPINION_TABLE = "tb_kis_invest_opinion"
KIS_VALUATION_DAILY_TABLE = "tb_kis_valuation_daily"
KIS_BACKFILL_PROGRESS_TABLE = "tb_kis_backfill_progress"
V_KIS_STOCK_DAILY_FEATURES = "v_kis_stock_daily_features"

_FEATURE_AUDIT_COLUMNS = (
    "fetched_at    DATETIME NOT NULL COMMENT '값을 가져온 수집 시각 (KST)',\n"
    "        first_seen_at DATETIME NOT NULL COMMENT '처음 본 시각 (가장 이른 fetched_at)'"
)


def _feature_upsert(table: str, keys: tuple[str, ...], values: tuple[str, ...]) -> str:
    """Upsert where a row only changes if the incoming fetch is at least as new.

    Identifiers come from the constants below, never from input; values are bind params.
    fetched_at is assigned last because MySQL evaluates assignments left to right.
    """
    cols = (*keys, *values, "fetched_at")
    guarded = ",\n        ".join(
        f"{c} = IF(VALUES(fetched_at) >= fetched_at, VALUES({c}), {c})" for c in values
    )
    return (
        f"INSERT INTO {table} ({', '.join(cols)}, first_seen_at)\n"
        f"    VALUES ({', '.join(':' + c for c in cols)}, :fetched_at)\n"
        f"    ON DUPLICATE KEY UPDATE\n        {guarded},\n"
        f"        first_seen_at = LEAST(first_seen_at, VALUES(first_seen_at)),\n"
        f"        fetched_at = GREATEST(fetched_at, VALUES(fetched_at))"
    )


_CREDIT_VALUES: tuple[str, ...] = (
    "settle_date",
    *(f"whol_{k}_{s}" for k in ("loan", "stln")
      for s in ("new_stcn", "rdmp_stcn", "rmnd_stcn", "new_amt", "rdmp_amt", "rmnd_amt")),
    "whol_loan_rmnd_rate", "whol_loan_gvrt", "whol_stln_rmnd_rate", "whol_stln_gvrt",
)  # fmt: skip
CREATE_KIS_CREDIT_DAILY: str = f"""
    CREATE TABLE IF NOT EXISTS {KIS_CREDIT_DAILY_TABLE} (
        short_code  VARCHAR(10) NOT NULL,
        trade_date  DATE        NOT NULL COMMENT '매매일 (deal_date)',
        settle_date DATE        NOT NULL COMMENT '결제일 (stlm_date, T+2) — 이 날부터 알 수 있다고 본다',
        whol_loan_new_stcn  BIGINT NULL COMMENT '신용융자 신규 주수',
        whol_loan_rdmp_stcn BIGINT NULL COMMENT '신용융자 상환 주수',
        whol_loan_rmnd_stcn BIGINT NULL COMMENT '신용융자 잔고 주수',
        whol_loan_new_amt   BIGINT NULL COMMENT '신용융자 신규 금액 (만원)',
        whol_loan_rdmp_amt  BIGINT NULL COMMENT '신용융자 상환 금액 (만원)',
        whol_loan_rmnd_amt  BIGINT NULL COMMENT '신용융자 잔고 금액 (만원)',
        whol_stln_new_stcn  BIGINT NULL COMMENT '대주 신규 주수',
        whol_stln_rdmp_stcn BIGINT NULL COMMENT '대주 상환 주수',
        whol_stln_rmnd_stcn BIGINT NULL COMMENT '대주 잔고 주수',
        whol_stln_new_amt   BIGINT NULL COMMENT '대주 신규 금액 (만원)',
        whol_stln_rdmp_amt  BIGINT NULL COMMENT '대주 상환 금액 (만원)',
        whol_stln_rmnd_amt  BIGINT NULL COMMENT '대주 잔고 금액 (만원)',
        whol_loan_rmnd_rate DECIMAL(9,4) NULL COMMENT '신용잔고율 (상장주식 대비 %)',
        whol_loan_gvrt      DECIMAL(9,4) NULL COMMENT '신용공여율 (거래량 대비 %)',
        whol_stln_rmnd_rate DECIMAL(9,4) NULL COMMENT '대주잔고율 (%)',
        whol_stln_gvrt      DECIMAL(9,4) NULL COMMENT '대주공여율 (%)',
        {_FEATURE_AUDIT_COLUMNS},
        PRIMARY KEY (short_code, trade_date),
        KEY idx_trade_date (trade_date),
        KEY idx_settle_date (settle_date)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
      COMMENT='KIS 종목별 일별 신용잔고 (daily_credit_balance)'
"""
UPSERT_KIS_CREDIT_DAILY: str = _feature_upsert(
    KIS_CREDIT_DAILY_TABLE, ("short_code", "trade_date"), _CREDIT_VALUES
)

_SHORT_SALE_VALUES = (
    "ssts_cntg_qty", "ssts_tr_pbmn", "avrg_prc", "ssts_vol_rlim", "ssts_tr_pbmn_rlim", "acml_vol",
)  # fmt: skip
CREATE_KIS_SHORT_SALE_DAILY: str = f"""
    CREATE TABLE IF NOT EXISTS {KIS_SHORT_SALE_DAILY_TABLE} (
        short_code VARCHAR(10) NOT NULL,
        trade_date DATE        NOT NULL,
        ssts_cntg_qty     BIGINT NULL COMMENT '공매도 체결 수량 (주)',
        ssts_tr_pbmn      BIGINT NULL COMMENT '공매도 거래 대금 (원)',
        avrg_prc          BIGINT NULL COMMENT '공매도 평균가 (원)',
        ssts_vol_rlim     DECIMAL(9,4) NULL COMMENT '공매도 수량 비중 (거래량 대비 %)',
        ssts_tr_pbmn_rlim DECIMAL(9,4) NULL COMMENT '공매도 대금 비중 (거래대금 대비 %)',
        acml_vol          BIGINT NULL COMMENT '그날 거래량 — 미완성 행 점검용',
        {_FEATURE_AUDIT_COLUMNS},
        PRIMARY KEY (short_code, trade_date),
        KEY idx_trade_date (trade_date)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
      COMMENT='KIS 종목별 일별 공매도 (daily_short_sale output2)'
"""
UPSERT_KIS_SHORT_SALE_DAILY: str = _feature_upsert(
    KIS_SHORT_SALE_DAILY_TABLE, ("short_code", "trade_date"), _SHORT_SALE_VALUES
)

_PROGRAM_VALUES = (
    *(f"whol_smtn_{c}" for c in
      ("seln_vol", "shnu_vol", "ntby_qty", "seln_tr_pbmn", "shnu_tr_pbmn", "ntby_tr_pbmn")),
    "acml_vol",
)  # fmt: skip
CREATE_KIS_PROGRAM_TRADE_DAILY: str = f"""
    CREATE TABLE IF NOT EXISTS {KIS_PROGRAM_TRADE_DAILY_TABLE} (
        short_code VARCHAR(10) NOT NULL,
        trade_date DATE        NOT NULL,
        whol_smtn_seln_vol     BIGINT NULL COMMENT '프로그램 매도 수량 (주)',
        whol_smtn_shnu_vol     BIGINT NULL COMMENT '프로그램 매수 수량 (주)',
        whol_smtn_ntby_qty     BIGINT NULL COMMENT '프로그램 순매수 수량 (주)',
        whol_smtn_seln_tr_pbmn BIGINT NULL COMMENT '프로그램 매도 대금 (원)',
        whol_smtn_shnu_tr_pbmn BIGINT NULL COMMENT '프로그램 매수 대금 (원)',
        whol_smtn_ntby_tr_pbmn BIGINT NULL COMMENT '프로그램 순매수 대금 (원)',
        acml_vol               BIGINT NULL COMMENT '그날 거래량 — 미완성 행 점검용',
        {_FEATURE_AUDIT_COLUMNS},
        PRIMARY KEY (short_code, trade_date),
        KEY idx_trade_date (trade_date)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
      COMMENT='KIS 종목별 일별 프로그램매매 (program_trade_by_stock_daily)'
"""
UPSERT_KIS_PROGRAM_TRADE_DAILY: str = _feature_upsert(
    KIS_PROGRAM_TRADE_DAILY_TABLE, ("short_code", "trade_date"), _PROGRAM_VALUES
)

_OPINION_VALUES = (
    "invt_opnn", "invt_opnn_cls_code", "rgbf_invt_opnn", "rgbf_invt_opnn_cls_code",
    "hts_goal_prc", "stck_prdy_clpr",
)  # fmt: skip
CREATE_KIS_INVEST_OPINION: str = f"""
    CREATE TABLE IF NOT EXISTS {KIS_INVEST_OPINION_TABLE} (
        short_code   VARCHAR(10) NOT NULL,
        opinion_date DATE        NOT NULL COMMENT '의견 발표일',
        mbcr_name    VARCHAR(40) NOT NULL COMMENT '증권사',
        invt_opnn               VARCHAR(20) NULL COMMENT '투자의견',
        invt_opnn_cls_code      VARCHAR(4)  NULL,
        rgbf_invt_opnn          VARCHAR(20) NULL COMMENT '직전 투자의견',
        rgbf_invt_opnn_cls_code VARCHAR(4)  NULL,
        hts_goal_prc   BIGINT NULL COMMENT '목표가 (원)',
        stck_prdy_clpr BIGINT NULL COMMENT '발표 전일 종가 (원)',
        {_FEATURE_AUDIT_COLUMNS},
        PRIMARY KEY (short_code, opinion_date, mbcr_name),
        KEY idx_opinion_date (opinion_date)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
      COMMENT='KIS 애널리스트 투자의견 이벤트 (invest_opinion, 괴리율 등 조회시점 값 제외)'
"""
UPSERT_KIS_INVEST_OPINION: str = _feature_upsert(
    KIS_INVEST_OPINION_TABLE, ("short_code", "opinion_date", "mbcr_name"), _OPINION_VALUES
)

_VALUATION_VALUES = (
    "per", "pbr", "eps", "bps", "hts_frgn_ehrt", "vol_tnrt", "marg_rate",
    "hts_avls", "lstn_stcn", "cpfn",
    "invt_caful_yn", "short_over_yn", "temp_stop_yn", "crdt_able_yn", "iscd_stat_cls_code",
)  # fmt: skip
CREATE_KIS_VALUATION_DAILY: str = f"""
    CREATE TABLE IF NOT EXISTS {KIS_VALUATION_DAILY_TABLE} (
        short_code VARCHAR(10) NOT NULL,
        base_date  DATE        NOT NULL COMMENT '장 마감 후 스냅샷 기준일',
        per DECIMAL(14,2) NULL,
        pbr DECIMAL(14,2) NULL,
        eps DECIMAL(14,2) NULL COMMENT '원',
        bps DECIMAL(14,2) NULL COMMENT '원',
        hts_frgn_ehrt DECIMAL(7,2) NULL COMMENT '외국인 보유율 (%)',
        vol_tnrt      DECIMAL(7,2) NULL COMMENT '거래량 회전율 (%)',
        marg_rate     DECIMAL(7,2) NULL COMMENT '증거금률 (%)',
        hts_avls  BIGINT NULL COMMENT '시가총액 (억원)',
        lstn_stcn BIGINT NULL COMMENT '상장 주수',
        cpfn      BIGINT NULL COMMENT '자본금 (억원)',
        invt_caful_yn CHAR(1) NULL COMMENT '투자유의',
        short_over_yn CHAR(1) NULL COMMENT '공매도 과열',
        temp_stop_yn  CHAR(1) NULL COMMENT '거래정지',
        crdt_able_yn  CHAR(1) NULL COMMENT '신용 가능',
        iscd_stat_cls_code VARCHAR(4) NULL COMMENT '종목 상태 구분',
        {_FEATURE_AUDIT_COLUMNS},
        PRIMARY KEY (short_code, base_date),
        KEY idx_base_date (base_date)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
      COMMENT='KIS 종목 밸류에이션·상태 일별 스냅샷 (inquire_price, 과거 없음 — 수집일부터)'
"""
UPSERT_KIS_VALUATION_DAILY: str = _feature_upsert(
    KIS_VALUATION_DAILY_TABLE, ("short_code", "base_date"), _VALUATION_VALUES
)

# 백필 진행 상태 — MIN(trade_date) 로는 "아직 안 받음"과 "원래 과거가 없음"을 구분 못 한다.
CREATE_KIS_BACKFILL_PROGRESS: str = f"""
    CREATE TABLE IF NOT EXISTS {KIS_BACKFILL_PROGRESS_TABLE} (
        api_key      VARCHAR(64) NOT NULL,
        short_code   VARCHAR(10) NOT NULL,
        target_start DATE        NOT NULL COMMENT '여기까지 거슬러 받는다',
        cursor_date  DATE        NOT NULL COMMENT '다음 요청의 끝 날짜',
        done         TINYINT     NOT NULL DEFAULT 0,
        calls        INT         NOT NULL DEFAULT 0,
        rows_loaded  INT         NOT NULL DEFAULT 0,
        updated_at   DATETIME    NOT NULL,
        PRIMARY KEY (api_key, short_code)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
      COMMENT='KIS 피처 백필 이어받기 상태'
"""
UPSERT_KIS_BACKFILL_PROGRESS: str = f"""
    INSERT INTO {KIS_BACKFILL_PROGRESS_TABLE}
        (api_key, short_code, target_start, cursor_date, done, calls, rows_loaded, updated_at)
    VALUES (:api_key, :short_code, :target_start, :cursor_date, :done, :calls, :rows_loaded, :updated_at)
    ON DUPLICATE KEY UPDATE
        target_start = VALUES(target_start),
        cursor_date  = VALUES(cursor_date),
        done         = VALUES(done),
        calls        = calls + VALUES(calls),
        rows_loaded  = rows_loaded + VALUES(rows_loaded),
        updated_at   = VALUES(updated_at)
"""
SELECT_KIS_BACKFILL_PROGRESS: str = f"""
    SELECT api_key, short_code, target_start, cursor_date, done
    FROM {KIS_BACKFILL_PROGRESS_TABLE}
    WHERE api_key IN :api_keys AND short_code IN :codes
"""

# 백필 대상 — 기간 중 한 번이라도 거래된 주식 (상장폐지 종목 포함: 생존 편향 방지).
SELECT_KIS_STOCKS_TRADED_BETWEEN: str = f"""
    SELECT d.short_code FROM {DAILY_STOCK_PRICE_TABLE} d
    LEFT JOIN {KOSPI_TABLE} i ON i.short_code = d.short_code
    WHERE d.stck_bsop_date BETWEEN :start AND :end
      AND (i.security_group_code IS NULL OR i.security_group_code NOT IN ('EF', 'EN'))
    GROUP BY d.short_code
    ORDER BY MAX(d.stck_bsop_date) DESC, SUM(d.acml_tr_pbmn) DESC
"""

# ETL 원천. 종목 묶음 단위로 읽어 메모리를 묶는다 (--kis-etl-days 0 이면 수만 건의 JSON).
# 정렬은 필요 없다 — 같은 키는 latest_wins 가 fetched_at 으로 고른다 (큰 JSON filesort 방지).
SELECT_KIS_SNAPSHOT_CODES: str = f"""
    SELECT DISTINCT scope_code FROM {KIS_SNAPSHOT_TABLE}
    WHERE api_key = :api_key AND base_date BETWEEN :start AND :end
"""
SELECT_KIS_SNAPSHOT_FOR_ETL_CODES: str = f"""
    SELECT scope_code, base_date, payload, fetched_at FROM {KIS_SNAPSHOT_TABLE}
    WHERE api_key = :api_key AND base_date BETWEEN :start AND :end
      AND scope_code IN :codes
"""

# 분석용 일별 뷰 — 일봉에 피처를 붙인다. 신용은 settle_date 로 "알 수 있는 날"을 함께 준다.
CREATE_V_KIS_STOCK_DAILY_FEATURES: str = f"""
    CREATE OR REPLACE VIEW {V_KIS_STOCK_DAILY_FEATURES} AS
    SELECT p.short_code, p.stck_bsop_date AS trade_date,
           p.stck_clpr, p.acml_vol, p.acml_tr_pbmn,
           pg.whol_smtn_ntby_qty AS pgm_ntby_qty, pg.whol_smtn_ntby_tr_pbmn AS pgm_ntby_tr_pbmn,
           ss.ssts_cntg_qty, ss.ssts_tr_pbmn, ss.ssts_vol_rlim,
           cr.settle_date AS credit_settle_date, cr.whol_loan_rmnd_rate, cr.whol_loan_rmnd_amt,
           cr.whol_loan_gvrt, cr.whol_stln_rmnd_stcn,
           iv.frgn_ntby_qty, iv.orgn_ntby_qty, iv.prsn_ntby_qty,
           iv.frgn_ntby_tr_pbmn, iv.orgn_ntby_tr_pbmn, iv.prsn_ntby_tr_pbmn,
           va.per, va.pbr, va.hts_frgn_ehrt, va.hts_avls
    FROM {DAILY_STOCK_PRICE_TABLE} p
    LEFT JOIN {KIS_PROGRAM_TRADE_DAILY_TABLE} pg
           ON pg.short_code = p.short_code AND pg.trade_date = p.stck_bsop_date
    LEFT JOIN {KIS_SHORT_SALE_DAILY_TABLE} ss
           ON ss.short_code = p.short_code AND ss.trade_date = p.stck_bsop_date
    LEFT JOIN {KIS_CREDIT_DAILY_TABLE} cr
           ON cr.short_code = p.short_code AND cr.trade_date = p.stck_bsop_date
    LEFT JOIN {KIS_INVESTOR_DAILY_TABLE} iv
           ON iv.short_code = p.short_code AND iv.trade_date = p.stck_bsop_date
    LEFT JOIN {KIS_VALUATION_DAILY_TABLE} va
           ON va.short_code = p.short_code AND va.base_date = p.stck_bsop_date
"""

KIS_FEATURE_CREATES: tuple[str, ...] = (
    CREATE_KIS_CREDIT_DAILY,
    CREATE_KIS_SHORT_SALE_DAILY,
    CREATE_KIS_PROGRAM_TRADE_DAILY,
    CREATE_KIS_INVEST_OPINION,
    CREATE_KIS_VALUATION_DAILY,
    CREATE_KIS_BACKFILL_PROGRESS,
    CREATE_V_KIS_STOCK_DAILY_FEATURES,
)


# ════════════════════════════════════════════════════════════════════════════
# 시그널 엔진 (2단계) — docs/signal_engine_design.md
# ════════════════════════════════════════════════════════════════════════════
# 거래일 캘린더: 날짜별 실제 거래 종목 수 (idx_date 사용). 휴장일의 잡행은 코드에서 거른다.
SELECT_TRADING_DAY_COUNTS: str = f"""
    SELECT stck_bsop_date, COUNT(*) FROM {DAILY_STOCK_PRICE_TABLE}
    WHERE stck_bsop_date >= :start AND acml_vol > 0
    GROUP BY stck_bsop_date
"""
# 원주가 + 수정 기준 전일대비 — signal_engine.prices.adjust_prices 의 입력.
SELECT_SIGNAL_RAW_PRICES: str = f"""
    SELECT short_code, stck_bsop_date AS trade_date, stck_oprc AS open, stck_hgpr AS high,
           stck_lwpr AS low, stck_clpr AS close, acml_vol AS volume,
           acml_tr_pbmn AS value, prdy_vrss
    FROM {DAILY_STOCK_PRICE_TABLE}
    WHERE short_code IN :codes AND stck_bsop_date BETWEEN :start AND :end
"""
# 유니버스 제외 — 코스피 마스터의 주식(ST) 외 그룹 + 이름에 '스팩'. 코스닥 마스터는 그룹 코드가 비어 있다.
SELECT_SIGNAL_EXCLUDED_CODES: str = f"""
    SELECT short_code FROM {KOSPI_TABLE}
    WHERE security_group_code <> 'ST' OR korean_name LIKE '%스팩%'
    UNION
    SELECT short_code FROM {KOSDAQ_TABLE} WHERE korean_name LIKE '%스팩%'
"""
# KIS 피처 원천 — signal_engine.features_kis 입력. 종목·기간은 바인딩.
SELECT_SIGNAL_KIS_INVESTOR: str = f"""
    SELECT short_code, trade_date, frgn_ntby_tr_pbmn, orgn_ntby_tr_pbmn, prsn_ntby_tr_pbmn
    FROM {KIS_INVESTOR_DAILY_TABLE}
    WHERE short_code IN :codes AND trade_date BETWEEN :start AND :end
"""
SELECT_SIGNAL_KIS_PROGRAM: str = f"""
    SELECT short_code, trade_date, whol_smtn_ntby_tr_pbmn FROM {KIS_PROGRAM_TRADE_DAILY_TABLE}
    WHERE short_code IN :codes AND trade_date BETWEEN :start AND :end
"""
SELECT_SIGNAL_KIS_SHORT: str = f"""
    SELECT short_code, trade_date, ssts_vol_rlim FROM {KIS_SHORT_SALE_DAILY_TABLE}
    WHERE short_code IN :codes AND trade_date BETWEEN :start AND :end
"""
SELECT_SIGNAL_KIS_CREDIT: str = f"""
    SELECT short_code, trade_date, settle_date, whol_loan_rmnd_rate, whol_loan_new_amt
    FROM {KIS_CREDIT_DAILY_TABLE}
    WHERE short_code IN :codes AND trade_date BETWEEN :start AND :end
"""
SELECT_SIGNAL_KIS_OPINION: str = f"""
    SELECT short_code, opinion_date, hts_goal_prc, stck_prdy_clpr, invt_opnn, rgbf_invt_opnn
    FROM {KIS_INVEST_OPINION_TABLE}
    WHERE short_code IN :codes AND opinion_date BETWEEN :start AND :end
"""
# 종목별 첫 가격일 — 상장 경과 세션 계산 (로드 구간과 무관하게).
SELECT_SIGNAL_FIRST_DATES: str = f"""
    SELECT short_code, MIN(stck_bsop_date) FROM {DAILY_STOCK_PRICE_TABLE} GROUP BY short_code
"""
