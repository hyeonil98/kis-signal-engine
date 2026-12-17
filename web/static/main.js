/* ============================================================
   종가 베팅 모니터링 — 클라이언트 스크립트
   ============================================================ */

const API = {
  status:   '/api/status',
  signals:  '/api/signals',
  positions:'/api/positions',
  trades:   '/api/trades',
};

let ws       = null;
let wsRetry  = 0;

// ══════════════════════════════════════════════════════════════
// 초기화
// ══════════════════════════════════════════════════════════════

// ── 폴링 (탭이 보일 때만) ──────────────────────────────────────
/**
 * 주기 실행하되 **탭이 숨겨져 있으면 건너뛴다.**
 *
 * 이 화면의 1분 주기 갱신은 /api/positions → KIS 잔고 조회로 이어진다.
 * 탭을 열어 둔 채 자리를 비우면 종일 실계좌 API 한도를 갉아먹는다
 * (2026-09-12 실계좌 전환 후로는 더 민감하다).
 * 다시 보이는 순간 한 번 당겨 실행해, 멈춰 있던 만큼의 낡은 값은 바로 지운다.
 */
function pollWhenVisible(fn, ms) {
  const id = setInterval(() => { if (!document.hidden) fn(); }, ms);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) fn(); });
  return id;
}

document.addEventListener('DOMContentLoaded', () => {
  _applyThemeIcon();
  startClock();
  refreshAll();
  connectWS();
  loadLogs();
  loadLogFiles();
  loadDataHealth();
  pollWhenVisible(loadDataHealth, 600_000);   // 10분 — 하루 단위로 바뀌는 값이다
  // 1분마다 포지션/상태 자동 새로고침 (탭이 보일 때만 — KIS 호출이 걸려 있다)
  pollWhenVisible(() => { loadPositions(); loadStatus(); }, 60_000);
  // 5초마다 로그 자동 갱신 (탭이 보일 때만)
  pollWhenVisible(loadLogs, 5_000);
});

// ── 테마 토글 ─────────────────────────────────────────────────
function toggleTheme() {
  const html = document.documentElement;
  const next = (html.getAttribute('data-theme') || 'dark') === 'dark' ? 'light' : 'dark';
  html.setAttribute('data-theme', next);
  localStorage.setItem('theme', next);
  _applyThemeIcon();
}
function _applyThemeIcon() {
  const theme = document.documentElement.getAttribute('data-theme') || 'dark';
  const icon = document.getElementById('theme-icon');
  if (icon) icon.className = theme === 'dark' ? 'bi bi-sun-fill' : 'bi bi-moon-fill';
}

function refreshAll() {
  loadStatus();
  loadSignals();
  loadPositions();
  loadTrades();
  markUpdateTime();
}

function markUpdateTime() {
  const el = document.getElementById('last-update-time');
  if (el) el.textContent = new Date().toLocaleTimeString('ko-KR');
}

// ══════════════════════════════════════════════════════════════
// 시계 & 마켓 상태
// ══════════════════════════════════════════════════════════════

function startClock() {
  const tick = () => {
    const now   = new Date();
    const hhmm  = now.toLocaleTimeString('ko-KR', { hour12: false });
    const clock = document.getElementById('clock');
    const mst   = document.getElementById('market-status');
    if (clock) clock.textContent = hhmm;
    if (mst) {
      const h = now.getHours(), m = now.getMinutes();
      const t = h * 60 + m;
      if (t >= 9*60 && t < 15*60 + 30) {
        mst.textContent = '장중';
        mst.className = 'market-status open';
      } else if ((t >= 8*60 && t < 9*60) || (t >= 15*60+30 && t < 16*60)) {
        mst.textContent = '시간외';
        mst.className = 'market-status pre';
      } else {
        mst.textContent = '장마감';
        mst.className = 'market-status closed';
      }
    }
    updateTimeline(now);
  };
  tick();
  setInterval(tick, 1000);
}

function updateTimeline(now) {
  const h = now.getHours(), m = now.getMinutes();
  const t = h * 60 + m;

  const steps = [
    { id: 'step-scan',    from: 14*60+50, to: 15*60+10 },
    { id: 'step-buy',     from: 15*60+10, to: 15*60+15 },
    { id: 'step-monitor', from: 15*60+10, to: 15*60+20 },
    { id: 'step-sell',    from: 9*60,     to: 15*60+20 },
    { id: 'step-close',   from: 15*60+20, to: 15*60+30 },
  ];

  steps.forEach(({ id, from, to }) => {
    const el = document.getElementById(id);
    if (!el) return;
    if (t >= to) {
      el.className = 'step-node done';
    } else if (t >= from) {
      el.className = 'step-node active';
    } else {
      el.className = 'step-node';
    }
  });
}

// ══════════════════════════════════════════════════════════════
// API 호출 공통
// ══════════════════════════════════════════════════════════════

async function fetchJSON(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

// ══════════════════════════════════════════════════════════════
// 전략 상태
// ══════════════════════════════════════════════════════════════

async function loadStatus() {
  try {
    const d = await fetchJSON(API.status);
    applyStatus(d);
  } catch (e) { /* silent */ }
}

function applyStatus(d) {
  const dot   = document.getElementById('status-dot');
  const text  = document.getElementById('status-text');
  const sub   = document.getElementById('stat-env-text');

  if (!dot) return;

  if (d.managed_by === 'trading-agent') {
    // 실매매 엔진은 trading-agent 에서 돈다 — 이 서버는 그 상태를 모른다.
    dot.className  = 'status-dot stopped';
    text.textContent = 'trading-agent';
    sub.textContent  = '실매매는 trading-agent 에서 실행';
  } else if (d.running) {
    dot.className  = 'status-dot running';
    text.textContent = '실행 중';
    sub.textContent  = `${d.env === 'real' ? '실전' : '모의'} ${d.dry_run ? '(dry-run)' : ''}`;
  } else {
    dot.className  = 'status-dot stopped';
    text.textContent = '중지';
    sub.textContent  = d.env ? `${d.env === 'real' ? '실전' : '모의'}투자` : '-';
  }
}

// ══════════════════════════════════════════════════════════════
// 매수 신호
// ══════════════════════════════════════════════════════════════

async function loadSignals() {
  const tbody = document.getElementById('signals-body');
  const badge = document.getElementById('signal-count-badge');

  try {
    // 스켈레톤
    tbody.innerHTML = renderSkeletonRows(5, 9);

    const d = await fetchJSON(API.signals);
    const signals = d.signals || [];

    // 카운트 업데이트
    animateCount('stat-signals', signals.length);
    if (badge) badge.textContent = signals.length;

    if (!signals.length) {
      tbody.innerHTML = `<tr><td colspan="9">${emptyState('📡', '신호 없음', '14:50에 자동 스캔됩니다')}</td></tr>`;
      return;
    }

    tbody.innerHTML = signals.map((s, i) => {
      const score    = s.strategy_score || 0;
      const scoreMax = 13;
      const scorePct = Math.min(100, (score / scoreMax) * 100);
      const scoreClass = score >= 9 ? 'high' : score >= 6 ? 'mid' : 'low';

      const rsi      = parseFloat(s.rsi_14 || 0);
      const rsiClass = rsi >= 70 ? 'rsi-high' : rsi >= 50 ? 'rsi-mid' : 'rsi-low';

      return `
      <tr style="animation:row-in 0.2s ${i * 0.04}s both">
        <td>
          <div class="stock-cell">
            <div class="name">${esc(s.korean_name || '-')}</div>
            <div class="code">${esc(s.short_code)}</div>
          </div>
        </td>
        <td>${marketBadge(s.market)}</td>
        <td class="text-right" style="font-variant-numeric:tabular-nums">${fmtNum(s.close_price)}</td>
        <td class="text-right pnl-pos" style="font-variant-numeric:tabular-nums">${fmtNum(s.target_price)}</td>
        <td class="text-right pnl-neg" style="font-variant-numeric:tabular-nums">${fmtNum(s.stop_price)}</td>
        <td class="text-right ${rsiClass}">${rsi.toFixed(1)}</td>
        <td class="text-right">${parseFloat(s.volume_ratio || 0).toFixed(2)}×</td>
        <td>
          <div class="score-wrap">
            <span class="score-num">${score}</span>
            <div class="score-bar">
              <div class="score-fill ${scoreClass}" style="width:${scorePct}%"></div>
            </div>
          </div>
        </td>
        <td>${signalBadge(s.complex_signal)}</td>
      </tr>`;
    }).join('');

  } catch (e) {
    tbody.innerHTML = `<tr><td colspan="9">${emptyState('⚠️', '불러오기 실패', esc(e.message))}</td></tr>`;
  }
}

// ══════════════════════════════════════════════════════════════
// 포지션
// ══════════════════════════════════════════════════════════════

async function loadPositions() {
  try {
    const d = await fetchJSON(API.positions);
    renderPositions(d.positions || []);
  } catch (e) { /* silent */ }
}

function renderPositions(positions) {
  const container = document.getElementById('positions-body');
  const badge     = document.getElementById('position-count-badge');
  const pnlEl     = document.getElementById('stat-pnl');
  const pnlSub    = document.getElementById('stat-pnl-sub');

  animateCount('stat-positions', positions.length);
  if (badge) badge.textContent = positions.length;

  if (!positions.length) {
    container.innerHTML = `<div class="empty-state">
      <div class="empty-icon">💼</div>
      <div class="empty-title">보유 포지션 없음</div>
      <div class="empty-sub">15:10에 매수 주문이 실행됩니다</div>
    </div>`;
    if (pnlEl) { pnlEl.textContent = '-'; pnlEl.style.color = 'var(--text-muted)'; }
    return;
  }

  // 평균 손익
  const validPnl  = positions.filter(p => p.pnl_pct != null);
  if (validPnl.length && pnlEl) {
    const avg = validPnl.reduce((s, p) => s + p.pnl_pct, 0) / validPnl.length;
    pnlEl.textContent = (avg >= 0 ? '+' : '') + avg.toFixed(2) + '%';
    pnlEl.style.color = avg > 0 ? 'var(--bull)' : avg < 0 ? 'var(--bear)' : 'var(--text-muted)';
    if (pnlSub) pnlSub.textContent = '평균 미실현 손익';
  }

  container.innerHTML = positions.map(p => {
    const buyPrice = parseInt(p.order_price) || 0;
    const curPrice = parseInt(p.current_price) || buyPrice;
    const pnlPct   = parseFloat(p.pnl_pct) || 0;
    const pnlClass = pnlPct > 0 ? 'pnl-pos' : pnlPct < 0 ? 'pnl-neg' : 'pnl-zero';
    const pnlStr   = (pnlPct >= 0 ? '+' : '') + pnlPct.toFixed(2) + '%';

    // 목표가 / 손절가 기준 게이지 (0%=손절, 100%=목표)
    const target   = parseInt(p.target_price) || 0;
    const stop     = parseInt(p.stop_price) || 0;
    const range    = target - stop;
    const gaugeW   = range > 0 ? Math.max(0, Math.min(100, ((curPrice - stop) / range) * 100)) : 50;
    const gaugeCol = pnlPct > 0 ? 'var(--bull)' : pnlPct < 0 ? 'var(--bear)' : 'var(--text-muted)';

    return `
    <div class="position-row">
      <div class="pos-stock">
        <div class="stock-cell">
          <div class="name">${esc(p.korean_name || '-')}</div>
          <div class="code">${esc(p.short_code)} · ${marketBadge(p.market)}</div>
        </div>
        <div class="pnl-gauge" style="margin-top:5px">
          <div class="pnl-gauge-fill" style="width:${gaugeW}%;background:${gaugeCol}"></div>
        </div>
      </div>
      <div class="pos-price-group">
        <div class="pos-buy-price">${fmtNum(buyPrice)}</div>
        <div class="pos-cur-price">${fmtNum(curPrice)}</div>
      </div>
      <div class="pos-pnl ${pnlClass}">${pnlStr}</div>
      <div>${statusBadge(p.status)}</div>
    </div>`;
  }).join('');
}

// ══════════════════════════════════════════════════════════════
// 거래 이력
// ══════════════════════════════════════════════════════════════

async function loadTrades() {
  const tbody = document.getElementById('trades-body');
  try {
    tbody.innerHTML = renderSkeletonRows(5, 9);

    const d = await fetchJSON(API.trades);
    const trades = d.trades || [];

    if (!trades.length) {
      tbody.innerHTML = `<tr><td colspan="9">${emptyState('📋', '거래 내역 없음', '매매가 체결되면 여기에 표시됩니다')}</td></tr>`;
      return;
    }

    tbody.innerHTML = trades.map((t, i) => {
      const pnlPct  = parseFloat(t.profit_loss_pct) || 0;
      const pnlAmt  = parseFloat(t.profit_loss) || 0;
      const pnlClass = pnlPct > 0 ? 'pnl-pos' : pnlPct < 0 ? 'pnl-neg' : 'pnl-zero';
      const pnlStr  = (pnlPct >= 0 ? '+' : '') + pnlPct.toFixed(2) + '%';
      const amtStr  = (pnlAmt >= 0 ? '+' : '') + Math.round(pnlAmt).toLocaleString('ko-KR') + '원';
      const score   = t.strategy_score || 0;

      return `
      <tr style="animation:row-in 0.2s ${i * 0.03}s both">
        <td style="font-variant-numeric:tabular-nums;color:var(--text-muted);font-size:12px">${fmtDate(t.trade_date)}</td>
        <td>
          <div class="stock-cell">
            <div class="name">${esc(t.korean_name || '-')}</div>
            <div class="code">${esc(t.short_code)}</div>
          </div>
        </td>
        <td>${marketBadge(t.market)}</td>
        <td class="text-right" style="font-variant-numeric:tabular-nums">${fmtNum(t.order_price)}</td>
        <td class="text-right" style="font-variant-numeric:tabular-nums">${t.executed_price ? fmtNum(t.executed_price) : '<span style="color:var(--text-muted)">-</span>'}</td>
        <td class="text-right ${pnlClass}">${pnlStr}</td>
        <td class="text-right ${pnlClass}">${amtStr}</td>
        <td>${reasonTag(t.sell_reason)}</td>
        <td class="text-center">
          <span class="badge" style="background:rgba(255,255,255,0.05);color:var(--text-secondary);border:1px solid var(--border)">${score}</span>
        </td>
      </tr>`;
    }).join('');

  } catch (e) {
    tbody.innerHTML = `<tr><td colspan="9">${emptyState('⚠️', '불러오기 실패', esc(e.message))}</td></tr>`;
  }
}

// ══════════════════════════════════════════════════════════════
// 전략 제어
// ══════════════════════════════════════════════════════════════

// 시작·중지 버튼은 없앴다. 실매매는 trading-agent 의 전략 실행기가 한다
// (python -m agent.cli strategy run). 이 화면은 후보·포지션·이력을 보기만 한다.

// ══════════════════════════════════════════════════════════════
// WebSocket
// ══════════════════════════════════════════════════════════════

function connectWS() {
  const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
  ws = new WebSocket(`${proto}//${location.host}/ws`);

  const pill = document.getElementById('ws-pill');
  const text = document.getElementById('ws-text');

  ws.onopen = () => {
    wsRetry = 0;
    pill.className = 'ws-pill connected';
    text.textContent = 'LIVE';
  };

  ws.onmessage = ({ data }) => {
    try {
      const msg = JSON.parse(data);
      if (msg.type === 'update') {
        renderPositions(msg.positions || []);
        if (msg.status) applyStatus(msg.status);
        markUpdateTime();
      }
    } catch { /* ignore */ }
  };

  ws.onclose = () => {
    pill.className = 'ws-pill disconnected';
    text.textContent = '연결 끊김';
    wsRetry++;
    const delay = Math.min(30_000, 3_000 * wsRetry);
    setTimeout(connectWS, delay);
  };

  ws.onerror = () => {
    pill.className = 'ws-pill disconnected';
    text.textContent = '오류';
  };
}

// ══════════════════════════════════════════════════════════════
// 유틸
// ══════════════════════════════════════════════════════════════

// 숫자 포맷 (원 단위)
function fmtNum(v) {
  const n = parseInt(v) || 0;
  return n.toLocaleString('ko-KR') + '원';
}

// 날짜 포맷
function fmtDate(v) {
  return v ? String(v).slice(0, 10) : '-';
}

// HTML 이스케이프
function esc(s) {
  return String(s || '')
    .replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

// 시장 뱃지
function marketBadge(market) {
  const m = (market || '').toUpperCase();
  if (m === 'KOSPI')  return `<span class="badge badge-kospi">KOSPI</span>`;
  if (m === 'KOSDAQ') return `<span class="badge badge-kosdaq">KOSDAQ</span>`;
  return `<span class="badge" style="background:var(--bg-hover);color:var(--text-muted)">${esc(market||'-')}</span>`;
}

// 신호 뱃지
function signalBadge(signal) {
  if (signal === 'STRONG_BUY') return `<span class="badge badge-strong-buy">강력매수</span>`;
  if (signal === 'BUY')        return `<span class="badge badge-buy">매수</span>`;
  return `<span class="badge" style="background:var(--bg-hover);color:var(--text-muted)">${esc(signal||'-')}</span>`;
}

// 상태 뱃지
function statusBadge(s) {
  const map = {
    ORDERED:  'badge-status-ordered',
    SELLING:  'badge-status-ordered',
    DRY_RUN:  'badge-status-dryrun',
    EXECUTED: 'badge-status-executed',
    FAILED:   'badge-status-failed',
  };
  const label = { ORDERED:'보유', SELLING:'매도중', DRY_RUN:'DRY-RUN', EXECUTED:'청산', FAILED:'실패' };
  const cls = map[s] || 'badge-status-dryrun';
  return `<span class="badge ${cls}">${label[s] || esc(s)}</span>`;
}

// 청산 사유 태그
function reasonTag(r) {
  const map = { TARGET:'목표가', STOP:'손절', TIME_CLOSE:'장종료', GROUP_SELL:'그룹청산', MANUAL:'수동' };
  const ico = { TARGET:'bi-bullseye', STOP:'bi-shield-x', TIME_CLOSE:'bi-clock', GROUP_SELL:'bi-people-fill' };
  if (!r) return `<span style="color:var(--text-muted)">-</span>`;
  return `<span class="reason-tag reason-${r}"><i class="bi ${ico[r]||'bi-tag'} me-1"></i>${map[r]||esc(r)}</span>`;
}

// 빈 상태 HTML
function emptyState(icon, title, sub = '') {
  return `<div class="empty-state">
    <div class="empty-icon">${icon}</div>
    <div class="empty-title">${esc(title)}</div>
    ${sub ? `<div class="empty-sub">${esc(sub)}</div>` : ''}
  </div>`;
}

// 스켈레톤 행
function renderSkeletonRows(rows, cols) {
  return Array.from({ length: rows }, () =>
    `<tr>${Array.from({ length: cols }, () =>
      `<td><div class="skeleton" style="height:14px;width:${60 + Math.random()*80}%;border-radius:3px"></div></td>`
    ).join('')}</tr>`
  ).join('');
}

// 숫자 카운트업 애니메이션
function animateCount(id, target) {
  const el = document.getElementById(id);
  if (!el) return;
  const from = parseInt(el.textContent) || 0;
  if (from === target) return;
  const step = (target - from) / 15;
  let cur = from;
  const tick = setInterval(() => {
    cur += step;
    if ((step > 0 && cur >= target) || (step < 0 && cur <= target)) {
      el.textContent = target;
      clearInterval(tick);
    } else {
      el.textContent = Math.round(cur);
    }
  }, 30);
}

// 토스트
function toast(msg, type = 'info', icon = 'bi-info-circle') {
  const container = document.getElementById('toast-container');
  const id  = 'toast-' + Date.now();
  const el  = document.createElement('div');
  el.id     = id;
  el.className = `toast-item toast-${type}`;
  el.innerHTML = `
    <div class="toast-icon"><i class="bi ${icon}"></i></div>
    <div class="toast-body">${esc(msg)}</div>
    <button class="toast-close" onclick="dismissToast('${id}')">✕</button>`;
  container.appendChild(el);
  setTimeout(() => dismissToast(id), 4000);
}

function dismissToast(id) {
  const el = document.getElementById(id);
  if (!el) return;
  el.classList.add('toast-fade-out');
  setTimeout(() => el.remove(), 300);
}

// ══════════════════════════════════════════════════════════════
// 로그 뷰어
// ══════════════════════════════════════════════════════════════

let _lastLogCount = 0;

async function loadLogs() {
  const level   = document.getElementById('log-level-filter')?.value || '';
  const viewer  = document.getElementById('log-viewer');
  if (!viewer) return;

  try {
    const url  = `/api/logs?n=200${level ? '&level=' + level : ''}`;
    const data = await fetchJSON(url);
    const logs = data.logs || [];

    if (logs.length === 0) {
      viewer.innerHTML = `<span class="log-line" style="color:var(--text-muted)">로그 없음</span>`;
      _lastLogCount = 0;
      return;
    }

    // 새 줄만 추가 (전체 재렌더링 방지)
    const newLogs = logs.slice(_lastLogCount);
    if (newLogs.length === 0) return;

    // 처음 로드이거나 필터 변경 시 전체 렌더링
    if (_lastLogCount === 0 || newLogs.length === logs.length) {
      viewer.innerHTML = logs.map(renderLogLine).join('');
    } else {
      newLogs.forEach(l => {
        const el = document.createElement('span');
        el.className = 'log-line log-new';
        el.innerHTML = renderLogLine(l);
        viewer.appendChild(el);
      });
    }

    _lastLogCount = logs.length;

    // 자동 스크롤
    if (document.getElementById('log-auto-scroll')?.checked) {
      viewer.scrollTop = viewer.scrollHeight;
    }
  } catch { /* silent */ }
}

function renderLogLine(l) {
  const lvl = l.level || 'INFO';
  const msgClass = lvl === 'ERROR' ? 'log-msg-error' : lvl === 'WARNING' ? 'log-msg-warning' : 'log-msg';
  const msg = esc(l.message || '');
  return `<span class="log-line">` +
    `<span class="log-ts">${esc(l.ts || '')}</span>` +
    `<span class="log-lvl log-lvl-${lvl}">${lvl}</span>` +
    `<span class="${msgClass}">${msg}</span>` +
  `</span>\n`;
}

function clearLogView() {
  const viewer = document.getElementById('log-viewer');
  if (viewer) viewer.innerHTML = `<span class="log-line" style="color:var(--text-muted)">화면이 지워졌습니다. 새 로그는 계속 수신됩니다.</span>`;
  _lastLogCount = 0;
}

// ── 로그 파일 목록 ──

async function loadLogFiles() {
  const tbody = document.getElementById('log-files-body');
  if (!tbody) return;
  try {
    const data  = await fetchJSON('/api/logs/files');
    const files = data.files || [];

    if (!files.length) {
      tbody.innerHTML = `<tr><td colspan="4">${emptyState('📁', '로그 파일 없음', 'logs/ 폴더가 비어 있습니다')}</td></tr>`;
      return;
    }

    tbody.innerHTML = files.map(f => `
      <tr>
        <td>
          <div class="stock-cell">
            <div class="name" style="font-size:12px">${esc(f.name)}</div>
            <div class="code">${esc(f.path)}</div>
          </div>
        </td>
        <td class="text-right" style="font-size:12px;color:var(--text-muted)">${f.size_kb} KB</td>
        <td style="font-size:11px;color:var(--text-muted);font-variant-numeric:tabular-nums">${esc(f.modified)}</td>
        <td>
          <button class="btn btn-ghost" style="font-size:11px;padding:4px 8px"
            onclick="tailLogFile('${esc(f.path)}')"
            title="로그 보기" aria-label="${esc(f.path)} 로그 보기">
            <i class="bi bi-eye"></i>
          </button>
        </td>
      </tr>`).join('');
  } catch { /* silent */ }
}

async function tailLogFile(path) {
  const viewer = document.getElementById('log-viewer');
  if (!viewer) return;

  viewer.innerHTML = `<span class="log-line" style="color:var(--text-muted)">📄 ${esc(path)} 로딩 중...</span>`;
  try {
    const data = await fetchJSON(`/api/logs/tail?path=${encodeURIComponent(path)}&lines=300`);
    const lines = data.lines || [];
    viewer.innerHTML = lines.map(l =>
      `<span class="log-line"><span class="log-msg">${esc(l)}</span></span>\n`
    ).join('');
    viewer.scrollTop = viewer.scrollHeight;
    toast(`${path} (${lines.length}줄)`, 'info', 'bi-file-text');
  } catch (e) {
    viewer.innerHTML = `<span class="log-line log-msg-error">파일 읽기 실패: ${esc(e.message)}</span>`;
  }
}

/* ── 행 등장 애니메이션 ── */
const rowInStyle = document.createElement('style');
rowInStyle.textContent = `
  @keyframes row-in {
    from { opacity: 0; transform: translateY(6px); }
    to   { opacity: 1; transform: translateY(0); }
  }`;
document.head.appendChild(rowInStyle);

// ── 데이터 신선도 ────────────────────────────────────────────
/**
 * 표별로 "데이터가 실제로 최신인가" 를 보여 준다.
 *
 * 배치 성공 여부만으로는 부족하다 — 2026-09 에 일봉이 5개월 반 멈춰 있었는데
 * 배치는 매일 "OK" 를 냈다. 최신 거래일과 커버리지를 직접 본다.
 */
async function loadDataHealth() {
  const body = document.getElementById('data-health-body');
  const badge = document.getElementById('dh-overall');
  if (!body) return;
  try {
    const d = await fetchJSON('/api/data-health');
    const MARK = {
      ok:      ['정상',   'var(--green-soft)'],
      warn:    ['주의',   'var(--yellow)'],
      bad:     ['이상',   'var(--bull)'],
      unknown: ['알 수 없음', 'var(--text-muted)'],
      // 일부러 수집을 멈춘 표. '이상' 과 눈으로 구분돼야 한다 —
      // 안 그러면 늘 켜진 경보가 되어 진짜 이상을 가린다.
      retired: ['수집 중단', 'var(--text-muted)'],
    };
    if (badge) {
      const [label, color] = MARK[d.overall] || MARK.unknown;
      badge.textContent = label;
      badge.style.color = color;
    }
    body.innerHTML = (d.tables || []).map(t => {
      const [label, color] = MARK[t.status] || MARK.unknown;
      const cov = t.coverage_pct != null
        ? `${t.coverage_pct}% <span style="color:var(--text-muted)">(${(t.stocks || 0).toLocaleString()})</span>`
        : '—';
      const lag = t.lag_days == null ? '—' : `${t.lag_days}일`;
      return `<tr>
        <td><span style="color:${color}">●</span> ${esc(t.label)}</td>
        <td>${esc(t.latest || '—')}</td>
        <td class="text-center">${lag}</td>
        <td class="text-center">${cov}</td>
        <td style="color:var(--text-muted)">${esc(t.note || '')}</td>
      </tr>`;
    }).join('') || emptyState('📦', '표시할 데이터가 없습니다');
  } catch (e) {
    body.innerHTML = `<tr><td colspan="5">${emptyState('⚠️', '불러오기 실패', esc(e.message))}</td></tr>`;
  }
}
