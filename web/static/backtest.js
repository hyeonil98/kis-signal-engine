/* ============================================================
   백테스트 페이지 스크립트
   ============================================================ */

let _allTrades    = [];
let _equityChart  = null;
let _exitChart    = null;
let _pollTimer    = null;
let _elapsedTimer = null;
let _startTime    = null;
let _strategies   = {};   // { id: {name, target_profit_rate, stop_loss_rate, target_count} }

// ── 초기화 ────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  _applyThemeIcon();
  setDefaultDates();
  loadStrategies();
  loadBacktestRuns();
});

// ── 지난 실행 비교 ───────────────────────────────────────────
/**
 * 백테스트 **요약**은 dry_run 여부와 무관하게 DB 에 남는다.
 * 거래 내역은 dry_run=false 일 때만 남으므로, 비교는 이 요약으로 한다.
 */
async function loadBacktestRuns() {
  const body = document.getElementById('bt-runs-body');
  if (!body) return;
  try {
    const d = await fetchJSON('/api/backtest/runs?limit=20');
    const runs = d.runs || [];
    if (!runs.length) {
      body.innerHTML = `<tr><td colspan="8">${emptyState('📊', '아직 실행 기록이 없습니다', '위에서 백테스트를 돌리면 여기에 쌓입니다')}</td></tr>`;
      return;
    }
    const num = (v, suffix = '') =>
      v == null ? '—' : Number(v).toLocaleString(undefined, { maximumFractionDigits: 2 }) + suffix;
    const signed = (v) => {
      if (v == null) return '<span>—</span>';
      const n = Number(v);
      const cls = n > 0 ? 'text-bull' : n < 0 ? 'text-bear' : '';
      return `<span class="${cls}">${n > 0 ? '+' : ''}${n.toLocaleString(undefined, { maximumFractionDigits: 2 })}</span>`;
    };
    body.innerHTML = runs.map(r => `<tr>
      <td style="white-space:nowrap">${esc(String(r.created_at).slice(5, 16))}</td>
      <td>${esc(r.strategy_name || r.strategy_id)}</td>
      <td style="white-space:nowrap;color:var(--text-muted)">${esc(r.start_date)} ~ ${esc(r.end_date)}</td>
      <td class="text-center">${num(r.total_trades)}</td>
      <td class="text-center">${num(r.win_rate, '%')}</td>
      <td class="text-right">${signed(r.avg_pnl_rate)}%</td>
      <td class="text-right">${signed(r.total_pnl)}</td>
      <td class="text-right" style="color:var(--text-muted)">${num(r.max_drawdown)}</td>
    </tr>`).join('');
  } catch (e) {
    body.innerHTML = `<tr><td colspan="8">${emptyState('⚠️', '불러오기 실패', esc(e.message))}</td></tr>`;
  }
}

// ── 전략 목록 로드 ────────────────────────────────────────────
async function loadStrategies() {
  try {
    const data = await fetchJSON('/api/backtest/strategies');
    const sel  = document.getElementById('strategy-select');
    if (!sel || !data.strategies?.length) return;

    _strategies = {};
    sel.innerHTML = '';
    data.strategies.forEach(s => {
      _strategies[s.id] = s;
      const opt = document.createElement('option');
      opt.value = s.id;
      opt.textContent = s.name;
      sel.appendChild(opt);
    });

    // 첫 번째 전략 파라미터 표시
    onStrategyChange();
  } catch (e) {
    console.warn('전략 목록 로드 실패:', e);
  }
}

function onStrategyChange() {
  const sid  = document.getElementById('strategy-select')?.value;
  const info = _strategies[sid];
  if (!info) return;

  const target = (info.target_profit_rate * 100).toFixed(0);
  const stop   = (info.stop_loss_rate  * 100).toFixed(0);

  const el = (id, text, color) => {
    const e = document.getElementById(id);
    if (!e) return;
    e.textContent = text;
    if (color) e.style.color = color;
  };

  el('sp-target', `+${target}%`, 'var(--bull)');
  el('sp-stop',   `${stop}%`,    'var(--bear)');
  el('sp-count',  `${info.target_count}종목`);

  const desc = document.getElementById('page-sub-desc');
  if (desc) desc.textContent =
    `[${info.name}] 과거 성과 시뮬레이션 · 목표 +${target}% / 손절 ${stop}%`;
}

function setDefaultDates() {
  const end   = new Date();
  const start = new Date();
  start.setFullYear(start.getFullYear() - 1);
  document.getElementById('end-date').value   = end.toISOString().slice(0, 10);
  document.getElementById('start-date').value = start.toISOString().slice(0, 10);
}

// ── 테마 토글 ─────────────────────────────────────────────────
function toggleTheme() {
  const html  = document.documentElement;
  const next  = (html.getAttribute('data-theme') || 'dark') === 'dark' ? 'light' : 'dark';
  html.setAttribute('data-theme', next);
  localStorage.setItem('theme', next);
  _applyThemeIcon();
  if (_equityChart) { _equityChart.destroy(); _equityChart = null; }
  if (_exitChart)   { _exitChart.destroy();   _exitChart   = null; }
  if (_allTrades.length) {
    const equityCurve = _buildEquityCurve(_allTrades);
    const exitTypes   = _buildExitTypes(_allTrades);
    renderEquityChart(equityCurve);
    renderExitChart(exitTypes);
  }
}
function _applyThemeIcon() {
  const theme = document.documentElement.getAttribute('data-theme') || 'dark';
  const icon  = document.getElementById('theme-icon');
  if (icon) icon.className = theme === 'dark' ? 'bi bi-sun-fill' : 'bi bi-moon-fill';
}

// ── 날짜 프리셋 ───────────────────────────────────────────────
function setPreset(months) {
  const end   = new Date();
  const start = new Date();
  start.setMonth(start.getMonth() - months);
  document.getElementById('start-date').value = start.toISOString().slice(0, 10);
  document.getElementById('end-date').value   = end.toISOString().slice(0, 10);
}

// ── 백테스트 실행 ─────────────────────────────────────────────
async function runBacktest() {
  const startDate = document.getElementById('start-date').value;
  const endDate   = document.getElementById('end-date').value;
  const dryRun    = document.getElementById('bt-dry-run').checked;
  const strategy  = document.getElementById('strategy-select')?.value || 'scoring';

  if (!startDate || !endDate) {
    toast('날짜를 입력하세요', 'danger', 'bi-exclamation-triangle');
    return;
  }
  if (startDate >= endDate) {
    toast('시작일이 종료일보다 앞이어야 합니다', 'danger', 'bi-exclamation-triangle');
    return;
  }

  try {
    const res  = await fetch(
      `/api/backtest/run?start_date=${startDate}&end_date=${endDate}&strategy=${strategy}&dry_run=${dryRun}`,
      { method: 'POST' }
    );
    const data = await res.json();

    if (data.status === 'already_running') {
      toast('백테스트가 이미 실행 중입니다', 'warning', 'bi-hourglass-split');
      return;
    }

    const btn = document.getElementById('bt-run-btn');
    btn.disabled = true;
    btn.innerHTML = '<div class="spinner" style="width:14px;height:14px;border-width:2px;margin-right:6px"></div>실행 중...';

    document.getElementById('bt-status-box').style.display = 'block';
    document.getElementById('bt-status-msg').textContent   = `${startDate} ~ ${endDate} 백테스트 시작...`;
    document.getElementById('bt-spinner').style.display    = 'block';

    _startTime = Date.now();
    _startElapsedTimer();
    _pollTimer = setInterval(_pollStatus, 2000);

    const sname = _strategies[strategy]?.name || strategy;
    toast(`[${sname}] 백테스트 시작 · ${startDate} ~ ${endDate}`, 'info', 'bi-play-fill');
  } catch (e) {
    toast('실행 실패: ' + e.message, 'danger', 'bi-exclamation-triangle');
  }
}

async function _pollStatus() {
  try {
    const data = await fetchJSON('/api/backtest/status');
    const msgEl = document.getElementById('bt-status-msg');
    if (msgEl) msgEl.textContent = data.message || '실행 중...';

    const done = !data.running && (data.progress === 100 || /완료|오류/.test(data.message || ''));
    if (done) {
      clearInterval(_pollTimer);
      clearInterval(_elapsedTimer);
      const btn = document.getElementById('bt-run-btn');
      btn.disabled = false;
      btn.innerHTML = '<i class="bi bi-play-fill me-1"></i>백테스트 실행';
      document.getElementById('bt-spinner').style.display = 'none';

      if (/오류/.test(data.message || '')) {
        toast(data.message, 'danger', 'bi-exclamation-triangle');
      } else {
        toast('백테스트 완료!', 'success', 'bi-check-circle-fill');
        loadBacktestRuns();   // 방금 실행이 목록 맨 위에 오도록
        loadResults();
      }
    }
  } catch { /* silent */ }
}

function _startElapsedTimer() {
  clearInterval(_elapsedTimer);
  _elapsedTimer = setInterval(() => {
    if (!_startTime) return;
    const elapsed = Math.floor((Date.now() - _startTime) / 1000);
    const el = document.getElementById('bt-elapsed');
    if (el) el.textContent = `경과: ${elapsed >= 60 ? Math.floor(elapsed/60)+'분 ' : ''}${elapsed%60}초`;
  }, 1000);
}

// ── 결과 로드 & 렌더링 ────────────────────────────────────────
async function loadResults() {
  try {
    const data = await fetchJSON('/api/backtest/results');
    if (!data.results) return;
    renderResults(data.results);
  } catch (e) {
    toast('결과 로드 실패: ' + e.message, 'danger');
  }
}

function renderResults(results) {
  const { summary, trades = [], equity_curve = [] } = results;
  _allTrades = trades;

  // 기간 배지
  const badge = document.getElementById('bt-period-badge');
  if (badge) badge.textContent = `${results.start_date} ~ ${results.end_date}`;

  // ── 스탯 카드 ──
  if (summary.total_trades != null) {
    animateCount('bt-total', summary.total_trades);
    const tc = results.target_count || 3;
    setEl('bt-groups', `${Math.floor(summary.total_trades / tc)}그룹`);
  }

  const winPct = summary.win_rate ?? 0;
  setEl('bt-winrate', winPct.toFixed(1) + '%',
    winPct >= 50 ? 'var(--green)' : 'var(--bull)');
  setEl('bt-wins-losses', `${summary.wins}승 / ${summary.losses}패`);

  const avg = summary.avg_pnl_rate ?? 0;
  setEl('bt-avg-pnl',
    (avg >= 0 ? '+' : '') + avg.toFixed(2) + '%',
    avg > 0 ? 'var(--bull)' : avg < 0 ? 'var(--bear)' : 'var(--text-muted)');

  const mdd = Math.abs(summary.max_drawdown ?? 0);
  setEl('bt-mdd', mdd.toLocaleString('ko-KR') + '원');

  // ── 차트 ──
  renderEquityChart(equity_curve);
  renderExitChart(summary.exit_types ?? {});

  // ── 거래 테이블 ──
  renderTradeTable(_allTrades);
  showTopTrades('gain');

  // 하단 차트 행 표시
  document.getElementById('bt-charts-row').style.display = 'grid';
}

// ── 에쿼티 커브 차트 ──────────────────────────────────────────
function renderEquityChart(equityCurve) {
  const placeholder = document.getElementById('chart-placeholder');
  const canvas      = document.getElementById('equity-chart');
  if (!canvas || !equityCurve.length) return;

  if (placeholder) placeholder.style.display = 'none';
  canvas.style.display = 'block';

  if (_equityChart) { _equityChart.destroy(); _equityChart = null; }

  const colors = _chartColors();
  const data   = equityCurve.map(d => d.cumulative);
  const labels = equityCurve.map(d => d.date);

  // 양수 구간은 파랑, 음수 구간은 빨강
  const borderColor = data[data.length - 1] >= 0 ? '#2979FF' : '#FF3B30';

  const ctx = canvas.getContext('2d');
  _equityChart = new Chart(ctx, {
    type: 'line',
    data: {
      labels,
      datasets: [{
        label: '누적 손익',
        data,
        borderColor,
        backgroundColor: (context) => {
          const chart = context.chart;
          const { chartArea } = chart;
          if (!chartArea) return 'transparent';
          const grad = chart.ctx.createLinearGradient(0, chartArea.top, 0, chartArea.bottom);
          grad.addColorStop(0,   borderColor === '#2979FF' ? 'rgba(41,121,255,0.18)' : 'rgba(255,59,48,0.15)');
          grad.addColorStop(0.7, borderColor === '#2979FF' ? 'rgba(41,121,255,0.04)' : 'rgba(255,59,48,0.03)');
          grad.addColorStop(1,   'transparent');
          return grad;
        },
        fill: true,
        tension: 0.35,
        borderWidth: 2,
        pointRadius: 0,
        pointHoverRadius: 5,
        pointHoverBackgroundColor: borderColor,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: colors.tooltipBg,
          titleColor: colors.text,
          bodyColor: colors.primary,
          borderColor: colors.border,
          borderWidth: 1,
          callbacks: {
            label: ctx => `누적 손익: ${Math.round(ctx.raw).toLocaleString('ko-KR')}원`,
          },
        },
      },
      scales: {
        x: {
          ticks: { color: colors.text, maxTicksLimit: 8, font: { size: 11 } },
          grid:  { color: colors.grid },
        },
        y: {
          ticks: {
            color: colors.text,
            font: { size: 11 },
            callback: v => v.toLocaleString('ko-KR') + '원',
          },
          grid: { color: colors.grid },
        },
      },
    },
  });
}

// ── 청산 유형 도넛 차트 ───────────────────────────────────────
const EXIT_LABELS = {
  TARGET:     '목표가',
  TARGET_GAP: '갭업 목표',
  STOP:       '손절',
  STOP_GAP:   '갭다운 손절',
  GROUP_SELL: '그룹 청산',
  CLOSE:      '시간 청산',
};
const EXIT_COLORS = ['#00C853', 'var(--green-soft)', '#FF3B30', 'var(--red-soft)', '#7B61FF', '#FFD600'];

function renderExitChart(exitTypes) {
  const canvas = document.getElementById('exit-chart');
  if (!canvas) return;

  const keys = Object.keys(exitTypes);
  if (!keys.length) return;

  if (_exitChart) { _exitChart.destroy(); _exitChart = null; }

  const colors = _chartColors();
  const ctx = canvas.getContext('2d');
  _exitChart = new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: keys.map(k => EXIT_LABELS[k] || k),
      datasets: [{
        data: keys.map(k => exitTypes[k]),
        backgroundColor: keys.map((_, i) => EXIT_COLORS[i % EXIT_COLORS.length]),
        borderWidth: 2,
        borderColor: colors.cardBg,
        hoverOffset: 8,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: true,
      cutout: '65%',
      plugins: {
        legend: {
          display: true,
          position: 'bottom',
          labels: { color: colors.text, font: { size: 11 }, padding: 10, boxWidth: 12 },
        },
        tooltip: {
          backgroundColor: colors.tooltipBg,
          titleColor: colors.text,
          bodyColor: colors.primary,
          borderColor: colors.border,
          borderWidth: 1,
          callbacks: {
            label: ctx => ` ${ctx.label}: ${ctx.raw}건 (${((ctx.raw / ctx.dataset.data.reduce((a,b)=>a+b,0))*100).toFixed(1)}%)`,
          },
        },
      },
    },
  });
}

// ── TOP 거래 테이블 ───────────────────────────────────────────
function showTopTrades(type) {
  const tbody = document.getElementById('top-trades-body');
  if (!_allTrades.length) return;

  const sorted = [..._allTrades].sort((a, b) => {
    const ar = parseFloat(a.pnl_rate || 0);
    const br = parseFloat(b.pnl_rate || 0);
    return type === 'gain' ? br - ar : ar - br;
  }).slice(0, 10);

  const gainBtn = document.getElementById('btn-top-gain');
  const lossBtn = document.getElementById('btn-top-loss');
  if (gainBtn) { gainBtn.className = type === 'gain' ? 'btn btn-primary btn-preset' : 'btn btn-ghost btn-preset'; }
  if (lossBtn) { lossBtn.className = type === 'loss' ? 'btn btn-primary btn-preset' : 'btn btn-ghost btn-preset'; }

  tbody.innerHTML = sorted.map((t, i) => {
    const rate = parseFloat(t.pnl_rate || 0);
    const cls  = rate > 0 ? 'pnl-pos' : rate < 0 ? 'pnl-neg' : 'pnl-zero';
    return `
    <tr style="animation:row-in 0.2s ${i*0.03}s both">
      <td style="font-size:11px;color:var(--text-muted);font-family:var(--font-mono)">${String(t.buy_date).slice(0,10)}</td>
      <td style="font-size:12px;font-family:var(--font-mono)">${esc(t.short_code)}</td>
      <td class="text-right" style="font-size:12px;font-family:var(--font-mono)">${fmtNum(t.buy_price)}</td>
      <td class="text-right" style="font-size:12px;font-family:var(--font-mono)">${fmtNum(t.exit_price)}</td>
      <td class="text-right ${cls}">${(rate >= 0 ? '+' : '') + rate.toFixed(2)}%</td>
      <td>${exitBadge(t.exit_type)}</td>
    </tr>`;
  }).join('');
}

// ── 전체 거래 테이블 ──────────────────────────────────────────
function renderTradeTable(trades) {
  const tbody = document.getElementById('bt-trades-body');
  const countBadge = document.getElementById('bt-trade-count');
  if (countBadge) countBadge.textContent = trades.length;

  if (!trades.length) {
    tbody.innerHTML = `<tr><td colspan="11">${emptyState('📋', '거래 내역 없음', '해당 기간에 매매 신호가 없습니다')}</td></tr>`;
    return;
  }

  tbody.innerHTML = trades.map((t, i) => {
    const rate  = parseFloat(t.pnl_rate || 0);
    const amt   = parseFloat(t.net_pnl  || 0);
    const cls   = rate > 0 ? 'pnl-pos' : rate < 0 ? 'pnl-neg' : 'pnl-zero';
    const rateStr = (rate >= 0 ? '+' : '') + rate.toFixed(2) + '%';
    const amtStr  = (amt  >= 0 ? '+' : '') + Math.round(amt).toLocaleString('ko-KR') + '원';

    return `
    <tr style="animation:row-in 0.2s ${Math.min(i,20)*0.02}s both">
      <td style="font-size:12px;color:var(--text-muted);font-family:var(--font-mono)">${String(t.buy_date ).slice(0,10)}</td>
      <td style="font-size:12px;color:var(--text-muted);font-family:var(--font-mono)">${String(t.sell_date).slice(0,10)}</td>
      <td><div class="stock-cell"><div class="name">${esc(t.short_code)}</div></div></td>
      <td style="font-size:12px">${esc(t.korean_name || '-')}</td>
      <td>${marketBadge(t.market)}</td>
      <td class="text-right" style="font-family:var(--font-mono)">${fmtNum(t.buy_price)}</td>
      <td class="text-right" style="font-family:var(--font-mono)">${fmtNum(t.exit_price)}</td>
      <td class="text-right ${cls}">${rateStr}</td>
      <td class="text-right ${cls}">${amtStr}</td>
      <td>${exitBadge(t.exit_type)}</td>
      <td class="text-center">
        <span class="badge" style="background:rgba(255,255,255,0.05);color:var(--text-secondary);border:1px solid var(--border)">
          ${t.strategy_score || 0}
        </span>
      </td>
    </tr>`;
  }).join('');
}

function filterTrades() {
  const filter  = document.getElementById('exit-filter')?.value || '';
  const filtered = filter ? _allTrades.filter(t => t.exit_type === filter) : _allTrades;
  renderTradeTable(filtered);
}

function exportCSV() {
  if (!_allTrades.length) { toast('다운로드할 데이터가 없습니다', 'warning'); return; }
  const header = '매수일,청산일,종목코드,종목명,시장,매수가,청산가,수익률(%),손익(원),청산유형,점수';
  const rows = _allTrades.map(t => [
    t.buy_date, t.sell_date, t.short_code, (t.korean_name||''),
    (t.market||''), t.buy_price, t.exit_price,
    parseFloat(t.pnl_rate||0).toFixed(2), Math.round(t.net_pnl||0),
    t.exit_type, t.strategy_score||0,
  ].join(','));
  const blob = new Blob(['\uFEFF' + header + '\n' + rows.join('\n')], { type: 'text/csv;charset=utf-8' });
  const url  = URL.createObjectURL(blob);
  const a    = Object.assign(document.createElement('a'), { href: url, download: `backtest_${Date.now()}.csv` });
  a.click();
  URL.revokeObjectURL(url);
  toast('CSV 다운로드 완료', 'success', 'bi-download');
}

// ── 헬퍼 ──────────────────────────────────────────────────────

function _buildEquityCurve(trades) {
  const by = {};
  for (const t of trades) {
    const d = String(t.sell_date || '').slice(0,10);
    if (d) by[d] = (by[d] || 0) + parseFloat(t.net_pnl || 0);
  }
  let cum = 0;
  return Object.keys(by).sort().map(d => {
    cum += by[d];
    return { date: d, daily_pnl: Math.round(by[d]), cumulative: Math.round(cum) };
  });
}

function _buildExitTypes(trades) {
  const et = {};
  for (const t of trades) et[t.exit_type] = (et[t.exit_type] || 0) + 1;
  return et;
}

function _chartColors() {
  const theme = document.documentElement.getAttribute('data-theme') || 'dark';
  if (theme === 'light') {
    return {
      text:      '#718096',
      grid:      'rgba(200,210,220,0.4)',
      primary:   '#1a202c',
      tooltipBg: 'rgba(255,255,255,0.95)',
      border:    '#dde3ee',
      cardBg:    '#ffffff',
    };
  }
  return {
    text:      '#8b9bc4',
    grid:      'rgba(30,45,69,0.5)',
    primary:   '#e2eaf6',
    tooltipBg: '#111827',
    border:    '#1e2d45',
    cardBg:    '#0e1828',
  };
}

function setEl(id, text, color) {
  const el = document.getElementById(id);
  if (!el) return;
  el.textContent = text;
  if (color) el.style.color = color;
}

async function fetchJSON(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

function fmtNum(v) {
  return (parseInt(v) || 0).toLocaleString('ko-KR') + '원';
}

function esc(s) {
  return String(s || '')
    .replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

function marketBadge(market) {
  const m = (market||'').toUpperCase();
  if (m === 'KOSPI')  return `<span class="badge badge-kospi">KOSPI</span>`;
  if (m === 'KOSDAQ') return `<span class="badge badge-kosdaq">KOSDAQ</span>`;
  return `<span class="badge" style="background:var(--bg-hover);color:var(--text-muted)">${esc(market||'-')}</span>`;
}

function exitBadge(type) {
  const MAP = {
    TARGET:     ['목표가',     'reason-TARGET'],
    TARGET_GAP: ['갭업 목표',  'reason-TARGET'],
    STOP:       ['손절',       'reason-STOP'],
    STOP_GAP:   ['갭다운 손절','reason-STOP'],
    GROUP_SELL: ['그룹 청산',  'reason-GROUP_SELL'],
    CLOSE:      ['시간 청산',  'reason-TIME_CLOSE'],
  };
  const [label, cls] = MAP[type] || [type || '-', ''];
  return cls
    ? `<span class="reason-tag ${cls}">${label}</span>`
    : `<span style="color:var(--text-muted);font-size:11px">${esc(label)}</span>`;
}

function emptyState(icon, title, sub = '') {
  return `<div class="empty-state">
    <div class="empty-icon">${icon}</div>
    <div class="empty-title">${esc(title)}</div>
    ${sub ? `<div class="empty-sub">${esc(sub)}</div>` : ''}
  </div>`;
}

function animateCount(id, target) {
  const el = document.getElementById(id);
  if (!el) return;
  const from = parseInt(el.textContent) || 0;
  if (from === target) { el.textContent = target; return; }
  const step = (target - from) / 20;
  let cur = from;
  const tick = setInterval(() => {
    cur += step;
    if ((step > 0 && cur >= target) || (step < 0 && cur <= target)) {
      el.textContent = target; clearInterval(tick);
    } else {
      el.textContent = Math.round(cur);
    }
  }, 30);
}

function toast(msg, type = 'info', icon = 'bi-info-circle') {
  const container = document.getElementById('toast-container');
  const id  = 'toast-' + Date.now();
  const el  = document.createElement('div');
  el.id = id;
  el.className = `toast-item toast-${type}`;
  el.innerHTML = `
    <div class="toast-icon"><i class="bi ${icon}"></i></div>
    <div class="toast-body">${esc(msg)}</div>
    <button class="toast-close" onclick="dismissToast('${id}')">✕</button>`;
  container.appendChild(el);
  setTimeout(() => dismissToast(id), 5000);
}

function dismissToast(id) {
  const el = document.getElementById(id);
  if (!el) return;
  el.classList.add('toast-fade-out');
  setTimeout(() => el.remove(), 300);
}

/* row-in 애니메이션 */
const _style = document.createElement('style');
_style.textContent = `@keyframes row-in{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:translateY(0)}}`;
document.head.appendChild(_style);
