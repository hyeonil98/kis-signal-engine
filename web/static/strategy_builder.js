/* ============================================================
   전략 빌더 페이지 스크립트
   ============================================================ */

// ── 전역 상태 ─────────────────────────────────────────────────
const _state = {
  catalog:         [],          // 서버에서 받은 전체 조건 목록
  byId:            {},          // { conditionId: Condition }
  conditions:      {},          // { conditionId: { enabled, required, weight, params } }
  settings:        {},          // 기본 설정 (이름, 손절 등)
  savedStrategies: [],          // 저장된 전략 목록
  previewResult:   null,        // 마지막 미리보기 결과
};

let _editingStrategyId = null;  // 현재 수정 중인 전략 ID (null = 새 전략)

// ── 초기화 ─────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  _applyThemeIcon();
  loadCatalog();
  loadSavedList();
});

// ── 테마 ───────────────────────────────────────────────────────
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

// ── 카탈로그 로드 ──────────────────────────────────────────────
async function loadCatalog() {
  try {
    const data = await fetchJSON('/api/strategy-builder/catalog');
    _state.catalog = data.conditions || [];
    _state.byId    = {};
    _state.catalog.forEach(c => {
      _state.byId[c.id] = c;
      // 초기 조건 상태 (비활성)
      if (!_state.conditions[c.id]) {
        _state.conditions[c.id] = {
          enabled:  false,
          required: false,
          weight:   c.default_weight,
          params:   { ...(c.default_params || {}) },
        };
      }
    });
    _renderAccordion(data.categories || [], _state.catalog);
  } catch (e) {
    console.error('카탈로그 로드 실패:', e);
    document.getElementById('condition-accordion').innerHTML =
      `<div class="no-cond"><i class="bi bi-exclamation-triangle"></i>조건 로드 실패: ${esc(e.message)}</div>`;
  }
}

// ── 아코디언 렌더링 ────────────────────────────────────────────
function _renderAccordion(categories, conditions) {
  const container = document.getElementById('condition-accordion');
  container.innerHTML = '';

  // 카테고리별 그룹핑
  const byCategory = {};
  conditions.forEach(c => {
    if (!byCategory[c.category]) byCategory[c.category] = [];
    byCategory[c.category].push(c);
  });

  categories.forEach(cat => {
    const conds = byCategory[cat.id] || [];
    if (!conds.length) return;

    const catEl = document.createElement('div');
    catEl.className = 'sb-category';
    catEl.id = `cat-${cat.id}`;

    catEl.innerHTML = `
      <div class="sb-cat-header" onclick="toggleCategory('${cat.id}')">
        <div class="sb-cat-icon" style="background:${cat.color}22;color:${cat.color}">
          <i class="bi ${cat.icon}"></i>
        </div>
        <span class="sb-cat-title">${esc(cat.label)}</span>
        <span class="sb-cat-badge" id="cat-badge-${cat.id}">0 / ${conds.length}</span>
        <i class="bi bi-chevron-down sb-cat-chevron"></i>
      </div>
      <div class="sb-cat-body" id="cat-body-${cat.id}">
        ${conds.map(c => _renderCondCard(c)).join('')}
      </div>`;

    container.appendChild(catEl);
  });

  _updateBadges();
}

function _renderCondCard(cond) {
  const ps = cond.param_schema || [];
  const paramHtml = ps.length ? `
    <div class="param-grid">
      ${ps.map(p => _renderParamInput(cond.id, p, cond.default_params)).join('')}
    </div>` : '';

  return `
    <div class="cond-card" id="cc-${cond.id}">
      <div class="cond-top">
        <div class="cond-info">
          <div class="cond-name">${esc(cond.label)}</div>
          <div class="cond-desc">${esc(cond.description)}</div>
        </div>
        <label class="toggle-switch" title="활성화">
          <input type="checkbox" id="chk-${cond.id}"
            aria-label="${esc(cond.label)} 사용"
            onchange="toggleCondition('${cond.id}', this.checked)">
          <span class="toggle-slider"></span>
        </label>
      </div>
      <div class="cond-expanded">
        <div class="cond-controls">
          <label class="required-wrap" title="필수 조건으로 설정하면 SQL WHERE에 추가됩니다">
            <input type="checkbox" id="req-${cond.id}"
              aria-label="${esc(cond.label)} 필수 조건"
              onchange="setRequired('${cond.id}', this.checked)">
            필수 조건
          </label>
          <div class="weight-row">
            <span>가중치</span>
            <input type="range" id="wt-${cond.id}"
              min="0" max="10" step="0.5"
              value="${cond.default_weight}"
              aria-label="${esc(cond.label)} 가중치"
              oninput="setWeight('${cond.id}', this.value)">
            <span class="weight-val" id="wv-${cond.id}">${cond.default_weight}</span>
          </div>
        </div>
        ${paramHtml}
      </div>
    </div>`;
}

function _renderParamInput(condId, p, defaults) {
  const val = (defaults && defaults[p.key] !== undefined) ? defaults[p.key] : (p.min || 0);

  if (p.min !== undefined && p.max !== undefined) {
    // range + number 표시
    return `
      <div class="param-item">
        <label for="pr-${condId}-${p.key}">${esc(p.label)}${p.unit ? ' (' + esc(p.unit) + ')' : ''}</label>
        <div class="range-wrap">
          <input type="range"
            id="pr-${condId}-${p.key}"
            min="${p.min}" max="${p.max}" step="${p.step || 1}"
            value="${val}"
            oninput="setParam('${condId}','${p.key}',parseFloat(this.value));
                     document.getElementById('pv-${condId}-${p.key}').textContent=this.value">
          <span class="range-val" id="pv-${condId}-${p.key}">${val}</span>
        </div>
      </div>`;
  }
  return `
    <div class="param-item">
      <label for="pr-${condId}-${p.key}">${esc(p.label)}${p.unit ? ' (' + esc(p.unit) + ')' : ''}</label>
      <input type="number"
        id="pr-${condId}-${p.key}"
        value="${val}"
        step="${p.step || 1}"
        oninput="setParam('${condId}','${p.key}',parseFloat(this.value))">
    </div>`;
}

// ── 카테고리 토글 ──────────────────────────────────────────────
function toggleCategory(catId) {
  const el = document.getElementById(`cat-${catId}`);
  if (el) el.classList.toggle('open');
}

// ── 조건 상태 변경 ─────────────────────────────────────────────
function toggleCondition(condId, enabled) {
  _state.conditions[condId].enabled = enabled;
  const card = document.getElementById(`cc-${condId}`);
  if (card) {
    card.classList.toggle('active', enabled);
  }
  // 비활성화 시 필수도 해제
  if (!enabled) {
    _state.conditions[condId].required = false;
    const reqChk = document.getElementById(`req-${condId}`);
    if (reqChk) reqChk.checked = false;
  }
  _updateBadges();
}

function setRequired(condId, required) {
  _state.conditions[condId].required = required;
  _updateBadges();
}

function setWeight(condId, value) {
  _state.conditions[condId].weight = parseFloat(value);
  const el = document.getElementById(`wv-${condId}`);
  if (el) el.textContent = parseFloat(value).toFixed(1);
}

function setParam(condId, key, value) {
  if (!_state.conditions[condId]) return;
  _state.conditions[condId].params[key] = value;
}

// ── 배지 업데이트 ──────────────────────────────────────────────
function _updateBadges() {
  let activeCount   = 0;
  let requiredCount = 0;

  const catCounts = {};

  Object.entries(_state.conditions).forEach(([id, st]) => {
    const cond = _state.byId[id];
    if (!cond) return;
    if (st.enabled) {
      activeCount++;
      if (!catCounts[cond.category]) catCounts[cond.category] = 0;
      catCounts[cond.category]++;
    }
    if (st.required) requiredCount++;
  });

  // 헤더 배지
  const ab = document.getElementById('active-count-badge');
  const rb = document.getElementById('required-count-badge');
  if (ab) ab.textContent = `${activeCount}개 활성`;
  if (rb) rb.textContent = `${requiredCount}개 필수`;

  // 카테고리별 배지 업데이트
  const container = document.getElementById('condition-accordion');
  container.querySelectorAll('[id^="cat-badge-"]').forEach(badgeEl => {
    const catId = badgeEl.id.replace('cat-badge-', '');
    const catConds = _state.catalog.filter(c => c.category === catId);
    const active   = catCounts[catId] || 0;
    badgeEl.textContent = `${active} / ${catConds.length}`;
    badgeEl.classList.toggle('has-active', active > 0);
  });
}

// ── 현재 설정 수집 ─────────────────────────────────────────────
function collectConfig() {
  const name = document.getElementById('s-name').value.trim();
  if (!name) {
    toast('전략명을 입력하세요', 'danger', 'bi-exclamation-triangle');
    return null;
  }

  const enabledConds = Object.entries(_state.conditions)
    .filter(([, st]) => st.enabled)
    .map(([id, st]) => {
      const cond = _state.byId[id];
      return {
        id:       id,
        enabled:  true,
        required: st.required,
        weight:   st.weight,
        params:   { ...st.params },
      };
    });

  if (!enabledConds.length) {
    toast('최소 1개 이상의 조건을 활성화하세요', 'danger', 'bi-exclamation-triangle');
    return null;
  }

  const profitRaw  = parseFloat(document.getElementById('s-profit').value) || 5;
  const stopRaw    = parseFloat(document.getElementById('s-stop').value)   || -2;
  const trrankUse  = document.getElementById('s-trrank-use')?.checked !== false;
  const trRankLimit = trrankUse ? (parseInt(document.getElementById('s-trrank').value) || 100) : 9999;

  return {
    strategy_name:      name,
    description:        document.getElementById('s-desc').value.trim(),
    target_profit_rate: profitRaw / 100,
    stop_loss_rate:     stopRaw  / 100,
    target_count:       parseInt(document.getElementById('s-count').value)   || 5,
    min_score:          parseFloat(document.getElementById('s-minscore').value) || 3,
    tr_rank_limit:      trRankLimit,
    use_tr_rank:        trrankUse,
    conditions:         enabledConds,
  };
}

// ── 거래대금 순위 상한 토글 ────────────────────────────────────
function toggleTrRank(enabled) {
  const input = document.getElementById('s-trrank');
  const label = document.getElementById('s-trrank-use-label');
  if (input) {
    input.disabled = !enabled;
    input.style.opacity = enabled ? '1' : '0.4';
  }
  if (label) label.textContent = enabled ? '사용' : '미사용 (전체)';
}

// ── 미리보기 ───────────────────────────────────────────────────
async function runPreview() {
  const config = collectConfig();
  if (!config) return;

  const btn = document.getElementById('preview-btn');
  btn.disabled = true;
  btn.innerHTML = '<i class="bi bi-hourglass-split"></i> 실행 중...';

  try {
    const res = await fetch('/api/strategy-builder/preview', {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify({ config }),
    });
    const data = await res.json();

    if (!res.ok) {
      throw new Error(data.detail || data.error || `HTTP ${res.status}`);
    }

    _state.previewResult = data;
    _renderPreview(data);
    toast(`미리보기 완료: ${data.candidates?.length || 0}종목`, 'success', 'bi-eye');

  } catch (e) {
    toast(`미리보기 실패: ${e.message}`, 'danger', 'bi-exclamation-triangle');
    console.error(e);
  } finally {
    btn.disabled = false;
    btn.innerHTML = '<i class="bi bi-eye"></i> 미리보기';
  }
}

function _renderPreview(data) {
  const panel = document.getElementById('preview-panel');
  const tbody = document.getElementById('preview-tbody');
  const dateBadge = document.getElementById('preview-date-badge');
  const countLabel = document.getElementById('preview-count-label');

  panel.style.display = 'block';

  if (dateBadge) dateBadge.textContent = data.date || data.target_date || '—';

  const candidates = data.candidates || [];
  if (countLabel) countLabel.textContent = `${candidates.length} 종목`;

  if (!candidates.length) {
    tbody.innerHTML = `<tr><td colspan="9" style="text-align:center;padding:24px;color:var(--text-muted)">조건에 맞는 종목이 없습니다</td></tr>`;
    return;
  }

  tbody.innerHTML = candidates.map((row, i) => `
    <tr>
      <td><span style="font-family:monospace;font-size:12px">${esc(row.short_code || '-')}</span></td>
      <td>${esc(row.korean_name || '-')}</td>
      <td>${marketBadge(row.market)}</td>
      <td class="text-right">${(parseInt(row.close_price) || 0).toLocaleString('ko-KR')}원</td>
      <td class="text-right" style="font-weight:700;color:${scoreColor(row.strategy_score)}">
        ${(parseFloat(row.strategy_score) || 0).toFixed(2)}
      </td>
      <td class="text-right">${parseFloat(row.volume_ratio || 0).toFixed(2)}x</td>
      <td class="text-right" style="color:${rsiColor(row.rsi_14)}">${parseFloat(row.rsi_14 || 0).toFixed(1)}</td>
      <td>${signalBadge(row.complex_signal || row.candle_signal)}</td>
      <td class="text-right">${esc(row.trading_value_rank || '-')}</td>
      <td>
        <button class="btn btn-ghost btn-icon"
          onclick="openChart('${esc(row.short_code)}','${esc(row.korean_name || '')}')"
          title="차트 보기" style="padding:3px 6px">
          <i class="bi bi-graph-up-arrow" style="font-size:12px;color:var(--accent-soft)"></i>
        </button>
      </td>
    </tr>`).join('');
}

function scoreColor(v) {
  const n = parseFloat(v) || 0;
  if (n >= 7) return 'var(--bull)';
  if (n >= 4) return 'var(--accent-soft)';
  return 'var(--text-secondary)';
}
function rsiColor(v) {
  const n = parseFloat(v) || 0;
  if (n >= 70) return 'var(--bull)';
  if (n <= 30) return 'var(--bear)';
  return 'var(--text-secondary)';
}
function signalBadge(sig) {
  if (!sig || sig === 'NEUTRAL') return `<span style="color:var(--text-muted);font-size:11px">-</span>`;
  if (sig === 'BUY')  return `<span class="badge" style="background:rgba(255,59,48,.15);color:var(--red-soft)">매수</span>`;
  if (sig === 'SELL') return `<span class="badge" style="background:rgba(0,122,255,.15);color:var(--accent-soft)">매도</span>`;
  return `<span style="font-size:11px;color:var(--text-muted)">${esc(sig)}</span>`;
}

// ── 전략 저장 ──────────────────────────────────────────────────
async function saveStrategy() {
  const config = collectConfig();
  if (!config) return;

  const btn = document.getElementById('save-btn');
  btn.disabled = true;
  btn.innerHTML = '<i class="bi bi-hourglass-split"></i> 저장 중...';

  try {
    const body = _editingStrategyId
      ? { ...config, strategy_id: _editingStrategyId }
      : config;

    const res = await fetch('/api/strategy-builder/save', {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify(body),
    });
    const data = await res.json();

    if (!res.ok) {
      throw new Error(data.detail || data.error || `HTTP ${res.status}`);
    }

    toast(`전략 저장 완료: ${data.strategy_id}`, 'success', 'bi-check-circle');
    _editingStrategyId = data.strategy_id;
    await loadSavedList();

  } catch (e) {
    toast(`저장 실패: ${e.message}`, 'danger', 'bi-exclamation-triangle');
    console.error(e);
  } finally {
    btn.disabled = false;
    btn.innerHTML = '<i class="bi bi-save"></i> 전략 저장';
  }
}

// ── 저장된 전략 목록 ───────────────────────────────────────────
async function loadSavedList() {
  try {
    const data = await fetchJSON('/api/strategy-builder/list');
    _state.savedStrategies = data.strategies || [];
    _renderSavedList();
  } catch (e) {
    console.warn('저장 목록 로드 실패:', e);
  }
}

function _renderSavedList() {
  const container = document.getElementById('saved-list');
  const list = _state.savedStrategies;

  if (!list.length) {
    container.innerHTML = `<div class="no-cond"><i class="bi bi-inbox"></i>저장된 전략 없음</div>`;
    return;
  }

  container.innerHTML = list.map(s => `
    <div class="saved-item" onclick="loadStrategy('${esc(s.strategy_id)}')">
      <div>
        <div class="si-name">${esc(s.strategy_name || s.strategy_id)}</div>
        <div class="si-meta">
          ${s.condition_count !== undefined ? `조건 ${s.condition_count}개` : ''}
          ${s.created_at ? ' · ' + s.created_at.slice(0, 10) : ''}
        </div>
      </div>
      <button class="btn btn-ghost btn-icon" title="삭제"
        onclick="event.stopPropagation(); deleteStrategy('${esc(s.strategy_id)}')">
        <i class="bi bi-trash3" style="color:var(--bear)"></i>
      </button>
    </div>`).join('');
}

// ── 저장된 전략 불러오기 ───────────────────────────────────────
async function loadStrategy(strategyId) {
  try {
    const data = await fetchJSON(`/api/strategy-builder/config/${strategyId}`);
    if (!data || !data.config) {
      toast('전략 설정을 불러올 수 없습니다', 'danger', 'bi-exclamation-triangle');
      return;
    }

    const cfg = data.config;
    _editingStrategyId = strategyId;

    // 기본 설정 채우기
    _setVal('s-name',    cfg.strategy_name   || '');
    _setVal('s-desc',    cfg.description     || '');
    _setVal('s-profit',  ((cfg.target_profit_rate || 0.05) * 100).toFixed(1));
    _setVal('s-stop',    ((cfg.stop_loss_rate     || -0.02) * 100).toFixed(1));
    _setVal('s-count',   cfg.target_count    || 5);
    _setVal('s-minscore',cfg.min_score       || 3);

    // TOP N 옵션 복원
    const useRank = cfg.use_tr_rank !== false && (cfg.tr_rank_limit || 100) < 9999;
    const trrankChk = document.getElementById('s-trrank-use');
    if (trrankChk) { trrankChk.checked = useRank; toggleTrRank(useRank); }
    _setVal('s-trrank', useRank ? (cfg.tr_rank_limit || 100) : 100);

    // 모든 조건 초기화
    Object.keys(_state.conditions).forEach(id => {
      _state.conditions[id] = {
        enabled:  false,
        required: false,
        weight:   _state.byId[id]?.default_weight || 1,
        params:   { ...(_state.byId[id]?.default_params || {}) },
      };
      _syncCondUI(id);
    });

    // 저장된 조건 적용
    (cfg.conditions || []).forEach(c => {
      if (!_state.conditions[c.id]) return;
      _state.conditions[c.id] = {
        enabled:  c.enabled !== false,
        required: !!c.required,
        weight:   c.weight  ?? (_state.byId[c.id]?.default_weight || 1),
        params:   { ...(_state.byId[c.id]?.default_params || {}), ...(c.params || {}) },
      };
      _syncCondUI(c.id);
    });

    _updateBadges();
    toast(`전략 불러오기 완료: ${cfg.strategy_name || strategyId}`, 'success', 'bi-bookmark-check');

  } catch (e) {
    toast(`불러오기 실패: ${e.message}`, 'danger', 'bi-exclamation-triangle');
    console.error(e);
  }
}

// DOM 값 동기화
function _syncCondUI(id) {
  const st   = _state.conditions[id];
  const card = document.getElementById(`cc-${id}`);
  const chk  = document.getElementById(`chk-${id}`);
  const req  = document.getElementById(`req-${id}`);
  const wt   = document.getElementById(`wt-${id}`);
  const wv   = document.getElementById(`wv-${id}`);

  if (card) card.classList.toggle('active', st.enabled);
  if (chk)  chk.checked = st.enabled;
  if (req)  req.checked = st.required;
  if (wt)   wt.value    = st.weight;
  if (wv)   wv.textContent = parseFloat(st.weight).toFixed(1);

  // 파라미터 슬라이더/입력 업데이트
  const cond = _state.byId[id];
  if (cond && cond.param_schema) {
    cond.param_schema.forEach(p => {
      const val = st.params[p.key];
      if (val === undefined) return;
      const inputEl = document.getElementById(`pr-${id}-${p.key}`);
      const valEl   = document.getElementById(`pv-${id}-${p.key}`);
      if (inputEl) inputEl.value = val;
      if (valEl)   valEl.textContent = val;
    });
  }
}

function _setVal(id, val) {
  const el = document.getElementById(id);
  if (el) el.value = val;
}

// ── 전략 삭제 ──────────────────────────────────────────────────
async function deleteStrategy(strategyId) {
  if (!confirm(`전략 "${strategyId}"을 삭제하시겠습니까?`)) return;

  try {
    const res = await fetch(`/api/strategy-builder/${strategyId}`, { method: 'DELETE' });
    const data = await res.json();

    if (!res.ok) throw new Error(data.detail || data.error || `HTTP ${res.status}`);

    toast('전략 삭제 완료', 'success', 'bi-trash3');

    if (_editingStrategyId === strategyId) {
      _editingStrategyId = null;
    }
    await loadSavedList();

  } catch (e) {
    toast(`삭제 실패: ${e.message}`, 'danger', 'bi-exclamation-triangle');
    console.error(e);
  }
}

// ── 새 전략 만들기 (초기화) ────────────────────────────────────
function newStrategy() {
  _editingStrategyId = null;

  _setVal('s-name',    '');
  _setVal('s-desc',    '');
  _setVal('s-profit',  '5');
  _setVal('s-stop',    '-2');
  _setVal('s-count',   '5');
  _setVal('s-minscore','3');
  _setVal('s-trrank',  '100');
  const trrankChk = document.getElementById('s-trrank-use');
  if (trrankChk) { trrankChk.checked = true; toggleTrRank(true); }

  // 모든 조건 초기화
  Object.keys(_state.conditions).forEach(id => {
    _state.conditions[id] = {
      enabled:  false,
      required: false,
      weight:   _state.byId[id]?.default_weight || 1,
      params:   { ...(_state.byId[id]?.default_params || {}) },
    };
    _syncCondUI(id);
  });

  _updateBadges();

  // 미리보기 숨기기
  const panel = document.getElementById('preview-panel');
  if (panel) panel.style.display = 'none';
  _state.previewResult = null;

  toast('새 전략 양식이 초기화되었습니다', 'info', 'bi-plus-circle');
}

// ── 차트 열기 ─────────────────────────────────────────────────
function openChart(code, name) {
  const url = `/chart?code=${encodeURIComponent(code)}&name=${encodeURIComponent(name || '')}`;
  window.open(url, '_blank');
}

// ── 백테스트로 이동 ────────────────────────────────────────────
function openBacktestWithThis() {
  // 현재 전략이 저장되어 있으면 해당 전략 선택 후 백테스트 페이지로
  if (_editingStrategyId) {
    sessionStorage.setItem('bt-strategy', _editingStrategyId);
  }
  window.location.href = '/backtest';
}

// ── 공통 유틸 ──────────────────────────────────────────────────
async function fetchJSON(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

function esc(s) {
  return String(s || '')
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function marketBadge(market) {
  const m = (market || '').toUpperCase();
  if (m === 'KOSPI')  return `<span class="badge badge-kospi">KOSPI</span>`;
  if (m === 'KOSDAQ') return `<span class="badge badge-kosdaq">KOSDAQ</span>`;
  return `<span class="badge" style="background:var(--bg-hover);color:var(--text-muted)">${esc(market || '-')}</span>`;
}

function toast(msg, type = 'info', icon = 'bi-info-circle') {
  const container = document.getElementById('toast-container');
  if (!container) return;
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
