"""KIS 실시간(WebSocket) 시세 — 국내주식·해외주식 33종.

**이 파일은 생성됐다. 직접 고치지 말 것** — `python korea/kis_api/_generate.py`.

REST 와 달리 구독/해지 프레임을 웹소켓으로 보낸다. 프레임 모양은 공통이고,
다른 것은 `tr_id` 와 `tr_key`(보통 종목코드) 뿐이다.
"""

from __future__ import annotations

REALTIME: dict[str, dict] = {
    'asking_price_krx': {
        'name': '국내주식 실시간호가 (KRX)',
        'tr_id': 'H0STASP0',
        'group': '[국내주식] 실시간시세',
        'sample': 'korea/examples_llm/domestic_stock/asking_price_krx',
    },
    'asking_price_nxt': {
        'name': '국내주식 실시간호가 (NXT)',
        'tr_id': 'H0NXASP0',
        'group': '[국내주식] 실시간시세',
        'sample': 'korea/examples_llm/domestic_stock/asking_price_nxt',
    },
    'asking_price_total': {
        'name': '국내주식 실시간호가 (통합)',
        'tr_id': 'H0UNASP0',
        'group': '[국내주식] 실시간시세',
        'sample': 'korea/examples_llm/domestic_stock/asking_price_total',
    },
    'ccnl_krx': {
        'name': '국내주식 실시간체결가(KRX)',
        'tr_id': 'H0STCNT0',
        'group': '[국내주식] 실시간시세',
        'sample': 'korea/examples_llm/domestic_stock/ccnl_krx',
    },
    'domestic_stock_ccnl_notice': {
        'name': '국내주식 주식체결통보',
        'tr_id': 'H0STCNI0',
        'group': '[국내주식] 실시간시세',
        'sample': 'korea/examples_llm/domestic_stock/ccnl_notice',
    },
    'ccnl_nxt': {
        'name': '국내주식 실시간체결가 (NXT)',
        'tr_id': 'H0NXCNT0',
        'group': '[국내주식] 실시간시세',
        'sample': 'korea/examples_llm/domestic_stock/ccnl_nxt',
    },
    'ccnl_total': {
        'name': '국내주식 실시간체결가 (통합)',
        'tr_id': 'H0UNCNT0',
        'group': '[국내주식] 실시간시세',
        'sample': 'korea/examples_llm/domestic_stock/ccnl_total',
    },
    'elw_asking_price': {
        'name': 'ELW 실시간호가',
        'tr_id': 'H0EWASP0',
        'group': '[국내주식] 실시간시세',
        'sample': 'korea/examples_llm/elw/elw_asking_price',
    },
    'elw_ccnl': {
        'name': 'ELW 실시간체결가',
        'tr_id': 'H0EWCNT0',
        'group': '[국내주식] 실시간시세',
        'sample': 'korea/examples_llm/elw/elw_ccnl',
    },
    'elw_exp_ccnl': {
        'name': 'ELW 실시간예상체결',
        'tr_id': 'H0EWANC0',
        'group': '[국내주식] 실시간시세',
        'sample': 'korea/examples_llm/elw/elw_exp_ccnl',
    },
    'etf_nav_trend': {
        'name': '국내ETF NAV추이',
        'tr_id': 'H0STNAV0',
        'group': '[국내주식] 실시간시세',
        'sample': 'korea/examples_llm/etfetn/etf_nav_trend',
    },
    'exp_ccnl_krx': {
        'name': '국내주식 실시간예상체결 (KRX)',
        'tr_id': 'H0STANC0',
        'group': '[국내주식] 실시간시세',
        'sample': 'korea/examples_llm/domestic_stock/exp_ccnl_krx',
    },
    'exp_ccnl_nxt': {
        'name': '국내주식 실시간예상체결 (NXT)',
        'tr_id': 'H0NXANC0',
        'group': '[국내주식] 실시간시세',
        'sample': 'korea/examples_llm/domestic_stock/exp_ccnl_nxt',
    },
    'exp_ccnl_total': {
        'name': '국내주식 실시간예상체결(통합)',
        'tr_id': 'H0UNANC0',
        'group': '[국내주식] 실시간시세',
        'sample': 'korea/examples_llm/domestic_stock/exp_ccnl_total',
    },
    'index_ccnl': {
        'name': '국내지수 실시간체결',
        'tr_id': 'H0UPCNT0',
        'group': '[국내주식] 실시간시세',
        'sample': 'korea/examples_llm/domestic_stock/index_ccnl',
    },
    'index_exp_ccnl': {
        'name': '국내지수 실시간예상체결',
        'tr_id': 'H0UPANC0',
        'group': '[국내주식] 실시간시세',
        'sample': 'korea/examples_llm/domestic_stock/index_exp_ccnl',
    },
    'index_program_trade': {
        'name': '국내지수 실시간프로그램매매',
        'tr_id': 'H0UPPGM0',
        'group': '[국내주식] 실시간시세',
        'sample': 'korea/examples_llm/domestic_stock/index_program_trade',
    },
    'market_status_krx': {
        'name': '국내주식 장운영정보 (KRX)',
        'tr_id': 'H0STMKO0',
        'group': '[국내주식] 실시간시세',
        'sample': 'korea/examples_llm/domestic_stock/market_status_krx',
    },
    'market_status_nxt': {
        'name': '국내주식 장운영정보(NXT)',
        'tr_id': 'H0NXMKO0',
        'group': '[국내주식] 실시간시세',
        'sample': 'korea/examples_llm/domestic_stock/market_status_nxt',
    },
    'market_status_total': {
        'name': '국내주식 장운영정보(통합)',
        'tr_id': 'H0UNMKO0',
        'group': '[국내주식] 실시간시세',
        'sample': 'korea/examples_llm/domestic_stock/market_status_total',
    },
    'member_krx': {
        'name': '국내주식 실시간회원사 (KRX)',
        'tr_id': 'H0STMBC0',
        'group': '[국내주식] 실시간시세',
        'sample': 'korea/examples_llm/domestic_stock/member_krx',
    },
    'member_nxt': {
        'name': '국내주식 실시간회원사 (NXT)',
        'tr_id': 'H0NXMBC0',
        'group': '[국내주식] 실시간시세',
        'sample': 'korea/examples_llm/domestic_stock/member_nxt',
    },
    'member_total': {
        'name': '국내주식 실시간회원사 (통합)',
        'tr_id': 'H0UNMBC0',
        'group': '[국내주식] 실시간시세',
        'sample': 'korea/examples_llm/domestic_stock/member_total',
    },
    'overtime_asking_price_krx': {
        'name': '국내주식 시간외 실시간호가 (KRX)',
        'tr_id': 'H0STOAA0',
        'group': '[국내주식] 실시간시세',
        'sample': 'korea/examples_llm/domestic_stock/overtime_asking_price_krx',
    },
    'overtime_ccnl_krx': {
        'name': '국내주식 시간외 실시간체결가 (KRX)',
        'tr_id': 'H0STOUP0',
        'group': '[국내주식] 실시간시세',
        'sample': 'korea/examples_llm/domestic_stock/overtime_ccnl_krx',
    },
    'overtime_exp_ccnl_krx': {
        'name': '국내주식 시간외 실시간예상체결 (KRX)',
        'tr_id': 'H0STOAC0',
        'group': '[국내주식] 실시간시세',
        'sample': 'korea/examples_llm/domestic_stock/overtime_exp_ccnl_krx',
    },
    'program_trade_krx': {
        'name': '국내주식 실시간프로그램매매 (KRX)',
        'tr_id': 'H0STPGM0',
        'group': '[국내주식] 실시간시세',
        'sample': 'korea/examples_llm/domestic_stock/program_trade_krx',
    },
    'program_trade_nxt': {
        'name': '국내주식 실시간프로그램매매 (NXT)',
        'tr_id': 'H0NXPGM0',
        'group': '[국내주식] 실시간시세',
        'sample': 'korea/examples_llm/domestic_stock/program_trade_nxt',
    },
    'program_trade_total': {
        'name': '국내주식 실시간프로그램매매 (통합)',
        'tr_id': 'H0UNPGM0',
        'group': '[국내주식] 실시간시세',
        'sample': 'korea/examples_llm/domestic_stock/program_trade_total',
    },
    'asking_price': {
        'name': '해외주식 실시간호가',
        'tr_id': 'HDFSASP0',
        'group': '[해외주식] 실시간시세',
        'sample': 'korea/examples_llm/overseas_stock/asking_price',
    },
    'overseas_stock_ccnl_notice': {
        'name': '해외주식 실시간체결통보',
        'tr_id': 'H0GSCNI0',
        'group': '[해외주식] 실시간시세',
        'sample': 'korea/examples_llm/overseas_stock/ccnl_notice',
    },
    'delayed_asking_price_asia': {
        'name': '해외주식 지연호가(아시아)',
        'tr_id': 'HDFSASP1',
        'group': '[해외주식] 실시간시세',
        'sample': 'korea/examples_llm/overseas_stock/delayed_asking_price_asia',
    },
    'delayed_ccnl': {
        'name': '해외주식 실시간지연체결가',
        'tr_id': 'HDFSCNT0',
        'group': '[해외주식] 실시간시세',
        'sample': 'korea/examples_llm/overseas_stock/delayed_ccnl',
    },
}


def subscribe_frame(api: str, tr_key: str, approval_key: str,
                    subscribe: bool = True) -> dict:
    """구독(또는 해지) 프레임을 만든다. 실제 전송은 호출자가 한다.

    전송은 일부러 하지 않는다 — 이 저장소의 웹소켓 연결 관리(재접속·
    구독 한도·복호화)는 서비스마다 다르고, 프레임 조립만 공유하면 충분하다.
    """
    spec = REALTIME.get(api)
    if spec is None:
        raise KeyError('알 수 없는 실시간 API: %s' % api)
    if not tr_key:
        raise ValueError('tr_key(종목코드)는 비울 수 없다')
    return {
        'header': {
            'approval_key': approval_key,
            'custtype': 'P',
            'tr_type': '1' if subscribe else '2',
            'content-type': 'utf-8',
        },
        'body': {'input': {'tr_id': spec['tr_id'], 'tr_key': tr_key}},
    }
