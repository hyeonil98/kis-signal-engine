/* ============================================================
   배치 관리 페이지 스크립트
   ============================================================ */

const DOMESTIC_STEPS = ['download', 'daily', 'technical', 'minute', 'backfill', 'history'];
const OVERSEAS_STEPS = ['futures', 'futures_master', 'options_master', 'futures_minute'];

let _stepMeta    = {};   // { id: description }
let _pollTimer   = null;
let _elapsedTimer= null;
let _startTime   = null;

document.addEventListener('DOMContentLoaded', () => {
  _applyThemeIcon();
  loadSteps();
  loadHistory();
  loadCron();
  pollStatusOnce();
});

// ── 테마 토글 ─────────────────────────────────────────────────
// ── 폴링 (탭이 보일 때만) ──────────────────────────────────────
// 배치 진행 폴링은 2초 주기다. 탭을 숨겨도 계속 돌면 서버에 불필요한 부하가 쌓인다.
// (main.js 에 같은 이름의 헬퍼가 있지만 이 화면은 batch.js 만 싣는다)
function pollWhenVisible(fn, ms) {
  const id = setInterval(() => { if (!document.hidden) fn(); }, ms);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) fn(); });
  return id;
}

function toggleTheme() {
  const html = document.documentElement;
  const next = (html.getAttribute('data-theme') || 'dark') === 'dark' ? 'light' : 'dark';
  html.setAttribute('data-theme', next);
  localStorage.setItem('theme', next);
  _applyThemeIcon();
}
function _applyThemeIcon() {
  const theme = document.documentElement.getAttribute('data-theme') || 'dark';
  const icon  = document.getElementById('theme-icon');
  if (icon) icon.className = theme === 'dark' ? 'bi bi-sun-fill' : 'bi bi-moon-fill';
}

// ── 단계 카탈로그 로드 ────────────────────────────────────────
async function loadSteps() {
  try {
    const data = await fetchJSON('/api/batch/steps');
    _stepMeta = {};
    data.steps.forEach(s => { _stepMeta[s.id] = s.description; });

    const domestic = document.getElementById('steps-domestic');
    const overseas = document.getElementById('steps-overseas');
    domestic.innerHTML = DOMESTIC_STEPS.map(s => stepRow(s, data.default_steps.includes(s))).join('');
    overseas.innerHTML = OVERSEAS_STEPS.map(s => stepRow(s, false)).join('');
  } catch (e) {
    toast('단계 목록 로드 실패: ' + e.message, 'danger');
  }
}

function stepRow(id, checked) {
  const desc = esc(_stepMeta[id] || '');
  return `
    <label class="step-check-row" for="step-${id}">
      <input type="checkbox" id="step-${id}" value="${id}" ${checked ? 'checked' : ''}>
      <span class="step-id">${id}</span>
      <span class="step-desc">${desc}</span>
    </label>`;
}

function selectPreset(type) {
  const all = [...DOMESTIC_STEPS, ...OVERSEAS_STEPS];
  const defaults = ['download', 'daily', 'technical'];
  all.forEach(id => {
    const el = document.getElementById(`step-${id}`);
    if (!el) return;
    if (type === 'all')      el.checked = true;
    else if (type === 'none') el.checked = false;
    else if (type === 'default') el.checked = defaults.includes(id);
  });
}

function toggleAdvanced() {
  document.getElementById('adv-options').classList.toggle('show');
}

function getSelectedSteps() {
  const all = [...DOMESTIC_STEPS, ...OVERSEAS_STEPS];
  return all.filter(id => document.getElementById(`step-${id}`)?.checked);
}

// ── 배치 실행 ─────────────────────────────────────────────────
async function runBatch() {
  const steps = getSelectedSteps();
  if (!steps.length) {
    toast('실행할 단계를 하나 이상 선택하세요', 'danger', 'bi-exclamation-triangle');
    return;
  }

  const codesRaw = document.getElementById('opt-codes').value.trim();
  const payload = {
    steps,
    market:            document.getElementById('opt-market').value,
    full:              document.getElementById('opt-full').checked,
    dry_run:           document.getElementById('opt-dry-run').checked,
    continue_on_error: document.getElementById('opt-continue').checked,
    codes:             codesRaw ? codesRaw.split(/\s+/) : null,
    backfill_start:    document.getElementById('opt-backfill-start').value || null,
    history_start:     document.getElementById('opt-history-start').value || null,
    backfill_code:     document.getElementById('opt-backfill-code').value.trim() || null,
    limit:             document.getElementById('opt-limit').value ? parseInt(document.getElementById('opt-limit').value) : null,
    all_futures:       document.getElementById('opt-all-futures').checked,
    options_type:      document.getElementById('opt-options-type').value,
    unit:              parseInt(document.getElementById('opt-unit').value) || 1,
  };

  try {
    const res  = await fetch('/api/batch/run', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const data = await res.json();

    if (data.status === 'already_running') {
      toast('이미 실행 중인 배치가 있습니다', 'warning', 'bi-hourglass-split');
      return;
    }

    const btn = document.getElementById('batch-run-btn');
    btn.disabled  = true;
    btn.innerHTML = '<div class="spinner" style="width:14px;height:14px;border-width:2px;margin-right:6px"></div>실행 중...';

    document.getElementById('batch-status-box').style.display = 'block';
    document.getElementById('batch-status-msg').textContent   = `${steps.join(' → ')} 실행 시작...`;

    document.getElementById('batch-progress-body').innerHTML =
      steps.map(s => progressRow({ step: s, status: 'PENDING' })).join('');

    _startTime = Date.now();
    _startElapsedTimer();
    clearInterval(_pollTimer);
    _pollTimer = pollWhenVisible(pollStatus, 2000);

    toast(`배치 실행 시작 · ${steps.join(', ')}`, 'info', 'bi-play-fill');
  } catch (e) {
    toast('실행 요청 실패: ' + e.message, 'danger', 'bi-exclamation-triangle');
  }
}

async function pollStatusOnce() {
  try {
    const data = await fetchJSON('/api/batch/status');
    // 안 돌고 있어도 **종목 진행률과 이어하기 안내는 그려야 한다.**
    // 중단된 수집이 남아 있다는 사실을 이 화면 말고는 알 길이 없다.
    renderCollection(data.collection);
    if (data.running) {
      const btn = document.getElementById('batch-run-btn');
      btn.disabled  = true;
      btn.innerHTML = '<div class="spinner" style="width:14px;height:14px;border-width:2px;margin-right:6px"></div>실행 중...';
      document.getElementById('batch-status-box').style.display = 'block';
      document.getElementById('batch-status-msg').textContent   = data.message || '실행 중...';
      renderProgress(data);
      _startTime = data.started_at ? new Date(data.started_at).getTime() : Date.now();
      _startElapsedTimer();
      clearInterval(_pollTimer);
      _pollTimer = pollWhenVisible(pollStatus, 2000);
    }
  } catch { /* silent */ }
}

async function pollStatus() {
  try {
    const data = await fetchJSON('/api/batch/status');
    const msgEl = document.getElementById('batch-status-msg');
    if (msgEl) msgEl.textContent = data.message || '실행 중...';
    renderProgress(data);

    if (!data.running) {
      clearInterval(_pollTimer);
      clearInterval(_elapsedTimer);
      const btn = document.getElementById('batch-run-btn');
      btn.disabled  = false;
      btn.innerHTML = '<i class="bi bi-play-fill me-1"></i>배치 실행';

      const hasFail = (data.steps || []).some(s => s.status === 'FAIL');
      if (hasFail) {
        toast('배치 완료 (일부 실패)', 'warning', 'bi-exclamation-triangle');
      } else {
        toast('배치 실행 완료', 'success', 'bi-check-circle-fill');
      }
      loadHistory();
    }
  } catch { /* silent */ }
}

/**
 * 종목 단위 진행을 그린다.
 *
 * 단계(step) 단위 표시만 있으면 몇 시간짜리 수집이 "실행 중..." 한 줄로만 보인다.
 * 도는 건지 멈춘 건지 구분이 안 돼서 실제로 여러 번 헷갈렸다.
 * 이 값은 서버가 **DB 에서** 읽어 주므로 컨테이너를 재시작해도 이어진다.
 */
function renderCollection(col) {
  const wrap = document.getElementById('collect-progress');
  const hint = document.getElementById('resume-hint');
  if (!wrap || !col) return;

  if (col.total > 0 && col.percent !== null) {
    wrap.style.display = 'block';
    document.getElementById('collect-progress-bar').style.width = col.percent + '%';
    document.getElementById('collect-progress-text').textContent =
      `${col.done.toLocaleString()} / ${col.total.toLocaleString()} (${col.percent}%)`;
  } else {
    wrap.style.display = 'none';
  }

  if (hint) {
    if (col.resumable) {
      hint.style.display = 'block';
      document.getElementById('resume-hint-text').textContent =
        `수집이 ${col.left.toLocaleString()}종목 남은 채 멈춰 있습니다 (${col.percent}% 완료).`;
    } else {
      hint.style.display = 'none';
    }
  }
}

async function resumeCollection() {
  // 이미 끝난 종목은 건너뛰므로 그냥 다시 부르면 이어진다
  try {
    const res = await fetch('/api/batch/run', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ steps: ['daily'], market: 'ALL', max_back_days: 600 }),
    });
    const data = await res.json();
    if (data.status === 'started') {
      toast('수집을 이어서 실행합니다', 'info', 'bi-play-fill');
      pollStatusOnce();
    } else {
      toast(`상태: ${esc(data.status)}`, 'warning', 'bi-exclamation-triangle');
    }
  } catch (e) {
    toast('이어하기 실패: ' + esc(e.message), 'danger', 'bi-exclamation-triangle');
  }
}

function renderProgress(data) {
  renderCollection(data.collection);
  const body = document.getElementById('batch-progress-body');
  if (!body) return;
  const steps = data.steps || [];
  const rows  = steps.map(progressRow);
  if (data.running && data.current_step) {
    rows.push(progressRow({ step: data.current_step, status: 'RUNNING' }));
  }
  body.innerHTML = rows.length ? rows.join('') : emptyState('🛠️', '실행 대기 중', '좌측에서 단계를 선택하고 실행하세요');
}

function progressRow(s) {
  const ICONS = {
    OK:      ['bi-check-circle-fill', 'icon-ok'],
    FAIL:    ['bi-x-circle-fill',     'icon-fail'],
    SKIP:    ['bi-dash-circle',       'icon-skip'],
    RUNNING: ['bi-arrow-repeat',      'icon-run'],
    PENDING: ['bi-circle',            'icon-skip'],
  };
  const [icon, cls] = ICONS[s.status] || ICONS.PENDING;
  const elapsed = s.elapsed_sec != null ? `${s.elapsed_sec.toFixed(1)}s` : '';
  return `
    <div class="batch-progress-row">
      <i class="bi ${icon} ${cls}"></i>
      <span class="name">${esc(s.step)}</span>
      <span class="detail">${esc(s.detail || '')}</span>
      <span class="elapsed">${elapsed}</span>
    </div>`;
}

function _startElapsedTimer() {
  clearInterval(_elapsedTimer);
  _elapsedTimer = setInterval(() => {
    if (!_startTime) return;
    const elapsed = Math.floor((Date.now() - _startTime) / 1000);
    const el = document.getElementById('batch-elapsed');
    if (el) el.textContent = `경과: ${elapsed >= 60 ? Math.floor(elapsed/60)+'분 ' : ''}${elapsed%60}초`;
  }, 1000);
}

// ── 실행 이력 ─────────────────────────────────────────────────
async function loadHistory() {
  const tbody = document.getElementById('history-body');
  try {
    const data = await fetchJSON('/api/batch/history?limit=30');
    const runs = data.runs || [];
    if (!runs.length) {
      tbody.innerHTML = `<tr><td colspan="8">${emptyState('📋', '실행 이력 없음', '배치를 실행하면 여기에 표시됩니다')}</td></tr>`;
      return;
    }
    tbody.innerHTML = runs.map((r, i) => {
      const elapsed = r.elapsed_sec != null ? fmtElapsed(r.elapsed_sec) : '-';
      const trigger = r.triggered_by === 'web'
        ? `<span class="badge badge-status-ordered">웹</span>`
        : `<span class="badge badge-status-dryrun">크론</span>`;
      return `
      <tr style="animation:row-in 0.2s ${Math.min(i,15)*0.02}s both">
        <td style="font-size:12px;font-family:var(--font-mono)">${esc(r.started_at || '-')}</td>
        <td>${trigger}</td>
        <td style="font-size:11.5px;color:var(--text-muted)">${esc((r.steps || []).join(', '))}</td>
        <td class="text-right" style="font-family:var(--font-mono);font-size:12px">${elapsed}</td>
        <td class="text-center" style="color:var(--green-soft)">${r.ok_count}</td>
        <td class="text-center" style="color:var(--red-soft)">${r.fail_count}</td>
        <td class="text-center" style="color:var(--text-muted)">${r.skip_count}</td>
        <td class="text-center">
          <button class="btn btn-ghost btn-icon" onclick="showDetail('${esc(r.run_id)}')" title="상세보기">
            <i class="bi bi-eye"></i>
          </button>
        </td>
      </tr>`;
    }).join('');
  } catch (e) {
    tbody.innerHTML = `<tr><td colspan="8">${emptyState('⚠️', '이력 로드 실패', esc(e.message))}</td></tr>`;
  }
}

async function showDetail(runId) {
  try {
    const data  = await fetchJSON(`/api/batch/history/${encodeURIComponent(runId)}`);
    const panel = document.getElementById('detail-panel');
    document.getElementById('detail-run-id').textContent = runId;
    const steps = data.steps || [];
    document.getElementById('detail-body').innerHTML = steps.length
      ? steps.map(s => progressRow({
          step: s.step, status: s.status, detail: s.detail,
          elapsed_sec: s.elapsed_sec,
        })).join('')
      : emptyState('📋', '상세 정보 없음');
    panel.style.display = 'block';
    panel.scrollIntoView({ behavior: 'smooth', block: 'start' });
  } catch (e) {
    toast('상세 조회 실패: ' + e.message, 'danger');
  }
}

function closeDetail() {
  document.getElementById('detail-panel').style.display = 'none';
}

// ── 크론 스케줄 ───────────────────────────────────────────────
async function loadCron() {
  try {
    const data = await fetchJSON('/api/batch/cron');
    const badge = document.getElementById('cron-source-badge');
    if (badge) badge.textContent = data.source === 'live' ? '서버 크론탭' : '등록 스크립트 기준';

    const body = document.getElementById('cron-body');
    body.innerHTML = (data.schedule || []).map(c => `
      <div class="cron-row">
        <span class="t">${esc(c.time)}</span>
        <span class="s">${esc(c.step)}</span>
        <span>${esc(c.desc)}</span>
      </div>`).join('');
  } catch (e) {
    document.getElementById('cron-body').innerHTML = emptyState('⚠️', '크론 정보 로드 실패');
  }
}

// ── 헬퍼 ──────────────────────────────────────────────────────
function fmtElapsed(sec) {
  const s = Math.round(sec);
  return s >= 60 ? `${Math.floor(s/60)}분 ${s%60}초` : `${s}초`;
}

async function fetchJSON(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

function esc(s) {
  return String(s ?? '')
    .replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

function emptyState(icon, title, sub = '') {
  return `<div class="empty-state">
    <div class="empty-icon">${icon}</div>
    <div class="empty-title">${esc(title)}</div>
    ${sub ? `<div class="empty-sub">${esc(sub)}</div>` : ''}
  </div>`;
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
