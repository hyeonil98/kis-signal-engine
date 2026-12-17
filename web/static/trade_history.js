/* 매매내역 페이지 JS */

let currentTab = 'holdings';

// ── 날짜 초기화 ──
(function initDates() {
  const today = new Date().toISOString().slice(0, 10);
  const d90   = new Date(Date.now() - 90 * 86400000).toISOString().slice(0, 10);
  document.getElementById('filter-from').value = d90;
  document.getElementById('filter-to').value   = today;
})();

// ── 탭 전환 ──
/**
 * HTML 이스케이프. innerHTML 로 넣는 **서버에서 온 값**은 전부 이 함수를 거친다.
 *
 * 종목 상세 API 는 없는 코드를 물어도 입력을 그대로 반향한다
 * (`/api/stocks/<script>…` → `short_code` 에 그대로 담겨 온다).
 * 그 값을 이스케이프 없이 그리면 링크 한 번으로 스크립트가 실행된다.
 */
function esc(s) {
  return String(s ?? '')
    .replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

function switchTab(tab) {
  currentTab = tab;
  document.querySelectorAll('.th-tab').forEach(el => el.classList.remove('active'));
  document.getElementById('tab-' + tab).classList.add('active');

  const filterBar  = document.getElementById('filter-bar');
  const summaryRow = document.getElementById('summary-row');

  if (tab === 'list' || tab === 'stocks') {
    filterBar.style.display  = 'flex';
    summaryRow.style.display = 'grid';
  } else {
    filterBar.style.display  = 'none';
    summaryRow.style.display = 'none';
  }

  loadTab(tab);
}

function onFilterChange() {
  loadTab(currentTab);
}

// ── 탭별 로드 ──
function loadTab(tab) {
  switch (tab) {
    case 'holdings': loadHoldings();  break;
    case 'today':    loadToday();     break;
    case 'list':     loadList();      break;
    case 'stocks':   loadStocks();    break;
  }
}

// ── 공통 유틸 ──
function mode()     { return document.getElementById('filter-mode').value;   }
function fromDate() { return document.getElementById('filter-from').value;   }
function toDate()   { return document.getElementById('filter-to').value;     }
function status()   { return document.getElementById('filter-status').value; }

function setLoading() {
  document.getElementById('content-area').innerHTML =
    '<div class="loading-spin"><i class="bi bi-arrow-repeat spin"></i> 로딩 중...</div>';
}

function setTitle(title, count) {
  document.getElementById('section-title').textContent = title;
  document.getElementById('row-count').textContent = count != null ? `총 ${count}건` : '';
}

function pnlClass(v) {
  if (v > 0) return 'pnl-pos';
  if (v < 0) return 'pnl-neg';
  return 'pnl-zero';
}

function fmt(v, decimals = 0) {
  if (v == null) return '-';
  return Number(v).toLocaleString('ko-KR', { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
}

function fmtPct(v) {
  if (v == null) return '-';
  return (v >= 0 ? '+' : '') + Number(v).toFixed(2) + '%';
}

function modeTag(m) {
  if (m === 'LIVE')     return `<span class="tag-live">LIVE</span>`;
  if (m === 'DRY_RUN')  return `<span class="tag-dry">모의</span>`;
  return `<span class="tag-bt">BT</span>`;
}

// ── 보유 중 ──
async function loadHoldings() {
  setLoading();
  setTitle('보유 중 종목', null);
  try {
    const m = mode();
    const res = await fetch(`/api/trade-history/holdings?mode=${m}`);
    const data = await res.json();
    if (data.error) throw new Error(data.error);
    renderHoldings(data.holdings || []);
    setTitle('보유 중 종목', data.count);
  } catch (e) {
    document.getElementById('content-area').innerHTML =
      `<div class="empty-state"><i class="bi bi-exclamation-circle"></i>${esc(e.message)}</div>`;
  }
}

function renderHoldings(rows) {
  if (!rows.length) {
    document.getElementById('content-area').innerHTML =
      '<div class="empty-state"><i class="bi bi-inbox"></i>보유 중인 종목이 없습니다</div>';
    return;
  }
  let html = `<table class="th-table"><thead><tr>
    <th>종목코드</th><th>종목명</th><th>시장</th>
    <th>매수일</th><th>매수가</th><th>수량</th><th>매수금액</th>
    <th>목표가</th><th>손절가</th><th>전략</th>
  </tr></thead><tbody>`;
  for (const r of rows) {
    html += `<tr>
      <td>${r.short_code}</td>
      <td>${r.korean_name || '-'}</td>
      <td>${r.market || '-'}</td>
      <td>${r.buy_date || '-'}</td>
      <td>${fmt(r.buy_exec_price)}</td>
      <td>${fmt(r.buy_exec_qty)}</td>
      <td>${fmt(r.buy_amount)}</td>
      <td>${fmt(r.target_price)}</td>
      <td>${fmt(r.stop_price)}</td>
      <td>${r.strategy_name || '-'}</td>
    </tr>`;
  }
  html += '</tbody></table>';
  document.getElementById('content-area').innerHTML = html;
}

// ── 오늘 매매 ──
async function loadToday() {
  setLoading();
  setTitle('오늘 매매내역', null);
  try {
    const m = mode();
    const res = await fetch(`/api/trade-history/today?mode=${m}`);
    const data = await res.json();
    if (data.error) throw new Error(data.error);
    renderTradeList(data.trades || [], '오늘 매매내역');
    setTitle(`오늘 매매내역 (${data.date})`, data.count);
  } catch (e) {
    document.getElementById('content-area').innerHTML =
      `<div class="empty-state"><i class="bi bi-exclamation-circle"></i>${esc(e.message)}</div>`;
  }
}

// ── 기간별 내역 ──
async function loadList() {
  setLoading();
  setTitle('기간별 매매내역', null);
  try {
    const params = new URLSearchParams({
      from_date: fromDate(), to_date: toDate(),
      mode: mode(), status: status(), limit: 500, offset: 0,
    });
    const [listRes, sumRes] = await Promise.all([
      fetch('/api/trade-history/list?' + params),
      fetch(`/api/trade-history/summary?from_date=${fromDate()}&to_date=${toDate()}&mode=${mode()}`),
    ]);
    const listData = await listRes.json();
    const sumData  = await sumRes.json();
    if (listData.error) throw new Error(listData.error);
    renderSummary(sumData.summary || {});
    renderTradeList(listData.trades || [], '기간별 매매내역');
    setTitle('기간별 매매내역', listData.count);
  } catch (e) {
    document.getElementById('content-area').innerHTML =
      `<div class="empty-state"><i class="bi bi-exclamation-circle"></i>${esc(e.message)}</div>`;
  }
}

// ── 종목별 분석 ──
async function loadStocks() {
  setLoading();
  setTitle('종목별 손익 분석', null);
  try {
    const [stockRes, sumRes] = await Promise.all([
      fetch(`/api/trade-history/by-stock?from_date=${fromDate()}&to_date=${toDate()}&mode=${mode()}`),
      fetch(`/api/trade-history/summary?from_date=${fromDate()}&to_date=${toDate()}&mode=${mode()}`),
    ]);
    const stockData = await stockRes.json();
    const sumData   = await sumRes.json();
    if (stockData.error) throw new Error(stockData.error);
    renderSummary(sumData.summary || {});
    renderStocks(stockData.stocks || []);
    setTitle('종목별 손익 분석', stockData.count);
  } catch (e) {
    document.getElementById('content-area').innerHTML =
      `<div class="empty-state"><i class="bi bi-exclamation-circle"></i>${esc(e.message)}</div>`;
  }
}

// ── 요약 카드 렌더 ──
function renderSummary(s) {
  const row = document.getElementById('summary-row');
  if (!s || !s.total_trades) {
    row.innerHTML = '';
    return;
  }
  const wr = s.win_rate_pct != null ? s.win_rate_pct.toFixed(1) + '%' : '-';
  const items = [
    { label: '총 거래수',      value: fmt(s.total_trades) + '건' },
    { label: '승/패',          value: `${fmt(s.win_count)}W / ${fmt(s.lose_count)}L` },
    { label: '승률',           value: wr, cls: parseFloat(s.win_rate_pct) >= 50 ? 'pnl-pos' : 'pnl-neg' },
    { label: '순손익 합계',     value: fmt(s.total_net_pnl) + '원', cls: pnlClass(s.total_net_pnl) },
    { label: '평균 수익률',     value: fmtPct(s.avg_pnl_pct), cls: pnlClass(s.avg_pnl_pct) },
    { label: '최대 이익',       value: fmt(s.max_profit) + '원', cls: 'pnl-pos' },
    { label: '최대 손실',       value: fmt(s.max_loss) + '원', cls: 'pnl-neg' },
    { label: '평균 보유일',     value: (s.avg_holding_days || 0).toFixed(1) + '일' },
  ];
  row.innerHTML = items.map(it =>
    `<div class="s-card">
      <div class="s-label">${it.label}</div>
      <div class="s-value ${it.cls || ''}">${it.value}</div>
    </div>`
  ).join('');
}

// ── 매매내역 테이블 렌더 ──
function renderTradeList(rows, title) {
  if (!rows.length) {
    document.getElementById('content-area').innerHTML =
      '<div class="empty-state"><i class="bi bi-inbox"></i>매매내역이 없습니다</div>';
    return;
  }
  let html = `<table class="th-table"><thead><tr>
    <th>종목코드</th><th>종목명</th>
    <th>매수일</th><th>매수가</th><th>수량</th><th>매수금액</th>
    <th>매도일</th><th>매도가</th><th>청산사유</th>
    <th>순손익(원)</th><th>수익률</th><th>보유일</th>
    <th>상태</th><th>모드</th>
  </tr></thead><tbody>`;
  for (const r of rows) {
    const pnl = r.net_pnl;
    const isClosed = r.status === 'CLOSED';
    html += `<tr>
      <td>${r.short_code}</td>
      <td>${r.korean_name || '-'}</td>
      <td>${r.buy_date || '-'}</td>
      <td>${fmt(r.buy_exec_price)}</td>
      <td>${fmt(r.buy_exec_qty)}</td>
      <td>${fmt(r.buy_amount)}</td>
      <td>${r.sell_date || '<span class="tag-hold">미청산</span>'}</td>
      <td>${isClosed ? fmt(r.sell_exec_price) : '-'}</td>
      <td>${r.sell_reason || '-'}</td>
      <td class="${isClosed ? pnlClass(pnl) : ''}">${isClosed ? fmt(pnl) : '-'}</td>
      <td class="${isClosed ? pnlClass(r.pnl_pct) : ''}">${isClosed ? fmtPct(r.pnl_pct) : '-'}</td>
      <td>${r.holding_days != null && isClosed ? r.holding_days + '일' : '-'}</td>
      <td>${r.status || '-'}</td>
      <td>${modeTag(r.trade_mode)}</td>
    </tr>`;
  }
  html += '</tbody></table>';
  document.getElementById('content-area').innerHTML = html;
}

// ── 종목별 테이블 렌더 ──
function renderStocks(rows) {
  if (!rows.length) {
    document.getElementById('content-area').innerHTML =
      '<div class="empty-state"><i class="bi bi-inbox"></i>데이터가 없습니다</div>';
    return;
  }
  let html = `<table class="stock-table"><thead><tr>
    <th>종목코드</th><th>종목명</th>
    <th>거래수</th><th>승/패</th><th>승률</th>
    <th>순손익 합계(원)</th><th>평균 수익률</th>
  </tr></thead><tbody>`;
  for (const r of rows) {
    const wr = r.trade_count > 0
      ? ((r.win_count / r.trade_count) * 100).toFixed(1) + '%'
      : '-';
    html += `<tr>
      <td>${r.short_code}</td>
      <td>${r.korean_name || '-'}</td>
      <td>${fmt(r.trade_count)}</td>
      <td>${fmt(r.win_count)}W / ${r.trade_count - r.win_count}L</td>
      <td class="${pnlClass(r.win_count / r.trade_count - 0.5)}">${wr}</td>
      <td class="${pnlClass(r.total_net_pnl)}">${fmt(r.total_net_pnl)}</td>
      <td class="${pnlClass(r.avg_pnl_pct)}">${fmtPct(r.avg_pnl_pct)}</td>
    </tr>`;
  }
  html += '</tbody></table>';
  document.getElementById('content-area').innerHTML = html;
}

// ── 초기 로드 ──
document.addEventListener('DOMContentLoaded', () => {
  loadTab('holdings');
});
