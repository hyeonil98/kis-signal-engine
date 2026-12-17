/* 미국주식 화면
 *
 * 국내 화면과 서식이 다르다. 가격을 `int()` 로 자르지 않는다 — 미국은 센트가 있어
 * 잘라 버리면 $0.95 짜리가 $0 이 된다. 없는 값은 0 이 아니라 '—' 로 둔다:
 * 0 으로 채우면 화면이 "값이 0" 이라고 거짓말한다.
 */
(function () {
  const $ = (id) => document.getElementById(id);

  const esc = (s) => String(s == null ? '' : s)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');

  const num = (v, digits = 2) =>
    (v == null || Number.isNaN(v)) ? '—'
      : Number(v).toLocaleString('en-US', { minimumFractionDigits: digits,
                                            maximumFractionDigits: digits });
  const intf = (v) => (v == null ? '—' : Number(v).toLocaleString('en-US'));

  const money = (v) => {
    if (v == null) return '—';
    const n = Number(v);
    if (n >= 1e9) return '$' + (n / 1e9).toFixed(1) + 'B';
    if (n >= 1e6) return '$' + (n / 1e6).toFixed(1) + 'M';
    if (n >= 1e3) return '$' + (n / 1e3).toFixed(1) + 'K';
    return '$' + n.toFixed(0);
  };

  async function getJSON(url) {
    const r = await fetch(url);
    const j = await r.json();
    if (j && j.error) throw new Error(j.error);
    return j;
  }

  const note = (msg) => `<div class="db-note">${esc(msg)}</div>`;
  const fail = (e) => `<div class="db-note" style="color:var(--bull)">불러오기 실패: ${esc(e.message)}</div>`;

  // ── 수집 현황 ──
  async function loadSummary() {
    const box = $('us-summary');
    try {
      const d = await getJSON('/api/us/summary');
      const cards = [
        ['활성 보통주', intf(d.symbols_active), `전체 ${intf(d.symbols_total)} 종목`],
        ['일봉 행수', intf(d.price_rows), `${intf(d.price_symbols)} 종목`],
        ['수집 기간', `${esc(d.first_date || '—')}`, `~ ${esc(d.last_date || '—')}`],
      ];
      const exRows = (d.by_exchange || []).map(e =>
        `<tr><td>${esc(e.name)} <span style="color:var(--text-muted)">${esc(e.exchange_code)}</span></td>
             <td class="text-center">${intf(e.common_active)}</td>
             <td class="text-center">${intf(e.with_prices)}</td></tr>`).join('');
      // 카드 클래스는 db_tools 화면이 쓰는 .metric* 을 그대로 쓴다.
      // 같은 것을 가리키는 이름을 새로 만들면 한쪽만 고쳐졌을 때 화면이 갈라진다.
      box.innerHTML = cards.map(([t, v, s]) =>
        `<div class="metric"><div class="metric-label">${esc(t)}</div>
           <div class="metric-value">${v}</div>
           <div class="metric-sub">${s}</div></div>`).join('')
        + `<div class="metric" style="grid-column:span 2">
             <div class="metric-label">거래소별</div>
             <div class="table-scroll"><table class="data-table">
               <thead><tr><th>거래소</th><th class="text-center">활성 보통주</th><th class="text-center">일봉 보유</th></tr></thead>
               <tbody>${exRows}</tbody></table></div></div>`;
    } catch (e) { box.innerHTML = fail(e); }
  }

  // ── 전략 신호 ──
  async function loadSignals() {
    const box = $('us-signals');
    box.innerHTML = note('스캔 중… (전 종목 지표를 계산합니다. 몇 초 걸립니다)');
    try {
      const p = new URLSearchParams();
      if ($('us-sig-date').value) p.set('target_date', $('us-sig-date').value);
      if ($('us-sig-exchange').value) p.set('exchange', $('us-sig-exchange').value);
      const d = await getJSON('/api/us/signals?' + p.toString());
      if (d.note) { box.innerHTML = note(d.note); return; }

      const head = `<div class="db-note" style="margin-bottom:8px">
        기준일 <b>${esc(d.target_date)}</b> · 조건 통과 <b>${intf(d.candidates_total)}</b>종목 중
        상위 <b>${intf(d.count)}</b> 선정 ·
        목표 +${((d.params?.target_profit_rate || 0) * 100).toFixed(0)}% ·
        최대 보유 ${intf(d.params?.max_hold_days)}거래일 ·
        수수료 편도 ${((d.params?.commission_rate || 0) * 100).toFixed(3)}%
      </div>`;
      if (!d.signals || !d.signals.length) {
        box.innerHTML = head + note('진입 조건을 통과한 종목이 없습니다');
        return;
      }
      const rows = d.signals.map(s => `<tr>
        <td class="text-center">${s.rank}</td>
        <td><b>${esc(s.symbol)}</b> <span style="color:var(--text-muted)">${esc(s.exchange)}</span>
            <div style="color:var(--text-muted);font-size:11px">${esc(s.name)}</div></td>
        <td class="text-right">$${num(s.close)}</td>
        <td class="text-right" style="color:var(--green-soft)">$${num(s.target_price)}</td>
        <td class="text-right" style="color:var(--bull)">$${num(s.stop_price)}</td>
        <td class="text-center">${num(s.high_52w_pct, 1)}%</td>
        <td class="text-center">${num(s.volume_ratio)}x</td>
        <td class="text-center">${num(s.atr_pct, 1)}%</td>
        <td class="text-center">${money(s.dollar_volume)}</td>
        <td class="text-center"><b>${num(s.score, 0)}</b></td></tr>`).join('');
      box.innerHTML = head + `<div class="table-scroll"><table class="data-table">
        <thead><tr><th class="text-center">#</th><th>종목</th><th class="text-right">종가</th>
          <th class="text-right">목표</th><th class="text-right">손절</th>
          <th class="text-center">52주비</th><th class="text-center">거래량</th>
          <th class="text-center">ATR</th><th class="text-center">거래대금</th>
          <th class="text-center">점수</th></tr></thead>
        <tbody>${rows}</tbody></table></div>`;
    } catch (e) { box.innerHTML = fail(e); }
  }

  // ── 종목 검색 ──
  async function loadStocks() {
    const box = $('us-stocks');
    box.innerHTML = note('검색 중…');
    try {
      const p = new URLSearchParams({ limit: '50' });
      if ($('us-q').value.trim()) p.set('q', $('us-q').value.trim());
      if ($('us-exchange').value) p.set('exchange', $('us-exchange').value);
      const d = await getJSON('/api/us/stocks?' + p.toString());
      if (!d.stocks || !d.stocks.length) { box.innerHTML = note('일치하는 종목이 없습니다'); return; }
      const rows = d.stocks.map(s => `<tr>
        <td><a href="#" class="us-sym" data-symbol="${esc(s.symbol)}" data-exchange="${esc(s.exchange_code)}"><b>${esc(s.symbol)}</b></a>
            <span style="color:var(--text-muted)">${esc(s.exchange_code)}</span></td>
        <td>${esc(s.english_name || s.korean_name || '')}</td>
        <td class="text-right">${s.last_close == null ? '—' : '$' + num(s.last_close)}</td>
        <td class="text-center">${esc(s.last_date || '—')}</td>
        <td class="text-center">${intf(s.rows_cnt)}</td></tr>`).join('');
      box.innerHTML = `<div class="table-scroll"><table class="data-table">
        <thead><tr><th>심볼</th><th>이름</th><th class="text-right">최근 종가</th>
          <th class="text-center">최근 거래일</th><th class="text-center">보유 행수</th></tr></thead>
        <tbody>${rows}</tbody></table></div>`
        + (d.truncated ? note(`상위 ${d.limit}건만 표시했습니다 — 검색어를 좁히세요`) : '');

      box.querySelectorAll('.us-sym').forEach(a => a.addEventListener('click', ev => {
        ev.preventDefault();
        loadPrices(a.dataset.symbol, a.dataset.exchange);
      }));
    } catch (e) { box.innerHTML = fail(e); }
  }

  // ── 일봉 ──
  async function loadPrices(symbol, exchange) {
    const box = $('us-prices');
    box.innerHTML = note(`${symbol} 일봉 불러오는 중…`);
    try {
      const p = new URLSearchParams({ symbol, days: '60' });
      if (exchange) p.set('exchange', exchange);
      const d = await getJSON('/api/us/prices?' + p.toString());
      if (!d.prices || !d.prices.length) { box.innerHTML = note(`${symbol} 일봉이 없습니다`); return; }
      const rows = d.prices.map(r => {
        const up = (r.change_rate || 0) >= 0;
        return `<tr>
          <td>${esc(r.trade_date)}</td>
          <td class="text-right">${num(r.open)}</td>
          <td class="text-right">${num(r.high)}</td>
          <td class="text-right">${num(r.low)}</td>
          <td class="text-right"><b>${num(r.close)}</b></td>
          <td class="text-right" style="color:${up ? 'var(--green-soft)' : 'var(--bull)'}">
            ${r.change_rate == null ? '—' : (up ? '+' : '') + num(r.change_rate)}%</td>
          <td class="text-right">${intf(r.volume)}</td>
          <td class="text-right">${money(r.amount)}</td></tr>`;
      }).join('');
      box.innerHTML = `<div class="db-title" style="margin-bottom:8px">${esc(symbol)} 일봉 (최근 ${d.count}일, USD)</div>
        <div class="table-scroll" style="max-height:420px"><table class="data-table">
        <thead><tr><th>거래일</th><th class="text-right">시가</th><th class="text-right">고가</th>
          <th class="text-right">저가</th><th class="text-right">종가</th><th class="text-right">등락</th>
          <th class="text-right">거래량</th><th class="text-right">거래대금</th></tr></thead>
        <tbody>${rows}</tbody></table></div>`;
    } catch (e) { box.innerHTML = fail(e); }
  }

  // ── 수집 구멍 ──
  async function loadGaps() {
    const box = $('us-gaps');
    box.innerHTML = note('불러오는 중…');
    try {
      const minRows = parseInt($('us-min-rows').value, 10) || 0;
      const d = await getJSON(`/api/us/gaps?min_rows=${minRows}&limit=200`);
      const kinds = Object.entries(d.kinds || {}).map(([k, v]) => `${k} ${intf(v)}`).join(' · ');
      if (!d.gaps || !d.gaps.length) {
        box.innerHTML = note('구멍이 없습니다'); return;
      }
      const rows = d.gaps.map(g => `<tr>
        <td><span class="badge">${esc(g.gap_kind)}</span></td>
        <td><b>${esc(g.symbol)}</b> <span style="color:var(--text-muted)">${esc(g.exchange_code)}</span></td>
        <td>${esc(g.english_name || '')}</td>
        <td class="text-center">${intf(g.rows_cnt)}</td>
        <td class="text-center">${esc(g.last_date || '—')}</td></tr>`).join('');
      box.innerHTML = `<div class="db-note" style="margin-bottom:8px">${esc(kinds)}</div>
        <div class="table-scroll" style="max-height:360px"><table class="data-table">
        <thead><tr><th>종류</th><th>심볼</th><th>이름</th>
          <th class="text-center">행수</th><th class="text-center">최근</th></tr></thead>
        <tbody>${rows}</tbody></table></div>`
        + (d.truncated ? note('상위 200건만 표시했습니다') : '');
    } catch (e) { box.innerHTML = fail(e); }
  }

  document.addEventListener('DOMContentLoaded', () => {
    loadSummary();
    loadGaps();
    $('us-sig-run').addEventListener('click', loadSignals);
    $('us-search').addEventListener('click', loadStocks);
    $('us-q').addEventListener('keydown', (e) => { if (e.key === 'Enter') loadStocks(); });
    $('us-gaps-run').addEventListener('click', loadGaps);
  });
})();
