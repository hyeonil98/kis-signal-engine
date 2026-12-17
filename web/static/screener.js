/* ============================================================
   종목 스크리너 스크립트
   ============================================================ */

let _market    = 'ALL';
let _data      = [];
let _sortCol   = 'score';
let _sortAsc   = false;
let _latestDate = null;

// ── 초기화 ─────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', async () => {
  _applyThemeIcon();
  // 최신 지표 날짜 조회
  try {
    const r = await fetchJSON('/api/screener/latest-date');
    _latestDate = r.latest_date;
    const el = document.getElementById('date-info');
    if (el) el.textContent = _latestDate ? `최신 지표 기준일: ${_latestDate}` : '지표 데이터 없음';
  } catch {}
});

// ── 시장 선택 ──────────────────────────────────────────────────
function setMarket(m) {
  _market = m;
  document.querySelectorAll('.mkt-btn[id^="mkt-"]').forEach(b => b.classList.remove('active'));
  document.getElementById(`mkt-${m}`)?.classList.add('active');
}

// ── RSI 빠른 설정 ─────────────────────────────────────────────
function setRsi(min, max) {
  document.getElementById('rsi-min').value = min;
  document.getElementById('rsi-max').value = max;
}

// ── 스캔 실행 ──────────────────────────────────────────────────
async function runScan() {
  const btn = document.getElementById('scan-btn');
  btn.disabled = true;
  btn.innerHTML = '<i class="bi bi-arrow-repeat spin"></i> 스캔 중...';
  setBodyLoading();

  const rsiMin   = document.getElementById('rsi-min').value   || null;
  const rsiMax   = document.getElementById('rsi-max').value   || null;
  const scoreMin = parseInt(document.getElementById('score-range').value) || null;
  const signal   = document.getElementById('signal-select').value;

  const params = new URLSearchParams();
  if (_market !== 'ALL') params.set('market', _market);
  if (rsiMin)   params.set('rsi_min',   rsiMin);
  if (rsiMax)   params.set('rsi_max',   rsiMax);
  if (scoreMin) params.set('score_min', scoreMin);
  if (signal !== 'ALL') params.set('signal', signal);

  try {
    const res = await fetchJSON(`/api/screener/scan?${params}`);
    if (res.error) throw new Error(res.error);
    _data = res.data || [];
    renderResults(res.base_date);
  } catch (e) {
    toast(`스캔 실패: ${e.message}`, 'danger', 'bi-exclamation-circle');
    setBodyEmpty('스캔 중 오류가 발생했습니다');
  } finally {
    btn.disabled = false;
    btn.innerHTML = '<i class="bi bi-search"></i> 스캔 실행';
  }
}

// ── 결과 렌더 ─────────────────────────────────────────────────
function renderResults(baseDate) {
  document.getElementById('result-count').textContent = `${_data.length}건`;
  const badge = document.getElementById('base-date-badge');
  if (badge) badge.innerHTML = baseDate
    ? `<i class="bi bi-calendar3"></i> 기준일: ${baseDate}`
    : '';

  if (!_data.length) {
    setBodyEmpty('조건에 해당하는 종목이 없습니다');
    return;
  }
  renderTable();
}

function renderTable() {
  const sorted = [..._data].sort((a, b) => {
    const av = a[_sortCol] ?? (_sortAsc ? Infinity : -Infinity);
    const bv = b[_sortCol] ?? (_sortAsc ? Infinity : -Infinity);
    if (typeof av === 'string') return _sortAsc ? av.localeCompare(bv) : bv.localeCompare(av);
    return _sortAsc ? av - bv : bv - av;
  });

  document.getElementById('screener-body').innerHTML = sorted.map(r => {
    const rsiCls = r.rsi_14 != null
      ? (r.rsi_14 >= 70 ? 'rsi-hot' : r.rsi_14 <= 30 ? 'rsi-cold' : 'rsi-normal')
      : 'rsi-normal';
    const macdCls = (r.macd_histogram ?? 0) >= 0 ? 'macd-pos' : 'macd-neg';
    const scoreCls = (r.score ?? 0) >= 60 ? 'score-high' : 'score-mid';
    const chgColor = (r.change_rate ?? 0) >= 0 ? 'var(--bull)' : 'var(--bear)';
    const chgSign  = (r.change_rate ?? 0) >= 0 ? '+' : '';
    const sigCls   = (r.complex_signal === 'STRONG_BUY' || r.complex_signal === 'BUY') ? 'signal-BUY'
                   : (r.complex_signal === 'STRONG_SELL' || r.complex_signal === 'SELL') ? 'signal-SELL' : 'signal-HOLD';
    const sigLbl   = r.complex_signal === 'STRONG_BUY'  ? '▲▲ 강매수'
                   : r.complex_signal === 'BUY'          ? '▲ 매수'
                   : r.complex_signal === 'STRONG_SELL'  ? '▼▼ 강매도'
                   : r.complex_signal === 'SELL'         ? '▼ 매도' : '— 중립';
    const mktCls   = r.market === 'KOSPI' ? 'badge-kospi' : 'badge-kosdaq';

    return `<tr class="highlight-row" onclick="openChart('${esc(r.short_code)}','${esc(r.korean_name||'')}')">
      <td>
        <div style="font-weight:600">${esc(r.korean_name || r.short_code)}</div>
        <div style="font-size:10px;color:var(--text-muted)">${esc(r.short_code)}</div>
      </td>
      <td><span class="badge ${mktCls}" style="font-size:10px">${r.market}</span></td>
      <td style="font-family:monospace">${fmt(r.close_price)}원</td>
      <td style="color:${chgColor};font-weight:600">${chgSign}${fmt2(r.change_rate)}%</td>
      <td class="${rsiCls}">${fmt1(r.rsi_14)}</td>
      <td class="${macdCls}">${fmt2(r.macd_histogram)}</td>
      <td>${fmt1(r.bb_position)}</td>
      <td>${fmt1(r.stoch_k)}</td>
      <td><span class="${sigCls}">${sigLbl}</span></td>
      <td class="${scoreCls}">${r.score ?? '—'}</td>
    </tr>`;
  }).join('');
}

function setBodyLoading() {
  document.getElementById('screener-body').innerHTML =
    `<tr><td colspan="10" style="text-align:center;padding:40px;color:var(--text-muted)">
      <i class="bi bi-arrow-repeat spin" style="font-size:20px;display:block;margin-bottom:8px"></i>
      스캔 중...</td></tr>`;
}

function setBodyEmpty(msg) {
  document.getElementById('screener-body').innerHTML =
    `<tr><td colspan="10" style="text-align:center;padding:40px;color:var(--text-muted)">
      <i class="bi bi-inbox" style="font-size:28px;display:block;margin-bottom:8px;opacity:.3"></i>
      ${esc(msg)}</td></tr>`;
}

// ── 정렬 ───────────────────────────────────────────────────────
function sortBy(col) {
  if (_sortCol === col) {
    _sortAsc = !_sortAsc;
  } else {
    _sortCol = col;
    _sortAsc = false;
  }
  document.querySelectorAll('th.sortable').forEach(th => {
    th.classList.remove('asc', 'desc');
    if (th.dataset.col === col) th.classList.add(_sortAsc ? 'asc' : 'desc');
  });
  if (_data.length) renderTable();
}

function openChart(code, name) {
  window.open(`/chart?code=${encodeURIComponent(code)}&name=${encodeURIComponent(name)}`, '_blank');
}

// ── 테마 ───────────────────────────────────────────────────────
function toggleTheme() {
  const next = document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
  document.documentElement.setAttribute('data-theme', next);
  localStorage.setItem('theme', next);
  _applyThemeIcon();
}
function _applyThemeIcon() {
  const theme = document.documentElement.getAttribute('data-theme') || 'dark';
  const icon  = document.getElementById('theme-icon');
  if (icon) icon.className = theme === 'dark' ? 'bi bi-sun-fill' : 'bi bi-moon-fill';
}

// ── 유틸 ───────────────────────────────────────────────────────
async function fetchJSON(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}
function fmt(v)  { return v != null ? Math.round(v).toLocaleString('ko-KR') : '—'; }
function fmt1(v) { return v != null ? parseFloat(v).toFixed(1) : '—'; }
function fmt2(v) { return v != null ? parseFloat(v).toFixed(2) : '—'; }
function esc(s)  {
  return String(s || '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

function toast(msg, type = 'info', icon = 'bi-info-circle') {
  const container = document.getElementById('toast-container');
  if (!container) return;
  const id = 'toast-' + Date.now();
  const el = document.createElement('div');
  el.id = id;
  el.className = `toast-item toast-${type}`;
  el.innerHTML = `
    <div class="toast-icon"><i class="bi ${icon}"></i></div>
    <div class="toast-body">${esc(msg)}</div>
    <button class="toast-close" onclick="this.closest('.toast-item').remove()">✕</button>`;
  container.appendChild(el);
  setTimeout(() => el.remove(), 5000);
}
