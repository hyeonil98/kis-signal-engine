/* ── 종목 조회 페이지 ── */

let allStocks  = [];
let filtered   = [];
let currentPage = 1;
const PAGE_SIZE = 50;

let state = {
  q:       '',
  market:  'ALL',
  sector:  '',
  sortBy:  'trading_value',
  sortDir: 'desc',
};

let selectedCode = null;
let searchTimer  = null;

// ── 초기화 ──────────────────────────────────────────────────────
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

async function init() {
  await loadSectors();
  await loadStocks();
}

// ── 섹터 목록 로드 ──────────────────────────────────────────────
async function loadSectors() {
  try {
    const res  = await fetch('/api/stocks/sectors');
    const data = await res.json();
    const sel  = document.getElementById('sector-select');
    (data.sectors || []).forEach(s => {
      const opt = document.createElement('option');
      opt.value = s; opt.textContent = s;
      sel.appendChild(opt);
    });
  } catch (e) {
    console.error('섹터 로드 실패', e);
  }
}

// ── 종목 목록 로드 ──────────────────────────────────────────────
async function loadStocks() {
  setLoading(true);
  try {
    const params = new URLSearchParams({
      q:       state.q,
      market:  state.market,
      sector:  state.sector,
      sort_by: state.sortBy,
      order:   state.sortDir,
      // 이 화면은 전 종목을 한 번에 받아 클라이언트에서 거른다. 서버 상한과 같은
      // 값을 쓴다. 예전 값 3000 은 SQL 에 박혀 있던 `LIMIT 3000` 과 우연히 같아서,
      // 실제 4,608 건 중 3,000 건만 받으면서도 응답의 total 이 3000 이라 잘린 줄을
      // 몰랐다. 실제 건수보다 넉넉히 잡을 것.
      limit:   10000,
      offset:  0,
    });
    const res  = await fetch(`/api/stocks/list?${params}`);
    const data = await res.json();

    if (data.error) { showToast('데이터 로드 실패: ' + data.error, 'error'); return; }

    allStocks = data.data || [];

    // 상한을 또 넘겼을 때 조용히 잘리지 않게 한다. total 은 페이징 전 전체 건수라
    // (서버가 len(rows) 로 센다) 여기서만 잘림을 알아챌 수 있다. 이걸 안 띄우면
    // 목록은 멀쩡해 보이고 뒤쪽 종목만 사라진다.
    if (typeof data.total === 'number' && data.total > allStocks.length) {
      showToast(
        `종목이 ${data.total}건인데 ${allStocks.length}건만 받았습니다. 목록이 잘렸습니다.`,
        'error',
      );
    }
    filtered  = allStocks;
    currentPage = 1;

    const badge = document.getElementById('base-date-badge');
    if (data.base_date) {
      badge.innerHTML = `<i class="bi bi-calendar3"></i> ${data.base_date} 기준`;
    }

    renderList();
  } catch (e) {
    console.error('종목 목록 로드 실패', e);
    showToast('네트워크 오류', 'error');
  } finally {
    setLoading(false);
  }
}

function setLoading(on) {
  if (on) {
    document.getElementById('stocks-body').innerHTML = `
      <tr class="loading-row">
        <td colspan="8">
          <i class="bi bi-arrow-repeat spin" style="font-size:20px;margin-bottom:8px;display:block"></i>
          데이터 로딩 중...
        </td>
      </tr>`;
    document.getElementById('result-count').textContent = '로딩 중...';
  }
}

// ── 렌더링 ──────────────────────────────────────────────────────
function renderList() {
  const total  = filtered.length;
  const start  = (currentPage - 1) * PAGE_SIZE;
  const page   = filtered.slice(start, start + PAGE_SIZE);

  document.getElementById('result-count').textContent = `${total.toLocaleString()}종목`;

  const tbody = document.getElementById('stocks-body');
  if (total === 0) {
    tbody.innerHTML = `<tr class="empty-row"><td colspan="8">
      <i class="bi bi-search"></i>조건에 맞는 종목이 없습니다</td></tr>`;
    document.getElementById('pagination').innerHTML = '';
    return;
  }

  tbody.innerHTML = page.map(s => stockRow(s)).join('');

  // 선택 상태 복원
  if (selectedCode) {
    const row = tbody.querySelector(`tr[data-code="${selectedCode}"]`);
    if (row) row.classList.add('selected');
  }

  renderPagination(total);
}

function stockRow(s) {
  const changeClass = getChangeClass(s.change_sign);
  const changeStr   = formatChange(s.change_sign, s.change_rate);
  const price       = s.close_price != null ? s.close_price.toLocaleString() : '-';
  const trValue     = s.trading_value != null ? formatAmt(s.trading_value) : '-';
  const mktCap      = s.market_cap    != null ? formatAmt(s.market_cap)    : '-';
  const rsiStr      = s.rsi_14 != null ? s.rsi_14.toFixed(1) : '-';
  const rsiClass    = s.rsi_14 >= 70 ? 'price-up' : s.rsi_14 <= 30 ? 'price-down' : '';
  const sigHtml     = signalBadge(s.complex_signal);
  const mktBadge    = s.market === 'KOSPI'
    ? '<span class="badge badge-kospi">KOSPI</span>'
    : '<span class="badge badge-kosdaq">KOSDAQ</span>';

  return `<tr data-code="${esc(s.short_code)}" onclick="selectStock('${esc(s.short_code)}')">
    <td>
      <div style="font-weight:600;font-size:13px">${esc(s.korean_name)}</div>
      <div style="font-size:11px;color:var(--text-muted);font-family:monospace">${esc(s.short_code)}</div>
    </td>
    <td>${mktBadge}</td>
    <td style="text-align:right;font-weight:600">${price}</td>
    <td style="text-align:right" class="${changeClass}">${changeStr}</td>
    <td style="text-align:right;font-size:12px;color:var(--text-secondary)">${trValue}</td>
    <td style="text-align:right;font-size:12px;color:var(--text-secondary)">${mktCap}</td>
    <td style="text-align:center;font-size:12px" class="${rsiClass}">${rsiStr}</td>
    <td style="text-align:center">${sigHtml}</td>
  </tr>`;
}

function renderPagination(total) {
  const totalPages = Math.ceil(total / PAGE_SIZE);
  if (totalPages <= 1) {
    document.getElementById('pagination').innerHTML = '';
    return;
  }

  let html = `<button class="page-btn" onclick="goPage(${currentPage - 1})"
    ${currentPage === 1 ? 'disabled' : ''}><i class="bi bi-chevron-left"></i></button>`;

  const start = Math.max(1, currentPage - 2);
  const end   = Math.min(totalPages, currentPage + 2);

  if (start > 1) html += `<button class="page-btn" onclick="goPage(1)">1</button>`;
  if (start > 2) html += `<span class="page-info">...</span>`;

  for (let i = start; i <= end; i++) {
    html += `<button class="page-btn ${i === currentPage ? 'active' : ''}" onclick="goPage(${i})">${i}</button>`;
  }

  if (end < totalPages - 1) html += `<span class="page-info">...</span>`;
  if (end < totalPages)     html += `<button class="page-btn" onclick="goPage(${totalPages})">${totalPages}</button>`;

  html += `<button class="page-btn" onclick="goPage(${currentPage + 1})"
    ${currentPage === totalPages ? 'disabled' : ''}><i class="bi bi-chevron-right"></i></button>`;
  html += `<span class="page-info">${currentPage}/${totalPages} 페이지</span>`;

  document.getElementById('pagination').innerHTML = html;
}

function goPage(n) {
  const totalPages = Math.ceil(filtered.length / PAGE_SIZE);
  if (n < 1 || n > totalPages) return;
  currentPage = n;
  renderList();
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

// ── 종목 선택 / 상세 조회 ────────────────────────────────────────
async function selectStock(code) {
  selectedCode = code;

  // 선택 행 강조
  document.querySelectorAll('.stocks-table tbody tr').forEach(tr => tr.classList.remove('selected'));
  const row = document.querySelector(`.stocks-table tbody tr[data-code="${code}"]`);
  if (row) row.classList.add('selected');

  const panel = document.getElementById('detail-panel');
  panel.innerHTML = `<div class="detail-empty">
    <i class="bi bi-arrow-repeat spin" style="font-size:28px"></i>
    <div style="margin-top:10px;font-size:13px">로딩 중...</div>
  </div>`;

  try {
    const res  = await fetch(`/api/stocks/${code}`);
    const data = await res.json();
    if (data.error) { showToast('상세 조회 실패: ' + data.error, 'error'); return; }
    renderDetail(data.stock);
  } catch (e) {
    showToast('네트워크 오류', 'error');
  }
}

function renderDetail(s) {
  const panel = document.getElementById('detail-panel');

  const changeClass = getChangeClass(s.change_sign);
  const changeStr   = formatChange(s.change_sign, s.change_rate);
  const priceAmt    = s.price_change != null
    ? (s.change_sign <= '2' ? '+' : '') + s.price_change.toLocaleString()
    : '';

  const mktBadge = s.market === 'KOSPI'
    ? '<span class="badge badge-kospi">KOSPI</span>'
    : '<span class="badge badge-kosdaq">KOSDAQ</span>';

  panel.innerHTML = `
    <!-- 헤더 -->
    <div class="detail-header">
      <div class="detail-stock-name">${esc(s.korean_name)}</div>
      <div class="detail-meta">
        <span class="detail-code">${esc(s.short_code)}</span>
        ${mktBadge}
        ${s.sector_medium ? `<span style="color:var(--text-secondary)">${esc(s.sector_medium)}</span>` : ''}
      </div>
    </div>

    <!-- 시세 -->
    <div class="detail-price-section">
      <div class="detail-price ${changeClass}">
        ${s.close_price != null ? s.close_price.toLocaleString() + '원' : '시세 없음'}
      </div>
      ${s.close_price != null ? `
        <div class="detail-change ${changeClass}">
          ${changeStr} ${priceAmt ? `(${priceAmt}원)` : ''}
        </div>
        <div class="ohlcv-grid">
          ${ohlcvItem('시가', s.open_price)}
          ${ohlcvItem('고가', s.high_price, 'price-up')}
          ${ohlcvItem('저가', s.low_price, 'price-down')}
          ${ohlcvItem('전일 종가', s.close_price)}
          ${ohlcvItem('거래량', s.volume != null ? formatVol(s.volume) : null)}
          ${ohlcvItem('거래대금', s.trading_value != null ? formatAmt(s.trading_value) : null)}
        </div>
        <div style="font-size:10px;color:var(--text-muted);margin-top:6px;text-align:right">
          ${s.price_date ? s.price_date + ' 기준' : ''}
        </div>
      ` : ''}
    </div>

    <!-- 기업 정보 -->
    <div class="detail-section">
      <div class="section-title"><i class="bi bi-buildings"></i> 기업 정보</div>
      <div class="info-grid">
        ${infoItem('시가총액', s.market_cap != null ? formatAmt(s.market_cap) : '-')}
        ${infoItem('시총 규모', s.market_cap_scale || '-')}
        ${infoItem('상장일', s.listing_date ? String(s.listing_date).replace(/-/g, '.') : '-')}
        ${infoItem('발행 주식', s.listed_shares != null ? (s.listed_shares * 1000).toLocaleString() + '주' : '-')}
        ${infoItem('액면가', s.par_value != null ? s.par_value.toLocaleString() + '원' : '-')}
        ${infoItem('IPO 가격', s.ipo_price != null ? s.ipo_price.toLocaleString() + '원' : '-')}
        ${s.sector_large ? infoItem('대분류', s.sector_large) : ''}
        ${s.sector_small ? infoItem('소분류', s.sector_small) : ''}
      </div>
    </div>

    <!-- 재무 정보 -->
    ${(s.revenue != null || s.operating_income != null) ? `
    <div class="detail-section">
      <div class="section-title"><i class="bi bi-cash-stack"></i> 재무 정보 ${s.base_year_month ? `(${String(s.base_year_month).substring(0,6)})` : ''}</div>
      <div class="info-grid">
        ${s.revenue          != null ? infoItem('매출액', formatBillion(s.revenue)) : ''}
        ${s.operating_income != null ? infoItem('영업이익', formatBillion(s.operating_income)) : ''}
        ${s.net_income       != null ? infoItem('순이익', formatBillion(s.net_income)) : ''}
        ${s.roe              != null ? infoItem('ROE', parseFloat(s.roe).toFixed(2) + '%') : ''}
      </div>
    </div>` : ''}

    <!-- 기술적 지표 -->
    ${s.rsi_14 != null ? `
    <div class="detail-section">
      <div class="section-title"><i class="bi bi-activity"></i> 기술적 지표</div>
      <div class="indicator-row">
        <span class="indicator-label">RSI (14)</span>
        <span class="indicator-value ${s.rsi_14 >= 70 ? 'price-up' : s.rsi_14 <= 30 ? 'price-down' : ''}">
          ${s.rsi_14.toFixed(2)} ${s.rsi_signal ? `(${s.rsi_signal})` : ''}
        </span>
      </div>
      ${s.macd_cross ? `<div class="indicator-row">
        <span class="indicator-label">MACD 교차</span>
        <span class="indicator-value ${s.macd_cross === 'GOLDEN' ? 'price-up' : s.macd_cross === 'DEATH' ? 'price-down' : ''}">
          ${s.macd_cross}
        </span>
      </div>` : ''}
      ${s.bb_position != null ? `<div class="indicator-row">
        <span class="indicator-label">BB 위치</span>
        <span class="indicator-value">${s.bb_position.toFixed(1)}%</span>
      </div>` : ''}
      ${s.volume_ratio != null ? `<div class="indicator-row">
        <span class="indicator-label">거래량 비율</span>
        <span class="indicator-value">${s.volume_ratio.toFixed(2)}배</span>
      </div>` : ''}
      ${s.adx_14 != null ? `<div class="indicator-row">
        <span class="indicator-label">ADX (추세강도)</span>
        <span class="indicator-value">${s.adx_14.toFixed(1)}</span>
      </div>` : ''}
      ${s.stoch_k != null ? `<div class="indicator-row">
        <span class="indicator-label">스토캐스틱 K/D</span>
        <span class="indicator-value">${s.stoch_k.toFixed(1)} / ${s.stoch_d != null ? s.stoch_d.toFixed(1) : '-'}</span>
      </div>` : ''}
      ${s.price_vs_cloud ? `<div class="indicator-row">
        <span class="indicator-label">구름대 위치</span>
        <span class="indicator-value ${s.price_vs_cloud === 'ABOVE' ? 'price-up' : s.price_vs_cloud === 'BELOW' ? 'price-down' : ''}">
          ${cloudLabel(s.price_vs_cloud)}
        </span>
      </div>` : ''}
      <div class="indicator-row">
        <span class="indicator-label">복합 신호</span>
        <span>${signalBadge(s.complex_signal)}</span>
      </div>
      ${s.complex_pattern_score != null ? `<div class="indicator-row">
        <span class="indicator-label">패턴 스코어</span>
        <span class="indicator-value" style="color:var(--yellow)">${s.complex_pattern_score.toFixed(1)}</span>
      </div>` : ''}
    </div>` : ''}

    <!-- 캔들 패턴 -->
    ${s.candle_signal ? `
    <div class="detail-section">
      <div class="section-title"><i class="bi bi-bar-chart-steps"></i> 캔들 패턴</div>
      <div class="indicator-row">
        <span class="indicator-label">캔들 유형</span>
        <span class="indicator-value">${s.candle_type || '-'}</span>
      </div>
      <div class="indicator-row">
        <span class="indicator-label">매매 신호</span>
        <span class="indicator-value">${signalBadge(s.candle_signal)}</span>
      </div>
      ${s.candle_strength != null ? `<div class="indicator-row">
        <span class="indicator-label">신호 강도</span>
        <span class="indicator-value">${'★'.repeat(s.candle_strength)}${'☆'.repeat(5 - s.candle_strength)}</span>
      </div>` : ''}
    </div>` : ''}

    <!-- 액션 버튼 -->
    <div class="detail-actions">
      <a href="/chart?code=${esc(s.short_code)}" class="btn-chart" target="_blank">
        <i class="bi bi-graph-up-arrow"></i> 차트 보기
      </a>
      <a href="/screener" class="btn-screener">
        <i class="bi bi-funnel"></i> 스크리너
      </a>
    </div>
  `;
}

function ohlcvItem(label, val, cls = '') {
  const v = val != null ? (typeof val === 'number' ? val.toLocaleString() : val) : '-';
  return `<div class="ohlcv-item">
    <div class="ohlcv-label">${label}</div>
    <div class="ohlcv-value ${cls}">${v}</div>
  </div>`;
}

function infoItem(label, val) {
  return `<div class="info-item">
    <div class="info-label">${label}</div>
    <div class="info-value">${val}</div>
  </div>`;
}

// ── 필터 / 정렬 ──────────────────────────────────────────────────
function onSearchInput(val) {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => {
    state.q = val.trim();
    if (state.q.length === 0 || state.q.length >= 1) {
      currentPage = 1;
      filterAndRender();
    }
  }, 300);
}

function filterAndRender() {
  const q      = state.q.toLowerCase();
  const market = state.market;
  const sector = state.sector;

  filtered = allStocks.filter(s => {
    if (q && !s.korean_name.toLowerCase().includes(q) && !s.short_code.toLowerCase().includes(q))
      return false;
    if (market !== 'ALL' && s.market !== market) return false;
    if (sector && s.sector !== sector) return false;
    return true;
  });

  sortFiltered();
  renderList();
}

function sortFiltered() {
  const by  = state.sortBy;
  const dir = state.sortDir === 'desc' ? -1 : 1;

  if (by === 'korean_name') {
    filtered.sort((a, b) => {
      const av = a.korean_name || '', bv = b.korean_name || '';
      return av.localeCompare(bv, 'ko') * dir;
    });
  } else {
    filtered.sort((a, b) => {
      const av = a[by] ?? -Infinity;
      const bv = b[by] ?? -Infinity;
      return (av < bv ? -1 : av > bv ? 1 : 0) * dir;
    });
  }
}

function setMarket(m) {
  state.market = m;
  ['ALL', 'KOSPI', 'KOSDAQ'].forEach(k => {
    document.getElementById(`mkt-${k}`).classList.toggle('active', k === m);
  });
  currentPage = 1;
  filterAndRender();
}

function setSector(v) {
  state.sector = v;
  currentPage  = 1;
  filterAndRender();
}

function setSort(field) {
  if (state.sortBy === field) {
    state.sortDir = state.sortDir === 'desc' ? 'asc' : 'desc';
  } else {
    state.sortBy  = field;
    state.sortDir = field === 'korean_name' ? 'asc' : 'desc';
  }
  document.querySelectorAll('.sort-btn').forEach(b => {
    b.classList.toggle('active', b.id === `sort-${field}`);
  });
  currentPage = 1;
  sortFiltered();
  renderList();
}

// ── 헬퍼 ────────────────────────────────────────────────────────
function getChangeClass(sign) {
  if (!sign) return 'price-flat';
  const n = parseInt(sign);
  if (n <= 2) return 'price-up';
  if (n >= 4) return 'price-down';
  return 'price-flat';
}

function formatChange(sign, rate) {
  if (rate == null) return '-';
  const n    = parseInt(sign || '3');
  const prefix = n <= 2 ? '+' : n >= 4 ? '' : '';
  return `${prefix}${parseFloat(rate).toFixed(2)}%`;
}

function formatAmt(v) {
  if (v == null) return '-';
  const n = parseFloat(v);
  if (n >= 1e12)      return (n / 1e12).toFixed(1) + '조';
  if (n >= 1e8)       return (n / 1e8).toFixed(0) + '억';
  if (n >= 1e4)       return (n / 1e4).toFixed(0) + '만';
  return n.toLocaleString();
}

function formatBillion(v) {
  if (v == null) return '-';
  const n = parseFloat(v);
  if (Math.abs(n) >= 1e12) return (n / 1e12).toFixed(1) + '조원';
  if (Math.abs(n) >= 1e8)  return (n / 1e8).toFixed(0) + '억원';
  return n.toLocaleString() + '원';
}

function formatVol(v) {
  if (v == null) return '-';
  const n = parseFloat(v);
  if (n >= 1e8) return (n / 1e8).toFixed(2) + '억주';
  if (n >= 1e4) return (n / 1e4).toFixed(0) + '만주';
  return n.toLocaleString() + '주';
}

function signalBadge(sig) {
  const cls = sig ? `sig-${sig}` : 'sig-null';
  const lbl = sig || '-';
  return `<span class="${cls}">${lbl}</span>`;
}

function cloudLabel(v) {
  const m = { ABOVE: '구름 위', BELOW: '구름 아래', IN_CLOUD: '구름 안' };
  return m[v] || v;
}

// ── 토스트 ───────────────────────────────────────────────────────
function showToast(msg, type = 'info') {
  const c = document.getElementById('toast-container');
  const t = document.createElement('div');
  t.className = `toast toast-${type}`;
  t.textContent = msg;
  c.appendChild(t);
  setTimeout(() => t.classList.add('show'), 10);
  setTimeout(() => { t.classList.remove('show'); setTimeout(() => t.remove(), 300); }, 3000);
}

// ── 테마 토글 ────────────────────────────────────────────────────
function toggleTheme() {
  const html  = document.documentElement;
  const theme = html.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
  html.setAttribute('data-theme', theme);
  localStorage.setItem('theme', theme);
  const icon  = document.getElementById('theme-icon');
  icon.className = theme === 'dark' ? 'bi bi-sun-fill' : 'bi bi-moon-fill';
}

(function () {
  const theme = localStorage.getItem('theme') || 'dark';
  const icon  = document.getElementById('theme-icon');
  if (icon) icon.className = theme === 'dark' ? 'bi bi-sun-fill' : 'bi bi-moon-fill';
})();

// 차트 페이지에서 code 파라미터 지원
(function checkUrlCode() {
  const code = new URLSearchParams(window.location.search).get('code');
  if (code) {
    document.getElementById('stock-search').value = code;
    state.q = code;
  }
})();

init();
