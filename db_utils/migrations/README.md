# finance_db 조회 성능 개선 — 실행 순서

2026-09-12 실측 결과에 따른 단계별 적용안. **위에서 아래로, 한 단계씩** 진행한다.
각 단계마다 되돌리는 법을 함께 적어 뒀다.

## 대상 서버

| 항목 | 값 |
|---|---|
| 호스트 | `.env` 의 `DB_HOST:DB_PORT` |
| 컨테이너 | `mysql` (`mysql:latest`, 9.5.0), compose 없이 `docker run`, **설정 파일 마운트 없음** |
| 데이터 | named volume → `/var/lib/mysql` |
| 서버 | RAM 12.4GB, 컨테이너 50여 개 동거, 스왑 4GB 중 1.7GB 사용 중 |
| 디스크 | 468GB 중 276GB 여유 |

## 왜 이 순서인가

가장 느린 쿼리(하루치 전 종목 분봉 집계, 7.29초)를 쪼개 보면 인덱스로 180만 행을
**찾는** 데 1.53초, 찾은 행을 **가지러 가는** 데 5.76초다. 파티셔닝은 뒤쪽 5.76초를
건드리지 않는다. 그래서 버퍼풀과 인덱스가 먼저다.

| 단계 | 파일 | 효과 | 위험 | 중단 |
|---|---|---|---|---|
| 1 | `01_server_config.sql` | 버퍼풀 128MB → 2GB | 낮음 | 없음 |
| 2 | `02_drop_dead_indexes.sql` | 인덱스 수 GB 회수, 적재 속도 향상 | 낮음 | 없음 |
| 3 | (재측정) | 4단계가 필요한지 판단 | — | 없음 |
| 4 | `rebuild_minute_candles.py` | PK 재설계 + 월별 파티션 | 중간 | 배치 중단 필요 |
| 5 | `04_partition_maintenance.sql` | 파티션 자동 생성·삭제 | 낮음 | 없음 |

## 1단계 — 서버 설정

앱 DB 계정 에는 `SUPER` 가 없어 **root** 로 해야 한다. 컨테이너에 설정 파일
마운트가 없으므로 `SET PERSIST` 를 쓴다 — 값이 데이터 볼륨의 `mysqld-auto.cnf` 에
저장되어 컨테이너를 다시 띄워도 유지된다.

```powershell
cd korea
$env:MYSQL_ROOT_PASSWORD = '...'
.venv\Scripts\python.exe db_utils\migrations\apply.py config --dry-run   # 무엇을 바꿀지만
.venv\Scripts\python.exe db_utils\migrations\apply.py config             # 적용
```

적용 뒤 서버 메모리를 확인한다. 가용이 2GB 정도 줄고 **스왑이 더 늘지 않아야** 한다:

```bash
ssh <db-server> 'free -m; docker stats mysql --no-stream'
```

늘었다면 즉시 되돌릴 수 있다 (동적 변수다):
`SET PERSIST innodb_buffer_pool_size = 134217728;`

`01_server_config.sql` 은 같은 내용을 SQL 로 적어 둔 것이다. 서버에서 직접 돌리려면:

```bash
ssh <db-server>
RP=$(docker inspect mysql --format '{{range .Config.Env}}{{println .}}{{end}}' \
     | grep '^MYSQL_ROOT_PASSWORD=' | cut -d= -f2-)
docker exec -i -e MYSQL_PWD="$RP" mysql mysql -uroot < 01_server_config.sql
```

## 2단계 — 읽기 0회 인덱스 제거

앱 DB 계정 권한으로 된다. 온라인 DDL 이라 중단이 없다.

```powershell
cd korea
.venv\Scripts\python.exe db_utils\migrations\apply.py indexes --dry-run
.venv\Scripts\python.exe db_utils\migrations\apply.py indexes
```

`tb_minute_candles` 는 **건드리지 않는다.** 처음엔 `idx_code_date` 가 중복이라 지우려
했는데, 실사용을 보니 1억 4,110만 회 읽히고 있었다 — 옵티마이저가 `uk_code_date_hour`
(6.5GB)보다 좁은 이 인덱스(3.3GB)를 일부러 고르고 있다. 이 테이블의 인덱스 정리는
4단계 재구축에서 일어난다(그때 `uk_code_date_hour` 6.5GB 가 통째로 사라진다).

## 3단계 — 재측정

```bash
cd korea && .venv/Scripts/python.exe db_utils/migrations/benchmark.py
```

1·2단계 후 A 쿼리가 1초 안쪽으로 떨어지면 4단계는 **조회 속도가 아니라 보관 정책**을
위해 하는 일이 된다 (`DROP PARTITION` 한 줄 vs 3,600만 행 `DELETE`). 그래도 할 값어치는
있지만, 급하지 않다.

## 4단계 — 분봉 테이블 재구축

```bash
cd korea
.venv/Scripts/python.exe db_utils/migrations/rebuild_minute_candles.py --dry-run   # 계획만 출력
.venv/Scripts/python.exe db_utils/migrations/rebuild_minute_candles.py             # 실제 이관
.venv/Scripts/python.exe db_utils/migrations/rebuild_minute_candles.py --swap      # 검증 후 교체
```

**전제:** 장 마감 후에. 분봉 수집 배치를 멈추고. 디스크 22GB 이상 여유
(현재 276GB 여유라 충분). 원본은 `tb_minute_candles_old` 로 남으므로 며칠 지켜본 뒤 지운다.

## 추가(03 파일) — daily_stock_prices 날짜 인덱스 (2026-12-11 적용 완료)

코드 전수 조사(72개 쿼리)에서 남은 인덱스 공백은 하나였다: `daily_stock_prices` 를
**날짜만으로** 거르는 쿼리(백테스트 후보의 파생 테이블, 거래일 목록, `MAX(날짜)`, 스크리너,
데이터 현황). 근거와 되돌리기는 `03_add_date_index.sql` 머리말에 있다.

```bash
.venv/bin/python db_utils/migrations/apply.py add-indexes --dry-run
.venv/bin/python db_utils/migrations/apply.py add-indexes   # 이미 있으면 건너뜀
```

`apply.py` 는 파일 전체를 먼저 검증한다(`index_ddl.py`, 테스트 `tests/test_index_ddl.py`).
허용 문법은 `ALTER TABLE t ADD INDEX i (cols), ALGORITHM=INPLACE, LOCK=NONE` 한 가지뿐이고,
주석·문자열·추가 절은 거부한다. DDL 세션의 `lock_wait_timeout` 은 10초 — 긴 백테스트가
메타데이터 락을 잡고 있으면 기다리지 않고 실패하니 그때 다시 돌리면 된다.

측정 (격리 복제 DB, 같은 부하에서 전후 비교 / 운영 적용 후 재확인):

| 쿼리 | 전 | 후 (복제) | 후 (운영) |
|---|---|---|---|
| 하루치 거래대금 순위 (백테스트 거래일마다) | 8,643ms | 8.1ms | 10.5ms |
| 1년 거래일 목록 `SELECT_TRADING_DATES` | 2,381ms | 0.6ms | 1.3ms |
| `MAX(stck_bsop_date)` | 1,139ms | ≈0 | ≈0 |
| 9개월 전 종목 로드 | 2,615ms | 1,700ms | — |
| 종목별 조회 (대조군) | 9.6ms | 8.5ms | — |

빌드 54초(온라인), 인덱스 140MB. 300거래일 백테스트에서 후보 조회만 약 43분 → 약 3초.

### 남은 비인덱스 병목 (코드 수정 필요)

- `run_batch._snapshot` 이 단계마다 앞뒤로 `COUNT(*)` 전체 스캔 — 분봉 표는 1회 411초.
- `SELECT_US_SUMMARY` / `SELECT_US_COLLECTION_GAPS` 가 요청마다 미국 일봉 전체 집계.
- 재기동 후 1.5일간 읽기 0회 인덱스 9개(약 1.9GB) — 주간 배치를 거친 뒤 다시 재서 판단.
