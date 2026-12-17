/* ============================================================
   KIS API 탐색기
   화면이 아는 것은 /api/kis/catalog 하나뿐이다.
   API 가 늘어도 이 파일은 그대로다 — 폼도 응답 표도 스펙에서 만든다.
   ============================================================ */

let _catalog = null;     // [{group, count, apis:[...]}]
let _current = null;     // 선택된 API 스펙 (파라미터 포함)
let _lastResult = null;  // 마지막 호출 결과 (JSON/표 전환용)
let _resultView = 'table';

// ── 초기화 ─────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', async () => {
  _applyThemeIcon();
  try {
    _catalog = await fetchJSON('/api/kis/catalog');
  } catch (e) {
    document.getElementById('kis-tree').innerHTML =
      `<div class="kis-warn">카탈로그를 불러오지 못했습니다: ${esc(String(e))}</div>`;
    return;
  }
  renderSummary();
  renderTree();
});

// ── 상단 요약 ──────────────────────────────────────────────────
function renderSummary() {
  const el = document.getElementById('kis-summary');
  if (!_catalog || !_catalog.total) {
    el.innerHTML = `<span class="kis-warn">kis_api 패키지가 없습니다. <code>python korea/kis_api/_generate.py</code> 를 먼저 돌리세요.</span>`;
    return;
  }
  el.innerHTML = `
    <span>전체 <b>${_catalog.total}</b>개</span>
    <span>REST <b>${_catalog.rest}</b></span>
    <span>실시간 <b>${_catalog.ws}</b></span>
    <span>분류 <b>${_catalog.groups.length}</b></span>
    <span>모의투자 기본 · 주문은 확인 후에만</span>`;
}

// ── 좌측 트리 ──────────────────────────────────────────────────
function renderTree() {
  const q = (document.getElementById('kis-search').value || '').trim().toLowerCase();
  const tree = document.getElementById('kis-tree');
  if (!_catalog || !_catalog.groups.length) { tree.innerHTML = ''; return; }

  let shown = 0;
  const html = _catalog.groups.map((g, gi) => {
    const apis = g.apis.filter(a =>
      !q || a.name.toLowerCase().includes(q) || a.key.toLowerCase().includes(q)
           || (a.trs || []).some(t => t.toLowerCase().includes(q)));
    if (!apis.length) return '';
    shown += apis.length;
    const open = q ? 'open' : (gi === 0 ? 'open' : '');
    return `
      <div class="kis-group ${open}" id="grp-${gi}">
        <div class="kis-group-head" onclick="kisToggleGroup(${gi})">
          <span>${esc(g.group)}</span>
          <span class="kis-group-count">${apis.length}/${g.count}</span>
        </div>
        <div class="kis-api-list">
          ${apis.map(a => `
            <button class="kis-api" id="api-${cssId(a.key)}" onclick="kisSelect('${esc(a.key)}')"
                    title="${esc(a.name)} · ${esc((a.trs || []).join(' / '))}">
              <span class="kis-badge ${badgeClass(a.http)}">${a.http}</span>${esc(a.name)}
            </button>`).join('')}
        </div>
      </div>`;
  }).join('');

  tree.innerHTML = html || `<div class="kis-note">검색 결과가 없습니다.</div>`;
  if (q) {
    const el = document.getElementById('kis-summary');
    if (el) el.dataset.filtered = shown;
  }
}

function kisFilter() { renderTree(); }

function kisToggleGroup(gi) {
  document.getElementById(`grp-${gi}`)?.classList.toggle('open');
}

// ── API 선택 ───────────────────────────────────────────────────
async function kisSelect(key) {
  document.querySelectorAll('.kis-api').forEach(b => b.classList.remove('active'));
  document.getElementById(`api-${cssId(key)}`)?.classList.add('active');

  const detail = document.getElementById('kis-detail');
  detail.innerHTML = `<div class="kis-note"><i class="bi bi-arrow-repeat spin"></i> 불러오는 중…</div>`;
  try {
    _current = await fetchJSON(`/api/kis/spec/${encodeURIComponent(key)}`);
  } catch (e) {
    detail.innerHTML = `<div class="kis-warn">스펙을 불러오지 못했습니다: ${esc(String(e))}</div>`;
    return;
  }
  _lastResult = null;
  renderDetail();
}

function renderDetail() {
  const s = _current;
  const detail = document.getElementById('kis-detail');

  const fields = (s.params || []).map(p => `
    <div class="kis-field">
      <label for="p-${esc(p.name)}">
        ${esc(p.name)}${p.required ? '<span class="req">*</span>' : ''}
        <span class="apikey">${esc(p.api_key)}</span>
      </label>
      <input id="p-${esc(p.name)}" type="text" value="${esc(p.default || '')}"
             placeholder="${esc(p.desc || '')}">
      ${p.desc ? `<div class="hint" title="${esc(p.desc)}">${esc(p.desc)}</div>` : ''}
    </div>`).join('');

  const isWs = s.ws;
  const isPost = s.http === 'POST';

  detail.innerHTML = `
    <div class="kis-head">
      <div>
        <div class="kis-title">
          <span class="kis-tag ${badgeClass(s.http)}">${s.http}</span>
          ${esc(s.name)}
        </div>
        <div class="kis-meta">
          ${esc(s.group)} · TR <code>${esc((s.trs || []).join(' / ') || '—')}</code><br>
          ${isWs ? '실시간(WebSocket)' : `<code>${esc(s.path)}</code>`}<br>
          샘플 <code>${esc(s.sample)}</code> · 키 <code>${esc(s.key)}</code>
        </div>
      </div>
    </div>

    ${isWs ? renderWsPanel(s) : `
      <div class="kis-form">${fields || '<div class="kis-note">파라미터가 없는 API 입니다.</div>'}</div>

      ${isPost ? `<div class="kis-warn">
        <b>주문·정정·취소 계열입니다.</b> 아래 '주문 허용'을 켜야 호출되고,
        '실제 전송'까지 켜야 진짜 주문이 나갑니다. 기본은 모의투자 + 전송 안 함입니다.
      </div>` : ''}

      <div class="kis-actions">
        <button class="btn btn-primary" id="kis-run" onclick="kisRun()">
          <i class="bi bi-play-fill"></i> 실행
        </button>
        <label class="kis-check">
          <input type="checkbox" id="kis-env"> 실전(real)
        </label>
        ${isPost ? `
        <label class="kis-check">
          <input type="checkbox" id="kis-confirm" onchange="kisToggleSend()"> 주문 허용
        </label>
        <label class="kis-check">
          <input type="checkbox" id="kis-send" disabled> 실제 전송(dry-run 해제)
        </label>` : ''}
      </div>
    `}

    <div class="kis-result" id="kis-result"></div>`;
}

function renderWsPanel(s) {
  return `
    <div class="kis-note">
      실시간(WebSocket) API 입니다. 이 화면에서는 <b>구독 프레임만</b> 만들어 보여 줍니다 —
      연결·재접속·구독 한도 관리는 서비스가 따로 합니다.
    </div>
    <div class="kis-form">
      <div class="kis-field">
        <label for="ws-key">tr_key <span class="apikey">보통 종목코드</span></label>
        <input id="ws-key" type="text" value="005930">
      </div>
    </div>
    <div class="kis-actions">
      <button class="btn btn-primary" onclick="kisFrame(true)"><i class="bi bi-broadcast"></i> 구독 프레임</button>
      <button class="btn" onclick="kisFrame(false)">해지 프레임</button>
    </div>`;
}

function kisToggleSend() {
  const confirmEl = document.getElementById('kis-confirm');
  const sendEl = document.getElementById('kis-send');
  if (!sendEl) return;
  sendEl.disabled = !confirmEl.checked;
  if (!confirmEl.checked) sendEl.checked = false;
}

// ── 실행 ───────────────────────────────────────────────────────
async function kisRun() {
  const s = _current;
  if (!s) return;
  const btn = document.getElementById('kis-run');
  const box = document.getElementById('kis-result');
  btn.disabled = true;
  btn.innerHTML = '<i class="bi bi-arrow-repeat spin"></i> 호출 중...';
  box.innerHTML = `<div class="kis-note">호출 중…</div>`;

  const params = {};
  (s.params || []).forEach(p => {
    params[p.name] = document.getElementById(`p-${p.name}`)?.value ?? '';
  });

  const env = document.getElementById('kis-env')?.checked ? 'real' : 'paper';
  const confirm = !!document.getElementById('kis-confirm')?.checked;
  const send = !!document.getElementById('kis-send')?.checked;

  try {
    const res = await fetch('/api/kis/call', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ key: s.key, params, env, confirm, dry_run: !send }),
    });
    const data = await res.json();
    _lastResult = data;
    if (!res.ok) {
      box.innerHTML = `<div class="kis-warn">${esc(data.error || `HTTP ${res.status}`)}
        ${data.hint ? `<br><span style="opacity:.8">${esc(data.hint)}</span>` : ''}</div>`;
    } else {
      renderResult(data);
    }
  } catch (e) {
    box.innerHTML = `<div class="kis-warn">호출 실패: ${esc(String(e))}</div>`;
  } finally {
    btn.disabled = false;
    btn.innerHTML = '<i class="bi bi-play-fill"></i> 실행';
  }
}

async function kisFrame(subscribe) {
  const key = document.getElementById('ws-key').value || '';
  const box = document.getElementById('kis-result');
  try {
    const data = await fetchJSON(
      `/api/kis/realtime/frame?api=${encodeURIComponent(_current.key)}` +
      `&tr_key=${encodeURIComponent(key)}&subscribe=${subscribe}`);
    box.innerHTML = `
      <div class="kis-stat"><span>TR <b>${esc(data.spec.tr_id)}</b></span>
        <span>${subscribe ? '구독' : '해지'} 프레임</span></div>
      <pre>${esc(JSON.stringify(data.frame, null, 2))}</pre>`;
  } catch (e) {
    box.innerHTML = `<div class="kis-warn">${esc(String(e))}</div>`;
  }
}

// ── 응답 렌더 ──────────────────────────────────────────────────
function renderResult(data) {
  const box = document.getElementById('kis-result');
  const r = data.response || {};
  const rows = pickRows(r);

  box.innerHTML = `
    <div class="kis-stat">
      <span>TR <b>${esc(data.tr_id || '—')}</b></span>
      <span>${esc(data.http)} <b>${esc(data.path || '')}</b></span>
      <span>환경 <b>${data.env === 'real' ? '실전' : '모의'}</b></span>
      ${data.dry_run ? '<span><b>DRY-RUN</b> (전송하지 않음)</span>' : ''}
      <span>응답 <b>${data.elapsed_ms}ms</b></span>
      <span>rt_cd <b>${esc(String(r.rt_cd ?? '—'))}</b></span>
      ${r.msg1 ? `<span>${esc(r.msg1)}</span>` : ''}
    </div>
    <div class="kis-tabs">
      <div class="kis-tab ${_resultView === 'table' ? 'active' : ''}" onclick="kisView('table')">표 ${rows.length ? `(${rows.length})` : ''}</div>
      <div class="kis-tab ${_resultView === 'json' ? 'active' : ''}" onclick="kisView('json')">JSON</div>
      <div class="kis-tab" onclick="kisCopy()">복사</div>
    </div>
    <div id="kis-body" style="margin-top:10px"></div>`;

  renderBody(rows);
}

function kisView(v) { _resultView = v; if (_lastResult) renderResult(_lastResult); }

function renderBody(rows) {
  const body = document.getElementById('kis-body');
  if (_resultView === 'json' || !rows.length) {
    body.innerHTML = `<pre>${esc(JSON.stringify(_lastResult.response, null, 2))}</pre>`;
    return;
  }
  const cols = [...new Set(rows.flatMap(r => Object.keys(r)))];
  body.innerHTML = `
    <div class="table-wrap">
      <table class="data-table">
        <thead><tr>${cols.map(c => `<th>${esc(c)}</th>`).join('')}</tr></thead>
        <tbody>
          ${rows.slice(0, 200).map(r => `<tr>${cols.map(c =>
            `<td>${esc(r[c] != null ? String(r[c]) : '—')}</td>`).join('')}</tr>`).join('')}
        </tbody>
      </table>
    </div>
    ${rows.length > 200 ? `<div class="kis-note">앞 200행만 표시했습니다 (전체 ${rows.length}행). 전부 보려면 JSON 탭.</div>` : ''}`;
}

/** KIS 응답은 output / output1 / output2 … 로 제각각이다. 표로 그릴 수 있는 것만 고른다. */
function pickRows(resp) {
  for (const k of ['output', 'output1', 'output2', 'output3']) {
    const v = resp[k];
    if (Array.isArray(v) && v.length && typeof v[0] === 'object') return v;
    if (v && typeof v === 'object' && !Array.isArray(v)) return [v];
  }
  return [];
}

function kisCopy() {
  if (!_lastResult) return;
  navigator.clipboard?.writeText(JSON.stringify(_lastResult.response, null, 2));
  toast('응답을 복사했습니다', 'success', 'bi-clipboard-check');
}

// ── 유틸 (페이지 자립 — 다른 화면과 같은 관례) ──────────────────
function badgeClass(http) {
  return http === 'POST' ? 'tag-post' : http === 'WS' ? 'tag-ws' : 'tag-get';
}
function cssId(key) { return String(key).replace(/[^a-zA-Z0-9_-]/g, '_'); }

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
  el.className = `toast toast-${type}`;
  el.style.cssText = 'background:var(--bg-card);border:1px solid var(--border);border-radius:8px;padding:9px 13px;font-size:12px;color:var(--text-primary)';
  el.innerHTML = `<i class="bi ${icon}"></i> ${esc(msg)}`;
  wrap.appendChild(el);
  setTimeout(() => el.remove(), 2600);
}
