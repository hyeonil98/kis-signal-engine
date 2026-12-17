-- ============================================================================
-- 04: tb_kis_snapshot 압축 + 기준일 인덱스  (2026-12-11)
--
-- ── 왜 필요한가 ─────────────────────────────────────────────────────────────
-- payload 가 JSON 원문이라 압축이 잘 된다. 복사본 실측: 데이터 139MB -> 39MB (-72%).
-- 예상 증가량(연 약 60GB)이 압축 후 약 17GB 로 줄어든다.
-- idx_base_date 는 보관 정책(batch_scripts/kis_retention.py, run_batch --steps kis_retention)의
-- 날짜 범위 DELETE 가 PK(api_key 선두)로는 범위를 못 잡아 풀스캔하는 것을 막는다.
--
-- ── 보관 정책 ───────────────────────────────────────────────────────────────
--   종목별 행 : 최근 90일 매일 → 1년까지 주(ISO)마다 마지막 기준일만 → 1년 넘으면 삭제
--   시장 단위 : (scope_code '' / NAS / NYS / AMS) 2년 보관 후 삭제
--   cron: 매일 05:30 run_batch.py --steps kis_retention
--
-- ── 실행 (일회성 — 다시 돌리면 ADD INDEX 중복으로 실패한다) ────────────────────────────────────────────────────────────────────
-- 테이블을 다시 쓰는 DDL 이다. 수집 cron(07:00/17:50/21:00/주말 10:00)과 겹치지 않을 때 실행.
--
-- 적용 후 압축 실패율 점검: SELECT * FROM INFORMATION_SCHEMA.INNODB_CMP;
--   (compress_ops_ok / compress_ops 가 낮아지면 KEY_BLOCK_SIZE=16 검토)
--
-- ── 되돌리기 ────────────────────────────────────────────────────────────────
--   ALTER TABLE tb_kis_snapshot ROW_FORMAT=DYNAMIC KEY_BLOCK_SIZE=0, DROP INDEX idx_base_date;
-- ============================================================================

ALTER TABLE tb_kis_snapshot
    ROW_FORMAT=COMPRESSED KEY_BLOCK_SIZE=8,
    ADD INDEX idx_base_date (base_date);
