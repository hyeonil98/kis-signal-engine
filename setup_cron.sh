#!/usr/bin/env bash
# ============================================================
# 배치 크론탭 등록 스크립트
# 실행: bash setup_cron.sh
# ============================================================

set -euo pipefail

# ── 설정 ─────────────────────────────────────────────────────
# 배포 계정으로 실행한다. 경로가 다르면 환경변수로 넘긴다.
PROJECT_DIR="${PROJECT_DIR:-$HOME/projects/trading-api}"
UV_BIN="${UV_BIN:-$HOME/.local/bin/uv}"
LOG_DIR="${PROJECT_DIR}/logs"
PYTHON_CMD="${UV_BIN} run python"
RUN_CMD="cd ${PROJECT_DIR} && ${PYTHON_CMD} batch_scripts/run_batch.py"
# 종가 베팅 후보를 고를 전략 id (공백으로 여러 개). 주문은 trading-agent 의 전략 실행기가 낸다.
#   예) PICKS_STRATEGIES="custom_ma_cloud_volume" bash setup_cron.sh
PICKS_STRATEGIES="${PICKS_STRATEGIES:-closing_price}"

# ── 사전 검사 ─────────────────────────────────────────────────
echo "========================================"
echo "  배치 크론탭 등록"
echo "========================================"

# 프로젝트 디렉터리 확인
if [ ! -d "$PROJECT_DIR" ]; then
  echo "[ERROR] 프로젝트 디렉터리가 없습니다: $PROJECT_DIR"
  exit 1
fi

# uv 바이너리 확인
if [ ! -x "$UV_BIN" ]; then
  echo "[ERROR] uv 바이너리가 없습니다: $UV_BIN"
  echo "        설치: curl -LsSf https://astral.sh/uv/install.sh | sh"
  exit 1
fi

# run_batch.py 확인
if [ ! -f "${PROJECT_DIR}/batch_scripts/run_batch.py" ]; then
  echo "[ERROR] run_batch.py가 없습니다: ${PROJECT_DIR}/batch_scripts/run_batch.py"
  exit 1
fi

# ── 로그 디렉터리 생성 ────────────────────────────────────────
mkdir -p "$LOG_DIR"
echo "[OK] 로그 디렉터리: $LOG_DIR"

# ── 서버 시간대 출력 ──────────────────────────────────────────
echo ""
echo "[INFO] 서버 현재 시각: $(date)"
echo "[INFO] 시간대: $(timedatectl 2>/dev/null | grep 'Time zone' | awk '{print $3}' || cat /etc/timezone 2>/dev/null || echo '확인불가')"
echo ""

# ── 기존 크론탭 백업 ──────────────────────────────────────────
BACKUP_FILE="/tmp/crontab_backup_$(date +%Y%m%d_%H%M%S).txt"
crontab -l > "$BACKUP_FILE" 2>/dev/null || true
echo "[OK] 기존 크론탭 백업: $BACKUP_FILE"

# ── 크론탭 항목 정의 ──────────────────────────────────────────
# 중복 등록 방지용 마커
#   BEGIN_MARK ~ END_MARK 사이가 이 스크립트가 관리하는 블록이다. 재등록 때 블록을 통째로 지운다.
#   MARKER 는 예전 형식(블록 경계 없이 머리 주석에만 마커)과의 호환을 위해 남긴다.
MARKER="# [trading-batch]"
BEGIN_MARK="# >>> trading-batch BEGIN (setup_cron.sh 관리, 손으로 고치지 말 것) >>>"
END_MARK="# <<< trading-batch END <<<"

NEW_CRONS=$(cat <<EOF
${BEGIN_MARK}
${MARKER} =============================================
${MARKER} 자동 트레이딩 배치 (setup_cron.sh 등록)
${MARKER} 서버 시간대: Asia/Seoul (KST = UTC+9)
${MARKER} =============================================

# ── 국내주식 ─────────────────────────────────────────────────────
# [1] 종목 마스터 다운로드 — 평일 07:30 (장 시작 전)
30 7 * * 1-5 ${RUN_CMD} --steps download >> ${LOG_DIR}/cron_download.log 2>&1

# [2] 일봉 수집 — 평일 16:10 (장 마감 후)
10 16 * * 1-5 ${RUN_CMD} --steps daily >> ${LOG_DIR}/cron_daily.log 2>&1

# [3] 기술지표 + 캔들패턴 계산 — 평일 17:30 (일봉 수집 완료 후)
30 17 * * 1-5 ${RUN_CMD} --steps technical >> ${LOG_DIR}/cron_technical.log 2>&1

# [4] 국내 분봉 수집 — 평일 15:35 (장 마감 직후)
35 15 * * 1-5 ${RUN_CMD} --steps minute >> ${LOG_DIR}/cron_minute.log 2>&1

# [4-1] 분봉 파티션 확보 — 평일 15:30 (분봉 수집 5분 전)
#   tb_minute_candles 는 월별 RANGE 파티션이다. 파티션이 없는 날짜의 행은 pmax 로
#   흘러들어가고, 그러면 그 달은 프루닝이 안 되는 거대 파티션이 된다. 한 번 섞이면
#   REORGANIZE 로 수천만 행을 다시 써야 하므로, 수집 직전에 매번 확인한다.
#   확보할 게 없으면 메타데이터 조회 한 번으로 끝나 부담이 없다.
#   ※ 보관 기간 삭제는 켜지 않았다. 켜려면 --retention-months N 을 붙인다 (되돌릴 수 없다).
30 15 * * 1-5 ${RUN_CMD} --steps partition >> ${LOG_DIR}/cron_partition.log 2>&1

# [4-2] 종가 베팅 매수 후보 — 평일 14:45
#   직전 영업일 지표로 고른다 (오늘 지표는 17:30 에야 생긴다). 결과는 tb_strategy_picks.
#   trading-agent 전략 실행기가 15:10 에 이 표를 읽어 산다. 이 배치는 주문을 내지 않는다.
#   직전 영업일 지표가 없으면 FAIL 로 끝나고 그날은 아무것도 사지 않는다.
45 14 * * 1-5 ${RUN_CMD} --steps picks --strategy ${PICKS_STRATEGIES} >> ${LOG_DIR}/cron_picks.log 2>&1

# [5] 백필 (누락 데이터 보충) — 토요일 02:00
0 2 * * 6 ${RUN_CMD} --steps backfill >> ${LOG_DIR}/cron_backfill.log 2>&1

# ── 해외선물 종목 마스터 ──────────────────────────────────────────
# [6] 해외선물 마스터 (ffcode.mst) — 매주 월요일 07:00
#     최다월물(most_traded_yn) / 최근월물(nearest_month_yn) 월물 롤오버 반영
0 7 * * 1 ${RUN_CMD} --steps futures_master >> ${LOG_DIR}/cron_futures_master.log 2>&1

# [7] 해외옵션 마스터 (focode.mst + fostkcode.mst) — 매주 월요일 07:10
#     지수옵션 + 주식옵션 종목리스트 (만기월 갱신)
10 7 * * 1 ${RUN_CMD} --steps options_master >> ${LOG_DIR}/cron_options_master.log 2>&1

# ── 해외선물 시세 ────────────────────────────────────────────────
# [8] 해외선물 분봉 수집 — 평일 07:20 (미국 야간장 마감 후 KST 기준)
#     CME E-mini(ES/NQ) 미국 정규장 종료: ~05:00 KST (EDT 기준 16:00)
#     07:20에 전날 미국 세션 분봉 데이터 일괄 수집
20 7 * * 1-5 ${RUN_CMD} --steps futures_minute >> ${LOG_DIR}/cron_futures_minute.log 2>&1

# [9] 해외선물 현재가 스냅샷 — 평일 09:00, 15:30 (한국장 오전/마감 전)
#     most_traded_yn=1 종목 현재가 수집 → tb_futures_price
0 9 * * 1-5 ${RUN_CMD} --steps futures >> ${LOG_DIR}/cron_futures_am.log 2>&1
30 15 * * 1-5 ${RUN_CMD} --steps futures >> ${LOG_DIR}/cron_futures_pm.log 2>&1

# ── KIS 전체 API 수집 (batch_scripts/kis_data_batch.py, 단일 kis lock, 12/s) ──
# [10] 국내 — 평일 21:00. 투자자 동향은 20:40 무렵 확정된다. 봇이 쉬는 시간대다.
#      kis_flow 약 6분, kis_all_stock(상위 200·ETF 50·ELW 50) 약 11분
0 21 * * 1-5 ${RUN_CMD} --steps kis_market kis_flow kis_all_market kis_all_stock kis_features >> ${LOG_DIR}/cron_kis_data.log 2>&1
# [11] 장 마감 직후에만 값이 있는 API(시간외 예상체결 등)를 위한 시장 스냅샷 — 평일 17:50
#      daily(16:10) 이후라 기준일이 당일이다. 21:00 실행은 빈 응답으로 이 값을 덮지 않는다
50 17 * * 1-5 ${RUN_CMD} --steps kis_all_market >> ${LOG_DIR}/cron_kis_data.log 2>&1
# [12] 미국 종목별 API — us_daily 와 같은 줄(07:00 화~토)에서 이어 실행해 최신 유니버스를 쓴다
0 7 * * 2-6 ${RUN_CMD} --steps us_daily kis_all_us >> ${LOG_DIR}/cron_us_daily.log 2>&1
# [12-1] 미국 종목 마스터 — 월요일 06:30. 주 첫 us_daily(화 07:00) 전에 신규 상장·폐지를 반영한다
30 6 * * 1 ${RUN_CMD} --steps us_master >> ${LOG_DIR}/cron_us_master.log 2>&1
# [12-2] 미국 일봉 구멍 메우기 — 일요일 03:00. 증분(us_daily)이 못 채우는 앞쪽 빈 이력을 재수집한다
0 3 * * 0 ${RUN_CMD} --steps us_backfill >> ${LOG_DIR}/cron_us_backfill.log 2>&1
# [13] 국내 전 종목 — 토요일 10:00 (약 11만 호출, 12/s 로 2.5시간)
0 10 * * 6 ${RUN_CMD} --steps kis_all_stock kis_features --kis-top 0 >> ${LOG_DIR}/cron_kis_weekly.log 2>&1
# [14] 미국 전 종목 — 일요일 10:00 (약 6만 호출)
0 10 * * 0 ${RUN_CMD} --steps kis_all_us --kis-top 0 >> ${LOG_DIR}/cron_kis_weekly.log 2>&1
# [15] 실패 API 재검사 — 토요일 09:50. 성공한 API 는 batch_scripts/kis_allowlist.json 에 추가되어 10:00 수집부터 반영된다
50 9 * * 6 cd ${PROJECT_DIR} && ${PYTHON_CMD} research/kis_probe/probe_all.py --retry-failed >> ${LOG_DIR}/cron_kis_probe.log 2>&1
# [16] KIS 스냅샷 보관 정리 — 매일 05:30. 종목별 90일 일별·1년 주별, 시장 단위 2년 (batch_scripts/kis_retention.py)
30 5 * * * ${RUN_CMD} --steps kis_retention >> ${LOG_DIR}/cron_kis_retention.log 2>&1
# [17] KIS 피처 과거 백필 — 평일 22:30, 300분 제한 (03:30 종료). 이어받기, 다 받으면 호출 0
30 22 * * 1-5 ${RUN_CMD} --steps kis_feature_backfill --kis-backfill-minutes 300 >> ${LOG_DIR}/cron_kis_backfill.log 2>&1
${END_MARK}
EOF
)

# ── 기존 trading-batch 항목 제거 ─────────────────────────────
# 표준입력의 크론탭에서 이 스크립트가 등록한 줄을 모두 걷어낸다. 남는 건 사용자가 따로 둔 항목뿐이다.
#   1) BEGIN_MARK ~ END_MARK 블록 (현재 형식)
#   2) 예전 형식 블록: 첫 MARKER 줄부터 이 스크립트의 마지막 작업 줄까지
#      (예전 스크립트는 MARKER 줄만 지워서, 그 아래 주석·작업 줄이 남았다)
#      이 범위 안에서도 지우는 건 마커·주석·빈 줄·이 스크립트의 작업 줄뿐이다. 다른 줄은 남긴다
#   3) 어디에 있든 이 스크립트의 작업 줄 — 예전 재실행으로 쌓인 중복분
#      "작업 줄" = 명령이 "cd PROJECT_DIR &&" 이고 run_batch.py 나 kis_probe/probe_all.py 를 부르는 줄.
#      같은 디렉터리에서 다른 것을 띄우는 사용자 줄(웹 서버 등)은 건드리지 않는다
strip_trading_block() {
  awk -v begin="$BEGIN_MARK" -v end="$END_MARK" -v marker="$MARKER" -v proj="cd ${PROJECT_DIR} &&" '
    function ours(l) {
      return index(l, proj) > 0 && (index(l, "batch_scripts/run_batch.py") || index(l, "research/kis_probe/probe_all.py"))
    }
    function cron_line(l) { sub(/^[ \t]+/, "", l); return l }
    { line[NR] = $0 }
    index($0, begin) == 1 { has_block = 1 }
    END {
      if (!has_block) {
        for (i = 1; i <= NR; i++) if (index(line[i], marker) == 1) { lb = i; break }
        if (lb) for (i = NR; i >= lb; i--) if (ours(line[i])) { le = i; break }
      }
      skip = 0
      for (i = 1; i <= NR; i++) {
        l = line[i]
        if (index(l, begin) == 1) { skip = 1; continue }
        if (skip) { if (index(l, end) == 1) skip = 0; continue }
        if (ours(l)) continue
        if (lb && i >= lb && i <= le) {
          t = cron_line(l)
          if (t == "" || substr(t, 1, 1) == "#") continue
        }
        print l
      }
    }'
}

# ── 중복 확인 후 등록 ────────────────────────────────────────
CURRENT=$(crontab -l 2>/dev/null || true)
# BEGIN 은 있는데 END 가 없으면(손으로 고친 경우) 블록 끝을 알 수 없다.
# 그대로 지우면 BEGIN 아래 사용자 줄까지 사라지므로 멈추고 사람에게 맡긴다
BEGIN_N=$(printf '%s\n' "$CURRENT" | grep -cF -- "$BEGIN_MARK" || true)
END_N=$(printf '%s\n' "$CURRENT" | grep -cF -- "$END_MARK" || true)
if [ "$BEGIN_N" != "$END_N" ]; then
  echo "[ERROR] 크론탭의 trading-batch 시작 표시(${BEGIN_N}개)와 끝 표시(${END_N}개) 수가 맞지 않습니다."
  echo "        crontab -e 로 블록을 확인해 고친 뒤 다시 실행하세요. 아무것도 바꾸지 않았습니다. (백업: $BACKUP_FILE)"
  exit 1
fi
EXISTING=$(printf '%s\n' "$CURRENT" | strip_trading_block)
REMOVED=$(( $(printf '%s\n' "$CURRENT" | wc -l) - $(printf '%s\n' "$EXISTING" | wc -l) ))
if [ "$REMOVED" -gt 0 ]; then
  echo "[WARN] 기존 trading-batch 항목 ${REMOVED}줄을 제거하고 새로 등록합니다. (백업: $BACKUP_FILE)"
fi
if [ -n "$EXISTING" ]; then
  printf '%s\n\n%s\n' "$EXISTING" "$NEW_CRONS" | crontab -
else
  printf '%s\n' "$NEW_CRONS" | crontab -
fi

# ── 등록 결과 확인 ────────────────────────────────────────────
echo ""
echo "========================================"
echo "  등록 완료. 현재 크론탭:"
echo "========================================"
crontab -l
echo ""
echo ""
echo "등록된 배치 스케줄:"
echo "  [국내주식]"
echo "  평일 07:30  download    KOSPI/KOSDAQ 종목마스터"
echo "  평일 15:35  minute      국내 분봉 수집"
echo "  평일 16:10  daily       일봉 가격 수집"
echo "  평일 17:30  technical   기술지표 + 캔들패턴"
echo "  토요일 02:00 backfill   누락 데이터 백필"
echo ""
echo "  [미국주식]"
echo "  월요일 06:30 us_master   미국 종목마스터 (nas/nys/ams)"
echo "  화~토 07:00 us_daily    미국 일봉 + kis_all_us"
echo "  일요일 03:00 us_backfill 미국 일봉 구멍 메우기"
echo ""
echo "  [해외선물/옵션]"
echo "  월요일 07:00 futures_master   해외선물 종목마스터 (ffcode.mst)"
echo "  월요일 07:10 options_master   해외옵션 종목마스터 (focode/fostkcode)"
echo "  평일 07:20  futures_minute   해외선물 분봉 (미국장 마감 후)"
echo "  평일 09:00  futures          해외선물 현재가 (오전 스냅샷)"
echo "  평일 15:30  futures          해외선물 현재가 (마감 전 스냅샷)"
echo ""
echo "[OK] 완료. 로그 위치: $LOG_DIR"
