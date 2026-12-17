/* ============================================================
   머신러닝 (ml_trading) 화면
   학습·백테스트는 몇 분이 걸린다. 시작만 시키고 상태를 폴링한다.
   ============================================================ */

let _mlTab = 'train';
let _mlView = 'result';
let _mlStatus = null;
let _mlTimer = null;

document.addEventListener('DOMContentLoaded', async () => {
  _applyThemeIcon();
  renderForm();
  await refreshStatus();
  // 돌고 있을 때만 자주 본다. 놀고 있는데 3초마다 두드리면 로그만 쌓인다.
  setInterval(() => { if (!document.hidden) refreshStatus(); }, 5000);
});

// ── 상태 ───────────────────────────────────────────────────────
async function refreshStatus() {
  try {
    _mlStatus = await fetchJSON('/api/ml/status');
  } catch (e) {
    document.getElementById('ml-state').innerHTML =
      `<span class="ml-dot err"></span><span>상태 조회 실패: ${esc(String(e))}</span>`;
    return;
  }
  const s = _mlStatus.state || {};
  const cls = s.error ? 'err' : (s.running ? 'run' : (s.finished_at ? 'ok' : ''));
  const bits = [`<span class="ml-dot ${cls}"></span><span>${esc(s.message || '대기 중')}</span>`];
  if (s.job) bits.push(`<span>작업 <b>${esc(s.job)}</b></span>`);
  if (s.started_at) bits.push(`<span>시작 ${esc(fmtTime(s.started_at))}</span>`);
  if (s.finished_at) bits.push(`<span>종료 ${esc(fmtTime(s.finished_at))}</span>`);
  if (!_mlStatus.available) bits.push(`<span style="color:var(--bull)">lightgbm 미탑재</span>`);
  if (s.error) bits.push(`<span style="color:var(--bull)">${esc(s.error)}</span>`);
  document.getElementById('ml-state').innerHTML = bits.join('');

  // 막 끝났으면 결과를 가져온다
  if (!s.running && _mlView === 'result') loadResult();
}

// ── 좌측 폼 ────────────────────────────────────────────────────
function mlTab(t) {
  _mlTab = t;
  document.getElementById('tab-train').classList.toggle('active', t === 'train');
  document.getElementById('tab-backtest').classList.toggle('active', t === 'backtest');
  renderForm();
}

function renderForm() {
  const box = document.getElementById('ml-form');
  const common = `
    <div class="ml-field">
      <label for="f-stocks">종목코드 (쉼표 구분)</label>
      <input id="f-stocks" type="text" placeholder="비우면 전체 — 005930,000660">
      <div class="ml-hint">전체로 돌리면 오래 걸립니다. 처음엔 몇 종목으로 확인하세요.</div>
    </div>
    <div class="ml-field">
      <label for="f-start">시작일</label>
      <input id="f-start" type="date">
    </div>
    <div class="ml-field">
      <label for="f-end">종료일</label>
      <input id="f-end" type="date">
    </div>`;

  if (_mlTab === 'train') {
    box.innerHTML = `
      <div class="ml-title">학습</div>
      ${common}
      <div class="ml-field">
        <label for="f-save">모델 저장 경로</label>
        <input id="f-save" type="text" value="ml_trading/saved_models/lgbm_model.pkl">
      </div>
      <label class="ml-check"><input type="checkbox" id="f-cv" checked> 시계열 교차검증 (5 fold)</label>
      <label class="ml-check"><input type="checkbox" id="f-savepred"> 예측을 DB에 저장 (tb_ml_predictions)</label>
      <button class="btn btn-primary" id="ml-run" onclick="mlRun('train')" style="width:100%;margin-top:8px">
        <i class="bi bi-play-fill"></i> 학습 시작
      </button>`;
  } else {
    box.innerHTML = `
      <div class="ml-title">백테스트</div>
      <div class="ml-field">
        <label for="f-model">모델 경로</label>
        <input id="f-model" type="text" placeholder="비우면 그 자리에서 학습">
        <div class="ml-hint">저장된 모델 탭에서 경로를 복사할 수 있습니다.</div>
      </div>
      ${common}
      <div class="ml-field">
        <label for="f-ratio">학습 데이터 비율</label>
        <input id="f-ratio" type="number" step="0.05" min="0.1" max="0.95" value="0.7">
      </div>
      <div class="ml-field">
        <label for="f-capital">초기 자본금 (원)</label>
        <input id="f-capital" type="number" step="1000000" value="100000000">
      </div>
      <label class="ml-check"><input type="checkbox" id="f-savetrades"> 거래 기록을 DB에 저장</label>
      <button class="btn btn-primary" id="ml-run" onclick="mlRun('backtest')" style="width:100%;margin-top:8px">
        <i class="bi bi-play-fill"></i> 백테스트 시작
      </button>`;
  }
}

// ── 실행 ───────────────────────────────────────────────────────
async function mlRun(job) {
  const btn = document.getElementById('ml-run');
  btn.disabled = true;
  btn.innerHTML = '<i class="bi bi-arrow-repeat spin"></i> 시작하는 중...';

  const body = {
    stocks:     document.getElementById('f-stocks').value || null,
    start_date: document.getElementById('f-start').value || null,
    end_date:   document.getElementById('f-end').value || null,
  };
  if (job === 'train') {
    body.save_path = document.getElementById('f-save').value;
    body.cross_validate = document.getElementById('f-cv').checked;
    body.save_predictions = document.getElementById('f-savepred').checked;
  } else {
    body.model_path = document.getElementById('f-model').value || null;
    body.train_ratio = parseFloat(document.getElementById('f-ratio').value);
    body.initial_capital = parseFloat(document.getElementById('f-capital').value);
    body.save_trades = document.getElementById('f-savetrades').checked;
  }

  try {
    const res = await fetch(`/api/ml/${job}`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    const data = await res.json();
    if (!res.ok) {
      toast(data.error || `HTTP ${res.status}`, 'error', 'bi-exclamation-triangle');
    } else {
      toast(`${job === 'train' ? '학습' : '백테스트'}을 시작했습니다`, 'success', 'bi-play-circle');
      _mlView = 'result';
      mlView('result');
    }
  } catch (e) {
    toast(String(e), 'error', 'bi-exclamation-triangle');
  } finally {
    btn.disabled = false;
    btn.innerHTML = `<i class="bi bi-play-fill"></i> ${job === 'train' ? '학습' : '백테스트'} 시작`;
    refreshStatus();
  }
}

// ── 우측 보기 ──────────────────────────────────────────────────
function mlView(v) {
  _mlView = v;
  ['result', 'pred', 'models'].forEach(k =>
    document.getElementById(`view-${k}`)?.classList.toggle('active', k === v));
  if (v === 'result') loadResult();
  else if (v === 'pred') loadPredictions();
  else renderModels();
}

async function loadResult() {
  const box = document.getElementById('ml-body');
  let data;
  try {
    data = await fetchJSON('/api/ml/result');
  } catch (e) {
    box.innerHTML = `<div class="ml-warn">${esc(String(e))}</div>`;
    return;
  }
  const r = data.result;
  if (!r) {
    box.innerHTML = `<div class="ml-note">아직 실행 결과가 없습니다. 왼쪽에서 학습이나 백테스트를 시작하세요.</div>`;
    return;
  }
  const res = r.result || {};
  const metrics = [];
  const push = (label, value) => { if (value !== undefined && value !== null) metrics.push({ label, value }); };

  if (r.job === 'train') {
    push('학습 표본', fmtInt(res.train_size));
    push('검증 표본', fmtInt(res.val_size));
    push('피처 수', fmtInt(res.feature_count));
    push('종목 수', fmtInt(res.stocks_count));
    push('기간', res.date_range);
    if (res.cv_result) {
      push('CV 정확도', fmtPct(res.cv_result.accuracy_mean));
      push('CV F1(macro)', fmt4(res.cv_result.f1_macro_mean));
    }
    if (res.train_result) push('검증 정확도', fmtPct(res.train_result.val_accuracy));
  } else {
    const p = res.performance || {};
    push('총 수익률', fmtPct(p.total_return));
    push('연환산 수익률', fmtPct(p.annual_return));
    push('샤프', fmt4(p.sharpe_ratio));
    push('최대 낙폭', fmtPct(p.max_drawdown));
    push('승률', fmtPct(p.win_rate));
    push('거래 수', fmtInt(p.total_trades ?? res.total_trades));
  }

  box.innerHTML = `
    <div class="ml-note" style="margin-bottom:12px">
      작업 <b>${esc(r.job)}</b> · 완료 ${esc(fmtTime(r.finished_at))}
    </div>
    ${metrics.length ? `<div class="metric-grid">${metrics.map(m => `
      <div class="metric">
        <div class="metric-label">${esc(m.label)}</div>
        <div class="metric-value">${esc(String(m.value))}</div>
      </div>`).join('')}</div>` : ''}
    <div class="ml-result"><pre>${esc(JSON.stringify(res, null, 2))}</pre></div>`;
}

async function loadPredictions() {
  const box = document.getElementById('ml-body');
  box.innerHTML = `<div class="ml-note">불러오는 중…</div>`;
  let data;
  try {
    data = await fetchJSON('/api/ml/predictions?limit=300');
  } catch (e) {
    box.innerHTML = `<div class="ml-warn">${esc(String(e))}</div>`;
    return;
  }
  if (!data.count) {
    box.innerHTML = `<div class="ml-note">${esc(data.note || '예측 결과가 없습니다. 학습 시 "예측을 DB에 저장" 을 켜세요.')}</div>`;
    return;
  }
  box.innerHTML = `
    <div class="ml-note" style="margin-bottom:12px">${data.count}건</div>
    <div class="table-wrap">
      <table class="data-table">
        <thead><tr>
          <th>예측일</th><th>종목</th><th>종목명</th><th>신호</th><th>상승확률</th><th>클래스</th>
        </tr></thead>
        <tbody>
          ${data.data.map(r => `
            <tr>
              <td>${esc(r.prediction_date)}</td>
              <td>${esc(r.short_code)}</td>
              <td>${esc(r.korean_name || '—')}</td>
              <td>${signalTag(r.signal)}</td>
              <td>${r.prob_up != null ? (r.prob_up * 100).toFixed(1) + '%' : '—'}</td>
              <td>${esc(String(r.predicted_class))}</td>
            </tr>`).join('')}
        </tbody>
      </table>
    </div>`;
}

function renderModels() {
  const box = document.getElementById('ml-body');
  const models = _mlStatus?.models || [];
  if (!models.length) {
    box.innerHTML = `<div class="ml-note">저장된 모델이 없습니다. 학습을 한 번 돌리면 여기에 나옵니다.</div>`;
    return;
  }
  box.innerHTML = models.map(m => `
    <div class="model-row">
      <span><b style="color:var(--text-primary)">${esc(m.name)}</b> <span style="opacity:.7">${esc(m.path)}</span></span>
      <span>${m.size_mb}MB · ${esc(m.modified)}</span>
    </div>`).join('');
}

function signalTag(s) {
  const color = s === 'BUY' ? 'var(--green)' : s === 'SELL' ? 'var(--bull)' : 'var(--text-muted)';
  return `<span style="color:${color};font-weight:600">${esc(s || '—')}</span>`;
}

// ── 유틸 (페이지 자립) ─────────────────────────────────────────
function fmtInt(v) { return v != null ? Number(v).toLocaleString('ko-KR') : '—'; }
function fmt4(v) { return typeof v === 'number' ? v.toFixed(4) : (v ?? '—'); }
function fmtPct(v) { return typeof v === 'number' ? (Math.abs(v) <= 1 ? (v * 100).toFixed(2) : v.toFixed(2)) + '%' : (v ?? '—'); }
function fmtTime(s) { return s ? String(s).replace('T', ' ').slice(0, 19) : '—'; }

function toggleTheme() {
  const cur = document.documentElement.getAttribute('data-theme') || 'dark';
  const next = cur === 'dark' ? 'light' : 'dark';
  document.documentElement.setAttribute('data-theme', next);
  localStorage.setItem('theme', next);
  _applyThemeIcon();
}
function _applyThemeIcon() {
  const icon = document.getElementById('theme-icon');
  if (!icon) return;
  const t = document.documentElement.getAttribute('data-theme') || 'dark';
  icon.className = t === 'dark' ? 'bi bi-sun-fill' : 'bi bi-moon-stars-fill';
}

async function fetchJSON(url) {
  const res = await fetch(url);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
  return data;
}

function esc(s) {
  return String(s ?? '').replace(/[&<>"']/g, c =>
    ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

function toast(msg, type = 'info', icon = 'bi-info-circle') {
  let wrap = document.getElementById('toast-wrap');
  if (!wrap) {
    wrap = document.createElement('div');
    wrap.id = 'toast-wrap';
    wrap.style.cssText = 'position:fixed;right:18px;bottom:18px;z-index:9999;display:flex;flex-direction:column;gap:8px';
    document.body.appendChild(wrap);
  }
  const el = document.createElement('div');
  el.style.cssText = 'background:var(--bg-card);border:1px solid var(--border);border-radius:8px;padding:9px 13px;font-size:12px;color:var(--text-primary)';
  el.innerHTML = `<i class="bi ${icon}"></i> ${esc(msg)}`;
  wrap.appendChild(el);
  setTimeout(() => el.remove(), 2600);
}
