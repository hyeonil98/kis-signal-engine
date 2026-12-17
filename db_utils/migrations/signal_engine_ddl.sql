-- Signal engine (phase 2) tables. NOT applied yet: waiting on the user's decisions
-- (docs/signal_engine_design.md "결정 필요"). Apply with:
--   docker exec -i mysql sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot finance_db' < this file

CREATE TABLE IF NOT EXISTS tb_signal_model_registry (
    model_id            VARCHAR(64)  NOT NULL,
    market              VARCHAR(8)   NOT NULL,          -- KR / US
    tier                CHAR(1)      NOT NULL,          -- A price-only, B +KIS
    horizon             TINYINT      NOT NULL,
    feature_set_version VARCHAR(32)  NOT NULL,
    feature_hash        CHAR(64)     NOT NULL,
    train_start         DATE         NOT NULL,
    train_end           DATE         NOT NULL,
    params              JSON         NOT NULL,
    wf_metrics          JSON         NULL,
    artifact_path       VARCHAR(255) NOT NULL,
    artifact_sha256     CHAR(64)     NOT NULL,
    code_hash           CHAR(40)     NULL,
    status              ENUM('candidate','active','retired') NOT NULL DEFAULT 'candidate',
    created_at          DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (model_id),
    KEY idx_market_status (market, status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS tb_signal_runs (
    run_id       BIGINT AUTO_INCREMENT,
    signal_date  DATE        NOT NULL,
    market       VARCHAR(8)  NOT NULL,
    model_id     VARCHAR(64) NOT NULL,
    status       ENUM('OK','DEGRADED','FAIL') NOT NULL,
    n_universe   INT         NOT NULL,
    n_candidates INT         NOT NULL,
    data_checks  JSON        NULL,
    started_at   DATETIME    NOT NULL,
    finished_at  DATETIME    NULL,
    PRIMARY KEY (run_id),
    UNIQUE KEY uk_date_market_model (signal_date, market, model_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS tb_signal_scores (
    signal_date  DATE        NOT NULL,
    market       VARCHAR(8)  NOT NULL,
    short_code   VARCHAR(12) NOT NULL,
    model_id     VARCHAR(64) NOT NULL,
    score        FLOAT       NOT NULL,
    score_rank   INT         NOT NULL,
    score_pct    FLOAT       NOT NULL,
    shadow_score FLOAT       NULL,
    PRIMARY KEY (signal_date, market, short_code, model_id),
    KEY idx_code_date (short_code, signal_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS tb_signal_candidates (
    signal_date  DATE        NOT NULL,
    market       VARCHAR(8)  NOT NULL,
    short_code   VARCHAR(12) NOT NULL,
    model_id     VARCHAR(64) NOT NULL,
    score_rank   INT         NOT NULL,
    score        FLOAT       NOT NULL,
    action       ENUM('BUY','HOLD') NOT NULL,       -- new name vs kept inside the band
    exec_date    DATE        NULL,
    horizon      TINYINT     NOT NULL,
    features     JSON        NULL,
    data_asof    JSON        NULL,
    top_contrib  JSON        NULL,
    flags        JSON        NULL,
    PRIMARY KEY (signal_date, market, short_code, model_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS tb_signal_eval_daily (
    signal_date  DATE        NOT NULL,
    market       VARCHAR(8)  NOT NULL,
    model_id     VARCHAR(64) NOT NULL,
    rank_ic      FLOAT       NULL,
    book_gross   FLOAT       NULL,
    book_net     FLOAT       NULL,
    universe_ret FLOAT       NULL,
    turnover     FLOAT       NULL,
    evaluated_at DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (signal_date, market, model_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
