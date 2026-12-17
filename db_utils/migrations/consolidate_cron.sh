#!/usr/bin/env bash
#
# 배치 크론탭을 배포 계정(OWNER) 한 벌로 정리한다.
#
#   sudo OWNER=<배포계정> bash db_utils/migrations/consolidate_cron.sh            # 무엇을 할지만 보여준다
#   sudo OWNER=<배포계정> bash db_utils/migrations/consolidate_cron.sh --apply    # 실제로 적용
#
# 왜 필요한가 (2026-09-13 확인)
# -----------------------------
# 같은 배치가 root 와 배포 계정 두 크론탭에 다 들어 있다. 지금은 **root 것만 돈다** —
# 로그 파일이 root 소유라 배포 계정 쪽은 `>> logs/cron_daily.log` 리다이렉트가 먼저 깨지고
# /bin/sh 가 거기서 멈춰 파이썬이 아예 실행되지 않는다.
#
# 그래서 순서가 중요하다. **로그를 먼저 chown 하면** 실패하던 항목들이 살아나
# 양쪽이 다 돌기 시작한다 — KIS API 유량을 두 배로 쓰고 같은 종목을 두 프로세스가
# 동시에 UPSERT 한다. 반드시 root 항목을 먼저 걷어낸 뒤 chown 한다.
#
# `crontab -u root -r` 로 통째로 지우지 않는다. root 에 트레이딩과 무관한 작업이
# 있을 수 있으므로 **trading-api 줄만** 걷어낸다.
set -euo pipefail

OWNER="${OWNER:?OWNER=<배포계정> 을 지정할 것}"
PROJECT_DIR="${PROJECT_DIR:-/home/${OWNER}/projects/trading-api}"
MARKER="trading-api"          # 이 문자열이 든 줄만 건드린다
STAMP="$(date +%Y%m%d_%H%M%S)"
APPLY=0
[ "${1:-}" = "--apply" ] && APPLY=1

if [ "$(id -u)" -ne 0 ]; then
  echo "root 로 실행해야 한다:  sudo bash $0 ${1:-}" >&2
  exit 1
fi

say() { printf '%s\n' "$*"; }
hr()  { printf '%s\n' "------------------------------------------------------------"; }

# ── 1. 현황 ──────────────────────────────────────────────────────────────────
hr; say "1. 현재 크론탭"
root_cron="$(crontab -l -u root 2>/dev/null || true)"
user_cron="$(crontab -l -u "$OWNER" 2>/dev/null || true)"

root_hits="$(printf '%s\n' "$root_cron" | grep -c -- "$MARKER" || true)"
user_hits="$(printf '%s\n' "$user_cron" | grep -c -- "$MARKER" || true)"
root_total="$(printf '%s\n' "$root_cron" | grep -cvE '^\s*(#|$)' || true)"

say "  root     : trading-api 줄 ${root_hits}개 / 전체 실행 줄 ${root_total}개"
say "  ${OWNER} : trading-api 줄 ${user_hits}개"

if [ "$root_hits" -eq 0 ]; then
  say ""
  say "  root 크론탭에 trading-api 항목이 없다. 걷어낼 게 없다."
fi

# ── 2. 걷어낼 줄 ─────────────────────────────────────────────────────────────
if [ "$root_hits" -gt 0 ]; then
  hr; say "2. root 에서 걷어낼 줄"
  printf '%s\n' "$root_cron" | grep -- "$MARKER" | sed 's/^/  - /'

  remaining="$(printf '%s\n' "$root_cron" | grep -cv -- "$MARKER" || true)"
  kept="$(printf '%s\n' "$root_cron" | grep -v -- "$MARKER" | grep -cvE '^\s*(#|$)' || true)"
  say ""
  say "  → root 에 남길 실행 줄: ${kept}개"
  if [ "$kept" -gt 0 ]; then
    say "    (트레이딩과 무관한 작업이다 — 건드리지 않는다)"
    printf '%s\n' "$root_cron" | grep -v -- "$MARKER" | grep -vE '^\s*(#|$)' | sed 's/^/      /'
  fi
fi

# ── 3. 로그 소유권 ───────────────────────────────────────────────────────────
hr; say "3. root 소유 로그"
root_logs="$(find "$PROJECT_DIR/logs" -user root 2>/dev/null | wc -l || echo 0)"
say "  ${root_logs}개"
find "$PROJECT_DIR/logs" -user root -maxdepth 2 -printf '  %p\n' 2>/dev/null | head -12 || true

# ── 4. 적용 ──────────────────────────────────────────────────────────────────
hr
if [ "$APPLY" -eq 0 ]; then
  say "--apply 를 붙이지 않았다. 아무것도 바꾸지 않았다."
  say ""
  say "적용하려면:  sudo bash $0 --apply"
  exit 0
fi

say "4. 적용"

# ① 백업 먼저
mkdir -p /root/cron_backup
if [ -n "$root_cron" ]; then
  printf '%s\n' "$root_cron" > "/root/cron_backup/root_crontab.${STAMP}.bak"
  say "  [OK] root 크론탭 백업 → /root/cron_backup/root_crontab.${STAMP}.bak"
fi
printf '%s\n' "$user_cron" > "/root/cron_backup/${OWNER}_crontab.${STAMP}.bak"
say "  [OK] ${OWNER} 크론탭 백업 → /root/cron_backup/${OWNER}_crontab.${STAMP}.bak"

# ② root 에서 trading-api 줄만 제거 — chown 보다 반드시 먼저
if [ "$root_hits" -gt 0 ]; then
  printf '%s\n' "$root_cron" | grep -v -- "$MARKER" | crontab -u root -
  say "  [OK] root 크론탭에서 trading-api 줄 ${root_hits}개 제거"
else
  say "  [skip] root 에 제거할 줄 없음"
fi

# ③ 그다음에 로그 소유권 이전
chown -R "${OWNER}:${OWNER}" "$PROJECT_DIR/logs"
say "  [OK] logs/ 소유권 → ${OWNER}"

# ── 5. 검증 ──────────────────────────────────────────────────────────────────
hr; say "5. 검증"
after_root="$(crontab -l -u root 2>/dev/null | grep -c -- "$MARKER" || true)"
after_user="$(crontab -l -u "$OWNER" 2>/dev/null | grep -c -- "$MARKER" || true)"
say "  root 의 trading-api 줄     : ${after_root}  (0 이어야 한다)"
say "  ${OWNER} 의 trading-api 줄 : ${after_user}"

still_root="$(find "$PROJECT_DIR/logs" -user root 2>/dev/null | wc -l || echo 0)"
say "  아직 root 소유인 로그      : ${still_root}  (0 이어야 한다)"

# 크론이 실제로 쓰는 리다이렉트를 그 계정으로 재현해 본다
probe_ok=0
for f in cron_daily.log cron_technical.log cron_minute.log; do
  if su -s /bin/sh -c "echo '# cron probe ${STAMP}' >> ${PROJECT_DIR}/logs/${f}" "$OWNER" 2>/dev/null; then
    probe_ok=$((probe_ok + 1))
    sed -i "/# cron probe ${STAMP}/d" "${PROJECT_DIR}/logs/${f}" 2>/dev/null || true
  fi
done
say "  ${OWNER} 쓰기 확인          : 3개 중 ${probe_ok}개 성공  (3 이어야 한다)"

hr
if [ "$after_root" -eq 0 ] && [ "$still_root" -eq 0 ] && [ "$probe_ok" -eq 3 ]; then
  say "정리 완료. 이제 배치는 ${OWNER} 한 벌로만 돈다."
  say ""
  say "다음 평일 07:30(download) 이 지나면 확인할 것:"
  say "  ls -l ${PROJECT_DIR}/logs/cron_download.log   # 소유자가 ${OWNER} 여야 한다"
else
  say "확인이 필요하다. 위 숫자 중 기대와 다른 것이 있다."
  say "되돌리려면: crontab -u root /root/cron_backup/root_crontab.${STAMP}.bak"
fi
