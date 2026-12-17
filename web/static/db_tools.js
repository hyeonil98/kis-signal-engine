/* ============================================================
   DB 도구 — 상태 조회 전용
   실행(마이그레이션)은 화면에서 하지 않는다. 명령을 보여 주기만 한다.
   ============================================================ */

document.addEventListener('DOMContentLoaded', async () => {
  _applyThemeIcon();
  await Promise.all([loadStatus(), loadHealth()]);
});

async function loadStatus() {
  let d;
  try {
    d = await fetchJSON('/api/db/status');
  } catch (e) {
    document.getElementById('db-summary').innerHTML =
      `<div class="db-warn">DB 상태를 읽지 못했습니다: ${esc(String(e))}</div>`;
    return;
  }

  const totalMb = (d.tables || []).reduce((a, t) => a + (t.total_mb || 0), 0);
  document.getElementById('db-summary').innerHTML = `
    ${metric('데이터베이스', d.database || '—', esc(d.host || ''))}
    ${metric('MySQL', d.version || '—')}
    ${metric('버퍼풀', `${fmtInt(d.buffer_pool_mb)}MB`,
             d.buffer_pool_mb <= 128 ? '기본값 그대로 — 느림의 주된 원인이다' : '')}
    ${metric('테이블 합계', `${fmtInt(totalMb)}MB`, `${(d.tables || []).length}개`)}`;

  // 테이블
  const maxMb = Math.max(1, ...(d.tables || []).map(t => t.total_mb || 0));
  document.getElementById('db-tables').innerHTML = `
    <div class="table-wrap">
      <table class="data-table">
        <thead><tr><th>테이블</th><th>행 수</th><th>데이터</th><th>인덱스</th><th>합계</th><th style="width:160px"></th></tr></thead>
        <tbody>
          ${(d.tables || []).map(t => `
            <tr>
              <td>${esc(t.name)}</td>
              <td>${fmtInt(t.rows)}</td>
              <td>${fmtInt(t.data_mb)}MB</td>
              <td>${fmtInt(t.index_mb)}MB</td>
              <td><b>${fmtInt(t.total_mb)}MB</b></td>
              <td><div class="bar" style="width:${Math.round((t.total_mb / maxMb) * 100)}%"></div></td>
            </tr>`).join('')}
        </tbody>
      </table>
    </div>`;

  // 파티션
  if ((d.partitions || []).length) {
    document.getElementById('db-partition-panel').style.display = '';
    document.getElementById('db-partitions').innerHTML = `
      <div class="table-wrap">
        <table class="data-table">
          <thead><tr><th>파티션</th><th>행 수</th><th>크기</th></tr></thead>
          <tbody>
            ${d.partitions.map(p => `
              <tr><td>${esc(p.name)}</td><td>${fmtInt(p.rows)}</td><td>${fmtInt(p.total_mb)}MB</td></tr>`).join('')}
          </tbody>
        </table>
      </div>`;
  }

  // 마이그레이션
  document.getElementById('db-migrations').innerHTML = (d.migrations || []).map(m => `
    <div class="mig-row">
      <div class="mig-head">
        <span class="mig-name">${esc(m.title)}</span>
        <span class="mig-tag ${m.risk === '중간' ? 'risk-mid' : 'risk-low'}">위험 ${esc(m.risk)}</span>
        ${m.stop_batch ? '<span class="mig-tag risk-mid">배치 중단 필요</span>' : ''}
        <span style="color:var(--text-muted);font-size:10.5px">${esc(m.file)}</span>
      </div>
      <code class="mig-cmd">${esc(m.run)}</code>
      <div class="mig-revert">되돌리기: ${esc(m.revert)}</div>
    </div>`).join('');
}

async function loadHealth() {
  let d;
  try {
    d = await fetchJSON('/api/db/data-health');
  } catch (e) {
    document.getElementById('db-health').innerHTML =
      `<div class="db-warn">${esc(String(e))}</div>`;
    return;
  }
  document.getElementById('db-health').innerHTML = (d.checks || []).map(c => {
    const lag = c.lag_days;
    const cls = c.error ? 'bad' : lag == null ? 'bad' : lag <= 4 ? 'ok' : lag <= 10 ? 'warn' : 'bad';
    return `
      <div class="health-row">
        <span class="health-dot ${cls}"></span>
        <span class="health-name">${esc(c.label)}</span>
        <span class="health-meta">${esc(c.table)}</span>
        <span>최근 <b style="color:var(--text-primary)">${esc(c.latest || '없음')}</b></span>
        <span class="health-meta">${lag != null ? `${lag}일 전` : ''}</span>
        <span class="health-meta">${c.rows_on_latest ? `${fmtInt(c.rows_on_latest)}건` : ''}</span>
        ${c.error ? `<span style="color:var(--bull)">${esc(c.error)}</span>` : ''}
      </div>`;
  }).join('');
}

function metric(label, value, sub = '') {
  return `<div class="metric">
    <div class="metric-label">${esc(label)}</div>
    <div class="metric-value">${esc(String(value))}</div>
    ${sub ? `<div class="metric-sub">${esc(sub)}</div>` : ''}
  </div>`;
}

// ── 유틸 (페이지 자립) ─────────────────────────────────────────
function fmtInt(v) { return v != null ? Number(v).toLocaleString('ko-KR') : '—'; }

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
