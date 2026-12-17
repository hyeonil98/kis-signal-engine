"""미국주식 52주 신고가 모멘텀 전략 (us_momentum)

왜 국내 전략을 그대로 쓰면 안 되는가
=====================================
국내 전략(`scoring`·`bb_volume`)은 **종가 베팅 → 다음날 청산**, 목표 +5% / 손절 -2% 다.
같은 수치를 미국에 옮기면 세 군데서 깨진다.

1. **비용이 다르다.** 국내 온라인 수수료는 편도 0.015%, 매도 시 거래세 0.18%로
   왕복 약 0.21% 다. KIS 해외주식(미국)은 **편도 0.25% 왕복 0.5%** 에 환전
   스프레드가 얹힌다. 목표가 +5% 인 거래에서 비용 비중이 4%→10% 이상으로 뛴다.
   목표·손절 폭을 그대로 두면 기댓값이 음수로 내려간다.
   (수수료율은 계좌·이벤트마다 다르다. 아래 상수를 자기 계좌 기준으로 확인할 것.)

2. **갭이 다르다.** 국내는 ±30% 가격제한폭이 있고 시간외 거래가 얇다. 미국은
   제한폭이 없고 **프리마켓/애프터마켓에서 하루치 변동의 상당 부분이 일어난다.**
   -2% 손절선은 다음날 시가에 그냥 건너뛰어진다 — 손절이 손절 구실을 못 한다.
   그래서 손절을 **ATR 기반**으로 잡는다. 종목의 실제 변동폭에 비례시켜야
   "정상적인 출렁임" 에 잘려 나가지 않는다.

3. **보유 기간이 다르다.** 제한폭이 없으니 모멘텀이 하루에 안 끝난다. 1일 청산은
   상승분을 스스로 버린다. 이 전략은 **최대 20거래일** 을 들고 간다.
   (그래서 `trading_scripts/backtest_engine.py` 로는 측정이 안 된다 — 그 엔진은
   국내 표를 보고 1일 보유가 박혀 있다. 이 파일 안에 백테스트를 따로 둔 이유다.)

진입 조건
---------
  1. 종가 ≥ 52주(252거래일) 최고가 × 0.98      신고가 근접·돌파
  2. 종가 > 50일선 > 200일선                    추세 정렬
  3. 당일 거래량 ≥ 50일 평균 × 1.5              수급 확인
  4. 거래대금 ≥ $20,000,000                     유동성 (미국은 종목이 7천 개다)
  5. 종가 ≥ $5                                  페니주 제외
  6. ATR(14) / 종가 ≤ 15%                       과열 변동성 제외

청산
----
  · 목표 +12%  · 손절 max(2×ATR, 6%)  · 최대 20거래일  (시간 초과 시 종가 청산)

측정 결과 — **우위가 없다. 이대로 실매매에 걸면 안 된다.**
--------------------------------------------------------
2012-01-26 ~ 2026-09-14 (3,679거래일, **16,652건**, 비용 반영, 보유 20일):

    승률 48.8%  ·  거래당 평균 **+0.000%**  ·  중앙값 -0.232%  ·  평균 보유 14.8일

**본전이다.** 16,652건이면 노이즈로 설명할 표본이 아니다 — 왕복 0.5% 를 내고 나면
남는 게 없다는 뜻이다. 보유 10일은 더 나쁘다(-0.233%).

이 숫자가 중요한 이유: 처음 13개월(2025-08~2026-09)만 재면 **+0.293%** 가 나온다.
그 구간이 유리했을 뿐이고, 짧은 표본으로 전략을 판정하면 이렇게 틀린다.
일봉 800일 상한을 풀고 1,301만 행(2008~2026)을 채워 다시 재고서야 드러났다.

**결론을 정하는 건 수수료다.** KIS 해외주식은 계좌·이벤트에 따라 편도 0.07%~0.25%
로 3배 넘게 차이 난다. 같은 진입·같은 청산가에 수수료만 바꾸면 결과가 뒤집힌다 —
아래 `_COMMISSION_RATE` 를 **자기 계좌 기준으로 반드시 확인할 것.**
(민감도 표는 docs/04-features-korea.md 참고)

보유 20일이 10일보다 나은 것은 14.6년에서도 유지됐다 — 이건 구간에 맞춘 값이 아니라
구조적인 것으로 보인다(가격제한폭이 없어 모멘텀이 하루에 안 끝난다).



실행:
  python trading_scripts/strategies/us_momentum_strategy.py
  python trading_scripts/strategies/us_momentum_strategy.py --date 2026-09-12
  python trading_scripts/strategies/us_momentum_strategy.py --backtest --start 2026-01-01
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import date, timedelta
from typing import Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import pandas as pd
from sqlalchemy import bindparam, text

from db_utils.db_info import (
    SELECT_US_BACKTEST_SYMBOLS,
    SELECT_US_BACKTEST_WINDOW,
    SELECT_US_DAILY_WINDOW_FOR,
    SELECT_US_LIQUID_SYMBOLS,
    SELECT_US_TRADE_DATES,
)
from trading_scripts.strategies.base_strategy import BaseClosingStrategy

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)


# ── 전략 파라미터 ───────────────────────────────────────────────
_HIGH_LOOKBACK      = 252      # 52주 (거래일)
_MA_FAST            = 50
_MA_SLOW            = 200
_ATR_PERIOD         = 14
_VOLUME_MA          = 50

_HIGH_PROXIMITY     = 0.98     # 52주 최고가의 98% 이상
_VOLUME_MULTIPLE    = 1.5
_MIN_PRICE          = 5.0      # 달러
_MIN_DOLLAR_VOLUME  = 20_000_000
_MAX_ATR_RATIO      = 0.15

_TARGET_PROFIT_RATE = 0.12
_STOP_ATR_MULTIPLE  = 2.0
_MIN_STOP_RATE      = 0.06     # ATR 이 아무리 작아도 이보다 좁게는 안 잡는다
# 보유 기간. 10일 → 20일로 올렸다 (2026-09-15 실측).
#
# 근거는 한 구간의 평균이 아니라 **구간을 갈라도 방향이 같다**는 점이다.
# 같은 진입(1,363건)에 청산만 바꿔 비교:
#     구간                    10일 평균   20일 평균
#     전체 2025-08~2026-09     +0.005%    +0.293%
#     전반 2025-08~2026-02     +0.272%    +0.643%
#     후반 2026-03~2026-09     -0.295%    -0.116%
# 세 구간 모두 20일이 낫다. 애초 설계 근거(가격제한폭이 없어 모멘텀이 하루에
# 안 끝난다)와도 같은 방향이라, 이 구간에 맞춘 값으로 보기 어렵다.
#
# 목표를 ATR 배수(4×ATR 등)로 바꿔 보는 것도 재 봤는데 **도움이 안 됐다**
# (-0.163%). 목표 폭이 아니라 시간이 모자랐던 것이다.
_MAX_HOLD_DAYS      = 20
_TARGET_COUNT       = 5

# 비용 — **자기 계좌 기준으로 확인하고 고칠 것.**
# KIS 해외주식(미국) 온라인 수수료는 계좌·이벤트에 따라 0.07%~0.25% 로 달라진다.
# 여기서는 우대 없는 0.25% 를 기본으로 잡았다. 낙관적으로 잡는 쪽이 위험하다.
_COMMISSION_RATE    = 0.0025   # 편도
# 미국은 증권거래세가 없다. 대신 매도 시 SEC fee + FINRA TAF 가 붙는다(합쳐 0.01% 미만).
_SELL_FEE_RATE      = 0.0001


def _px(value) -> Optional[float]:
    """가격을 float 로. **없거나 NaN 이면 None 이다 — 0 이 아니다.**

    0 으로 바꾸면 "시가 0" 이 손절선 아래라 즉시 -100% 손절로 기록된다.
    """
    if value is None:
        return None
    try:
        f = float(value)
    except (TypeError, ValueError):
        return None
    if f != f or f <= 0:          # NaN 또는 0 이하
        return None
    return f


class UsMomentumStrategy(BaseClosingStrategy):
    """미국주식 52주 신고가 모멘텀 — 다중일 보유."""

    STRATEGY_ID   = 'us_momentum'
    STRATEGY_NAME = '미국 52주 신고가 모멘텀'
    MARKET        = 'US'      # 국내 전용 backtest_engine 에 넘어가지 않게 한다

    TARGET_PROFIT_RATE = _TARGET_PROFIT_RATE
    STOP_LOSS_RATE     = -_MIN_STOP_RATE     # 실제 손절은 종목별 ATR 로 정해진다
    TARGET_COUNT       = _TARGET_COUNT
    COMMISSION_RATE    = _COMMISSION_RATE
    TAX_RATE           = _SELL_FEE_RATE

    MAX_HOLD_DAYS      = _MAX_HOLD_DAYS

    def __init__(self, exchange: Optional[str] = None):
        super().__init__()
        self.exchange = exchange       # None = 나스닥·뉴욕·아멕스 전부

    # ── 지표 계산 ───────────────────────────────────────────────

    @staticmethod
    def _add_indicators(df: pd.DataFrame) -> pd.DataFrame:
        """종목별 지표를 한 번에 붙인다 (종목·날짜 오름차순 정렬이 전제).

        `groupby(...).apply(...)` 를 쓰지 않는 이유: pandas 2.2 부터 apply 가
        그룹 컬럼을 넘겨주는 동작이 deprecated 라 경고가 뜨고, 다음 판에서는
        `exchange_code`·`symbol` 이 함수 안에서 사라진다. `transform` 은 그 영향을
        받지 않고 종목 수만큼의 파이썬 호출도 줄어든다.
        """
        df = df.copy()
        keys = [df['exchange_code'], df['symbol']]
        # **`observed=True` 를 반드시 준다.** 백테스트는 메모리 때문에 거래소·심볼을
        # category 로 올리는데, category 를 기본값(observed=False)으로 묶으면 pandas 가
        # **존재하지 않는 조합까지** 만든다 — 3거래소 × 4,730심볼 = 14,190그룹이
        # 실제 4,730개 대신 생긴다. 결과는 같지만 시간과 메모리를 세 배로 쓴다.
        # (pandas 가 다음 판에서 기본값을 바꾼다고 경고하는 그 동작이다.)
        g = df.groupby(['exchange_code', 'symbol'], sort=False, observed=True)

        # rolling 의 기본은 min_periods=window 다. 이력이 짧은 종목은 NaN 이 되어
        # 아래 조건에서 자연히 걸러진다 — 짧은 이력으로 "52주 신고가" 를 판정하면
        # 상장한 지 두 달 된 종목이 전부 걸린다.
        df['high_52w'] = g['high_price'].transform(
            lambda s: s.rolling(_HIGH_LOOKBACK).max())
        df['ma_fast'] = g['close_price'].transform(
            lambda s: s.rolling(_MA_FAST).mean())
        df['ma_slow'] = g['close_price'].transform(
            lambda s: s.rolling(_MA_SLOW).mean())
        df['vol_ma'] = g['volume'].transform(
            lambda s: s.rolling(_VOLUME_MA).mean())

        # Wilder ATR — 전일 종가도 종목 경계를 넘지 않게 groupby 로 shift 한다.
        # 그냥 shift(1) 하면 앞 종목의 마지막 종가가 다음 종목 첫 행에 새어 든다.
        prev_close = g['close_price'].shift(1)
        tr = pd.concat([
            df['high_price'] - df['low_price'],
            (df['high_price'] - prev_close).abs(),
            (df['low_price'] - prev_close).abs(),
        ], axis=1).max(axis=1)
        df['atr'] = tr.groupby(keys, sort=False, observed=True).transform(
            lambda s: s.ewm(alpha=1 / _ATR_PERIOD, adjust=False,
                            min_periods=_ATR_PERIOD).mean())

        # `amount` 가 object dtype 으로 넘어오면(None 이 섞인 경우) pandas 2.x 의
        # fillna 가 조용히 다운캐스팅하고, 그 동작은 다음 판에서 바뀐다.
        # 호출자가 숫자 변환을 했는지에 기대지 않고 여기서 한 번 더 맞춘다.
        amount = pd.to_numeric(df['amount'], errors='coerce')
        volume = pd.to_numeric(df['volume'], errors='coerce').fillna(0)
        close = pd.to_numeric(df['close_price'], errors='coerce')
        df['dollar_volume'] = amount.fillna(close * volume)
        return df

    # ── 후보 조회 ───────────────────────────────────────────────

    def _liquid_symbols(self, target_date: date) -> pd.DataFrame:
        with self.engine.connect() as conn:
            rows = conn.execute(text(SELECT_US_LIQUID_SYMBOLS), {
                'target_date':   target_date,
                'min_price':     _MIN_PRICE,
                'min_amount':    _MIN_DOLLAR_VOLUME,
                'exchange_code': self.exchange,
            }).all()
        return pd.DataFrame(rows, columns=['exchange_code', 'symbol'])

    def _load_window(self, pairs: pd.DataFrame, target_date: date) -> pd.DataFrame:
        """지표 계산에 필요한 만큼의 과거 일봉을 끌어온다."""
        if pairs.empty:
            return pd.DataFrame()
        # 252거래일 ≈ 366 달력일. 휴장·결측을 감안해 여유를 준다.
        start_date = target_date - timedelta(days=int(_HIGH_LOOKBACK * 1.55))
        symbols = sorted(pairs['symbol'].unique().tolist())

        stmt = text(SELECT_US_DAILY_WINDOW_FOR).bindparams(
            bindparam('symbols', expanding=True)
        )
        frames = []
        CHUNK = 900          # 바인드 파라미터가 너무 많으면 드라이버가 힘들어한다
        with self.engine.connect() as conn:
            for i in range(0, len(symbols), CHUNK):
                rows = conn.execute(stmt, {
                    'start_date':  start_date,
                    'target_date': target_date,
                    'symbols':     symbols[i:i + CHUNK],
                }).all()
                if rows:
                    frames.append(pd.DataFrame(rows, columns=[
                        'exchange_code', 'symbol', 'trade_date',
                        'open_price', 'high_price', 'low_price', 'close_price',
                        'volume', 'amount', 'english_name', 'korean_name',
                    ]))
        if not frames:
            return pd.DataFrame()
        df = pd.concat(frames, ignore_index=True)

        # 심볼만으로 긁어왔으므로, 유동성 문턱을 통과한 (거래소, 심볼) 쌍만 남긴다.
        # 같은 심볼이 두 거래소에 있는 드문 경우를 여기서 정리한다.
        wanted = set(map(tuple, pairs[['exchange_code', 'symbol']].values))
        mask = [(e, s) in wanted for e, s in zip(df['exchange_code'], df['symbol'])]
        df = df[mask]

        for col in ('open_price', 'high_price', 'low_price', 'close_price',
                    'volume', 'amount'):
            df[col] = pd.to_numeric(df[col], errors='coerce')
        df['trade_date'] = pd.to_datetime(df['trade_date']).dt.date
        return df.sort_values(['exchange_code', 'symbol', 'trade_date'])

    def get_candidates(self, target_date: date) -> pd.DataFrame:
        """기준일의 진입 조건을 모두 만족하는 종목."""
        pairs = self._liquid_symbols(target_date)
        if pairs.empty:
            self.logger.warning(
                f"[{target_date}] 유동성 문턱(${_MIN_DOLLAR_VOLUME:,} · ${_MIN_PRICE})을 "
                f"넘는 종목이 없다. 그날 일봉이 수집됐는지 확인할 것"
            )
            return pd.DataFrame()
        self.logger.info(f"[{target_date}] 유동성 통과 {len(pairs):,}종목 → 지표 계산")

        df = self._load_window(pairs, target_date)
        if df.empty:
            return pd.DataFrame()

        enriched = self._add_indicators(df)
        # 기준일 행만 본다
        latest = enriched[enriched['trade_date'] == target_date].copy()
        if latest.empty:
            self.logger.warning(f"[{target_date}] 해당 거래일 행이 없다 (미국 휴장일?)")
            return pd.DataFrame()

        # 조건식은 `_entry_mask()` 한 곳에만 둔다 — 백테스트와 두 벌로 적으면
        # 한쪽만 고쳤을 때 신호와 백테스트가 조용히 갈라진다.
        out = latest[self._entry_mask(latest)].copy()
        if out.empty:
            self.logger.info(f"[{target_date}] 진입 조건 통과 종목 없음")
            return out

        out['high_52w_ratio'] = out['close_price'] / out['high_52w']
        out['volume_ratio']   = out['volume'] / out['vol_ma']
        out['atr_ratio']      = out['atr'] / out['close_price']
        out['ma_gap']         = (out['ma_fast'] - out['ma_slow']) / out['ma_slow']
        out['strategy_score'] = out.apply(self._score, axis=1)
        self.logger.info(f"[{target_date}] 진입 조건 통과 {len(out):,}종목")
        return out

    # ── 점수 ────────────────────────────────────────────────────

    @staticmethod
    def _score(row) -> float:
        """최대 8점. 신고가 갱신 정도와 수급을 더 높게 본다.

        국내 전략처럼 '거래대금 순위' 를 쓰지 않는다 — 미국은 종목 수가 7천이라
        절대 금액 문턱($20M)이 순위보다 뜻이 분명하다.
        """
        score = 0.0
        ratio = float(row['high_52w_ratio'])
        if ratio >= 1.00:      score += 3        # 신고가 갱신
        elif ratio >= 0.995:   score += 2
        else:                  score += 1

        vol = float(row['volume_ratio'])
        if vol >= 3.0:         score += 2
        elif vol >= 2.0:       score += 1

        if float(row['ma_gap']) >= 0.05:     score += 1   # 추세가 벌어져 있다
        if float(row['atr_ratio']) <= 0.06:  score += 1   # 조용한 상승
        if float(row['dollar_volume']) >= 100_000_000: score += 1
        return score

    def select_top(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            return df
        out = df.sort_values(
            ['strategy_score', 'dollar_volume'], ascending=[False, False]
        ).head(self.TARGET_COUNT).reset_index(drop=True)
        out['target_price'] = out['close_price'] * (1 + _TARGET_PROFIT_RATE)
        out['stop_price']   = out.apply(
            lambda r: float(r['close_price']) - self._stop_distance(r), axis=1)
        return out

    @staticmethod
    def _stop_distance(row) -> float:
        """손절까지의 거리(달러). ATR 2배와 최소 6% 중 **넓은** 쪽.

        좁은 쪽을 고르면 미국 종목의 평상시 출렁임에 그대로 잘린다 —
        이 전략이 국내 -2% 손절을 그대로 못 쓰는 이유가 이것이다.
        """
        close = float(row['close_price'])
        atr = float(row['atr']) if row.get('atr') is not None and not pd.isna(row['atr']) else 0.0
        return max(atr * _STOP_ATR_MULTIPLE, close * _MIN_STOP_RATE)

    # ── 출력 (부모 것은 원화 정수 서식이라 못 쓴다) ──────────────

    def _print_result(self, df: pd.DataFrame, target_date: date):
        header = (
            f"\n{'='*82}\n"
            f"  [{self.STRATEGY_NAME}] 매수 대상 [{target_date}]  ({len(df)}종목)\n"
            f"  목표 +{_TARGET_PROFIT_RATE*100:.0f}%  ·  손절 ATR×{_STOP_ATR_MULTIPLE:g} "
            f"(최소 {_MIN_STOP_RATE*100:.0f}%)  ·  최대 보유 {self.MAX_HOLD_DAYS}거래일\n"
            f"{'='*82}\n"
            f"{'#':<3} {'심볼':<8} {'거래소':<5} {'종가($)':>10} {'목표($)':>10} "
            f"{'손절($)':>10} {'52주비':>7} {'거래량배':>8} {'점수':>5}\n"
            f"{'-'*82}"
        )
        rows = []
        for i, r in df.iterrows():
            rows.append(
                f"{i+1:<3} {r['symbol']:<8} {r['exchange_code']:<5} "
                f"{float(r['close_price']):>10,.2f} {float(r['target_price']):>10,.2f} "
                f"{float(r['stop_price']):>10,.2f} "
                f"{float(r['high_52w_ratio'])*100:>6.1f}% {float(r['volume_ratio']):>7.2f}x "
                f"{float(r['strategy_score']):>5.0f}"
            )
            name = r.get('english_name') or r.get('korean_name') or ''
            rows.append(f"      {str(name)[:70]}")
        self.logger.info("\n".join([header] + rows + ['=' * 82]))

    # ── 백테스트 (다중일 보유라 공용 엔진으로는 못 잰다) ─────────

    def latest_trade_date(self) -> Optional[date]:
        """수집된 마지막 **미국 현지 거래일**. 없으면 None.

        기준일 기본값으로 쓴다. 한국에서 `date.today()` 를 쓰면 미국 장이 아직
        안 끝나 늘 0건이 된다.
        """
        from db_utils.db_info import US_DAILY_PRICE_TABLE
        with self.engine.connect() as conn:
            return conn.execute(
                text(f"SELECT MAX(trade_date) FROM `{US_DAILY_PRICE_TABLE}`")).scalar()

    def _trade_dates(self, start: date, end: date) -> list[date]:
        with self.engine.connect() as conn:
            rows = conn.execute(text(SELECT_US_TRADE_DATES),
                                {'start_date': start, 'end_date': end}).all()
        return [r[0] for r in rows]

    def _load_backtest_frame(self, start: date, end: date) -> pd.DataFrame:
        """기간 전체 + 지표 워밍업 구간을 **한 번에** 읽고 지표까지 붙여 돌려준다.

        거래일마다 창을 다시 읽던 구조는 13개월에 2.5시간이 걸렸다(실측).
        창이 거의 겹치는데 280번을 다시 읽기 때문이다. 한 번 읽고 지표를 한 번
        계산하면 같은 일이 몇 분에 끝난다.
        """
        warmup_start = start - timedelta(days=int(_HIGH_LOOKBACK * 1.55))
        # **뒤로도 여유를 둔다.** `end` 까지만 읽으면 마지막 20거래일에 진입한 거래가
        # 정방향 데이터를 못 받아 전부 'TIME' 으로 강제 청산된다 — 279거래일·하루 5종목
        # 이면 7%가 조용히 잘리고, 그 값이 평균 보유일수와 손익률을 그대로 오염시킨다.
        # 지표는 뒤를 안 보므로(rolling 은 과거만) 뒤 데이터를 더 읽어도 미래참조가 아니다.
        load_end = end + timedelta(days=self.MAX_HOLD_DAYS * 2 + 10)

        with self.engine.connect() as conn:
            rows = conn.execute(text(SELECT_US_BACKTEST_SYMBOLS), {
                'start_date':    start,
                'end_date':      end,
                'min_amount':    _MIN_DOLLAR_VOLUME,
                'min_price':     _MIN_PRICE,
                'exchange_code': self.exchange,
            }).all()
        symbols = sorted({r[0] for r in rows})
        if not symbols:
            return pd.DataFrame()
        self.logger.info(
            f"기간 중 한 번이라도 유동성 문턱을 넘은 종목 {len(symbols):,}개 — "
            f"{warmup_start} 부터 한 번에 읽는다"
        )

        # 이름 컬럼이 없는 전용 쿼리를 쓴다 — 10년치에서는 문자열이 숫자보다 무겁다.
        stmt = text(SELECT_US_BACKTEST_WINDOW).bindparams(
            bindparam('symbols', expanding=True))
        frames = []
        CHUNK = 900
        with self.engine.connect() as conn:
            for i in range(0, len(symbols), CHUNK):
                part = conn.execute(stmt, {
                    'start_date':  warmup_start,
                    'target_date': load_end,
                    'symbols':     symbols[i:i + CHUNK],
                }).all()
                if part:
                    frames.append(pd.DataFrame(part, columns=[
                        'exchange_code', 'symbol', 'trade_date',
                        'open_price', 'high_price', 'low_price', 'close_price',
                        'volume', 'amount',
                    ]))
        if not frames:
            return pd.DataFrame()
        df = pd.concat(frames, ignore_index=True)
        for col in ('open_price', 'high_price', 'low_price', 'close_price',
                    'volume', 'amount'):
            df[col] = pd.to_numeric(df[col], errors='coerce')
        df['trade_date'] = pd.to_datetime(df['trade_date']).dt.date
        # 거래소·심볼을 category 로. 같은 문자열이 수천만 번 반복되므로
        # object 로 두면 행당 60바이트씩, 전체로는 숫자 컬럼 전부보다 무거워진다.
        for col in ('exchange_code', 'symbol'):
            df[col] = df[col].astype('category')
        df = df.sort_values(['exchange_code', 'symbol', 'trade_date'])
        mb = df.memory_usage(deep=True).sum() / 1024 / 1024
        self.logger.info(f"일봉 {len(df):,}행 적재 ({mb:,.0f}MB) — 지표 계산")
        return self._add_indicators(df)

    @staticmethod
    def _entry_mask(day: pd.DataFrame) -> pd.Series:
        """진입 조건. `get_candidates()` 와 **같은 식**을 쓴다.

        두 벌로 적으면 한쪽만 고쳤을 때 백테스트와 실거래 신호가 조용히 갈라진다.

        `self` 를 쓰지 않으므로 staticmethod 다 — 인스턴스 없이도 부를 수 있어야
        테스트에서 조건식만 따로 재 볼 수 있다.
        """
        return (
            (day['close_price'] >= day['high_52w'] * _HIGH_PROXIMITY) &
            (day['close_price'] > day['ma_fast']) &
            (day['ma_fast']    > day['ma_slow']) &
            (day['volume']     >= day['vol_ma'] * _VOLUME_MULTIPLE) &
            (day['dollar_volume'] >= _MIN_DOLLAR_VOLUME) &
            (day['close_price'] >= _MIN_PRICE) &
            (day['atr'] / day['close_price'] <= _MAX_ATR_RATIO) &
            day['high_52w'].notna() & day['ma_slow'].notna() & day['atr'].notna()
        )

    def backtest(self, start: date, end: date) -> dict:
        """진입일마다 선정 → 최대 MAX_HOLD_DAYS 보유하며 청산 판정.

        갭을 **시가에서** 먼저 본다. 미국은 갭이 크다 — 장중 저가가 손절선을
        건드렸다고 손절가에 체결됐다고 치면 손실을 실제보다 작게 잡는다.
        """
        trade_dates = self._trade_dates(start, end)
        if not trade_dates:
            self.logger.warning(f"[{start}~{end}] 미국 일봉 거래일이 없다")
            return {'trades': 0}

        self.logger.info(
            f"===== [{self.STRATEGY_NAME}] 백테스트 {start} ~ {end} "
            f"({len(trade_dates)}거래일) ====="
        )
        enriched = self._load_backtest_frame(start, end)
        if enriched.empty:
            self.logger.warning("지표를 붙일 데이터가 없다")
            return {'trades': 0}

        # 우리가 가진 데이터의 마지막 날. 이 날에 걸린 경로는 "아직 안 끝난" 것이다.
        data_max = max(enriched['trade_date'])
        wanted_dates = set(trade_dates)

        # ── 1단계: 진입 조건을 통과한 행만 뽑는다 ──
        #
        # 예전엔 날짜마다 슬라이스를 돌며 조건을 걸었는데, 그 전에 **전 종목의 가격
        # 경로**를 파이썬 리스트로 만들어 뒀다. 10년치면 수천만 행이 파이썬 객체가
        # 되어 수 GB 를 쓴다 — 정작 쓰이는 건 선정된 몇백 종목뿐이다.
        # 조건 통과 행은 하루 20개 남짓이라 전부 모아도 수천 행이다.
        mask = self._entry_mask(enriched) & enriched['trade_date'].isin(wanted_dates)
        cands = enriched[mask].copy()
        if cands.empty:
            self.logger.warning("진입 조건을 통과한 행이 없다")
            return {'trades': 0}

        cands['high_52w_ratio'] = cands['close_price'] / cands['high_52w']
        cands['volume_ratio']   = cands['volume'] / cands['vol_ma']
        cands['atr_ratio']      = cands['atr'] / cands['close_price']
        cands['ma_gap']         = (cands['ma_fast'] - cands['ma_slow']) / cands['ma_slow']
        cands['strategy_score'] = cands.apply(self._score, axis=1)

        # ── 2단계: 날짜별 상위 N ──
        # `select_top()` 과 **같은 정렬 기준**이다. groupby.apply 대신 정렬+head 를
        # 쓰는 이유는 결과가 같으면서 훨씬 빠르고, pandas 의 apply 폐기 경고도 피해서다.
        cands = cands.sort_values(['trade_date', 'strategy_score', 'dollar_volume'],
                                  ascending=[True, False, False])
        picks_all = cands.groupby('trade_date', sort=False, observed=True
                                  ).head(self.TARGET_COUNT).copy()
        picks_all['target_price'] = picks_all['close_price'] * (1 + _TARGET_PROFIT_RATE)
        picks_all['stop_price'] = picks_all['close_price'] - picks_all.apply(
            self._stop_distance, axis=1)
        self.logger.info(
            f"조건 통과 {len(cands):,}행 → 날짜별 상위 {self.TARGET_COUNT}종목 "
            f"{len(picks_all):,}건 진입")

        # ── 3단계: **선정된 종목만** 가격 경로를 만든다 ──
        sel = set(zip(picks_all['exchange_code'].astype(str),
                      picks_all['symbol'].astype(str)))
        paths: dict = {}
        for key, g in enriched.groupby(['exchange_code', 'symbol'], sort=False,
                                       observed=True):
            k = (str(key[0]), str(key[1]))
            if k in sel:
                paths[k] = g[['trade_date', 'open_price', 'high_price',
                              'low_price', 'close_price']].values.tolist()
        self.logger.info(f"청산 판정용 경로 {len(paths):,}종목만 구성 "
                         f"(전체 {enriched['symbol'].nunique():,}종목 중)")
        del enriched, cands

        trades = []
        unfinished = 0
        for d, picks in picks_all.groupby('trade_date', sort=True, observed=True):
            forward = {}
            for _, r in picks.iterrows():
                key = (str(r['exchange_code']), str(r['symbol']))
                seq = paths.get(key) or []
                after = [x for x in seq if x[0] > d][:self.MAX_HOLD_DAYS]
                # **`or 0` 을 쓰지 않는다.** 진짜 0 이 들어오면 시가 0 이 손절선 아래라
                # 즉시 'STOP_GAP' -100% 가 찍히고 평균을 통째로 망친다. NaN 은 `or 0` 을
                # 통과해 버려(NaN 은 참) 비교를 전부 빠져나간 뒤 NaN 가격으로 TIME 청산된다.
                # 그 거래는 승률 분모에는 들어가면서 손익은 mean/median 에서 조용히 빠진다.
                forward[key] = [
                    row for row in (
                        {'date': x[0], 'open': _px(x[1]), 'high': _px(x[2]),
                         'low': _px(x[3]), 'close': _px(x[4])}
                        for x in after)
                    if row['close'] is not None
                ]

            for _, r in picks.iterrows():
                key = (str(r['exchange_code']), str(r['symbol']))
                path = forward.get(key) or []
                if not path:
                    continue                      # 이후 데이터가 없다 = 아직 안 끝난 거래
                buy = float(r['close_price'])
                target = float(r['target_price'])
                stop = float(r['stop_price'])

                exit_price, exit_type, exit_date, held = None, None, None, 0
                for day in path:
                    held += 1
                    # 시가·고가·저가는 없을 수 있다(None). 없는 값으로는 판정하지 않는다 —
                    # 0 으로 바꾸면 가짜 손절이, NaN 으로 두면 비교가 조용히 다 거짓이 된다.
                    o, hi, lo = day['open'], day['high'], day['low']
                    if o is not None and o <= stop:           # 갭 하락 — 시가 체결
                        exit_price, exit_type = o, 'STOP_GAP'
                    elif o is not None and o >= target:       # 갭 상승
                        exit_price, exit_type = o, 'TARGET_GAP'
                    elif lo is not None and lo <= stop:
                        exit_price, exit_type = stop, 'STOP'
                    elif hi is not None and hi >= target:
                        exit_price, exit_type = target, 'TARGET'
                    if exit_price is not None:
                        exit_date = day['date']
                        break
                if exit_price is None:
                    # 보유 기간을 다 채우지 못했는데 경로가 **데이터 끝**에서 멈췄다면,
                    # 그건 "시간 초과" 가 아니라 **결과를 아직 모르는 것**이다.
                    # 그걸 종가로 청산 처리하면 아직 안 끝난 거래가 통계에 섞인다.
                    if len(path) < self.MAX_HOLD_DAYS and path[-1]['date'] >= data_max:
                        unfinished += 1
                        continue
                    exit_price, exit_type = path[-1]['close'], 'TIME'
                    exit_date, held = path[-1]['date'], len(path)

                fee_buy  = buy * self.COMMISSION_RATE
                fee_sell = exit_price * (self.COMMISSION_RATE + self.TAX_RATE)
                net = exit_price - buy - fee_buy - fee_sell
                trades.append({
                    'entry_date': d, 'exit_date': exit_date,
                    'exchange_code': r['exchange_code'], 'symbol': r['symbol'],
                    'buy_price': round(buy, 4), 'exit_price': round(exit_price, 4),
                    'exit_type': exit_type, 'held_days': held,
                    'pnl': round(net, 4), 'pnl_rate': round(net / buy * 100, 3),
                    'score': float(r['strategy_score']),
                })


        if unfinished:
            self.logger.info(
                f"아직 끝나지 않은 거래 {unfinished:,}건은 통계에서 제외했다 "
                f"(보유 기간이 데이터 끝을 넘어간다 — 종가로 청산 처리하면 "
                f"평균 보유일수와 손익률이 그쪽으로 끌려간다)")
        return self._summarize(trades, start, end, unfinished=unfinished)

    def _summarize(self, trades: list, start: date, end: date,
                   unfinished: int = 0) -> dict:
        if not trades:
            self.logger.warning("체결된 거래가 없다 — 조건이 너무 좁거나 데이터가 부족하다")
            return {'trades': 0}
        df = pd.DataFrame(trades)
        wins = df[df['pnl'] > 0]
        summary = {
            'trades': len(df),
            'win_rate': round(len(wins) / len(df) * 100, 2),
            'avg_pnl_rate': round(df['pnl_rate'].mean(), 3),
            'median_pnl_rate': round(df['pnl_rate'].median(), 3),
            'total_pnl': round(df['pnl'].sum(), 2),
            'avg_held_days': round(df['held_days'].mean(), 2),
            'best': round(df['pnl_rate'].max(), 2),
            'worst': round(df['pnl_rate'].min(), 2),
            'exit_types': df['exit_type'].value_counts().to_dict(),
            'unfinished': unfinished,
        }
        lines = [
            "", "=" * 72,
            f"  [{self.STRATEGY_NAME}] 백테스트 결과  {start} ~ {end}",
            "=" * 72,
            f"  거래 수        : {summary['trades']:,}건",
            f"  승률           : {summary['win_rate']:.2f}%",
            f"  평균 손익률    : {summary['avg_pnl_rate']:+.3f}%  "
            f"(중앙값 {summary['median_pnl_rate']:+.3f}%)",
            f"  평균 보유      : {summary['avg_held_days']:.2f}거래일",
            f"  최고 / 최저    : {summary['best']:+.2f}% / {summary['worst']:+.2f}%",
            f"  청산 유형      : {summary['exit_types']}",
            (f"  미완 제외      : {unfinished:,}건 (보유 기간이 데이터 끝을 넘어감)"
             if unfinished else "  미완 제외      : 없음"),
            f"  (비용 반영: 편도 수수료 {self.COMMISSION_RATE*100:.3f}% + "
            f"매도 제비용 {self.TAX_RATE*100:.3f}%)",
            "=" * 72, "",
        ]
        self.logger.info("\n".join(lines))
        return summary


def _parse_args():
    p = argparse.ArgumentParser(description="미국주식 52주 신고가 모멘텀 전략")
    p.add_argument('--date', metavar='YYYY-MM-DD', help="기준일 (기본: 오늘)")
    p.add_argument('--exchange', choices=['NAS', 'NYS', 'AMS'],
                   help="특정 거래소만 (기본: 전체)")
    p.add_argument('--backtest', action='store_true', help="백테스트 실행")
    p.add_argument('--start', metavar='YYYY-MM-DD', help="[백테스트] 시작일")
    p.add_argument('--end', metavar='YYYY-MM-DD', help="[백테스트] 종료일 (기본: 오늘)")
    return p.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    strategy = UsMomentumStrategy(exchange=args.exchange)

    if args.backtest:
        if not args.start:
            raise SystemExit("--backtest 에는 --start 가 필요하다 (예: --start 2026-01-01)")
        strategy.backtest(
            start=date.fromisoformat(args.start),
            end=(date.fromisoformat(args.end) if args.end
                 else (strategy.latest_trade_date() or date.today())),
        )
    else:
        # **`date.today()` 를 기본값으로 쓰면 안 된다.** 여기서 쓰는 날짜는 미국
        # **현지 거래일**이다. 미국 장 D 의 마감은 한국 시각 D+1 새벽이므로, 한국에서
        # 오늘 날짜로 조회하면 그 날짜의 행은 아직 존재하지 않는다 — 조건을 아무리
        # 잘 짜도 늘 "유동성 문턱을 넘는 종목이 없다" 가 나온다.
        # 웹(`/api/us/signals`)이 같은 이유로 MAX(trade_date) 를 쓴다.
        target = date.fromisoformat(args.date) if args.date else strategy.latest_trade_date()
        if target is None:
            raise SystemExit("수집된 미국 일봉이 없다. us_daily 배치를 먼저 돌릴 것")
        strategy.run(target_date=target)
