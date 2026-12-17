/* ============================================================
   성과 분석 페이지 스크립트
   ============================================================ */

let _period  = 90;
let _charts  = {};

// ── 초기화 ─────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  _applyThemeIcon();
  loadAnalytics();
});

// ── 기간 선택 ──────────────────────────────────────────────────
function setPeriod(p) {
  _period = p;
  document.querySelectorAll('.period-btn').forEach(b => b.classList.remove('active'));
  document.getElementById(`p-${p}`)?.classList.add('active');
  loadAnalytics();
}

// ── 데이터 로드 ────────────────────────────────────────────────
async function loadAnalytics() {
  try {
    const data = await fetchJSON(`/api/analytics/data?period=${_period}`);
    if (data.error) { toast(data.error, 'danger', 'bi-exclamation-circle'); return; }
    renderSummary(data.summary, data.period);
    renderCumulativeChart(data.daily);
    renderDailyChart(data.daily);
    renderReasonChart(data.by_reason);
    renderMonthlyTable(data.monthly);
    renderTopTable(data.top_stocks);
  } catch (e) {
    toast(`분석 데이터 로드 실패: ${e.message}`, 'danger', 'bi-exclamation-circle');
  }
}

// ── 요약 카드 렌더 ─────────────────────────────────────────────
function renderSummary(s, period) {
  if (!s || s.total_trades == null) {
    document.getElementById('summary-grid').innerHTML =
      `<div style="grid-column:1/-1;text-align:center;padding:40px;color:var(--text-muted)">
        <i class="bi bi-inbox" style="font-size:32px;display:block;margin-bottom:8px;opacity:.3"></i>
        해당 기간에 거래 이력이 없습니다
      </div>`;
    return;
  }

  const total = s.total_trades || 0;
  const wins  = s.win_count || 0;
  const wr    = total > 0 ? (wins / total * 100).toFixed(1) : '0.0';
  const pnl   = s.total_pnl || 0;
  const avg   = s.avg_pct || 0;
  const best  = s.best_pct || 0;
  const worst = s.worst_pct || 0;

  // Profit Factor = avg_win / |avg_loss|
  const awp = Math.abs(s.avg_win_pct || 0);
  const alp = Math.abs(s.avg_loss_pct || 0);
  const pf  = alp > 0 ? (awp / alp).toFixed(2) : '—';

  const cards = [
    { label: '총 거래수', value: `${total}건`, sub: `${period.start} ~ ${period.end}`, cls: 'sc-neutral' },
    { label: '승률',      value: `${wr}%`,     sub: `${wins}승 ${total - wins}패`,     cls: parseFloat(wr) >= 50 ? 'sc-bull' : 'sc-bear' },
    { label: '누적 손익', value: fmtMoney(pnl), sub: `평균 ${avg >= 0 ? '+' : ''}${avg.toFixed(2)}%`, cls: pnl >= 0 ? 'sc-bull' : 'sc-bear' },
    { label: '평균 수익률', value: `${avg >= 0 ? '+' : ''}${avg.toFixed(2)}%`, sub: `최대 +${best.toFixed(2)}%`, cls: avg >= 0 ? 'sc-bull' : 'sc-bear' },
    { label: '최대 손실률', value: `${worst.toFixed(2)}%`, sub: `평균 손실 ${(s.avg_loss_pct||0).toFixed(2)}%`, cls: 'sc-bear' },
    { label: 'Profit Factor', value: pf, sub: `승 평균 +${awp.toFixed(2)}%`, cls: parseFloat(pf) >= 1 ? 'sc-bull' : 'sc-bear' },
  ];

  document.getElementById('summary-grid').innerHTML = cards.map(c => `
    <div class="summary-card">
      <div class="sc-label">${c.label}</div>
      <div class="sc-value ${c.cls}">${c.value}</div>
      <div class="sc-sub">${c.sub}</div>
    </div>`).join('');
}

// ── 누적 손익 라인 차트 ────────────────────────────────────────
function renderCumulativeChart(daily) {
  const ctx = document.getElementById('chart-cumulative');
  if (!ctx) return;
  _charts.cumulative?.destroy();

  const dark = isDark();
  const labels  = daily.map(d => d.date);
  const values  = daily.map(d => d.cum_pnl);
  const lastVal = values[values.length - 1] ?? 0;
  const color   = lastVal >= 0 ? '#FF3B30' : '#2979FF';

  _charts.cumulative = new Chart(ctx, {
    type: 'line',
    data: {
      labels,
      datasets: [{
        data: values,
        borderColor: color,
        backgroundColor: lastVal >= 0 ? 'rgba(255,59,48,.08)' : 'rgba(41,121,255,.08)',
        borderWidth: 2,
        pointRadius: daily.length > 60 ? 0 : 3,
        pointHoverRadius: 5,
        fill: true,
        tension: 0.3,
      }]
    },
    options: {
      responsive: true,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: ctx => `누적: ${fmtMoney(ctx.raw)}원  (거래${daily[ctx.dataIndex]?.trade_count}건)`,
          }
        }
      },
      scales: {
        x: { ticks: { color: dark ? '#6b7fa0' : '#9aabb5', maxTicksLimit: 8 }, grid: { display: false } },
        y: { ticks: { color: dark ? '#6b7fa0' : '#9aabb5',
                      callback: v => fmtMoney(v) + '원' },
             grid: { color: dark ? 'rgba(255,255,255,.04)' : 'rgba(0,0,0,.05)' } }
      }
    }
  });
}

// ── 일별 손익 바 차트 ─────────────────────────────────────────
function renderDailyChart(daily) {
  const ctx = document.getElementById('chart-daily');
  if (!ctx) return;
  _charts.daily?.destroy();

  const dark = isDark();
  _charts.daily = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: daily.map(d => d.date),
      datasets: [{
        data: daily.map(d => d.daily_pnl),
        backgroundColor: daily.map(d => d.daily_pnl >= 0 ? 'rgba(255,59,48,.7)' : 'rgba(41,121,255,.7)'),
        borderRadius: 3,
        borderSkipped: false,
      }]
    },
    options: {
      responsive: true,
      plugins: { legend: { display: false },
        tooltip: { callbacks: { label: c => `${fmtMoney(c.raw)}원` } }
      },
      scales: {
        x: { ticks: { color: dark ? '#6b7fa0' : '#9aabb5', maxTicksLimit: 10 }, grid: { display: false } },
        y: { ticks: { color: dark ? '#6b7fa0' : '#9aabb5', callback: v => fmtMoney(v) },
             grid: { color: dark ? 'rgba(255,255,255,.04)' : 'rgba(0,0,0,.05)' } }
      }
    }
  });
}

// ── 청산 사유 도넛 차트 ────────────────────────────────────────
const REASON_META = {
  TARGET:     { label: '목표가 청산', color: '#00C853', icon: 'bi-check-circle-fill' },
  STOP:       { label: '손절 청산',   color: '#FF3B30', icon: 'bi-x-circle-fill' },
  TIME_CLOSE: { label: '시간 청산',   color: '#2979FF', icon: 'bi-clock-fill' },
  MANUAL:     { label: '수동 청산',   color: '#FFD600', icon: 'bi-hand-index-fill' },
  UNKNOWN:    { label: '미확인',      color: '#6b7fa0', icon: 'bi-question-circle-fill' },
};

function renderReasonChart(reasons) {
  const ctx = document.getElementById('chart-reason');
  if (!ctx) return;
  _charts.reason?.destroy();

  const labels = reasons.map(r => REASON_META[r.sell_reason]?.label ?? r.sell_reason);
  const counts = reasons.map(r => r.cnt);
  const colors = reasons.map(r => REASON_META[r.sell_reason]?.color ?? '#888');

  _charts.reason = new Chart(ctx, {
    type: 'doughnut',
    data: { labels, datasets: [{ data: counts, backgroundColor: colors, borderWidth: 0, hoverOffset: 6 }] },
    options: {
      responsive: true,
      cutout: '65%',
      plugins: { legend: { display: false },
        tooltip: { callbacks: { label: c => `${c.label}: ${c.raw}건 (${(c.raw / counts.reduce((a,b)=>a+b,0)*100).toFixed(1)}%)` } }
      }
    }
  });

  const total = counts.reduce((a,b) => a+b, 0);
  document.getElementById('reason-legend').innerHTML = reasons.map(r => {
    const m   = REASON_META[r.sell_reason] ?? REASON_META.UNKNOWN;
    const pct = total > 0 ? (r.cnt / total * 100).toFixed(1) : 0;
    return `
      <div style="display:flex;align-items:center;justify-content:space-between;font-size:11px">
        <span style="display:flex;align-items:center;gap:5px">
          <span style="width:8px;height:8px;border-radius:50%;background:${m.color};flex-shrink:0"></span>
          ${m.label}
        </span>
        <span style="color:var(--text-secondary)">${r.cnt}건 (${pct}%)</span>
      </div>`;
  }).join('');
}

// ── 월별 테이블 ────────────────────────────────────────────────
function renderMonthlyTable(monthly) {
  const tbody = document.getElementById('monthly-body');
  if (!monthly.length) {
    tbody.innerHTML = `<tr><td colspan="5" style="text-align:center;padding:20px;color:var(--text-muted)">데이터 없음</td></tr>`;
    return;
  }
  tbody.innerHTML = [...monthly].reverse().map(m => {
    const wr  = m.trade_count > 0 ? (m.win_count / m.trade_count * 100).toFixed(1) : '0.0';
    const cls = m.monthly_pnl >= 0 ? 'pnl-positive' : 'pnl-negative';
    return `<tr>
      <td>${m.month}</td>
      <td>${m.trade_count}건</td>
      <td>${wr}%</td>
      <td class="${cls}">${fmtMoney(m.monthly_pnl)}원</td>
      <td class="${cls}">${m.avg_pct >= 0 ? '+' : ''}${parseFloat(m.avg_pct).toFixed(2)}%</td>
    </tr>`;
  }).join('');
}

// ── 상위 종목 테이블 ───────────────────────────────────────────
function renderTopTable(stocks) {
  const tbody = document.getElementById('top-body');
  if (!stocks.length) {
    tbody.innerHTML = `<tr><td colspan="4" style="text-align:center;padding:20px;color:var(--text-muted)">데이터 없음</td></tr>`;
    return;
  }
  tbody.innerHTML = stocks.slice(0, 10).map(s => {
    const wr  = s.trade_count > 0 ? (s.win_count / s.trade_count * 100).toFixed(0) : '0';
    const cls = s.total_pnl >= 0 ? 'pnl-positive' : 'pnl-negative';
    return `<tr style="cursor:pointer" onclick="openChart('${esc(s.short_code)}','${esc(s.korean_name||'')}')">
      <td>
        <div style="font-weight:600">${esc(s.korean_name || s.short_code)}</div>
        <div style="font-size:10px;color:var(--text-muted)">${esc(s.short_code)} · ${s.trade_count}건</div>
      </td>
      <td>${s.trade_count}건</td>
      <td>${wr}%</td>
      <td class="${cls}">${fmtMoney(s.total_pnl)}원</td>
    </tr>`;
  }).join('');
}

function openChart(code, name) {
  window.open(`/chart?code=${encodeURIComponent(code)}&name=${encodeURIComponent(name)}`, '_blank');
}

// ── 테마 ───────────────────────────────────────────────────────
function isDark() {
  return document.documentElement.getAttribute('data-theme') !== 'light';
}

function toggleTheme() {
  const next = isDark() ? 'light' : 'dark';
  document.documentElement.setAttribute('data-theme', next);
  localStorage.setItem('theme', next);
  _applyThemeIcon();
  // 차트 재렌더 (테마 색상 적용)
  loadAnalytics();
}

function _applyThemeIcon() {
  const icon = document.getElementById('theme-icon');
  if (icon) icon.className = isDark() ? 'bi bi-sun-fill' : 'bi bi-moon-fill';
}

// ── 유틸 ───────────────────────────────────────────────────────
async function fetchJSON(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

function fmtMoney(v) {
  const n = Math.round(parseFloat(v) || 0);
  return n.toLocaleString('ko-KR');
}

function esc(s) {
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
