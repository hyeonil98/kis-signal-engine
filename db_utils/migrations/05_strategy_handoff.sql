-- ============================================================================
-- 05: 종가 베팅 실매매를 trading-agent 로 넘긴다  (2026-12-17)
--
-- 실행:  앱 DB 계정 권한으로 이 파일을 그대로 실행한다 (두 문장 모두 온라인 DDL).
--        mysql -h <DB_HOST> -P <DB_PORT> -u <DB_USER> -p finance_db < 05_strategy_handoff.sql
--
-- ── 무엇이 바뀌나 ───────────────────────────────────────────────────────────
-- 예전: trading-api 의 live_trading.py 가 14:50 에 후보를 고르고 15:10 에 주문까지 냈다.
-- 이제: trading-api 는 후보만 고른다 (batch: --steps picks → tb_strategy_picks).
--       주문·감시·청산은 trading-agent 의 전략 실행기가 한다 (tb_live_trades 에 기록).
--       같은 계좌에 주문을 내는 프로그램을 하나로 줄이려는 것이다.
--
-- ── tb_strategy_picks ───────────────────────────────────────────────────────
-- signal_date 와 trade_date 가 다르다. 14:50 에는 오늘 일봉·지표가 아직 없다
-- (daily 16:10, technical 17:30). 그래서 **직전 영업일 지표**로 고르고 오늘 종가에 산다.
--
-- ── tb_live_trades 추가 칼럼 ────────────────────────────────────────────────
-- strategy_id    : 어떤 전략의 포지션인가
-- filled_qty     : 실제 매수 체결 수량 (주문수량과 다를 수 있다)
-- buy_fill_price : 실제 매수 평균 체결가. 목표가·손절가는 이 값 기준이다
-- sell_order_id  : 매도 주문번호 (status=SELLING 동안 체결 확인에 쓴다)
-- order_price 는 예전과 같이 "기준가"(주문 직전 현재가)이고, executed_price 는 매도 체결가다.
--
-- ── 되돌리기 ────────────────────────────────────────────────────────────────
--   DROP TABLE tb_strategy_picks;
--   ALTER TABLE tb_live_trades DROP COLUMN strategy_id, DROP COLUMN filled_qty,
--         DROP COLUMN buy_fill_price, DROP COLUMN sell_order_id;
-- ============================================================================

CREATE TABLE IF NOT EXISTS tb_strategy_picks (
    idx           BIGINT       NOT NULL AUTO_INCREMENT,
    strategy_id   VARCHAR(64)  NOT NULL COMMENT '전략 id (tb_strategy_configs)',
    trade_date    DATE         NOT NULL COMMENT '매수할 날 (오늘)',
    signal_date   DATE         NOT NULL COMMENT '후보를 고른 지표 날짜 (직전 영업일)',
    rank_no       INT          NOT NULL COMMENT '선정 순위 (1부터)',
    short_code    VARCHAR(10)  NOT NULL,
    korean_name   VARCHAR(100),
    market        VARCHAR(10),
    ref_price     INT          NOT NULL DEFAULT 0 COMMENT 'signal_date 종가 (참고용 — 주문은 현재가 기준)',
    score         DECIMAL(10,2) NOT NULL DEFAULT 0,
    target_rate   DECIMAL(8,4) NOT NULL COMMENT '목표 수익률 (0.10 = +10%)',
    stop_rate     DECIMAL(8,4) NOT NULL COMMENT '손절 수익률 (-0.03 = -3%)',
    created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (idx),
    UNIQUE KEY uk_strategy_date_code (strategy_id, trade_date, short_code),
    INDEX idx_trade_date (trade_date)
) COMMENT='전략별 당일 매수 후보 (trading-api 가 쓰고 trading-agent 가 읽는다)';

ALTER TABLE tb_live_trades
    ADD COLUMN strategy_id    VARCHAR(64) NULL COMMENT '전략 id' AFTER idx,
    ADD COLUMN filled_qty     INT         NULL COMMENT '매수 체결수량' AFTER order_qty,
    ADD COLUMN buy_fill_price INT         NULL COMMENT '매수 평균체결가' AFTER order_price,
    ADD COLUMN sell_order_id  VARCHAR(50) NULL COMMENT '매도 주문번호' AFTER order_id,
    ALGORITHM=INPLACE, LOCK=NONE;

-- ── (선택) trading-agent 전용 계정 ───────────────────────────────────────────
-- 에이전트는 finance_db 를 읽기만 하고, 쓰는 곳은 tb_live_trades 하나뿐이다.
-- 권한으로도 그 경계를 지키려면 root 로 아래를 실행하고, trading-agent .env 의
-- STRATEGY_DB_USER / STRATEGY_DB_PASSWORD 에 넣는다.
--
--   CREATE USER 'trading_agent'@'%' IDENTIFIED BY '<비밀번호>';
--   GRANT SELECT ON finance_db.* TO 'trading_agent'@'%';
--   GRANT INSERT, UPDATE ON finance_db.tb_live_trades TO 'trading_agent'@'%';
