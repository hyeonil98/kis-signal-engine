-- ============================================================================
-- 03: daily_stock_prices 날짜 인덱스 추가  (2026-12-11)
--
-- 실행:  apply.py add-indexes --dry-run  →  apply.py add-indexes
--        (앱 DB 계정 권한으로 가능. 온라인 DDL 이라 배치 적재를 막지 않는다)
--
-- ── 왜 필요한가 ─────────────────────────────────────────────────────────────
-- daily_stock_prices 의 인덱스는 PK(idx), uk_stock_date(short_code, stck_bsop_date),
-- stck_clpr 뿐이라 "날짜만으로" 거르는 쿼리는 전부 714만 행 풀스캔이다.
-- 코드 전수 조사(72개 쿼리)에서 이 패턴만 인덱스 공백으로 남았다:
--   · 백테스트 후보 — SELECT_CLOSING_PRICE_CANDIDATES / SELECT_BB_VOLUME_CANDIDATES /
--     custom_strategy 의 파생 테이블 tr·mk (WHERE stck_bsop_date = :d)
--     → 백테스트 1회에 거래일 수(약 300)만큼 반복된다
--   · SELECT_TRADING_DATES (DISTINCT 날짜 BETWEEN) — 백테스트·모의매매 시작마다
--   · MAX/MIN(stck_bsop_date) — run_batch _snapshot, data_health, data_service,
--     DataLoader.get_date_range, minute_history top_codes
--   · SELECT_SCREENER, data_health 커버리지, DataLoader 날짜 전용 로드
-- 실사용 통계(2026-12-09 재기동 이후): 이 테이블 풀스캔 행 1,533만.
--
-- ── 측정 ────────────────────────────────────────────────────────────────────
-- 격리된 복제 DB(idx-bench) 측정치는 README.md 3단계 표 참고.
--
-- ── 되돌리기 ────────────────────────────────────────────────────────────────
--   ALTER TABLE daily_stock_prices DROP INDEX idx_date, ALGORITHM=INPLACE, LOCK=NONE;
-- ============================================================================

ALTER TABLE daily_stock_prices
    ADD INDEX idx_date (stck_bsop_date),
    ALGORITHM=INPLACE, LOCK=NONE;
