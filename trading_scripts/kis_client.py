"""
한국투자증권 KIS REST API 클라이언트

- ~/KIS/config/kis_devlp.yaml 설정 파일 기반
- 접근 토큰 자동 발급 / 캐시 (당일 재사용)
- 현재가 조회, 잔고 조회 (조회 전용)
- 주문 함수는 없다. 같은 계좌에 주문을 내는 곳은 trading-agent 하나다 (2026-12-17).
"""
import json
import logging
import os
import sys
import time
import requests
import yaml
from datetime import datetime
from pathlib import Path
from typing import Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common_utils.log_config import set_logging


class KISClient:
    """한국투자증권 REST API 클라이언트"""

    BASE_URL_REAL  = "https://openapi.koreainvestment.com:9443"
    BASE_URL_PAPER = "https://openapivts.koreainvestment.com:29443"

    def __init__(self, env: str = "real"):
        """
        Args:
            env: "real" (실전투자) | "paper" (모의투자)
        """
        self.env = env
        self.logger = set_logging(log_type='kis_client', enable_console=True)
        self._cfg = self._load_config()
        self._token: Optional[str] = None
        self._base_url = self.BASE_URL_REAL if env == "real" else self.BASE_URL_PAPER
        self._token_dir = Path.home() / "KIS" / "config" / f"KIS{datetime.today().strftime('%Y%m%d')}"
        self._token_dir.mkdir(parents=True, exist_ok=True)

    # ── 설정 ──

    def _load_config(self) -> dict:
        # 0순위: 환경변수 직접 읽기 (.env / Docker 환경)
        # APP_KEY + SECRET_KEY 가 있으면 YAML 없이도 동작
        app_key    = os.getenv("APP_KEY")
        secret_key = os.getenv("SECRET_KEY")
        if app_key and secret_key:
            acct_raw   = os.getenv("ACCOUNT_NUMBER", "")
            acct_no    = acct_raw.split("-")[0] if acct_raw else ""
            acct_prod  = acct_raw.split("-")[1] if "-" in acct_raw else "01"
            # 모의투자 계좌: TEST_ACCOUNT_NUMBER 없거나 비어있으면 실계좌 번호 사용
            paper_acct = os.getenv("TEST_ACCOUNT_NUMBER") or acct_no
            cfg = {
                "my_app":         app_key,
                "my_sec":         secret_key,
                "paper_app":      os.getenv("TEST_APP_KEY", ""),
                "paper_sec":      os.getenv("TEST_SECRET_KEY", ""),
                "my_acct_stock":  acct_no,
                "my_paper_stock": paper_acct,
                "my_prod":        acct_prod,
                "my_htsid":       os.getenv("LOGIN_ID", ""),
            }
            self.logger.info("[KIS] 환경변수에서 설정 로드")
            return cfg

        # 1순위: 환경변수 KIS_CONFIG_PATH
        candidates = [
            Path(os.environ["KIS_CONFIG_PATH"]) if "KIS_CONFIG_PATH" in os.environ else None,
            # 2순위: 기본 홈 경로
            Path.home() / "KIS" / "config" / "kis_devlp.yaml",
            # 3순위: 프로젝트 루트
            Path(__file__).parent.parent / "kis_devlp.yaml",
        ]
        for config_path in candidates:
            if config_path and config_path.exists():
                self.logger.info(f"[KIS] 설정 파일 로드: {config_path}")
                with open(config_path, encoding="utf-8") as f:
                    return yaml.safe_load(f)
        raise FileNotFoundError(
            f"KIS 설정 파일을 찾을 수 없습니다. "
            f"KIS_CONFIG_PATH 환경변수를 설정하거나 "
            f"{Path.home() / 'KIS' / 'config' / 'kis_devlp.yaml'} 에 파일을 두세요."
        )

    @property
    def _app_key(self) -> str:
        return self._cfg["my_app"] if self.env == "real" else self._cfg["paper_app"]

    @property
    def _app_secret(self) -> str:
        return self._cfg["my_sec"] if self.env == "real" else self._cfg["paper_sec"]

    @property
    def account_no(self) -> str:
        return self._cfg["my_acct_stock"] if self.env == "real" else self._cfg["my_paper_stock"]

    @property
    def account_prod(self) -> str:
        return self._cfg.get("my_prod", "01")

    # ── 토큰 ──

    def _token_cache_path(self) -> Path:
        return self._token_dir / f"token_{self.env}.yaml"

    def _load_cached_token(self) -> Optional[str]:
        path = self._token_cache_path()
        if not path.exists():
            return None
        try:
            with open(path, encoding="utf-8") as f:
                data = yaml.safe_load(f)
            exp = data.get("valid-date")
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            if exp and datetime.strftime(exp, "%Y-%m-%d %H:%M:%S") > now:
                return data.get("token")
        except Exception:
            pass
        return None

    def _save_token(self, token: str, expires: str):
        valid_date = datetime.strptime(expires, "%Y-%m-%d %H:%M:%S")
        path = self._token_cache_path()
        # 임시 파일에 쓰고 바꿔치기한다. trading-agent 도 같은 파일을 읽는데, 쓰는 도중에
        # 읽으면 빈 토큰을 받아 새로 발급하고, 그러면 이쪽 토큰이 무효가 된다.
        tmp = path.with_suffix(f".{os.getpid()}.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(f"token: {token}\n")
            f.write(f"valid-date: {valid_date}\n")
        os.replace(tmp, path)

    def authenticate(self) -> str:
        """접근 토큰 발급 (당일 캐시 우선)"""
        cached = self._load_cached_token()
        if cached:
            self._token = cached
            self.logger.info(f"[KIS] 캐시 토큰 사용 ({self.env})")
            return cached

        url = f"{self._base_url}/oauth2/tokenP"
        payload = {
            "grant_type": "client_credentials",
            "appkey": self._app_key,
            "appsecret": self._app_secret,
        }
        headers = {
            "Content-Type": "application/json",
            "Accept": "text/plain",
            "charset": "UTF-8",
        }
        res = requests.post(url, data=json.dumps(payload), headers=headers, timeout=10)
        res.raise_for_status()
        data = res.json()
        token = data["access_token"]
        expires = data["access_token_token_expired"]
        self._save_token(token, expires)
        self._token = token
        self.logger.info(f"[KIS] 신규 토큰 발급 완료 ({self.env})")
        return token

    # ── 공통 HTTP ──

    def _headers(self, tr_id: str) -> dict:
        if not self._token:
            self.authenticate()
        # 모의투자 tr_id 변환 (T→V, J→V, C→V)
        effective_tr_id = tr_id
        if self.env == "paper" and tr_id[0] in ("T", "J", "C"):
            effective_tr_id = "V" + tr_id[1:]
        return {
            "Content-Type": "application/json",
            "Accept": "text/plain",
            "charset": "UTF-8",
            "User-Agent": self._cfg.get("my_agent", "Mozilla/5.0"),
            "authorization": f"Bearer {self._token}",
            "appkey": self._app_key,
            "appsecret": self._app_secret,
            "tr_id": effective_tr_id,
            "custtype": "P",
            "tr_cont": "",
        }

    def _get(self, path: str, tr_id: str, params: dict) -> dict:
        url = f"{self._base_url}{path}"
        t0 = time.perf_counter()
        try:
            res = requests.get(url, headers=self._headers(tr_id), params=params, timeout=10)
            elapsed = (time.perf_counter() - t0) * 1000
            if res.status_code != 200:
                self.logger.error(
                    f"[KIS] GET {tr_id} {path}  status={res.status_code}  "
                    f"{elapsed:.0f}ms  body={res.text[:200]}"
                )
                return {}
            data = res.json()
            rt_cd = data.get("rt_cd", "?")
            msg   = data.get("msg1", "")
            self.logger.debug(
                f"[KIS] GET {tr_id} {path}  rt_cd={rt_cd}  {elapsed:.0f}ms  msg={msg}"
            )
            return data
        except Exception as e:
            self.logger.error(f"[KIS] GET {tr_id} {path}  오류: {e}", exc_info=True)
            return {}

    def get_current_price(self, stock_code: str) -> Optional[int]:
        """주식 현재가 조회"""
        data = self._get(
            "/uapi/domestic-stock/v1/quotations/inquire-price",
            "FHKST01010100",
            {"FID_COND_MRKT_DIV_CODE": "J", "FID_INPUT_ISCD": stock_code},
        )
        if data.get("rt_cd") == "0":
            return int(data["output"]["stck_prpr"])
        self.logger.warning(f"[KIS] 현재가 조회 실패: {stock_code} - {data.get('msg1', '')}")
        return None

    def get_price_info(self, stock_code: str) -> dict:
        """주식 현재가 상세 조회 (등락률, 거래량 포함)"""
        data = self._get(
            "/uapi/domestic-stock/v1/quotations/inquire-price",
            "FHKST01010100",
            {"FID_COND_MRKT_DIV_CODE": "J", "FID_INPUT_ISCD": stock_code},
        )
        if data.get("rt_cd") == "0":
            out = data["output"]
            return {
                "current_price": int(out.get("stck_prpr", 0)),
                "prev_close":    int(out.get("stck_sdpr", 0)),
                "change_rate":   float(out.get("prdy_ctrt", 0)),
                "volume":        int(out.get("acml_vol", 0)),
                "high":          int(out.get("stck_hgpr", 0)),
                "low":           int(out.get("stck_lwpr", 0)),
                "open":          int(out.get("stck_oprc", 0)),
            }
        return {}

    # ── 잔고 ──

    def get_balance(self) -> dict:
        """주식 잔고 조회 (보유 종목 + 예수금)"""
        tr_id = "TTTC8434R"
        data = self._get(
            "/uapi/domestic-stock/v1/trading/inquire-balance",
            tr_id,
            {
                "CANO": self.account_no,
                "ACNT_PRDT_CD": self.account_prod,
                "AFHR_FLPR_YN": "N",
                "OFL_YN": "",
                "INQR_DVSN": "02",
                "UNPR_DVSN": "01",
                "FUND_STTL_ICLD_YN": "N",
                "FNCG_AMT_AUTO_RDPT_YN": "N",
                "PRCS_DVSN": "01",
                "CTX_AREA_FK100": "",
                "CTX_AREA_NK100": "",
            },
        )
        if data.get("rt_cd") == "0":
            return {
                "holdings": data.get("output1", []),
                "summary":  data.get("output2", [{}])[0] if data.get("output2") else {},
            }
        return {"holdings": [], "summary": {}}
