# 2단계 설계: 시그널 엔진 (KIS 피처 + walk-forward 검증)

작성 2026-12-11. 상태: **설계안 — 사용자 결정 대기 (맨 아래 "결정 필요")**.
전체 구조: 수집 → ① 피처 표(1단계 완료) → **② 시그널 엔진(이 문서)** → ③ Claude 에이전트 → ④ 리스크 게이트 → ⑤ 주문 → ⑥ 기록 → ⑦ 평가.
②의 산출물은 `tb_signal_candidates` (3단계 `get_candidates` 도구가 읽는 표).

## 0. 설계 전제가 된 데이터 사실 (DB 확인)

| # | 사실 | 영향 |
|---|---|---|
| 1 | `daily_stock_prices` 는 **원주가**. 005930: 2018-04-27 2,650,000 → 05-04 51,900 (50:1 분할). `prdy_vrss` 는 수정 기준 → 계수 `r_t = (close_t − prdy_vrss_t) / close_{t-1}` | 수익률·지표를 직접 수정해서 계산. `tb_technical_indicators` 는 분할 구간이 틀림 → 쓰지 않음 |
| 2 | 생존 편향: 일자별 종목 수 2018 759 → 2023-06 3,035 → 현재 4,325 (미국 2010 47 → 6,659) | 편향 없는 판정 구간은 **2023-07 이후** (~850거래일). 그 전은 학습 보조 |
| 3 | `tb_kis_investor_daily`(외국인·기관 수급)는 **2026-12-03부터**만 있음. 백필 대상(`kis_feature_backfill.BACKFILL_KEYS`)에 빠짐 | 수급 2년 백필 추가 필요 (≈4.8만 호출, 하룻밤) |
| 4 | 프로그램·공매도·신용·의견의 **매일** 수집은 거래대금 상위 200종목뿐 (전 종목은 토요일) | 학습(2,800종목)과 운영 입력이 어긋남 → 유니버스 ~1,000종목 일일 직접 수집 단계 필요 (~4천 호출, 5~10분) |
| 5 | 서버 RAM 12GB(가용 ~4GB), 12코어 | float32 + parquet 캐시, 학습은 일요일 낮 |

## 1. 기존 코드 평가

**누설·결함 (ml_trading 은 대체, 고치지 않음)**
- `batch_scripts/technical_indicators.py:277` `chikou_span = close.shift(-kijun)` → **26일 뒤 종가**가 `ichimoku_chikou` 로 저장, `ml_trading/data/data_loader.py` 가 피처로 사용 → 기존 모델·`tb_ml_predictions` 결과 신뢰 불가.
- 원주가 사용: `ml_trading/data/target_generator.py` `shift(-n)` 수익률이 분할일에 −98%.
- 행 기준 시프트(날짜 아님), 신호일 종가 체결 가정(18시 이후 데이터로는 불가능), 80/20 분할에 퍼지 없음, 검증셋으로 조기종료 후 같은 셋 성능 보고, 전체 기간 행 수로 종목 선택(미래 정보), pickle 저장.
- 비용 상수 제각각(0.23% / 0.2% / 0.18%).

**재사용**: LightGBM, `ml_trading/analysis/performance_metrics.py`(CAGR·Sharpe·MDD), `cost_model.py` 구조, `trading_scripts/strategies` 는 **비교 기준선**으로 (Scoring·BBVolume·커스텀 전략이 ML에 지는지 확인). `us_momentum_strategy` 는 비용 차감 후 우위 없음이 이미 측정됨.

## 2. 설계

### 2.1 결정 시점·라벨
- 신호일 T 21:00 수집 직후(~21:40) 점수 → **T+1 시가 매수, T+5 종가 매도**(주 타깃 h=5; h=1·10 진단용).
- 라벨: 유니버스 중앙값 대비 초과수익의 날짜별 순위 → rank-gauss. LGBM 회귀(lambdarank 비교 실험).
- 비용은 평가 단계에서 반영. 라벨 NaN: T+1 상한가 갭(체결 불가), 보유 중 정지·데이터 구멍, 아직 h일이 안 지남.

### 2.2 시점 규칙 (as-of join) — 학습·운영이 공유하는 Python 함수 하나
신호일 T 에는 `avail_date ≤ T` 인 최신 행만 사용, 신선도(경과 영업일) 피처 추가, 상한 초과 시 NaN.

| 원천 | avail_date | 최대 경과 |
|---|---|---|
| 가격 | T | 0 |
| 투자자·프로그램 | trade_date (18시 확정) | 2영업일 |
| 공매도 | 다음 영업일 | 3영업일 |
| 신용 | settle_date (T+2) | 4영업일 |
| 투자의견 | opinion_date (보수적 변형: 다음 영업일, 둘 다 실험) | 90일 창 집계 |
| 밸류에이션 | 이력 없음 → **모델 제외, 에이전트 컨텍스트로만** | — |

운영·리플레이에선 추가로 `fetched_at ≤ 실행시각` 확인. 백필 값의 사후 정정은 알려진 한계로 기록.

### 2.3 유니버스 (시점 기준)
보통주만(우선주·SPAC·ETF/ETN/REIT 제외), T일 거래량>0, 종가 ≥ 1,000원, 상장 120거래일 이상, 20일 중앙 거래대금 ≥ 10억 → 2023년 이후 ~1,000종목. 관리·경고 종목은 이력이 없어 운영에서만 제외.

### 2.4 피처
- **가격**(수정 OHLCV에서 직접): 1/5/20/60/120일 수익률, 12-1 모멘텀, 52주 고가 대비, 변동성 20/60, ATR비, 갭, 거래대금 z, Amihud, 이평 괴리, RSI, BB 위치, MACD/가격, 시장 대비·국면. 날짜별 순위 정규화.
- **KIS**: 외국인·기관·개인 순매수/20일 평균 거래대금(1/5/20일), 외국인 연속 순매수, 프로그램 순매수 비율, 공매도 비중(1일·5일·20일 대비), 신용 잔고율 수준·변화, 신규 융자/거래대금, 의견 90일 건수·상하향·목표가 괴리, 원천별 신선도·결측 표시.

### 2.5 Walk-forward 두 단계 + 기여도 검증
- **Tier A (가격만)**: 2010~ 확장 창, 월 단위 재학습·다음 달 테스트, 퍼지 h+1영업일, 조기종료는 학습 창 마지막 3개월. **판정은 2023-07 이후**, 2016~2023-06 은 참고.
- **Tier B (가격+KIS)**: 2024-11~, 첫 학습 12개월 → OOS 약 180일.
- **기여도 검증**: A_long / A_short(가격만 2년) / B(가격+KIS) / C(A점수+KIS 스태킹)를 같은 fold·같은 행으로 비교, 일별 IC 차이 Newey-West 검정. 180일로는 ΔIC 0.01~0.015 이상만 검출 가능.

### 2.6 평가
일별 rank IC(평균·ICIR·NW t), 연도·국면별 IC, 십분위 단조성, 상위 30/50 동일가중 롱(h일 분할 보유)의 비용 후 초과수익·적중률·회전율·MDD, 용량(ADV×1%). 비용: 수수료 편도 0.015%, 거래세 날짜별 표(확인 필요), 슬리피지 거래대금 구간별 0.05~0.3%. 기준선: 기존 전략 + 5일 반전 + 12-1 모멘텀.

### 2.7 3단계 진입 조건 (합의 필요)
1. 누설 테스트(잘라내기 불변성) 전부 통과.
2. Tier A, 2023-07 이후 OOS: 평균 rank IC ≥ 0.02 & NW t ≥ 3, 월간 IC 양수 ≥ 60%, 상위 50 비용 후 초과수익 연 +5% 이상, 기준선 전부 상회.
3. Tier B: ΔIC>0 이고 순수익이 나빠지지 않으면 운영 모델, 아니면 Tier A 운영 + KIS 는 후보 표 컨텍스트로만 (3단계 진행은 막지 않음).
4. 섀도 운영 5영업일 연속: 매일 후보 30~50행, 신선도 점검 OK, < 10분, 같은 입력 → 같은 출력.

### 2.8 표 (db_info "신호 엔진 표" 섹션)
- `tb_signal_model_registry` (model_id, market, tier, horizon, feature_set_version·hash, train 기간, params, wf_metrics, artifact_path·sha256, code_hash, status candidate/active/retired)
- `tb_signal_runs` (run_id, signal_date, market, model_id, status OK/DEGRADED/FAIL, 규모, data_checks JSON)
- `tb_signal_scores` (유니버스 전체 ~1,000행/일, score·rank·pct, shadow_score)
- `tb_signal_candidates` (signal_date, market, short_code, rank, score, exec_date, horizon, 주요 피처 값, data_asof JSON, top_contrib JSON(LightGBM pred_contrib), flags JSON)
- `tb_signal_eval_daily` (T+h 후 채움: ic, rank_ic, topn 수익 gross/net, turnover)
- 학습 피처 매트릭스는 DB가 아니라 `files/signal_store/{market}/{version}/year=YYYY.parquet` (float32).

### 2.9 모듈 `signal_engine/`
config · calendar(거래일) · prices(수정계수) · universe · labels · features_price · features_kis(as-of) · dataset(parquet) · walkforward · model(네이티브 저장+sha256) · metrics · baselines · registry · score_daily · evaluate_daily · cli(build-dataset/walkforward/ablation/train/promote/score/report).

### 2.10 배치·cron
- 새 스텝: `kis_feature_daily`(유니버스 ~1,000 × 4 API 최근 10일, kis_lock), `signal_score`, `signal_eval`, `signal_train`(candidate 로만 저장, 승격은 수동 CLI). 백필에 investor 키 추가.
- 평일 21:00 줄: `... kis_all_stock kis_feature_daily kis_features signal_score signal_eval` (22:30 백필 전 종료). `signal_score` 는 휴장 SKIP, 수급 커버리지 < 90% 면 DEGRADED.
- 재학습: 일요일 13:00, 마지막 학습 후 28일 이상일 때만.

### 2.11 미국
KIS 미국 데이터는 상위 400종목 스냅샷뿐(수급·신용·공매도 이력 없음) → 가격 전용 별도 모델, 같은 파이프라인 `market='US'`, 2023년 이후 판정. 선택 작업(2b).

## 3. 작업 순서 (TDD)

| # | 작업 | 핵심 테스트 | 규모 |
|---|---|---|---|
| T0 | ✅ investor 백필 키(2026-12-11 완료) + `kis_feature_daily`(미착수) | 30행 페이징 커서, 대금 단위 점검, 재수집 멱등 | M |
| T1 | ✅ calendar·prices (2026-12-11: `signal_engine/trading_calendar.py`, `prices.py`. 이벤트 판정은 가격제한폭 초과 기준 — 2025-03 NXT 통합 시세 이후 prdy_vrss 가 종가와 1~10% 어긋나는 날이 많아 소규모 유상증자 조정은 못 잡음. 300종목 검증: 이벤트 139건/101종목, 남은 30%↑ 수익률은 레버리지 ETP 뿐) | 005930 2018-05-04 계수 1/50, 정지일 처리, 000660 구멍 | M |
| T2 | ✅ universe (`signal_engine/universe.py`, 2026-12-11) | 우선주·ETF 제외, ADV 가 T 까지 데이터만 | S |
| T3 | ✅ labels (`signal_engine/labels.py`, horizon·entry 설정값 — 결정 2 대기, 기본 next_open/5) | T+1 시가→T+h 종가, NaN 규칙, rank-gauss | S |
| T4 | ✅ features_price (`signal_engine/features_price.py`, 피처 25개, 잘라내기 불변성·스케일 불변성 테스트, 2026-12-11) | **잘라내기 불변성**(T 에서 자른 결과 = 전체 결과의 T) 범용 누설 탐지 | M |
| T5 | ✅ features_kis as-of (`signal_engine/features_kis.py`, 2026-12-11: 수급·프로그램·공매도(d+1)·신용(결제일)·의견(다음날, 90일 창), 신선도 상한, 거래대금 정규화. 실데이터 005930 확인) | 공매도 d행은 d 에서 안 보이고 d+1 에서 보임, 신용 settle_date | M |
| T6 | dataset·parquet | float32, 2023~ 패널 < 2GB, 재현성 | M |
| T7 | ✅ walkforward (`signal_engine/walkforward.py`) | 학습 라벨 끝 < 테스트 시작 − 퍼지, 조기종료 구간이 학습 창 안 | S |
| T8 | ◐ metrics (`signal_engine/metrics.py`; 거래세 표는 결정 5 확인 필요) — model·baselines 미착수 | 합성 데이터 IC·NW t, 날짜별 세율, 회전율 | M |
| T9 | Tier A 실험 보고서 | 진입 조건 2 | L |
| T10 | (백필 후) Tier B + 기여도 검증 | 진입 조건 3 | M |
| T11 | DDL·registry·score_daily·run_batch·cron | 후보 30~50행, data_asof ≤ T, 휴장 SKIP | M |
| T12 | signal_eval + 섀도 5~10일 | 진입 조건 4 | S |
| T13 | (선택) 미국 가격 모델 | — | M |

## 결정 필요
1. (수급 2년 백필은 KIS 수집 목표 범위로 진행 완료) 매일 유니버스 ~1,000종목 피처 수집(21:00대 5~10분) 승인.
2. 체결 가정: T+1 시가 매수·5일 보유 (기존 종가 베팅 1일과 다름).
3. 판정 구간을 2023-07 이후로 제한.
4. 원주가 기반 `tb_technical_indicators`·chikou 누설 수정을 별도 작업으로 할지, 기존 `tb_ml_predictions` 를 신뢰 불가로 볼지.
5. 거래세 표·KIS 수수료율 확인.
6. KIS 피처 효과가 작으면 "컨텍스트로만 사용"으로 끝날 수 있음에 동의.
