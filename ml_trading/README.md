# ML 기반 주식 자동매매 시스템 (시뮬레이션)

LightGBM 모델을 활용한 주식 매매 신호 예측 및 백테스트 시뮬레이션 시스템입니다.

## 목차

1. [개요](#개요)
2. [시스템 아키텍처](#시스템-아키텍처)
3. [설치](#설치)
4. [빠른 시작](#빠른-시작)
5. [상세 모듈 설명](#상세-모듈-설명)
6. [설정 가이드](#설정-가이드)
7. [사용 예제](#사용-예제)
8. [성과 지표 해설](#성과-지표-해설)
9. [DB 스키마](#db-스키마)
10. [트러블슈팅](#트러블슈팅)

---

## 개요

### 목적
수집된 기술적 지표와 캔들 패턴 데이터를 기반으로 ML 모델을 학습하여 주식의 향후 가격 방향(상승/보합/하락)을 예측하고, 이를 활용한 매매 전략의 성과를 백테스트합니다.

### 주요 기능
- **데이터 파이프라인**: DB에서 OHLCV, 기술적 지표, 캔들 패턴 데이터 로드 및 피처 엔지니어링
- **ML 모델**: LightGBM 기반 3-class 분류 (상승/보합/하락)
- **백테스트 엔진**: 거래비용을 반영한 시뮬레이션 매매
- **성과 분석**: 수익률, 샤프비율, MDD 등 다양한 성과 지표 계산
- **대시보드**: Streamlit 기반 인터랙티브 분석 도구

### 기술 스택
| 구분 | 기술 |
|------|------|
| ML 프레임워크 | LightGBM, scikit-learn |
| 데이터 처리 | Pandas, NumPy |
| 시각화 | Plotly |
| 대시보드 | Streamlit |
| 데이터베이스 | MySQL (SQLAlchemy) |

---

## 시스템 아키텍처

```
┌─────────────────────────────────────────────────────────────────┐
│                        사용자 인터페이스                          │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐  │
│  │  CLI Scripts    │  │    Streamlit    │  │   Python API    │  │
│  │  (train/test)   │  │   Dashboard     │  │                 │  │
│  └────────┬────────┘  └────────┬────────┘  └────────┬────────┘  │
└───────────┼─────────────────────┼─────────────────────┼──────────┘
            │                     │                     │
            ▼                     ▼                     ▼
┌─────────────────────────────────────────────────────────────────┐
│                          핵심 엔진                               │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │                    Backtest Engine                       │    │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────────┐  │    │
│  │  │  Portfolio  │  │  Cost Model │  │  Signal Handler │  │    │
│  │  └─────────────┘  └─────────────┘  └─────────────────┘  │    │
│  └─────────────────────────────────────────────────────────┘    │
│                              │                                   │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │                     ML Models                            │    │
│  │  ┌─────────────────────────────────────────────────┐    │    │
│  │  │              LightGBM Classifier                 │    │    │
│  │  │  (상승/보합/하락 3-class 분류)                    │    │    │
│  │  └─────────────────────────────────────────────────┘    │    │
│  └─────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
            │
            ▼
┌─────────────────────────────────────────────────────────────────┐
│                       데이터 파이프라인                           │
│  ┌─────────────┐  ┌─────────────────┐  ┌─────────────────────┐  │
│  │ Data Loader │─▶│ Feature Engineer│─▶│  Target Generator   │  │
│  └─────────────┘  └─────────────────┘  └─────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
            │
            ▼
┌─────────────────────────────────────────────────────────────────┐
│                         데이터베이스                              │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐  │
│  │daily_stock_prices│ │tb_technical_    │  │tb_candle_       │  │
│  │    (OHLCV)       │ │   indicators    │  │   patterns      │  │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 설치

### 1. 필수 패키지 설치

```bash
cd ml_trading
pip install -r requirements.txt
```

### 2. requirements.txt 내용

```
# ML 모델
lightgbm>=4.0.0
scikit-learn>=1.3.0

# 데이터 처리
pandas>=2.0.0
numpy>=1.24.0

# 대시보드
streamlit>=1.28.0

# 시각화
plotly>=5.17.0
```

### 3. 환경 변수 설정

프로젝트 루트에 `.env` 파일이 필요합니다:

```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=your_username
DB_PASSWORD=your_password
DB_NAME=trading_db
```

### 4. 데이터베이스 테이블 확인

다음 테이블에 데이터가 있어야 합니다:
- `daily_stock_prices` - 일별 주가 데이터
- `tb_technical_indicators` - 기술적 지표
- `tb_candle_patterns` - 캔들 패턴

---

## 빠른 시작

### CLI 사용법

#### 1. 모델 학습

```bash
# 기본 학습 (자동으로 충분한 데이터가 있는 종목 선택)
python ml_trading/scripts/train_model.py

# 특정 종목으로 학습
python ml_trading/scripts/train_model.py --stocks 005930 000660 035420

# 모델 저장
python ml_trading/scripts/train_model.py --save-path ml_trading/saved_models/my_model.pkl

# 전체 옵션
python ml_trading/scripts/train_model.py \
    --stocks 005930 000660 \
    --start-date 2023-01-01 \
    --end-date 2024-12-31 \
    --save-path ml_trading/saved_models/lgbm_model.pkl \
    --save-predictions
```

#### 2. 백테스트 실행

```bash
# 기본 백테스트 (새 모델 학습 후 테스트)
python ml_trading/scripts/run_backtest.py

# 저장된 모델로 백테스트
python ml_trading/scripts/run_backtest.py --model-path ml_trading/saved_models/lgbm_model.pkl

# 초기 자본금 설정
python ml_trading/scripts/run_backtest.py --initial-capital 50000000

# 전체 옵션
python ml_trading/scripts/run_backtest.py \
    --model-path ml_trading/saved_models/lgbm_model.pkl \
    --stocks 005930 000660 035420 \
    --start-date 2023-01-01 \
    --end-date 2024-12-31 \
    --train-ratio 0.7 \
    --initial-capital 100000000 \
    --save-trades
```

#### 3. 대시보드 실행

```bash
streamlit run ml_trading/dashboard/streamlit_app.py
```

브라우저에서 `http://localhost:8501` 접속

---

## 상세 모듈 설명

### 1. 데이터 파이프라인 (`ml_trading/data/`)

#### DataLoader (`data_loader.py`)

DB에서 원시 데이터를 로드합니다.

```python
from ml_trading.data import DataLoader

loader = DataLoader()

# 사용 가능한 종목 목록
stocks = loader.get_available_stocks(min_records=200)

# 주가 데이터 로드
prices = loader.load_stock_prices(
    short_codes=['005930', '000660'],
    start_date='2023-01-01',
    end_date='2024-12-31'
)

# 기술적 지표 로드
indicators = loader.load_technical_indicators(short_codes=['005930'])

# 캔들 패턴 로드
patterns = loader.load_candle_patterns(short_codes=['005930'])

# 통합 데이터 로드 (권장)
merged_data = loader.load_merged_data(
    short_codes=['005930', '000660'],
    start_date='2023-01-01'
)
```

**로드되는 데이터 컬럼:**

| 테이블 | 주요 컬럼 |
|--------|----------|
| `daily_stock_prices` | trade_date, short_code, open, high, low, close, volume |
| `tb_technical_indicators` | SMA(5/10/20/60/120), EMA, RSI, MACD, 볼린저밴드, 스토캐스틱, ADX, CCI, OBV, 일목균형표 |
| `tb_candle_patterns` | doji, hammer, engulfing, morning_star, three_white_soldiers 등 19개 패턴 |

---

#### FeatureEngineer (`feature_engineer.py`)

원시 데이터로부터 ML 모델용 피처를 생성합니다.

```python
from ml_trading.data import FeatureEngineer

engineer = FeatureEngineer()

# 피처 생성
df = engineer.create_all_features(raw_data)

# 피처 컬럼 목록 확인
feature_cols = engineer.get_feature_columns(df)
print(f"Total features: {len(feature_cols)}")

# NaN 제거 및 최종 준비
df = engineer.prepare_features(df, drop_na=True)
```

**생성되는 피처 (약 50개):**

| 카테고리 | 피처 | 설명 |
|---------|------|------|
| **가격 피처** | `return_1d`, `return_5d`, `return_10d`, `return_20d` | 기간별 수익률 |
| | `close_position` | 일중 고저 범위 내 종가 위치 (0~1) |
| | `intraday_return` | 시가 대비 종가 수익률 |
| **거래량 피처** | `volume_change` | 전일 대비 거래량 변화율 |
| | `volume_ma5_ratio`, `volume_ma20_ratio` | 이동평균 대비 거래량 비율 |
| **변동성 피처** | `daily_range` | 일간 변동폭 (고가-저가)/종가 |
| | `volatility_5d`, `volatility_10d`, `volatility_20d` | 기간별 변동성 |
| | `atr_14`, `atr_ratio` | ATR 및 비율 |
| **이평선 비율** | `close_vs_sma_5`, `close_vs_sma_20`, ... | 이평선 대비 괴리율 |
| | `ma_aligned_up`, `ma_aligned_down` | 이평선 정배열/역배열 여부 |
| **시차 피처** | `rsi_14_lag1~5`, `volume_ratio_lag1~5`, ... | 주요 지표의 과거 값 |
| | `rsi_change_1d`, `rsi_change_5d` | RSI 변화량 |
| | `macd_hist_change` | MACD 히스토그램 변화 |
| **일목균형표** | `cloud_thickness` | 구름대 두께 |
| | `above_cloud`, `below_cloud`, `in_cloud` | 구름대 위치 |
| | `tenkan_above_kijun` | 전환선/기준선 관계 |
| **기술적 지표** | RSI, MACD, 볼린저밴드, 스토캐스틱, ADX, CCI 등 | 원본 지표 |
| **캔들 패턴** | doji, hammer, engulfing, morning_star 등 | 패턴 플래그 (0/1) |

---

#### TargetGenerator (`target_generator.py`)

N일 후 수익률을 기반으로 분류 타겟을 생성합니다.

```python
from ml_trading.data import TargetGenerator
from ml_trading.config import ModelConfig

# 커스텀 설정
config = ModelConfig(
    prediction_days=5,      # 5일 후 수익률 예측
    up_threshold=0.02,      # 2% 이상 상승 시 "상승"
    down_threshold=-0.02    # 2% 이상 하락 시 "하락"
)

generator = TargetGenerator(config)
df = generator.generate_target(data)

# 클래스 분포 확인
print(df['target'].value_counts())
# 0: 하락
# 1: 보합
# 2: 상승

# 클래스 가중치 (불균형 처리용)
weights = generator.get_class_weights(df)
```

**타겟 클래스 정의:**

| 클래스 | 값 | 조건 |
|--------|---|------|
| 하락 | 0 | N일 후 수익률 ≤ -2% |
| 보합 | 1 | -2% < N일 후 수익률 < 2% |
| 상승 | 2 | N일 후 수익률 ≥ 2% |

---

### 2. ML 모델 (`ml_trading/models/`)

#### LGBMModel (`lgbm_model.py`)

LightGBM 기반 분류 모델입니다.

```python
from ml_trading.models import LGBMModel
from ml_trading.config import ModelConfig

# 모델 생성
config = ModelConfig()
model = LGBMModel(config)

# 학습
train_result = model.train(
    X_train, y_train,
    X_val, y_val  # 검증 데이터 (Early Stopping용)
)
print(f"Best iteration: {train_result['best_iteration']}")
print(f"Validation accuracy: {train_result['val_accuracy']:.4f}")

# 예측
predictions = model.predict(X_test)          # 클래스 예측
probabilities = model.predict_proba(X_test)  # 확률 예측

# 매매 신호 생성
signals = model.predict_with_signal(X_test)
# 반환: predicted_class, prob_down, prob_hold, prob_up, signal
# signal: STRONG_BUY, BUY, HOLD, SELL, STRONG_SELL

# 피처 중요도
importance = model.get_feature_importance()
print(importance.head(10))

# 시계열 교차검증
cv_results = model.cross_validate(X, y, n_splits=5)
print(f"CV Accuracy: {cv_results['accuracy_mean']:.4f} (+/- {cv_results['accuracy_std']:.4f})")

# 모델 저장/로드
model.save('model.pkl')
model.load('model.pkl')
```

**매매 신호 기준:**

| 신호 | 조건 |
|------|------|
| STRONG_BUY | 상승 확률 ≥ 70% |
| BUY | 상승 확률 ≥ 50% |
| STRONG_SELL | 하락 확률 ≥ 70% |
| SELL | 하락 확률 ≥ 50% |
| HOLD | 그 외 |

---

### 3. 백테스트 엔진 (`ml_trading/backtest/`)

#### CostModel (`cost_model.py`)

거래비용을 계산합니다.

```python
from ml_trading.backtest import CostModel
from ml_trading.config import BacktestConfig

config = BacktestConfig(
    commission_rate=0.00015,  # 수수료 0.015%
    tax_rate=0.0023,          # 세금 0.23% (매도 시에만)
    slippage_rate=0.001       # 슬리피지 0.1%
)

cost_model = CostModel(config)

# 매수 비용 계산
buy_cost = cost_model.calculate_buy_cost(price=50000, quantity=100)
print(f"매수 총 비용: {buy_cost.total:,.0f}원")

# 매도 비용 계산
sell_cost = cost_model.calculate_sell_cost(price=52000, quantity=100)
print(f"매도 총 비용: {sell_cost.total:,.0f}원")

# 왕복 거래 비용률
print(f"왕복 비용률: {cost_model.get_round_trip_cost_rate()*100:.3f}%")
```

**비용 구조:**

| 비용 항목 | 매수 | 매도 | 기본값 |
|----------|------|------|--------|
| 수수료 | O | O | 0.015% |
| 세금 | X | O | 0.23% |
| 슬리피지 | O | O | 0.1% |
| **합계** | 0.115% | 0.345% | 0.46% (왕복) |

---

#### Portfolio (`portfolio.py`)

포트폴리오 상태를 관리합니다.

```python
from ml_trading.backtest import Portfolio
from datetime import datetime

# 포트폴리오 생성
portfolio = Portfolio(initial_capital=100_000_000)

# 매수
trade = portfolio.buy(
    trade_date=datetime.now(),
    short_code='005930',
    price=70000,
    quantity=100
)

# 매도
trade = portfolio.sell(
    trade_date=datetime.now(),
    short_code='005930',
    price=72000,
    quantity=50  # 부분 매도 가능
)

# 포지션 조회
position = portfolio.get_position('005930')
print(f"보유 수량: {position.quantity}")
print(f"평균 매수가: {position.avg_price:,.0f}")

# 총 자산 계산
current_prices = {'005930': 72000}
equity = portfolio.get_total_equity(current_prices)
print(f"총 자산: {equity:,.0f}")

# 거래 기록
trades_df = portfolio.get_trades_df()

# 자산 곡선
equity_df = portfolio.get_equity_df()

# 요약
summary = portfolio.get_summary(current_prices)
```

---

#### BacktestEngine (`backtest_engine.py`)

백테스트를 실행하는 메인 엔진입니다.

```python
from ml_trading.backtest import BacktestEngine
from ml_trading.models import LGBMModel

# 학습된 모델 로드
model = LGBMModel()
model.load('model.pkl')

# 백테스트 엔진 생성
engine = BacktestEngine(
    model=model,
    backtest_config=BacktestConfig(initial_capital=100_000_000),
    trading_config=TradingConfig(max_position_per_stock=0.1)
)

# 백테스트 실행
results = engine.run(
    data=test_data,
    feature_cols=feature_columns,
    start_date='2024-01-01',
    end_date='2024-12-31'
)

# 결과 출력
engine.print_summary()

# 거래 기록 DB 저장
engine.save_trades_to_db()
```

**백테스트 로직:**

```
매일 시뮬레이션:
1. 보유 종목에 대해 매도 신호 확인 → 매도 실행
2. 미보유 종목에 대해 매수 신호 확인 → 확률 높은 순으로 매수
3. 자산 기록
```

**매수 조건:**
- 현금 충분
- 최소 거래금액 (10만원) 이상
- 종목당 최대 비중 (10%) 미만
- 총 투자 비중 (80%) 미만

---

### 4. 성과 분석 (`ml_trading/analysis/`)

#### PerformanceMetrics (`performance_metrics.py`)

다양한 성과 지표를 계산합니다.

```python
from ml_trading.analysis import PerformanceMetrics

pm = PerformanceMetrics(risk_free_rate=0.03)  # 무위험이자율 3%

# 모든 지표 계산
metrics = pm.calculate_all(backtest_results)

# 결과 출력
pm.print_metrics(metrics)
```

---

#### Visualizer (`visualizer.py`)

Plotly 기반 시각화를 제공합니다.

```python
from ml_trading.analysis import Visualizer

viz = Visualizer(output_dir='outputs/charts')

# 자산 곡선
viz.plot_equity_curve(equity_df, save_path='equity.html')

# 월별 수익률 히트맵
viz.plot_monthly_returns(equity_df, save_path='monthly.html')

# 거래 분석
viz.plot_trade_analysis(trades_df, save_path='trades.html')

# 피처 중요도
viz.plot_feature_importance(importance_df, top_n=20)

# 전체 보고서 생성
report_path = viz.create_report(
    backtest_results=results,
    metrics=metrics,
    model_importance=importance_df,
    report_name='backtest_report'
)
```

---

## 설정 가이드

### ModelConfig

```python
from ml_trading.config import ModelConfig

config = ModelConfig(
    # 타겟 설정
    prediction_days=5,        # N일 후 수익률 예측
    up_threshold=0.02,        # 상승 기준 (2%)
    down_threshold=-0.02,     # 하락 기준 (-2%)

    # LightGBM 파라미터
    lgbm_params={
        'objective': 'multiclass',
        'num_class': 3,
        'metric': 'multi_logloss',
        'boosting_type': 'gbdt',
        'num_leaves': 31,
        'learning_rate': 0.05,
        'feature_fraction': 0.8,
        'bagging_fraction': 0.8,
        'bagging_freq': 5,
        'verbose': -1,
        'n_jobs': -1,
        'random_state': 42,
    },

    # 학습 설정
    num_boost_round=1000,
    early_stopping_rounds=50,
    n_splits=5,               # CV fold 수

    # 피처 설정
    lag_periods=[1, 2, 3, 5],
    rolling_windows=[5, 10, 20]
)
```

### TradingConfig

```python
from ml_trading.config import TradingConfig

config = TradingConfig(
    # 매매 신호 임계값
    strong_buy_prob=0.7,      # STRONG_BUY 확률
    buy_prob=0.5,             # BUY 확률
    sell_prob=0.5,            # SELL 확률
    strong_sell_prob=0.7,     # STRONG_SELL 확률

    # 포지션 관리
    max_position_per_stock=0.1,   # 종목당 최대 10%
    max_total_position=0.8,       # 총 투자 최대 80%
    min_trade_amount=100000       # 최소 거래금액 10만원
)
```

### BacktestConfig

```python
from ml_trading.config import BacktestConfig

config = BacktestConfig(
    # 초기 자본
    initial_capital=100_000_000,  # 1억원

    # 거래비용
    commission_rate=0.00015,      # 수수료 0.015%
    tax_rate=0.0023,              # 세금 0.23%
    slippage_rate=0.001,          # 슬리피지 0.1%

    # 리밸런싱
    rebalance_frequency='daily',

    # 벤치마크
    benchmark_code='005930'       # 삼성전자
)
```

---

## 사용 예제

### 전체 파이프라인 (Python)

```python
from ml_trading.data import DataLoader, FeatureEngineer, TargetGenerator
from ml_trading.models import LGBMModel
from ml_trading.backtest import BacktestEngine
from ml_trading.analysis import PerformanceMetrics, Visualizer
from ml_trading.config import ModelConfig, BacktestConfig

# 1. 데이터 로드
loader = DataLoader()
stocks = loader.get_available_stocks(min_records=300)[:20]
df = loader.load_merged_data(short_codes=stocks)

# 2. 피처 엔지니어링
engineer = FeatureEngineer()
df = engineer.create_all_features(df)

# 3. 타겟 생성
generator = TargetGenerator()
df = generator.generate_target(df)

# 4. 데이터 정제
feature_cols = engineer.get_feature_columns(df)
df = df.dropna(subset=feature_cols + ['target'])
df = df.sort_values(['trade_date', 'short_code']).reset_index(drop=True)

# 5. 학습/테스트 분할
split_idx = int(len(df) * 0.7)
train_df = df.iloc[:split_idx]
test_df = df.iloc[split_idx:]

# 6. 모델 학습
model = LGBMModel()
X_train = train_df[feature_cols]
y_train = train_df['target'].astype(int)
model.train(X_train, y_train)

# 7. 백테스트
engine = BacktestEngine(model)
results = engine.run(test_df, feature_cols)

# 8. 성과 분석
pm = PerformanceMetrics()
metrics = pm.calculate_all(results)
pm.print_metrics(metrics)

# 9. 시각화
viz = Visualizer()
viz.create_report(results, metrics, model.get_feature_importance())
```

### 종목별 예측 (실시간 활용)

```python
from ml_trading.data import DataLoader, FeatureEngineer
from ml_trading.models import LGBMModel

# 모델 로드
model = LGBMModel()
model.load('saved_models/lgbm_model.pkl')

# 최신 데이터 로드
loader = DataLoader()
df = loader.load_merged_data(short_codes=['005930'], start_date='2024-01-01')

# 피처 생성
engineer = FeatureEngineer()
df = engineer.create_all_features(df)
feature_cols = engineer.get_feature_columns(df)

# 가장 최근 날짜 데이터로 예측
latest = df[df['trade_date'] == df['trade_date'].max()]
X = latest[feature_cols].dropna()

if len(X) > 0:
    prediction = model.predict_with_signal(X)
    print(f"종목: 005930")
    print(f"예측 신호: {prediction['signal'].values[0]}")
    print(f"상승 확률: {prediction['prob_up'].values[0]:.1%}")
```

---

## 성과 지표 해설

### 수익률 지표

| 지표 | 설명 | 기준 |
|------|------|------|
| **Total Return** | 총 수익률 (%) | 높을수록 좋음 |
| **CAGR** | 연평균 복리 수익률 | 시장 평균 대비 비교 |

### 리스크 지표

| 지표 | 설명 | 해석 |
|------|------|------|
| **Volatility** | 연율화 변동성 | 낮을수록 안정적 |
| **Sharpe Ratio** | (수익률 - 무위험이자율) / 변동성 | > 1.0 양호, > 2.0 우수 |
| **Sortino Ratio** | 하방 변동성만 고려한 샤프비율 | > 1.0 양호 |
| **Calmar Ratio** | CAGR / MDD | > 1.0 양호 |

### 낙폭 지표

| 지표 | 설명 | 해석 |
|------|------|------|
| **Max Drawdown** | 최고점 대비 최대 하락폭 | 절대값 작을수록 좋음 |
| **MDD Duration** | 최대 낙폭 지속 기간 | 짧을수록 회복 빠름 |

### 거래 지표

| 지표 | 설명 | 해석 |
|------|------|------|
| **Win Rate** | 승률 (수익 거래 비율) | > 50% 기대 |
| **Profit Factor** | 총이익 / 총손실 | > 1.5 양호 |
| **Avg Profit** | 평균 수익 금액 | - |
| **Avg Loss** | 평균 손실 금액 | Avg Profit > \|Avg Loss\| 바람직 |

---

## DB 스키마

### 예측 결과 테이블

```sql
CREATE TABLE tb_ml_predictions (
    prediction_date DATE,
    short_code VARCHAR(10),
    predicted_class INT,          -- 1:상승, 0:보합, -1:하락
    prob_up DECIMAL(5,4),         -- 상승 확률
    signal VARCHAR(20),           -- STRONG_BUY/BUY/HOLD/SELL/STRONG_SELL
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (prediction_date, short_code)
);
```

### 시뮬레이션 거래 테이블

```sql
CREATE TABLE tb_simulation_trades (
    trade_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    trade_date DATE,
    short_code VARCHAR(10),
    side VARCHAR(10),             -- BUY/SELL
    quantity INT,
    price DECIMAL(12,2),
    commission DECIMAL(12,2),
    tax DECIMAL(12,2),
    slippage DECIMAL(12,2),
    realized_pnl DECIMAL(12,2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

---

## 트러블슈팅

### 1. DB 연결 오류

```
EnvironmentError: 필수 환경 변수가 누락되었습니다
```

**해결:** `.env` 파일에 DB 연결 정보 확인

```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=password
DB_NAME=trading_db
```

### 2. 데이터 부족 오류

```
ValueError: Not enough data for training
```

**해결:**
- `min_records` 파라미터 낮추기
- 더 많은 종목 또는 기간 선택

```python
stocks = loader.get_available_stocks(min_records=100)  # 기본 200 → 100
```

### 3. LightGBM 설치 오류

```
ImportError: No module named 'lightgbm'
```

**해결:**

```bash
# Windows
pip install lightgbm

# macOS (Apple Silicon)
brew install libomp
pip install lightgbm

# Linux
pip install lightgbm
```

### 4. Plotly 차트가 표시되지 않음

```
Plotly not installed. Visualization features will be limited.
```

**해결:**

```bash
pip install plotly
```

### 5. Streamlit 실행 오류

```
ModuleNotFoundError: No module named 'ml_trading'
```

**해결:** 프로젝트 루트 디렉토리에서 실행

```bash
cd /path/to/open-trading-api
streamlit run ml_trading/dashboard/streamlit_app.py
```

---

## 라이선스

이 프로젝트는 내부 사용 목적으로 개발되었습니다.

## 기여

이슈 리포트 및 기능 제안은 GitHub Issues를 통해 제출해주세요.
