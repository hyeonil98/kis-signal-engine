/* 로그 화면 — DB 월별 샤드(tb_app_log_YYYYMM) 조회
 *
 * 이 화면이 조심하는 것: **잘렸다는 사실을 숨기지 않는다.** 상한에 걸렸는데
 * 아무 말이 없으면 화면이 "이게 전부" 로 보이고, 정작 찾던 줄이 잘려 나간 걸 모른다.
 */
(function () {
  const $ = (id) => document.getElementById(id);

  const esc = (s) => String(s == null ? '' : s)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
  const intf = (v) => (v == null ? '—' : Number(v).toLocaleString('ko-KR'));

  // 레벨별 색. WARNING 과 ERROR 가 눈으로 구분돼야 한다 —
  // 같은 색이면 경고 더미 속에서 진짜 에러를 못 찾는다.
  const LEVEL_COLOR = {
    DEBUG:    'var(--text-muted)',
    INFO:     'var(--text-secondary)',
    WARNING:  'var(--yellow)',
    ERROR:    'var(--bull)',
    CRITICAL: 'var(--bull)',
  };

  async function getJSON(url) {
    const r = await fetch(url);
    const j = await r.json();
    if (j && j.error) throw new Error(j.error);
    return j;
  }

  const note = (msg) => `<div class="db-note">${esc(msg)}</div>`;
  const fail = (e) => `<div class="db-note" style="color:var(--bull)">불러오기 실패: ${esc(e.message)}</div>`;

  function params() {
    const p = new URLSearchParams();
    p.set('hours', $('log-hours').value);
    p.set('limit', $('log-limit').value);
    if ($('log-min-level').value) p.set('min_level', $('log-min-level').value);
    if ($('log-type').value) p.set('log_type', $('log-type').value);
    if ($('log-q').value.trim()) p.set('q', $('log-q').value.trim());
    return p;
  }

  async function loadMeta() {
    try {
      const d = await getJSON('/api/app-logs/meta?hours=' + $('log-hours').value);

      // 로거 드롭다운 — 고른 값은 유지한다(새로고침할 때마다 초기화되면 못 쓴다)
      const sel = $('log-type');
      const cur = sel.value;
      sel.innerHTML = '<option value="">전체 로거</option>'
        + (d.log_types || []).map(([t, n]) =>
            `<option value="${esc(t)}">${esc(t)} (${intf(n)})</option>`).join('');
      sel.value = cur;

      const levels = (d.levels || []).map(([l, n]) =>
        `<span style="color:${LEVEL_COLOR[l] || 'var(--text-muted)'}">${esc(l)} ${intf(n)}</span>`
      ).join(' · ');
      const hosts = (d.hosts || []).map(([h, n]) => `${esc(h)} ${intf(n)}`).join(' · ');
      $('log-meta').innerHTML =
        `최근 ${esc(d.hours)}시간 — ${levels || '기록 없음'}`
        + (hosts ? `<br>호스트: ${hosts}` : '');

      const shards = (d.shards || []).map(s => `<tr>
        <td><code>${esc(s.table)}</code></td>
        <td class="text-center">${esc(s.month || '—')}</td>
        <td class="text-right">${intf(s.rows)}</td>
        <td class="text-right">${s.mb == null ? '—' : s.mb + ' MB'}</td></tr>`).join('');
      $('log-shards').innerHTML = shards
        ? `<div class="table-scroll"><table class="data-table">
             <thead><tr><th>샤드</th><th class="text-center">해당 월</th>
               <th class="text-right">행수(추정)</th><th class="text-right">크기</th></tr></thead>
             <tbody>${shards}</tbody></table></div>
           <div class="db-note" style="margin-top:8px">합계 ${d.total_mb} MB ·
             행수는 InnoDB 추정치라 실제와 다를 수 있습니다</div>`
        : note('샤드가 없습니다');
    } catch (e) {
      $('log-meta').innerHTML = fail(e);
    }
  }

  async function loadLogs() {
    const box = $('log-rows');
    box.innerHTML = note('불러오는 중…');
    try {
      const d = await getJSON('/api/app-logs?' + params().toString());
      if (!d.logs || !d.logs.length) { box.innerHTML = note('조건에 맞는 로그가 없습니다'); return; }

      const rows = d.logs.map(l => {
        const color = LEVEL_COLOR[l.level] || 'var(--text-muted)';
        const exc = l.exception
          ? `<details style="margin-top:4px"><summary style="cursor:pointer;color:var(--bull)">트레이스백</summary>
               <pre style="white-space:pre-wrap;font-size:11px;margin:6px 0 0">${esc(l.exception)}</pre></details>`
          : '';
        return `<tr>
          <td style="white-space:nowrap;color:var(--text-muted);font-size:11px">${esc(l.logged_at)}</td>
          <td style="color:${color};font-weight:600;white-space:nowrap">${esc(l.level)}</td>
          <td style="white-space:nowrap">${esc(l.log_type)}</td>
          <td style="color:var(--text-muted);font-size:11px;white-space:nowrap">${esc(l.source)}</td>
          <td><span style="white-space:pre-wrap">${esc(l.message)}</span>${exc}</td>
        </tr>`;
      }).join('');

      // 잘렸으면 분명히 말한다
      const trunc = d.truncated
        ? `<div class="db-note" style="color:var(--yellow);margin-top:8px">
             상한 ${intf(d.limit)}줄에 걸렸습니다 — <b>더 있습니다.</b>
             조회 줄 수를 늘리거나 조건을 좁히세요</div>`
        : '';
      box.innerHTML = `<div class="db-note" style="margin-bottom:8px">
          ${intf(d.count)}줄 · 훑은 샤드: ${(d.shards || []).map(esc).join(', ') || '없음'}</div>
        <div class="table-scroll" style="max-height:620px"><table class="data-table">
          <thead><tr><th>시각</th><th>레벨</th><th>로거</th><th>위치</th><th>내용</th></tr></thead>
          <tbody>${rows}</tbody></table></div>${trunc}`;
    } catch (e) { box.innerHTML = fail(e); }
  }

  function refresh() { loadMeta(); loadLogs(); }

  document.addEventListener('DOMContentLoaded', () => {
    refresh();
    $('log-search').addEventListener('click', loadLogs);
    $('log-hours').addEventListener('change', refresh);
    $('log-min-level').addEventListener('change', loadLogs);
    $('log-type').addEventListener('change', loadLogs);
    $('log-limit').addEventListener('change', loadLogs);
    $('log-q').addEventListener('keydown', (e) => { if (e.key === 'Enter') loadLogs(); });
  });
})();
