# kis-signal-engine

한국투자증권(KIS) Open API로 국내·해외 시세를 모으고, 전략을 백테스트하고, 매일 살 후보를 고르는 데이터 쪽 시스템. 수집은 cron 배치, 관리는 FastAPI 웹 화면, 저장은 MySQL.

**주문은 내지 않는다.** 같은 계좌에 주문을 내는 곳은 [kis-trading-agent](https://github.com/hyeonil98/kis-trading-agent) 하나다(2026-12-17부터). 이 프로젝트는 `finance_db`에 데이터와 후보(`tb_strategy_picks`)를 쓰고, kis-trading-agent가 그걸 읽어 사고판다. `kis_api`의 주문 API는 설정과 상관없이 막혀 있다.

## 구성

```
.
├── kis_api/           KIS Open API 클라이언트 (국내 157 · 해외 46 · 실시간 33개, 생성 코드)
├── batch_scripts/     데이터 수집 배치 (run_batch.py)
├── trading_scripts/   백테스트, 전략 (주문 코드 없음)
├── signal_engine/     종목 점수 모델 (개발 중)
├── ml_trading/        초기 LightGBM 실험 (signal_engine으로 대체 중)
├── web/               FastAPI 관리 화면
├── db_utils/          DB 연결, 샤딩, 마이그레이션
├── common_utils/      로깅, Slack 알림, KIS 응답 파싱
├── redis_utils/ kafka_utils/ stocks_info/ research/
├── tests/
└── docs/
```

## 설치

Python 3.13, [uv](https://docs.astral.sh/uv/) 필요.

```bash
uv sync
cp .env.example .env   # KIS 키, DB, Redis, Kafka, Slack 값 채우기
```

DB 스키마 변경은 `db_utils/migrations/`에 있다.

종목 마스터(`*.mst`, `*.zip`, `*.xlsx`)와 학습 산출물(`*.pkl`, `*.parquet`)은 저장소에 넣지 않는다. 마스터는 `--steps download`(해외선물·옵션은 `futures_master`, `options_master`, 미국은 `us_master`)가 내려받고, 모델은 학습 스크립트가 다시 만든다.

## 사용

**배치**: 단계를 골라 실행한다. 전체 단계는 `run_batch.py`의 `ALL_STEPS`, cron 일정은 `setup_cron.sh` 참고.

```bash
uv run python batch_scripts/run_batch.py                  # download → daily → technical
uv run python batch_scripts/run_batch.py --steps minute --codes 005930
```

**종가 베팅 후보**: 평일 14:45 cron이 `picks` 단계를 돌려 전략별로 오늘 살 종목을 `tb_strategy_picks`에 넣는다. 전략 설정은 DB `tb_strategy_configs`에서 읽는다. 매수(15:10), 다음 날 목표가·손절가 매도, 15:20 청산은 trading-agent의 전략 실행기가 한다.

```bash
uv run python batch_scripts/run_batch.py --steps picks --strategy custom_ma_cloud_volume
uv run python batch_scripts/strategy_picks.py --strategy closing_price --dry-run   # 저장 없이 확인
```

후보는 **직전 영업일 지표**로 고른다. 14:45에는 오늘 일봉(16:10)과 지표(17:30)가 아직 없기 때문이다. 백테스트는 "그날 지표 → 그날 종가 매수"라 하루가 어긋난다. 실전 성과와 비교하려면 백테스트도 같은 기준으로 다시 돌려야 한다. 직전 영업일 지표가 없으면 더 오래된 지표로 고르지 않고 실패로 끝난다. 휴장일 목록은 `common_utils/krx_calendar.py`에 있으니 해마다 갱신한다(trading-agent `agent/core/risk.py`와 같은 목록이다).

**kis_api**: 기본이 모의투자이고, 주문(POST) API는 항상 막혀 있다. 토큰은 `KISClient` 캐시를 같이 쓴다(KIS는 앱키당 토큰이 하나). 생성 코드라 고칠 땐 `_generate.py`를 다시 돌린다.

```python
from kis_api import KISOpenAPI
api = KISOpenAPI(env="paper")
api.domestic.inquire_price("J", "005930")
```

**시그널 엔진**: 설계는 [docs/signal_engine_design.md](docs/signal_engine_design.md).

## 웹

```bash
uv run python run_web.py                                  # 로컬, http://localhost:8000
docker compose -f docker-compose.web.yml up -d --build    # 서버, 포트 18081
```

모니터링, 백테스트, 전략 빌더, 차트, 스크리너, 매매 이력, 배치 실행 화면이 있다. 모니터링 화면은 오늘 후보와 trading-agent가 기록한 포지션·이력을 보여 주기만 하고, 매매를 켜고 끄지 않는다. KIS 콘솔(`/api/kis/call`)도 주문 API는 거부한다.

서버 컨테이너는 소스와 KIS 토큰 캐시(`~/KIS`)를 볼륨으로 붙여 쓴다. 배포는 rsync 후 재시작. 볼륨을 바꾸기 전에 `docker-compose.web.yml` 주석을 읽을 것.

## 테스트

```bash
uv run pytest
```

Windows에서는 Linux 전용 `fcntl`을 쓰는 KIS 배치 테스트 일부가 실패한다.
