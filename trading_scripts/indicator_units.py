"""지표가 DB 에 **어떤 단위로** 저장돼 있는지.

여기 있는 건 상수뿐이고 아무것도 import 하지 않는다 — 일부러 그렇다.
예전에는 이 상수가 `strategies/condition_catalog.py` 에 있었는데,
`closing_price_strategy` 가 그걸 가져오면서

    closing_price_strategy → strategies/__init__ → scoring_strategy → closing_price_strategy

순환이 생겼다. 그래서 `python trading_scripts/live_trading.py` 처럼
전략 패키지보다 먼저 로드되는 진입점은 ImportError 로 아예 실행이 안 됐다
(웹은 우연히 `strategies` 를 먼저 import 해서 드러나지 않았다).
"""

# tb_technical_indicators.volume_ratio 는 **퍼센트**로 저장된다.
# 즉 "거래량 2배" = 200. 비율(2.0)과 비교하면 거의 모든 행이 통과해
# 필터가 없는 것과 같아진다. 비율로 쓰려면 이 값으로 나눈다.
VOLUME_RATIO_SCALE = 100.0
