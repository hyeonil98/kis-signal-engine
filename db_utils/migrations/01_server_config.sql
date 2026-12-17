-- ============================================================================
-- 1단계: MySQL 서버 설정  (2026-09-12)
--
-- 서버에서 root 로 실행할 것. 앱 DB 계정에는 SUPER 가 없다.
--   ssh <db-server>
--   RP=$(docker inspect mysql --format '{{range .Config.Env}}{{println .}}{{end}} \
--        | grep '^MYSQL_ROOT_PASSWORD=' | cut -d= -f2-)
--   docker exec -i -e MYSQL_PWD="$RP" mysql mysql -uroot < 01_server_config.sql
--
-- SET PERSIST 를 쓰는 이유: 이 컨테이너는 compose 없이 `docker run mysqld` 로 떠 있고
-- 설정 파일 마운트가 없다. SET GLOBAL 은 컨테이너를 다시 띄우면 사라지지만,
-- SET PERSIST 는 데이터 볼륨의 /var/lib/mysql/mysqld-auto.cnf 에 기록되어 살아남는다.
-- ============================================================================

-- ── 변경 전 확인 ────────────────────────────────────────────────────────────
SELECT variable_name, variable_value
FROM   performance_schema.global_variables
WHERE  variable_name IN ('innodb_buffer_pool_size','innodb_buffer_pool_instances',
                         'innodb_buffer_pool_chunk_size','tmp_table_size',
                         'max_heap_table_size','innodb_redo_log_capacity');

-- ── 버퍼풀 128MB → 2GB ──────────────────────────────────────────────────────
--
-- 왜 2GB 인가 (8GB 가 아니라):
--   서버 RAM 12.4GB 중 6.1GB 이미 사용, 스왑 4GB 중 1.7GB 사용 중이고
--   컨테이너가 50여 개 동거한다. 8GB 를 잡으면 다른 서비스가 OOM 으로 죽는다.
--   2GB 여도 현재 대비 16배이고, 하루치 분봉(약 126MB)이 열흘치 상주한다.
--
-- innodb_flush_method 가 O_DIRECT 라 OS 페이지 캐시는 InnoDB 데이터를 캐시하지
-- 않는다. 즉 free 에 보이는 3.8GB buffers/cache 는 MySQL 에 아무 도움이 안 되고 있다.
-- 그 메모리를 버퍼풀로 옮기는 것이므로 실질 손해가 아니다.
--
-- 온라인 리사이즈다. 청크(128MB) 단위로 늘어나며 서비스 중단이 없다.
-- 되돌리려면: SET PERSIST innodb_buffer_pool_size = 134217728;
SET PERSIST innodb_buffer_pool_size = 2147483648;   -- 2 GiB

-- 버퍼풀이 1GB 를 넘으면 인스턴스를 나누는 편이 낫다 (뮤텍스 경합 감소).
-- 읽기 전용 변수라 PERSIST_ONLY — 다음 컨테이너 재기동 때 적용된다.
-- 주의: 적용 후 pool_size 는 chunk_size(128MB) × instances(8) = 1GB 의 배수여야 한다.
--       2GB 는 배수이므로 문제 없다.
SET PERSIST_ONLY innodb_buffer_pool_instances = 8;

-- ── GROUP BY 임시 테이블 ────────────────────────────────────────────────────
--
-- 가장 느린 A 쿼리는 4,602 종목을 GROUP BY 한다. 지금 16MB(기본값)라 디스크
-- 임시 테이블로 떨어진다. 연결당 상한이므로 메모리 여유를 고려해 128MB 로만 올린다.
-- 되돌리려면: SET PERSIST tmp_table_size = 16777216;  (max_heap_table_size 도 같이)
SET PERSIST tmp_table_size      = 134217728;   -- 128 MiB
SET PERSIST max_heap_table_size = 134217728;   -- 128 MiB

-- ── redo 로그 ───────────────────────────────────────────────────────────────
--
-- 기본값 100MB. 분봉 UPSERT 와 4단계의 대량 이관에서 체크포인트가 병목이 된다.
-- 디스크를 쓰는 설정이라 RAM 압박과 무관하다 (디스크 276GB 여유).
-- MySQL 8.0.30+ 동적 변수. 되돌리려면: SET PERSIST innodb_redo_log_capacity = 104857600;
SET PERSIST innodb_redo_log_capacity = 1073741824;   -- 1 GiB

-- ── 손대지 않는 것 ──────────────────────────────────────────────────────────
-- sort_buffer_size / join_buffer_size 는 기본값 256KB 그대로 둔다.
-- 연결마다 잡히는 버퍼라 올리면 메모리만 먹고 대개 느려진다 — 흔한 실수다.

-- ── 변경 후 확인 ────────────────────────────────────────────────────────────
SELECT variable_name, variable_value
FROM   performance_schema.global_variables
WHERE  variable_name IN ('innodb_buffer_pool_size','innodb_buffer_pool_instances',
                         'tmp_table_size','max_heap_table_size','innodb_redo_log_capacity');

-- 리사이즈가 끝났는지 (Completed resizing buffer pool 이 떠야 한다)
SELECT variable_value AS resize_status
FROM   performance_schema.global_status
WHERE  variable_name = 'Innodb_buffer_pool_resize_status';

-- 적용 후 서버에서 확인할 것:
--   free -m          가용 메모리가 2GB 정도 줄었는지, 스왑이 더 늘지 않았는지
--   docker stats mysql --no-stream
