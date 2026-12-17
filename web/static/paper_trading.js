'use strict';

/* ── 초기화 ────────────────────────────────────── */

async function init() {
  await Promise.all([loadDates(), checkKisStatus()]);
  initTheme();
}

async function loadDates() {
  try {
    const res  = await fetch('/api/paper-trade/latest-date');
    const data = await res.json();
    const sel  = document.getElementById('sel-date');
    sel.innerHTML = '';
    if (!data.dates || !data.dates.length) {
      sel.innerHTML = '<option value="">날짜 없음 — 배치 실행 필요</option>';
      return;
    }
    data.dates.forEach(d => {
      const opt = document.createElement('option');
      opt.value = d;
      opt.textContent = d;
      if (d === data.default) opt.selected = true;
      sel.appendChild(opt);
    });
    document.getElementById('run-btn').disabled = false;
  } catch (e) {
    document.getElementById('sel-date').innerHTML = '<option value="">오류 — 서버 확인 필요</option>';
  }
}

async function checkKisStatus() {
  try {
    const res  = await fetch('/api/paper-trade/config-status');
    const data = await res.json();
    renderKisStatus(data);
  } catch (e) {
    document.getElementById('kis-status-rows').innerHTML =
      '<div style="color:var(--text-muted);font-size:11px">상태 확인 실패</div>';
  }
}

function renderKisStatus(data) {
  const rows = document.getElementById('kis-status-rows');
  const guide = document.getElementById('kis-guide');

  if (data.configured) {
    rows.innerHTML = `
      <div class="kis-status-row"><span class="dot-ok"></span>앱 키 등록됨</div>
      <div class="kis-status-row"><span class="dot-ok"></span>계좌 연결됨 (${data.account_hint})</div>
      <div style="margin-top:8px;font-size:10px;color:var(--text-muted)">
        실시간 모의투자: 모니터링 페이지 → <b>env=paper</b> 선택 후 시작
      </div>`;
    guide.style.display = 'none';
  } else {
    const appRow = data.has_app_key
      ? `<div class="kis-status-row"><span class="dot-ok"></span>앱 키 등록됨</div>`
      : `<div class="kis-status-row"><span class="dot-err"></span>앱 키 미설정</div>`;
    const acctRow = data.has_account
      ? `<div class="kis-status-row"><span class="dot-ok"></span>계좌 연결됨</div>`
      : `<div class="kis-status-row"><span class="dot-err"></span>계좌 미설정</div>`;
    rows.innerHTML = appRow + acctRow +
      `<div style="margin-top:6px;font-size:10px;color:var(--orange-soft)">
        DB 시뮬레이션은 지금 바로 실행 가능합니다
      </div>`;
    guide.style.display = 'block';
  }
}

/* ── 시뮬레이션 실행 ────────────────────────────── */

async function runSimulation() {
  const strategy   = document.getElementById('sel-strategy').value;
  const targetDate = document.getElementById('sel-date').value;

  if (!targetDate) { showToast('날짜를 선택하세요', 'warning'); return; }

  document.getElementById('empty-state').style.display   = 'none';
  document.getElementById('result-panel').style.display  = 'none';
  document.getElementById('loading-state').style.display = 'block';
  document.getElementById('run-btn').disabled = true;

  try {
    const res  = await fetch('/api/paper-trade/simulate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ target_date: targetDate, strategy }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ error: res.statusText }));
      throw new Error(err.error || res.statusText);
    }
    const data = await res.json();
    renderResults(data);
  } catch (e) {
    showToast('시뮬레이션 실패: ' + e.message, 'error');
    document.getElementById('loading-state').style.display = 'none';
    document.getElementById('empty-state').style.display   = 'block';
  } finally {
    document.getElementById('run-btn').disabled = false;
  }
}

/* ── 결과 렌더링 ────────────────────────────────── */

function renderResults(data) {
  document.getElementById('loading-state').style.display = 'none';
  document.getElementById('result-panel').style.display  = 'block';

  const s   = data.summary;
  const tp  = (data.target_profit_rate * 100).toFixed(0);
  const sl  = (data.stop_loss_rate * 100).toFixed(0);

  // 파라미터 정보
  document.getElementById('param-info').innerHTML =
    `<span class="param-badge"><i class="bi bi-calendar3" style="margin-right:3px"></i>${data.target_date}</span>` +
    `<span class="param-badge"><i class="bi bi-layers" style="margin-right:3px"></i>${data.strategy_name}</span>` +
    `<span class="param-badge">목표 <b>+${tp}%</b></span>` +
    `<span class="param-badge">손절 <b>${sl}%</b></span>`;

  // 요약 카드
  const pnlClass = s.total_pnl > 0 ? 'bull' : s.total_pnl < 0 ? 'bear' : 'neutral';
  const avgClass = s.avg_pnl_rate > 0 ? 'bull' : s.avg_pnl_rate < 0 ? 'bear' : 'neutral';
  document.getElementById('summary-grid').innerHTML = `
    <div class="sum-card">
      <div class="sum-label">총 거래</div>
      <div class="sum-val neutral">${s.total_trades}</div>
    </div>
    <div class="sum-card">
      <div class="sum-label">승 / 패</div>
      <div class="sum-val neutral">${s.wins}<span style="font-size:13px;font-weight:400;color:var(--text-muted)"> / ${s.losses}</span></div>
    </div>
    <div class="sum-card">
      <div class="sum-label">승률</div>
      <div class="sum-val ${s.win_rate >= 50 ? 'bull' : 'bear'}">${s.win_rate}%</div>
    </div>
    <div class="sum-card">
      <div class="sum-label">평균 수익률</div>
      <div class="sum-val ${avgClass}">${s.avg_pnl_rate > 0 ? '+' : ''}${s.avg_pnl_rate}%</div>
    </div>
    <div class="sum-card">
      <div class="sum-label">총 순손익 (1주)</div>
      <div class="sum-val ${pnlClass}">${s.total_pnl > 0 ? '+' : ''}${s.total_pnl.toLocaleString()}원</div>
    </div>`;

  // 후보 종목 테이블
  document.getElementById('cand-count').textContent  = `${data.candidates.length}건`;
  document.getElementById('cand-date-info').textContent = `기준일: ${data.target_date}`;

  const candBody = document.getElementById('cand-body');
  if (!data.candidates.length) {
    candBody.innerHTML = `<tr><td colspan="9" style="text-align:center;padding:20px;color:var(--text-muted)">선정 후보 없음</td></tr>`;
  } else {
    candBody.innerHTML = data.candidates.map(c => {
      const mktBadge = c.market === 'KOSPI'
        ? '<span class="badge badge-kospi">KOSPI</span>'
        : '<span class="badge badge-kosdaq">KOSDAQ</span>';
      const sig = signalBadge(c.complex_signal);
      const scoreChip = c.strategy_score >= 10
        ? `<span class="score-chip high">${c.strategy_score}점</span>`
        : `<span class="score-chip">${c.strategy_score}점</span>`;
      const rsi = c.rsi_14 != null ? c.rsi_14.toFixed(1) : '—';
      const rank = c.trading_value_rank != null ? `${c.trading_value_rank}위` : '—';
      return `<tr>
        <td><b>${c.korean_name}</b> <span style="font-size:10px;color:var(--text-muted)">${c.short_code}</span></td>
        <td>${mktBadge}</td>
        <td style="text-align:right;font-weight:700">${c.close_price.toLocaleString()}</td>
        <td style="text-align:right;color:var(--bull)">${c.target_price.toLocaleString()}</td>
        <td style="text-align:right;color:var(--bear)">${c.stop_price.toLocaleString()}</td>
        <td style="text-align:right">${scoreChip}</td>
        <td>${sig}</td>
        <td style="text-align:right">${rsi}</td>
        <td style="text-align:right">${rank}</td>
      </tr>`;
    }).join('');
  }

  // 시뮬레이션 결과 테이블
  document.getElementById('trade-count').textContent = `${data.trades.length}건`;
  const tradeBody = document.getElementById('trade-body');
  if (!data.trades.length) {
    tradeBody.innerHTML = `<tr><td colspan="9" style="text-align:center;padding:20px;color:var(--text-muted)">
      ${data.candidates.length > 0 ? '다음 영업일 데이터 없음 — 최근 날짜 선택 시 발생 가능' : '후보 종목 없음'}
    </td></tr>`;
  } else {
    tradeBody.innerHTML = data.trades.map(t => {
      const mktBadge = t.market === 'KOSPI'
        ? '<span class="badge badge-kospi">KOSPI</span>'
        : '<span class="badge badge-kosdaq">KOSDAQ</span>';
      const pnlRate = t.pnl_rate;
      const pnlClass = pnlRate > 0 ? 'pnl-pos' : pnlRate < 0 ? 'pnl-neg' : 'pnl-zero';
      const pnlSign = pnlRate > 0 ? '+' : '';
      const netPnl = t.net_pnl;
      const netClass = netPnl > 0 ? 'pnl-pos' : netPnl < 0 ? 'pnl-neg' : 'pnl-zero';
      const exitBadge = `<span class="exit-${t.exit_type}">${exitLabel(t.exit_type)}</span>`;
      const nextOpen = t.next_day ? t.next_day.open : '—';
      return `<tr>
        <td><b>${t.korean_name}</b> <span style="font-size:10px;color:var(--text-muted)">${t.short_code}</span></td>
        <td>${mktBadge}</td>
        <td style="text-align:right">${Math.round(t.buy_price).toLocaleString()}</td>
        <td style="text-align:right;color:var(--text-secondary)">${nextOpen !== '—' ? Math.round(nextOpen).toLocaleString() : '—'}</td>
        <td style="text-align:right;font-weight:700">${Math.round(t.exit_price).toLocaleString()}</td>
        <td style="text-align:right" class="${pnlClass}">${pnlSign}${pnlRate.toFixed(2)}%</td>
        <td style="text-align:right" class="${netClass}">${netPnl > 0 ? '+' : ''}${Math.round(netPnl).toLocaleString()}원</td>
        <td>${exitBadge}</td>
        <td style="font-size:11px;color:var(--text-muted)">${t.sell_date || '—'}</td>
      </tr>`;
    }).join('');
  }
}

/* ── 헬퍼 ────────────────────────────────────────── */

function signalBadge(sig) {
  if (!sig) return '<span style="color:var(--text-muted);font-size:10px">—</span>';
  const map = {
    STRONG_BUY:  ['sig-STRONG_BUY',  '강한매수'],
    BUY:         ['sig-BUY',         '매수'],
    NEUTRAL:     ['sig-null',        '중립'],
    SELL:        ['sig-SELL',        '매도'],
    STRONG_SELL: ['sig-STRONG_SELL', '강한매도'],
  };
  const [cls, lbl] = map[sig] || ['sig-null', sig];
  return `<span class="${cls}">${lbl}</span>`;
}

function exitLabel(type) {
  const map = {
    TARGET:     '목표 달성',
    TARGET_GAP: '갭업 목표',
    STOP:       '손절',
    STOP_GAP:   '갭다운 손절',
    CLOSE:      '종가 청산',
    GROUP_SELL: '그룹 강제',
  };
  return map[type] || type;
}

function showToast(msg, type = 'info') {
  const c   = document.getElementById('toast-container');
  const el  = document.createElement('div');
  const col = type === 'error' ? '#FF3B30' : type === 'warning' ? 'var(--orange-soft)' : '#2979FF';
  el.style.cssText = `
    background:var(--bg-card);border:1px solid ${col};border-left:3px solid ${col};
    padding:10px 14px;border-radius:6px;font-size:12px;color:var(--text-primary);
    margin-bottom:8px;animation:fadeIn .2s ease;`;
  el.textContent = msg;
  c.appendChild(el);
  setTimeout(() => el.remove(), 3500);
}

/* ── 테마 ────────────────────────────────────────── */
function initTheme() {
  const t = localStorage.getItem('theme') || 'dark';
  document.documentElement.setAttribute('data-theme', t);
  document.getElementById('theme-icon').className =
    t === 'dark' ? 'bi bi-sun-fill' : 'bi bi-moon-fill';
}
function toggleTheme() {
  const t = document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
  document.documentElement.setAttribute('data-theme', t);
  localStorage.setItem('theme', t);
  document.getElementById('theme-icon').className =
    t === 'dark' ? 'bi bi-sun-fill' : 'bi bi-moon-fill';
}

document.addEventListener('DOMContentLoaded', init);
