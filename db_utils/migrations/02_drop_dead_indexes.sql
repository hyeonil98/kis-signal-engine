-- ============================================================================
-- 2단계: 쓰이지 않는 인덱스 제거  (2026-09-12)
--
-- ※ 2026-09-12 root 권한으로 performance_schema 실사용 통계를 확인해 내용을 고쳤다.
--   코드 grep 만으로 내린 첫 판단 중 두 가지가 틀렸다 — 아래 각주 참고.
--
-- 실행:  README.md 2단계 참고 (앱 DB 계정 권한으로 가능, 온라인 DDL)
--
-- ── 판정 근거 ───────────────────────────────────────────────────────────────
-- performance_schema.table_io_waits_summary_by_index_usage 의 count_read.
-- 관측 창은 MySQL 가동 시간(측정 시점 약 2.7일)이다.
--
--   ★ count_read = 0 은 "이 인덱스는 영원히 안 쓰인다"는 증명이 아니다.
--     2.7일 안에 안 돌았을 뿐인 주간/월간 배치가 있을 수 있다. 아래 목록을
--     지우기 전에, 주간 배치나 백테스트를 한 번 돌리고 다시 재 볼 것:
--
--       SELECT index_name, count_read
--       FROM   performance_schema.table_io_waits_summary_by_index_usage
--       WHERE  object_schema='finance_db' AND object_name='<테이블>'
--       ORDER  BY count_read;
-- ============================================================================

-- ── 변경 전 스냅샷 ──────────────────────────────────────────────────────────
SELECT table_name,
       ROUND(data_length /1024/1024, 1) AS data_mb,
       ROUND(index_length/1024/1024, 1) AS index_mb
FROM   information_schema.tables
WHERE  table_schema = DATABASE()
  AND  table_name IN ('daily_stock_prices','tb_minute_candles',
                      'tb_technical_indicators','tb_candle_patterns');


-- ────────────────────────────────────────────────────────────────────────────
-- (1) daily_stock_prices — 가격 단일 인덱스 3개  [회수 약 415MB]
--
-- 실측 count_read:  stck_oprc 0 / stck_hgpr 0 / stck_lwpr 0
-- 크기:             각 137.8 ~ 138.8 MB
-- 코드 근거:        이 컬럼들을 WHERE 에 쓰는 곳은 전부 컬럼 대 컬럼 비교라
--                   (p.stck_clpr > t.bb_upper_20 / p.stck_clpr > p.stck_oprc)
--                   인덱스를 쓸 수 없다.
--
-- 롤백:
--   ALTER TABLE daily_stock_prices ADD INDEX `stck_oprc` (`stck_oprc`);
--   ALTER TABLE daily_stock_prices ADD INDEX `stck_hgpr` (`stck_hgpr`);
--   ALTER TABLE daily_stock_prices ADD INDEX `stck_lwpr` (`stck_lwpr`);
-- ────────────────────────────────────────────────────────────────────────────
ALTER TABLE daily_stock_prices DROP INDEX `stck_oprc`;
ALTER TABLE daily_stock_prices DROP INDEX `stck_hgpr`;
ALTER TABLE daily_stock_prices DROP INDEX `stck_lwpr`;

-- ⚠ stck_clpr 는 뺐다. 코드상으로는 위 셋과 똑같이 못 쓰는 인덱스인데
--   count_read 가 3,468,063 으로 잡힌다. 행 수(395만)와 비슷한 걸 보면
--   옵티마이저가 풀스캔이 필요할 때 "가장 좁은 인덱스"로 골라 훑은 것이다
--   (조건 검색이 아니라 스캔 경로로 쓰인 것). 지워도 uk_stock_date 가 대신하므로
--   기능상 문제는 없지만, 위 셋과 근거의 성격이 다르므로 따로 판단할 것.
--   지우려면: ALTER TABLE daily_stock_prices DROP INDEX `stck_clpr`;


-- ────────────────────────────────────────────────────────────────────────────
-- (2) tb_technical_indicators — 저카디널리티 단일 인덱스 5개  [회수 약 364MB]
--
-- 실측 count_read 가 전부 0:
--   idx_rsi_signal      86.6 MB   idx_price_vs_cloud  80.6 MB
--   idx_complex_signal  79.6 MB   idx_ma224_breakout  59.6 MB
--   idx_macd_cross      57.6 MB
--
-- 왜 안 쓰이나: 값이 2~5종뿐인 단일 컬럼 인덱스다. 실제 쿼리는 전부
--   `WHERE stck_bsop_date = :target_date AND <조건>` 이라 날짜가 앞에 온
--   복합 인덱스여야 걸린다. 실제로 쓰이는 건 uk_stock_date(4,702만 회)와
--   idx_date(482만 회)다.
--
-- 대체 인덱스를 같이 만든다 — 지우기만 하면 조건 필터가 느려질 수 있다.
--
-- 롤백: 아래 DROP 을 ADD INDEX 로 바꿔 되돌리고, 새로 만든 둘을 지운다.
-- ────────────────────────────────────────────────────────────────────────────
ALTER TABLE tb_technical_indicators DROP INDEX `idx_rsi_signal`;
ALTER TABLE tb_technical_indicators DROP INDEX `idx_macd_cross`;
ALTER TABLE tb_technical_indicators DROP INDEX `idx_price_vs_cloud`;
ALTER TABLE tb_technical_indicators DROP INDEX `idx_complex_signal`;
ALTER TABLE tb_technical_indicators DROP INDEX `idx_ma224_breakout`;

ALTER TABLE tb_technical_indicators ADD INDEX `idx_date_signal` (`stck_bsop_date`,`complex_signal`);
ALTER TABLE tb_technical_indicators ADD INDEX `idx_date_ma224`  (`stck_bsop_date`,`ma224_breakout`);


-- ────────────────────────────────────────────────────────────────────────────
-- (3) tb_candle_patterns — count_read 0 인 인덱스 3개
--
--   idx_trade_signal 0 / idx_evening_star 0 / idx_engulfing 0
--   (idx_morning_star 는 3,459,885 회로 실제 쓰인다 — 남긴다)
--
-- 이 테이블은 735MB 로 작아서 회수량이 크지 않다. 다만 패턴 배치가 매 행마다
-- 인덱스를 갱신하므로 적재 속도에는 도움이 된다.
--
-- ⚠ idx_evening_star / idx_engulfing 은 morning_star 와 짝을 이루는 전략용이다.
--   2.7일 창에서 0 이라고 해서 안 쓰는 게 아닐 수 있다. 전략 스캔을 한 번 돌리고
--   다시 재 본 뒤 지울 것. 급하지 않으면 건너뛰어도 된다.
--
-- ALTER TABLE tb_candle_patterns DROP INDEX `idx_trade_signal`;
-- ALTER TABLE tb_candle_patterns DROP INDEX `idx_evening_star`;
-- ALTER TABLE tb_candle_patterns DROP INDEX `idx_engulfing`;


-- ============================================================================
-- (4) tb_minute_candles — idx_code_date 는 지우지 말 것  ← 첫 판단을 뒤집음
--
-- 처음에는 "uk_code_date_hour 의 왼쪽 접두사이므로 100% 중복"이라고 봤다.
-- 구조적으로는 맞지만, 실측을 보면 옵티마이저가 **일부러** 이걸 고르고 있다:
--
--   idx_date           read = 590,965,867   1,926 MB
--   idx_code_date      read = 141,100,394   3,281 MB   ← 실제로 쓰인다
--   uk_code_date_hour  read =       9,211   6,500 MB   ← 거의 안 쓰인다
--
-- 이유는 크기다. idx_code_date(3.3GB)가 uk_code_date_hour(6.5GB)의 절반이라
-- 같은 (종목,날짜) 검색에 읽을 페이지가 절반이다. 지우면 종목별 조회가
-- 2배 큰 인덱스를 훑게 되어 오히려 느려진다.
--
-- 진짜 낭비는 uk_code_date_hour 다 — 6.5GB 를 차지하면서 하는 일이 사실상
-- UPSERT 의 중복 방지뿐이다(read 9,211회). 그런데 이건 지울 수 없다.
-- ON DUPLICATE KEY UPDATE 가 이 키에 의존하기 때문이다.
--
-- → 4단계 재구축이 이걸 해결한다. 새 구조에서는
--      PRIMARY KEY (stck_bsop_date, short_code, stck_cntg_hour)
--   가 유일성 보장을 떠맡으므로 uk_code_date_hour 가 통째로 사라진다.
--   6.5GB 회수 + UPSERT 마다 갱신하던 인덱스가 하나 줄어든다.
--   idx_code_date 는 그대로 남겨 종목별 조회를 계속 받는다.
--
-- 즉 이 테이블의 인덱스 정리는 2단계가 아니라 4단계에서 일어난다.
-- ============================================================================


-- ── 통계 갱신 ───────────────────────────────────────────────────────────────
ANALYZE TABLE daily_stock_prices;
ANALYZE TABLE tb_technical_indicators;


-- ── 변경 후 확인 ────────────────────────────────────────────────────────────
SELECT table_name,
       ROUND(data_length /1024/1024, 1) AS data_mb,
       ROUND(index_length/1024/1024, 1) AS index_mb
FROM   information_schema.tables
WHERE  table_schema = DATABASE()
  AND  table_name IN ('daily_stock_prices','tb_technical_indicators');
