"""전략 후보 선정 — 오늘 종가에 살 종목을 골라 tb_strategy_picks 에 넣는다.

trading-api 는 주문을 내지 않는다. 주문·감시·청산은 trading-agent 의 전략 실행기가
이 테이블을 읽어서 한다 (db_utils/migrations/05_strategy_handoff.sql 참고).

[어느 날짜의 지표로 고르나 — 직전 영업일]
  14:50 에는 오늘 일봉(16:10)·지표(17:30)가 아직 없다. 예전 live_trading.py 는
  `stck_bsop_date = 오늘` 로 찾아서 실전에서는 매일 후보가 0건이었다.
  그래서 직전 영업일 지표로 고르고 오늘 종가 근처(15:10)에 산다.
  백테스트("D일 지표 → D일 종가 매수")와는 하루가 밀린다 — 성과를 비교할 때는
  백테스트도 같은 기준으로 다시 돌려야 한다.

[지표가 늦으면 고르지 않는다]
  직전 영업일 지표가 없으면 (지표 배치 실패 등) 더 오래된 지표로 고르지 않고 실패로
  끝낸다. 오래된 신호로 사는 것보다 하루 쉬는 쪽이 낫다.

실행:
  python batch_scripts/run_batch.py --steps picks --strategy custom_ma_cloud_volume
  python batch_scripts/strategy_picks.py --strategy custom_ma_cloud_volume --dry-run
"""
from __future__ import annotations

import argparse
import os
import sys
from dataclasses import dataclass
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text

from common_utils.krx_calendar import is_trading_day, previous_trading_day

#: --strategy 에 이 값을 주면 DB 전략이 아니라 기본 스코어링 전략(ClosingPriceStrategy)을 쓴다.
DEFAULT_STRATEGY_ID = "closing_price"
DEFAULT_TARGET_RATE = 0.10
DEFAULT_STOP_RATE = -0.03


class StalePicksError(RuntimeError):
    """후보를 고를 지표가 준비되지 않았다."""


@dataclass
class PicksResult:
    strategy_id: str
    trade_date: date
    signal_date: date
    picks: list[dict]
    written: bool

    @property
    def summary(self) -> str:
        codes = ", ".join(p["short_code"] for p in self.picks) or "없음"
        mode = "" if self.written else " (dry-run, 저장 안 함)"
        return (f"{self.strategy_id} {self.trade_date} ← 지표 {self.signal_date}: "
                f"{len(self.picks)}종목 [{codes}]{mode}")


def _load(strategy_id: str):
    """(전략 인스턴스, 목표율, 손절율). 없는 전략 id 면 ValueError — 조용히 기본형으로 넘어가지 않는다."""
    if strategy_id == DEFAULT_STRATEGY_ID:
        from trading_scripts.closing_price_strategy import ClosingPriceStrategy
        return ClosingPriceStrategy(), DEFAULT_TARGET_RATE, DEFAULT_STOP_RATE
    from trading_scripts.strategies.db_loader import load_strategy
    strategy = load_strategy(strategy_id)
    return strategy, float(strategy.TARGET_PROFIT_RATE), float(strategy.STOP_LOSS_RATE)


def build_picks(strategy, signal_date: date, *, strategy_id: str, trade_date: date,
                target_rate: float, stop_rate: float) -> list[dict]:
    """전략으로 고른 종목을 tb_strategy_picks 행으로 만든다."""
    df = strategy.get_candidates(signal_date)
    selected = strategy.select_top(df)
    if selected is None or selected.empty:
        return []
    rows = []
    for rank, rec in enumerate(selected.to_dict("records"), start=1):
        rows.append({
            "strategy_id": strategy_id,
            "trade_date": trade_date,
            "signal_date": signal_date,
            "rank_no": rank,
            "short_code": str(rec["short_code"]),
            "korean_name": rec.get("korean_name") or "",
            "market": rec.get("market") or "",
            "ref_price": int(float(rec.get("close_price") or 0)),
            "score": float(rec.get("strategy_score") or 0),
            "target_rate": target_rate,
            "stop_rate": stop_rate,
        })
    return rows


def run_picks(strategy_id: str, *, trade_date: date | None = None, dry_run: bool = False,
              engine=None) -> PicksResult:
    from db_utils.db_info import (
        COUNT_INDICATORS_ON_DATE,
        CREATE_STRATEGY_PICKS,
        DELETE_STRATEGY_PICKS,
        INSERT_STRATEGY_PICK,
    )
    if engine is None:
        from db_utils.db_manager import engine as default_engine
        engine = default_engine

    trade_date = trade_date or date.today()
    if not is_trading_day(trade_date):
        raise StalePicksError(f"{trade_date} 은 휴장일이다 — 후보를 고르지 않는다")
    signal_date = previous_trading_day(trade_date)

    with engine.connect() as conn:
        n = conn.execute(text(COUNT_INDICATORS_ON_DATE), {"d": signal_date}).scalar() or 0
    if n == 0:
        raise StalePicksError(
            f"직전 영업일({signal_date}) 지표가 없다 — technical 배치를 확인할 것. "
            f"오래된 지표로는 고르지 않는다")

    strategy, target_rate, stop_rate = _load(strategy_id)
    picks = build_picks(strategy, signal_date, strategy_id=strategy_id, trade_date=trade_date,
                        target_rate=target_rate, stop_rate=stop_rate)

    if not dry_run:
        with engine.begin() as conn:
            conn.execute(text(CREATE_STRATEGY_PICKS))
            conn.execute(text(DELETE_STRATEGY_PICKS),
                         {"strategy_id": strategy_id, "trade_date": trade_date})
            for row in picks:
                conn.execute(text(INSERT_STRATEGY_PICK), row)

    return PicksResult(strategy_id, trade_date, signal_date, picks, written=not dry_run)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):  # Windows 콘솔(cp949)에서 '—' 등이 깨지지 않게
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description="전략 후보 선정 → tb_strategy_picks")
    p.add_argument("--strategy", required=True,
                   help=f"tb_strategy_configs 의 전략 id (기본 스코어링 전략은 {DEFAULT_STRATEGY_ID})")
    p.add_argument("--date", default=None, help="매수할 날 YYYY-MM-DD (기본: 오늘)")
    p.add_argument("--dry-run", action="store_true", help="고르기만 하고 저장하지 않는다")
    args = p.parse_args()
    trade_date = date.fromisoformat(args.date) if args.date else None
    try:
        result = run_picks(args.strategy, trade_date=trade_date, dry_run=args.dry_run)
    except (StalePicksError, ValueError) as e:
        print(f"[picks] 중단: {e}")
        return 2
    print(f"[picks] {result.summary}")
    for row in result.picks:
        print(f"  {row['rank_no']}. {row['short_code']} {row['korean_name']} "
              f"기준가 {row['ref_price']:,} 점수 {row['score']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
