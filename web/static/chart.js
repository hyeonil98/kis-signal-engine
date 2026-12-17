/* ============================================================
   종목 차트 페이지 스크립트
   TradingView Lightweight Charts v4 사용
   ============================================================ */

// ── 상태 ───────────────────────────────────────────────────────
let _currentCode  = null;
let _currentName  = null;
let _rawData      = [];
let _searchTimer  = null;
let _activePreset = 6;
let _chartsReady  = false;   // 차트 인스턴스 생성 여부

// 차트 인스턴스
const _charts = { main: null, volume: null, rsi: null, macd: null, stoch: null };
// 시리즈 인스턴스
const _s = {};
// 지표 활성 여부
const _tog = {
  bb: true, ma20: true, ma60: false, ma224: false,
  ichimoku: false, volume: true, rsi: true, macd: false, stoch: false,
};

// ── 테마 옵션 ──────────────────────────────────────────────────
function _chartBaseOpts() {
  const dark = document.documentElement.getAttribute('data-theme') !== 'light';
  return {
    layout: {
      background: { color: dark ? '#0d0f14' : '#ffffff' },
      textColor:  dark ? '#9ca3b0' : '#374151',
    },
    grid: {
      vertLines: { color: dark ? 'rgba(255,255,255,.04)' : 'rgba(0,0,0,.05)' },
      horzLines: { color: dark ? 'rgba(255,255,255,.04)' : 'rgba(0,0,0,.05)' },
    },
    crosshair: { mode: LightweightCharts.CrosshairMode.Normal },
    rightPriceScale: { borderColor: dark ? 'rgba(255,255,255,.08)' : 'rgba(0,0,0,.1)' },
    timeScale: {
      borderColor:    dark ? 'rgba(255,255,255,.08)' : 'rgba(0,0,0,.1)',
      timeVisible:    true,
      secondsVisible: false,
    },
    handleScroll: { mouseWheel: true, pressedMouseMove: true },
    handleScale:  { axisPressedMouseMove: true, mouseWheel: true },
  };
}

// ── 초기화 ─────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  _applyThemeIcon();
  _setupSearch();

  const params = new URLSearchParams(location.search);
  const code = params.get('code');
  const name = params.get('name');
  if (code) {
    document.getElementById('stock-search').value = name ? `${name} (${code})` : code;
    loadStock(code, name || '');
  }
});

// ── 차트 생성 (데이터 로드 시 최초 1회) ──────────────────────
function _ensureCharts() {
  if (_chartsReady) return;
  _chartsReady = true;

  const opts = _chartBaseOpts();
  const noTimeScale = { ...opts, timeScale: { ...opts.timeScale, visible: false } };

  // ─ 메인 ─
  _charts.main = LightweightCharts.createChart(document.getElementById('chart-main'), { ...opts, height: 400 });

  _s.candle   = _charts.main.addCandlestickSeries({
    upColor: '#FF3B30', downColor: '#007AFF',
    wickUpColor: '#FF3B30', wickDownColor: '#007AFF',
    borderVisible: false,
  });
  _s.bbUpper  = _charts.main.addLineSeries({ color: 'rgba(123,97,255,.75)', lineWidth: 1, lineStyle: 0, priceLineVisible: false, lastValueVisible: false, visible: _tog.bb });
  _s.bbMiddle = _charts.main.addLineSeries({ color: 'rgba(123,97,255,.4)',  lineWidth: 1, lineStyle: 1, priceLineVisible: false, lastValueVisible: false, visible: _tog.bb });
  _s.bbLower  = _charts.main.addLineSeries({ color: 'rgba(123,97,255,.75)', lineWidth: 1, lineStyle: 0, priceLineVisible: false, lastValueVisible: false, visible: _tog.bb });
  _s.ma20     = _charts.main.addLineSeries({ color: '#FFD600', lineWidth: 1, priceLineVisible: false, lastValueVisible: false, visible: _tog.ma20 });
  _s.ma60     = _charts.main.addLineSeries({ color: '#FF6D00', lineWidth: 1, priceLineVisible: false, lastValueVisible: false, visible: _tog.ma60 });
  _s.ma224    = _charts.main.addLineSeries({ color: '#00C853', lineWidth: 2, priceLineVisible: false, lastValueVisible: false, visible: _tog.ma224 });
  _s.cloudTop = _charts.main.addLineSeries({ color: 'rgba(41,121,255,.55)', lineWidth: 1, lineStyle: 2, priceLineVisible: false, lastValueVisible: false, visible: _tog.ichimoku });
  _s.cloudBot = _charts.main.addLineSeries({ color: 'rgba(255,59,48,.55)',  lineWidth: 1, lineStyle: 2, priceLineVisible: false, lastValueVisible: false, visible: _tog.ichimoku });

  // ─ 거래량 ─
  _charts.volume = LightweightCharts.createChart(document.getElementById('chart-volume'), { ...noTimeScale, height: 90 });
  _s.volume = _charts.volume.addHistogramSeries({ priceFormat: { type: 'volume' }, priceScaleId: 'vol' });
  _charts.volume.priceScale('vol').applyOptions({ scaleMargins: { top: 0.1, bottom: 0 } });

  // ─ RSI ─
  _charts.rsi = LightweightCharts.createChart(document.getElementById('chart-rsi'), { ...noTimeScale, height: 110 });
  _s.rsi = _charts.rsi.addLineSeries({ color: '#2979FF', lineWidth: 2, priceLineVisible: false, lastValueVisible: true });
  _s.rsi.createPriceLine({ price: 70, color: 'rgba(255,59,48,.5)',  lineWidth: 1, lineStyle: 2, axisLabelVisible: true, title: '70' });
  _s.rsi.createPriceLine({ price: 30, color: 'rgba(41,121,255,.5)', lineWidth: 1, lineStyle: 2, axisLabelVisible: true, title: '30' });

  // ─ MACD ─
  _charts.macd = LightweightCharts.createChart(document.getElementById('chart-macd'), { ...noTimeScale, height: 100 });
  _s.macdHist   = _charts.macd.addHistogramSeries({ priceLineVisible: false, lastValueVisible: false });
  _s.macdLine   = _charts.macd.addLineSeries({ color: '#2979FF', lineWidth: 1, priceLineVisible: false, lastValueVisible: true });
  _s.macdSig    = _charts.macd.addLineSeries({ color: '#FF3B30', lineWidth: 1, priceLineVisible: false, lastValueVisible: true });

  // ─ 스토캐스틱 ─
  _charts.stoch = LightweightCharts.createChart(document.getElementById('chart-stoch'), { ...noTimeScale, height: 100 });
  _s.stochK = _charts.stoch.addLineSeries({ color: '#FFD600', lineWidth: 1, priceLineVisible: false, lastValueVisible: true });
  _s.stochD = _charts.stoch.addLineSeries({ color: '#FF6D00', lineWidth: 1, lineStyle: 1, priceLineVisible: false, lastValueVisible: true });
  _s.stochK.createPriceLine({ price: 80, color: 'rgba(255,59,48,.5)',  lineWidth: 1, lineStyle: 2, axisLabelVisible: true, title: '80' });
  _s.stochK.createPriceLine({ price: 20, color: 'rgba(41,121,255,.5)', lineWidth: 1, lineStyle: 2, axisLabelVisible: true, title: '20' });

  // 타임스케일 동기화
  _syncTimeScale();

  // 크로스헤어 → 레전드 업데이트
  _charts.main.subscribeCrosshairMove(param => {
    if (!param.time) { _clearLegends(); return; }
    const candle = param.seriesData?.get(_s.candle);
    _updateMainLegend(candle);
    const d = _rawData.find(r => r.date === param.time);
    if (d) _updateSubLegends(d);
  });

  // 리사이즈 감지
  new ResizeObserver(() => _resizeAll()).observe(document.getElementById('charts-area'));
}

// ── 타임스케일 동기화 ──────────────────────────────────────────
function _syncTimeScale() {
  const slaves = [_charts.volume, _charts.rsi, _charts.macd, _charts.stoch];
  _charts.main.timeScale().subscribeVisibleLogicalRangeChange(range => {
    if (!range) return;
    slaves.forEach(c => { try { c?.timeScale().setVisibleLogicalRange(range); } catch {} });
  });
}

// ── 리사이즈 ───────────────────────────────────────────────────
function _resizeAll() {
  const w = document.getElementById('charts-area')?.clientWidth || 800;
  const sizes = { main: 400, volume: 90, rsi: 110, macd: 100, stoch: 100 };
  Object.entries(sizes).forEach(([k, h]) => {
    try { _charts[k]?.resize(w - 2, h); } catch {}
  });
}

// ── 레전드 ────────────────────────────────────────────────────
function _clearLegends() {
  const ids = ['legend-main', 'legend-rsi', 'legend-volume', 'legend-macd', 'legend-stoch'];
  ids.forEach(id => {
    const el = document.getElementById(id);
    if (el) el.innerHTML = '';
  });
}

function _updateMainLegend(candle) {
  const el = document.getElementById('legend-main');
  if (!el || !candle) return;
  const chg   = candle.close - candle.open;
  const pct   = candle.open ? (chg / candle.open * 100) : 0;
  const color = chg >= 0 ? '#FF3B30' : '#007AFF';
  el.innerHTML = `
    <span style="color:${color};font-weight:700">
      O:${fmtP(candle.open)} &nbsp;H:${fmtP(candle.high)} &nbsp;L:${fmtP(candle.low)} &nbsp;C:${fmtP(candle.close)}
    </span>
    <span style="color:${color};margin-left:6px">${chg >= 0 ? '+' : ''}${pct.toFixed(2)}%</span>`;
}

function _updateSubLegends(d) {
  // RSI
  const rsiEl = document.getElementById('legend-rsi');
  if (rsiEl && d.rsi_14 != null) {
    const v = parseFloat(d.rsi_14);
    rsiEl.textContent = v.toFixed(1);
    rsiEl.style.color = v >= 70 ? 'var(--bull)' : v <= 30 ? 'var(--bear)' : 'var(--accent-soft)';
  }
  // 거래량
  const volEl = document.getElementById('legend-volume');
  if (volEl && d.volume != null) {
    const v = parseFloat(d.volume);
    volEl.textContent = v >= 1e6 ? (v / 1e6).toFixed(1) + 'M주' : Math.round(v / 1000) + 'K주';
  }
  // MACD
  const macdEl = document.getElementById('legend-macd');
  if (macdEl && d.macd_line != null) {
    macdEl.innerHTML = `
      <span style="color:#2979FF">MACD:${parseFloat(d.macd_line || 0).toFixed(2)}</span>
      <span style="color:#FF3B30;margin-left:6px">Sig:${parseFloat(d.macd_signal || 0).toFixed(2)}</span>
      <span style="color:${parseFloat(d.macd_histogram||0)>=0?'#00C853':'#FF3B30'};margin-left:6px">Hist:${parseFloat(d.macd_histogram||0).toFixed(2)}</span>`;
  }
  // 스토캐스틱
  const stochEl = document.getElementById('legend-stoch');
  if (stochEl && d.stoch_k != null) {
    stochEl.innerHTML = `
      <span style="color:#FFD600">K:${parseFloat(d.stoch_k||0).toFixed(1)}</span>
      <span style="color:#FF6D00;margin-left:6px">D:${parseFloat(d.stoch_d||0).toFixed(1)}</span>`;
  }
}

// ── 종목 로드 ──────────────────────────────────────────────────
async function loadStock(code, name) {
  _currentCode = code;
  _currentName = name;

  const p = new URLSearchParams({ code, name: name || '' });
  history.replaceState({}, '', '/chart?' + p.toString());

  const { start, end } = _getDateRange();

  // 로딩 상태 시작
  document.getElementById('stock-search').disabled = true;
  document.getElementById('chart-empty').style.display   = 'none';
  document.getElementById('charts-area').style.display   = 'none';
  document.getElementById('stock-info-bar').style.display = 'none';
  document.getElementById('chart-loading').style.display = 'block';

  try {
    const data = await fetchJSON(`/api/chart/data/${encodeURIComponent(code)}?start=${start}&end=${end}`);
    if (data.error) throw new Error(data.error);

    _rawData = data.data || [];
    if (!_rawData.length) {
      document.getElementById('chart-loading').style.display = 'none';
      document.getElementById('chart-empty').style.display   = 'block';

      // 진단: DB에 데이터가 아예 없는지 vs. 기간 밖에 있는지 구분
      if (data.avail_max) {
        const hint = data.avail_min
          ? `수집된 기간: ${data.avail_min} ~ ${data.avail_max}`
          : `마지막 데이터: ${data.avail_max}`;
        toast(`[${code}] 선택 기간(${start} ~ ${end})에 데이터 없음 — ${hint}`, 'warning', 'bi-calendar-x');
      } else {
        toast(`[${code}] DB에 가격 데이터가 없습니다. 배치 수집을 먼저 실행하세요.`, 'danger', 'bi-database-x');
      }
      return;
    }

    // ① 차트 영역 표시 → ② requestAnimationFrame으로 레이아웃 확보 후 차트 생성
    document.getElementById('chart-loading').style.display   = 'none';
    document.getElementById('charts-area').style.display     = 'block';
    document.getElementById('stock-info-bar').style.display  = 'flex';

    if (_chartsReady) {
      // 이미 생성된 경우: rAF 불필요, 즉시 렌더
      _resizeAll();
      _renderAllSeries(_rawData);
      _renderStockInfoBar(data.stock, _rawData);
      _updatePeriodLabel();
    } else {
      // 최초 생성: rAF 두 번으로 레이아웃 확보 후 차트 초기화
      requestAnimationFrame(() => requestAnimationFrame(() => {
        _ensureCharts();
        _resizeAll();
        _renderAllSeries(_rawData);
        _renderStockInfoBar(data.stock, _rawData);
        _updatePeriodLabel();
      }));
    }

  } catch (e) {
    document.getElementById('chart-loading').style.display = 'none';
    document.getElementById('chart-empty').style.display   = 'block';
    toast(`차트 로드 실패: ${e.message}`, 'danger', 'bi-exclamation-triangle');
    console.error(e);
  } finally {
    document.getElementById('stock-search').disabled = false;
  }
}

// ── 전체 시리즈 렌더링 ─────────────────────────────────────────
function _renderAllSeries(data) {
  // 캔들
  const candles = data
    .filter(d => d.open_price && d.high_price && d.low_price && d.close_price)
    .map(d => ({ time: d.date, open: +d.open_price, high: +d.high_price, low: +d.low_price, close: +d.close_price }));
  _s.candle.setData(candles);

  // BB / MA / 구름
  _setLine(_s.bbUpper,  data, 'bb_upper_20');
  _setLine(_s.bbMiddle, data, 'bb_middle_20');
  _setLine(_s.bbLower,  data, 'bb_lower_20');
  _setLine(_s.ma20,     data, 'sma_20');
  _setLine(_s.ma60,     data, 'sma_60');
  _setLine(_s.ma224,    data, 'sma_224');
  _setLine(_s.cloudTop, data, 'cloud_top');
  _setLine(_s.cloudBot, data, 'cloud_bottom');

  // 거래량
  _s.volume.setData(data
    .filter(d => d.volume != null)
    .map(d => ({
      time:  d.date,
      value: +d.volume,
      color: (+d.close_price||0) >= (+d.open_price||0) ? 'rgba(255,59,48,.5)' : 'rgba(0,122,255,.5)',
    })));

  // RSI
  _setLine(_s.rsi, data, 'rsi_14');

  // MACD
  _s.macdHist.setData(data
    .filter(d => d.macd_histogram != null)
    .map(d => ({
      time:  d.date,
      value: +d.macd_histogram,
      color: +d.macd_histogram >= 0 ? 'rgba(0,200,83,.75)' : 'rgba(255,59,48,.75)',
    })));
  _setLine(_s.macdLine, data, 'macd_line');
  _setLine(_s.macdSig,  data, 'macd_signal');

  // 스토캐스틱
  _setLine(_s.stochK, data, 'stoch_k');
  _setLine(_s.stochD, data, 'stoch_d');

  // 캔들 패턴 마커
  _setMarkers(data, candles);

  _charts.main.timeScale().fitContent();
}

function _setLine(series, data, field) {
  series.setData(
    data.filter(d => d[field] != null).map(d => ({ time: d.date, value: +d[field] }))
  );
}

// ── 패턴 마커 ──────────────────────────────────────────────────
const PATTERNS = [
  { key: 'is_hammer',               label: '망치',     color: '#FF3B30' },
  { key: 'is_inverted_hammer',      label: '역망치',   color: '#FF6D00' },
  { key: 'is_bullish_engulfing',    label: '강세장악', color: '#00C853' },
  { key: 'is_morning_star',         label: '샛별형',   color: '#FFD600' },
  { key: 'is_three_white_soldiers', label: '적삼병',   color: '#FF3B30' },
];

function _setMarkers(data, candles) {
  const dateSet    = new Set(candles.map(c => c.time));
  const markers    = [];
  const activePats = new Set();

  data.forEach(d => {
    let hit = false;
    PATTERNS.forEach(p => {
      if (parseInt(d[p.key]) === 1 && dateSet.has(d.date)) {
        activePats.add(p.key);
        if (!hit) {
          markers.push({ time: d.date, position: 'belowBar', color: p.color, shape: 'arrowUp', text: p.label });
          hit = true;
        }
      }
    });
    if (!hit && d.candle_signal === 'BUY' && dateSet.has(d.date)) {
      markers.push({ time: d.date, position: 'belowBar', color: '#2979FF', shape: 'circle', text: '신호' });
    }
  });

  markers.sort((a, b) => a.time < b.time ? -1 : 1);
  _s.candle.setMarkers(markers);

  const legendEl = document.getElementById('pattern-legend');
  if (activePats.size) {
    legendEl.style.display = 'flex';
    legendEl.innerHTML = [...activePats].map(k => {
      const p = PATTERNS.find(x => x.key === k);
      return `<span class="pat-tag" style="background:${p.color}22;color:${p.color}">
        <i class="bi bi-caret-up-fill" style="font-size:9px"></i> ${p.label}
      </span>`;
    }).join('');
  } else {
    legendEl.style.display = 'none';
  }
}

// ── 종목 정보 바 ───────────────────────────────────────────────
function _renderStockInfoBar(stock, data) {
  const last = data[data.length - 1];
  document.getElementById('sib-name').textContent  = stock.korean_name || _currentName || _currentCode;
  document.getElementById('sib-code').textContent  = _currentCode;

  const mktEl = document.getElementById('sib-market');
  mktEl.textContent = stock.market || '';
  mktEl.className = 'badge ' + (stock.market === 'KOSPI' ? 'badge-kospi' : 'badge-kosdaq');

  const close = last?.close_price;
  const rate  = parseFloat(last?.change_rate || 0);
  const color = rate >= 0 ? 'var(--bull)' : 'var(--bear)';

  const priceEl = document.getElementById('sib-price');
  priceEl.textContent = close ? fmtP(close) + '원' : '—';
  priceEl.style.color = color;

  const chgEl = document.getElementById('sib-change');
  chgEl.textContent = (rate >= 0 ? '+' : '') + rate.toFixed(2) + '%';
  chgEl.style.color = color;
}

function _updatePeriodLabel() {
  const el = document.getElementById('sib-period');
  if (!el || !_rawData.length) return;
  el.textContent = `${_rawData[0].date} ~ ${_rawData[_rawData.length - 1].date}  (${_rawData.length}일)`;
}

// ── 날짜 프리셋 ────────────────────────────────────────────────
function _getDateRange() {
  const end   = new Date();
  const start = new Date();
  start.setMonth(start.getMonth() - _activePreset);
  return { start: start.toISOString().slice(0, 10), end: end.toISOString().slice(0, 10) };
}

function setPreset(months) {
  _activePreset = months;
  document.querySelectorAll('.preset-btn').forEach(b => b.classList.remove('active'));
  document.getElementById(`preset-${months}`)?.classList.add('active');
  if (_currentCode) loadStock(_currentCode, _currentName);
}

// ── 지표 토글 ──────────────────────────────────────────────────
function toggleIndicator(key) {
  _tog[key] = !_tog[key];
  document.getElementById(`tog-${key}`)?.classList.toggle('active', _tog[key]);
  if (!_chartsReady) return;

  switch (key) {
    case 'bb':
      [_s.bbUpper, _s.bbMiddle, _s.bbLower].forEach(s => s?.applyOptions({ visible: _tog.bb }));
      break;
    case 'ma20':  _s.ma20?.applyOptions({ visible: _tog.ma20 });   break;
    case 'ma60':  _s.ma60?.applyOptions({ visible: _tog.ma60 });   break;
    case 'ma224': _s.ma224?.applyOptions({ visible: _tog.ma224 }); break;
    case 'ichimoku':
      [_s.cloudTop, _s.cloudBot].forEach(s => s?.applyOptions({ visible: _tog.ichimoku }));
      break;
    case 'volume':
      document.getElementById('panel-volume').style.display = _tog.volume ? 'block' : 'none';
      break;
    case 'rsi':
      document.getElementById('panel-rsi').style.display = _tog.rsi ? 'block' : 'none';
      break;
    case 'macd':
      document.getElementById('panel-macd').style.display = _tog.macd ? 'block' : 'none';
      if (_tog.macd) { try { _resizeAll(); } catch {} }
      break;
    case 'stoch':
      document.getElementById('panel-stoch').style.display = _tog.stoch ? 'block' : 'none';
      if (_tog.stoch) { try { _resizeAll(); } catch {} }
      break;
  }
}

// ── 검색 ───────────────────────────────────────────────────────
function _setupSearch() {
  const input    = document.getElementById('stock-search');
  const dropdown = document.getElementById('search-dropdown');
  document.addEventListener('click', e => {
    if (!input?.contains(e.target) && !dropdown?.contains(e.target))
      dropdown?.classList.remove('open');
  });
}

function onSearchInput(val) {
  clearTimeout(_searchTimer);
  const dropdown = document.getElementById('search-dropdown');
  if (!val || val.length < 1) { dropdown.classList.remove('open'); return; }

  _searchTimer = setTimeout(async () => {
    try {
      const data = await fetchJSON(`/api/chart/search?q=${encodeURIComponent(val)}`);
      const results = data.results || [];
      dropdown.innerHTML = results.length
        ? results.map(r => `
            <div class="search-result-item"
              onclick="selectStock('${esc(r.short_code)}','${esc(r.korean_name || '')}')">
              <span class="sri-code">${esc(r.short_code)}</span>
              <span class="sri-name">${esc(r.korean_name || '-')}</span>
              <span class="badge ${r.market === 'KOSPI' ? 'badge-kospi' : 'badge-kosdaq'}" style="font-size:10px">${esc(r.market)}</span>
            </div>`).join('')
        : `<div style="padding:12px 14px;font-size:12px;color:var(--text-muted)">결과 없음</div>`;
      dropdown.classList.add('open');
    } catch (e) { console.warn('검색 실패:', e); }
  }, 250);
}

function onSearchKey(e) {
  if (e.key === 'Escape') {
    document.getElementById('search-dropdown').classList.remove('open');
  }
  if (e.key === 'Enter') {
    const val = e.target.value.trim();
    if (!val) return;
    const match = val.match(/\((\d{5,6})\)/);
    const code  = match ? match[1] : val.split(/[\s(]/)[0];
    if (code) selectStock(code, '');
  }
}

function selectStock(code, name) {
  const input = document.getElementById('stock-search');
  input.value = name ? `${name} (${code})` : code;
  document.getElementById('search-dropdown').classList.remove('open');
  loadStock(code, name);
}

// ── 전략 빌더 이동 ─────────────────────────────────────────────
function openInStrategyBuilder() {
  window.open('/strategy-builder', '_blank');
}

// ── 테마 ───────────────────────────────────────────────────────
function toggleTheme() {
  const html = document.documentElement;
  const next = html.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
  html.setAttribute('data-theme', next);
  localStorage.setItem('theme', next);
  _applyThemeIcon();
  if (_chartsReady) {
    const opts = _chartBaseOpts();
    Object.values(_charts).forEach(c => { try { c?.applyOptions(opts); } catch {} });
  }
}

function _applyThemeIcon() {
  const theme = document.documentElement.getAttribute('data-theme') || 'dark';
  const icon  = document.getElementById('theme-icon');
  if (icon) icon.className = theme === 'dark' ? 'bi bi-sun-fill' : 'bi bi-moon-fill';
}

// ── 유틸 ───────────────────────────────────────────────────────
async function fetchJSON(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

function esc(s) {
  return String(s || '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

function fmtP(v) {
  return (parseInt(v) || 0).toLocaleString('ko-KR');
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
