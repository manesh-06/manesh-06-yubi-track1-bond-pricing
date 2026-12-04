import { useEffect, useMemo, useRef, useState } from 'react';
import { Activity, ArrowDownRight, ArrowUpRight, CalendarDays, Check, ChevronDown, CircleDollarSign, Clock3, FileCheck2, Gauge, Landmark, LoaderCircle, ShieldCheck, SlidersHorizontal, Sparkles, TrendingDown, Upload, Waves } from 'lucide-react';

type DayCount = 'ACT/ACT ICMA' | 'ACT/ACT ISDA' | 'ACT/365F' | 'ACT/360' | '30E/360';
type Terms = {
  face_value: string;
  annual_coupon_rate_pct: string;
  valuation_date: string;
  maturity_date: string;
  yield_rate_pct: string;
  frequency: string;
  day_count: DayCount;
  market_curve_id?: string;
  issue_date: string;
  first_coupon_date: string;
};
type Example = {
  id: string;
  label: string;
  description: string;
  face_value: number;
  annual_coupon_rate_pct: number;
  maturity_date: string;
  yield_rate_pct: number;
  frequency: number;
  day_count: DayCount;
};
type CashFlow = {
  accrual_start: string;
  payment_date: string;
  coupon_amount: number;
  principal_amount: number;
  total_cash_flow: number;
  period_year_fraction: number;
  discount_periods: number;
  discount_factor: number;
  present_value: number;
};
type PriceResult = {
  face_value: number;
  annual_coupon_rate_pct: number;
  valuation_date: string;
  maturity_date: string;
  yield_rate_pct: number;
  frequency: number;
  day_count: DayCount;
  accrued_interest: number;
  dirty_price: number;
  clean_price: number;
  clean_price_per_100: number;
  coupon_cash_flow: number;
  cash_flows: CashFlow[];
  sensitivity: { yield_rate_pct: number; clean_price_per_100: number }[];
  formula: string;
  discounting_basis: string;
  market_curve_id?: string | null;
  market_curve_source?: string | null;
  market_curve_as_of_date?: string | null;
};
type MarketCurve = { curve_id: string; as_of_date: string; currency: string; source: string; is_synthetic: boolean; points: { tenor_years: number; zero_rate_pct: number }[] };
type CCILSnapshot = { as_of_date: string; currency: string; source: string; points: { tenor_years: number; zero_rate_pct: number }[] };
type CCILComparison = {
  currency: string; source: string; older_date: string; newer_date: string;
  tenor_count: number; tenor_min_years: number; tenor_max_years: number;
  summary: { up_count: number; unchanged_count: number; down_count: number; mean_change_bp: number; median_change_bp: number; min_change_bp: number; min_change_tenor_years: number; max_change_bp: number; max_change_tenor_years: number; direction: string };
  reasoning: string;
  points: { tenor_years: number; older_rate_pct: number; newer_rate_pct: number; change_bp: number }[];
  snapshots: CCILSnapshot[];
  data_note: string;
};

const today = () => {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;
};
const initialTerms = (): Terms => ({
  face_value: '1000', annual_coupon_rate_pct: '4.25', valuation_date: today(),
  maturity_date: '2031-12-04', yield_rate_pct: '4.00', frequency: '2', day_count: 'ACT/ACT ICMA',
  issue_date: '', first_coupon_date: '',
});
const numberFormat = (value: number, digits = 2) => new Intl.NumberFormat('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits }).format(value);
const percent = (value: number, digits = 2) => `${numberFormat(value, digits)}%`;

function apiErrorMessage(detail: unknown): string {
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) {
    const messages = detail.map((item: unknown) => {
      if (typeof item !== 'object' || item === null) return '';
      const issue = item as { loc?: unknown; msg?: unknown };
      const location = Array.isArray(issue.loc) ? issue.loc.filter((part) => part !== 'body').join('.') : '';
      const message = typeof issue.msg === 'string' ? issue.msg : 'Invalid input';
      return location ? `${location}: ${message}` : message;
    }).filter(Boolean);
    if (messages.length) return messages.join(' · ');
  }
  return 'Check the entered bond terms and dates.';
}

function SensitivityChart({ points, currentYield }: { points: PriceResult['sensitivity']; currentYield: number }) {
  const width = 620;
  const height = 190;
  const pad = { top: 15, right: 16, bottom: 30, left: 50 };
  const values = points.map((point) => point.clean_price_per_100);
  const minY = Math.min(...values);
  const maxY = Math.max(...values);
  const spanY = Math.max(maxY - minY, 0.01);
  const x = (index: number) => pad.left + index * (width - pad.left - pad.right) / Math.max(points.length - 1, 1);
  const y = (value: number) => pad.top + (maxY - value) / spanY * (height - pad.top - pad.bottom);
  const path = points.map((point, index) => `${index === 0 ? 'M' : 'L'} ${x(index).toFixed(1)} ${y(point.clean_price_per_100).toFixed(1)}`).join(' ');
  const currentIndex = points.reduce((best, point, index) => Math.abs(point.yield_rate_pct - currentYield) < Math.abs(points[best].yield_rate_pct - currentYield) ? index : best, 0);
  return (
    <div className="chart-wrap">
      <svg className="sensitivity-chart" viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Clean price sensitivity to yield changes">
        <defs><linearGradient id="areaTint" x1="0" x2="0" y1="0" y2="1"><stop offset="0%" stopColor="#377a73" stopOpacity=".17"/><stop offset="100%" stopColor="#377a73" stopOpacity="0"/></linearGradient></defs>
        {[0, 0.5, 1].map((fraction) => {
          const lineY = pad.top + fraction * (height - pad.top - pad.bottom);
          const label = maxY - fraction * spanY;
          return <g key={fraction}><line x1={pad.left} x2={width - pad.right} y1={lineY} y2={lineY} className="chart-grid"/><text x={pad.left - 9} y={lineY + 4} textAnchor="end" className="chart-label">{numberFormat(label, 2)}</text></g>;
        })}
        <path d={`${path} L ${x(points.length - 1)} ${height - pad.bottom} L ${x(0)} ${height - pad.bottom} Z`} fill="url(#areaTint)" />
        <path d={path} className="chart-line" />
        {points.map((point, index) => <g key={`${point.yield_rate_pct}-${index}`}>
          <circle cx={x(index)} cy={y(point.clean_price_per_100)} r={index === currentIndex ? 5 : 3.5} className={index === currentIndex ? 'chart-dot chart-dot-current' : 'chart-dot'} />
          <text x={x(index)} y={height - 8} textAnchor="middle" className="chart-label">{percent(point.yield_rate_pct, 2)}</text>
        </g>)}
        <text x={pad.left} y={11} className="chart-axis-title">CLEAN PRICE / 100</text>
      </svg>
    </div>
  );
}

function CCILCurveChart({ comparison }: { comparison: CCILComparison }) {
  const width = 760;
  const height = 230;
  const pad = { top: 18, right: 20, bottom: 34, left: 52 };
  const rates = comparison.points.flatMap((point) => [point.older_rate_pct, point.newer_rate_pct]);
  const minRate = Math.floor(Math.min(...rates) * 2) / 2;
  const maxRate = Math.ceil(Math.max(...rates) * 2) / 2;
  const span = Math.max(maxRate - minRate, 0.1);
  const maxTenor = Math.max(comparison.tenor_max_years, 1);
  const x = (tenor: number) => pad.left + tenor / maxTenor * (width - pad.left - pad.right);
  const y = (rate: number) => pad.top + (maxRate - rate) / span * (height - pad.top - pad.bottom);
  const olderPath = comparison.points.map((point, index) => `${index ? 'L' : 'M'} ${x(point.tenor_years).toFixed(1)} ${y(point.older_rate_pct).toFixed(1)}`).join(' ');
  const newerPath = comparison.points.map((point, index) => `${index ? 'L' : 'M'} ${x(point.tenor_years).toFixed(1)} ${y(point.newer_rate_pct).toFixed(1)}`).join(' ');
  return <div className="ccil-chart-wrap">
    <div className="ccil-legend"><span><i className="older"/>{comparison.older_date}</span><span><i className="newer"/>{comparison.newer_date}</span><small>CCIL zero rate (%) by maturity</small></div>
    <svg className="ccil-chart" viewBox={`0 0 ${width} ${height}`} role="img" aria-label={`CCIL zero-rate curve comparison for ${comparison.older_date} and ${comparison.newer_date}`}>
      {[0, 0.5, 1].map((fraction) => {
        const lineY = pad.top + fraction * (height - pad.top - pad.bottom);
        const value = maxRate - fraction * span;
        return <g key={fraction}><line x1={pad.left} x2={width - pad.right} y1={lineY} y2={lineY} className="chart-grid"/><text x={pad.left - 8} y={lineY + 4} textAnchor="end" className="chart-label">{value.toFixed(1)}%</text></g>;
      })}
      {[0, maxTenor / 2, maxTenor].map((tenor) => <text key={tenor} x={x(tenor)} y={height - 8} textAnchor="middle" className="chart-label">{tenor.toFixed(0)}y</text>)}
      <path d={olderPath} className="ccil-line ccil-line-older"/><path d={newerPath} className="ccil-line ccil-line-newer"/>
      <text x={pad.left} y={11} className="chart-axis-title">ZERO RATE</text>
    </svg>
  </div>;
}

export default function App() {
  const [terms, setTerms] = useState<Terms>(initialTerms);
  const [examples, setExamples] = useState<Example[]>([]);
  const [result, setResult] = useState<PriceResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [apiState, setApiState] = useState<'checking' | 'online' | 'offline'>('checking');
  const [selectedExample, setSelectedExample] = useState('');
  const requestVersionRef = useRef(0);
  const [curves, setCurves] = useState<MarketCurve[]>([]);
  const [selectedCurve, setSelectedCurve] = useState('');
  const [curveAsOf, setCurveAsOf] = useState(today());
  const [curveCurrency, setCurveCurrency] = useState('USD');
  const [curveSource, setCurveSource] = useState('User supplied CSV');
  const [marketMessage, setMarketMessage] = useState('');
  const [marketBusy, setMarketBusy] = useState(false);
  const [ccilComparison, setCcilComparison] = useState<CCILComparison | null>(null);
  const [ccilBusy, setCcilBusy] = useState(false);
  const [ccilMessage, setCcilMessage] = useState('');
  const [benchmark, setBenchmark] = useState<{ count: number; elapsed_ms: number; throughput_per_second: number } | null>(null);
  const [elasticity, setElasticity] = useState<{ elasticity: number; r_squared: number; observation_count: number } | null>(null);
  const [analysisMessage, setAnalysisMessage] = useState('');

  const fetchPrice = async (nextTerms: Terms) => {
    const requestVersion = ++requestVersionRef.current;
    setBusy(true);
    setResult(null);
    setError('');
    try {
      const response = await fetch('/api/price', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          face_value: Number(nextTerms.face_value),
          annual_coupon_rate_pct: Number(nextTerms.annual_coupon_rate_pct),
          valuation_date: nextTerms.valuation_date,
          maturity_date: nextTerms.maturity_date,
          yield_rate_pct: Number(nextTerms.yield_rate_pct),
          frequency: Number(nextTerms.frequency),
          day_count: nextTerms.day_count,
          market_curve_id: nextTerms.market_curve_id || null,
          issue_date: nextTerms.issue_date || null,
          first_coupon_date: nextTerms.first_coupon_date || null,
        }),
      });
      const data = await response.json() as { detail?: unknown } & Partial<PriceResult>;
      if (requestVersion !== requestVersionRef.current) return;
      if (!response.ok) {
        setError(apiErrorMessage(data.detail));
        setApiState('online');
        return;
      }
      setResult(data as PriceResult);
      setApiState('online');
    } catch (cause) {
      if (requestVersion !== requestVersionRef.current) return;
      setError(cause instanceof Error ? cause.message : 'The pricing service could not complete this request.');
      setApiState('offline');
    } finally {
      if (requestVersion === requestVersionRef.current) setBusy(false);
    }
  };

  useEffect(() => {
    let active = true;
    fetch('/api/examples')
      .then((response) => { if (!response.ok) throw new Error('API unavailable'); return response.json(); })
      .then((rows: Example[]) => {
        if (!active) return;
        setExamples(rows);
        const starter = rows.find((row) => row.id === 'syn-5y') ?? rows[0];
        if (starter) {
          const next = { ...terms, face_value: String(starter.face_value), annual_coupon_rate_pct: String(starter.annual_coupon_rate_pct), maturity_date: starter.maturity_date, yield_rate_pct: String(starter.yield_rate_pct), frequency: String(starter.frequency), day_count: starter.day_count };
          setTerms(next);
          setSelectedExample(starter.id);
          void fetchPrice(next);
        }
      })
      .catch(() => { if (active) { setApiState('offline'); setError('FastAPI service is not reachable yet. Start the backend and refresh this page.'); } });
    fetch('/api/market-data/curves')
      .then((response) => { if (!response.ok) throw new Error('Market data unavailable'); return response.json(); })
      .then((rows: MarketCurve[]) => { if (active) setCurves(rows); })
      .catch(() => { if (active) setMarketMessage('Market curve service is unavailable. Flat-yield pricing remains available.'); });
    return () => { active = false; };
    // Initial load is intentionally once; the starter preset is fetched when examples arrive.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const update = (key: keyof Terms, value: string) => {
    requestVersionRef.current += 1;
    setBusy(false);
    setResult(null);
    setError('');
    setSelectedExample('');
    setTerms((current) => ({ ...current, [key]: value }));
  };
  const chooseExample = (sample: Example) => {
    const next: Terms = {
      face_value: String(sample.face_value), annual_coupon_rate_pct: String(sample.annual_coupon_rate_pct),
      valuation_date: terms.valuation_date, maturity_date: sample.maturity_date,
      yield_rate_pct: String(sample.yield_rate_pct), frequency: String(sample.frequency), day_count: sample.day_count,
      issue_date: '', first_coupon_date: '', market_curve_id: selectedCurve || undefined,
    };
    setTerms(next);
    setSelectedExample(sample.id);
    void fetchPrice(next);
  };

  const importCurveFile = async (file?: File) => {
    if (!file) return;
    setMarketBusy(true);
    setMarketMessage('');
    try {
      const text = await file.text();
      const rows = text.split(/\r?\n/).map((line) => line.trim()).filter(Boolean);
      const dataRows = rows.filter((line, index) => !(index === 0 && /tenor/i.test(line) && /rate/i.test(line)));
      const points = dataRows.map((line) => {
        const [tenor, rate] = line.split(',').map((value) => Number(value.trim()));
        if (!Number.isFinite(tenor) || !Number.isFinite(rate)) throw new Error('CSV rows must be tenor_years,zero_rate_pct numbers.');
        return { tenor_years: tenor, zero_rate_pct: rate };
      });
      const response = await fetch('/api/market-data/curves/import', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ as_of_date: curveAsOf, currency: curveCurrency, source: `${curveSource} (${file.name})`, points }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(apiErrorMessage(data.detail));
      const imported = data as MarketCurve;
      setCurves((current) => [...current.filter((curve) => curve.curve_id !== imported.curve_id), imported]);
      setSelectedCurve(imported.curve_id);
      setTerms((current) => ({ ...current, market_curve_id: imported.curve_id }));
      setMarketMessage(`Imported ${imported.points.length} curve points from ${imported.source}.`);
    } catch (cause) {
      setMarketMessage(cause instanceof Error ? cause.message : 'Could not import the market curve.');
    } finally { setMarketBusy(false); }
  };

  const analyzeCCILWorkbook = async (file?: File) => {
    if (!file) return;
    if (file.size > 2_000_000) { setCcilMessage('Choose an XLSX file no larger than 2 MB.'); return; }
    setCcilBusy(true);
    setCcilMessage('');
    try {
      const bytes = new Uint8Array(await file.arrayBuffer());
      let binary = '';
      for (let offset = 0; offset < bytes.length; offset += 0x8000) {
        binary += String.fromCharCode(...bytes.subarray(offset, offset + 0x8000));
      }
      const response = await fetch('/api/market-data/ccil/compare', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ filename: file.name, data_base64: btoa(binary) }),
      });
      const data = await response.json() as { detail?: unknown } & Partial<CCILComparison>;
      if (!response.ok) throw new Error(apiErrorMessage(data.detail));
      setCcilComparison(data as CCILComparison);
      setCcilMessage('Workbook analyzed in memory. No data was fetched from CCIL or saved by this action.');
    } catch (cause) {
      setCcilComparison(null);
      setCcilMessage(cause instanceof Error ? cause.message : 'Could not analyze this CCIL workbook.');
    } finally { setCcilBusy(false); }
  };

  const useCCILSnapshot = async (snapshot: CCILSnapshot) => {
    setCcilBusy(true);
    setCcilMessage('');
    try {
      const response = await fetch('/api/market-data/curves/import', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ as_of_date: snapshot.as_of_date, currency: snapshot.currency, source: snapshot.source, points: snapshot.points }),
      });
      const data = await response.json() as { detail?: unknown } & Partial<MarketCurve>;
      if (!response.ok) throw new Error(apiErrorMessage(data.detail));
      const imported = data as MarketCurve;
      setCurves((current) => [...current.filter((curve) => curve.curve_id !== imported.curve_id), imported]);
      setSelectedCurve(imported.curve_id);
      setCurveAsOf(snapshot.as_of_date);
      setCurveCurrency(snapshot.currency);
      setCurveSource('CCIL ZCYC manual workbook');
      const next = { ...terms, market_curve_id: imported.curve_id };
      setTerms(next);
      setMarketMessage(`Selected ${snapshot.as_of_date} CCIL ZCYC snapshot for curve pricing.`);
      if (result) void fetchPrice(next);
    } catch (cause) {
      setCcilMessage(cause instanceof Error ? cause.message : 'Could not import this snapshot for pricing.');
    } finally { setCcilBusy(false); }
  };

  const applyCurve = (curveId: string) => {
    setSelectedCurve(curveId);
    const next = { ...terms, market_curve_id: curveId || undefined };
    setTerms(next);
    if (result) void fetchPrice(next);
  };

  const runBenchmark = async () => {
    setAnalysisMessage('');
    try {
      const base = { ...terms, market_curve_id: selectedCurve || undefined };
      const body = { ...base, face_value: Number(base.face_value), annual_coupon_rate_pct: Number(base.annual_coupon_rate_pct), yield_rate_pct: Number(base.yield_rate_pct), frequency: Number(base.frequency) };
      const response = await fetch('/api/benchmark?count=2000', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
      const data = await response.json();
      if (!response.ok) throw new Error(apiErrorMessage(data.detail));
      setBenchmark(data);
    } catch (cause) { setAnalysisMessage(cause instanceof Error ? cause.message : 'Benchmark failed.'); }
  };

  const runElasticity = async () => {
    setAnalysisMessage('');
    try {
      const response = await fetch('/api/elasticity/demo', { method: 'POST' });
      const data = await response.json();
      if (!response.ok) throw new Error(apiErrorMessage(data.detail));
      setElasticity(data);
    } catch (cause) { setAnalysisMessage(cause instanceof Error ? cause.message : 'Demand analysis failed.'); }
  };

  const chartTrend = useMemo(() => {
    if (!result || result.sensitivity.length < 2) return 0;
    return result.sensitivity[0].clean_price_per_100 - result.sensitivity[result.sensitivity.length - 1].clean_price_per_100;
  }, [result]);
  const freqLabel: Record<string, string> = { '1': 'Annual', '2': 'Semi-annual', '4': 'Quarterly', '12': 'Monthly' };

  return (
    <div className="app-shell">
      <aside className="rail">
        <div className="brand-mark"><span className="brand-core"><Landmark size={19} strokeWidth={2.2}/></span><span className="brand-word">YUBI<span> / LAB</span></span></div>
        <div className="rail-rule" />
        <div className="rail-section-label">ENGINEERING<br/>CHALLENGE</div>
        <div className="rail-track"><span className="rail-track-number">01</span><span className="rail-track-name">BOND<br/>PRICING</span></div>
        <div className="rail-spacer" />
        <div className="rail-status"><span className={`status-light ${apiState}`} /><div><b>{apiState === 'online' ? 'ENGINE READY' : apiState === 'checking' ? 'CONNECTING' : 'API OFFLINE'}</b><span>{apiState === 'online' ? 'FastAPI · live' : 'Local calculation service'}</span></div></div>
        <div className="rail-footer">DETERMINISTIC<br/>BY DESIGN</div>
      </aside>

      <main className="workspace">
        <header className="topbar">
          <div className="breadcrumbs"><span>YUBI ENGINEERING</span><span className="crumb-slash">/</span><b>FIXED INCOME LAB</b></div>
          <div className="topbar-right"><span className="mode-pill"><ShieldCheck size={13}/> MARKET SNAPSHOT INPUT</span><span className="edition">TRACK 1 <i>·</i> ENGINE</span></div>
        </header>

        <section className="intro-row">
          <div>
            <div className="eyebrow"><span className="eyebrow-line"/>TRACK 01 <span className="eyebrow-dot">·</span> PRICING ENGINE</div>
            <h1>Bond pricing,<br/><em>made transparent.</em></h1>
            <p className="intro-copy">A deterministic fixed-income workbench. Inspect every coupon, convention and discount factor behind the number.</p>
          </div>
          <div className="intro-note"><div className="note-icon"><Sparkles size={17}/></div><div><b>Built for explanation</b><span>Every result includes its cash-flow path and assumptions.</span></div></div>
        </section>

        <section className="sample-strip">
          <div className="sample-heading"><span className="sample-icon"><Waves size={15}/></span><div><b>START WITH A SAMPLE</b><span>Illustrative terms · not market data</span></div></div>
          <div className="sample-options">
            {examples.map((sample) => <button key={sample.id} className={`sample-chip ${selectedExample === sample.id ? 'selected' : ''}`} onClick={() => chooseExample(sample)}>
              <span>{sample.label.replace('SYNTHETIC · ', '')}</span><b>{sample.annual_coupon_rate_pct.toFixed(2)}% <small>COUPON</small></b>
            </button>)}
            {examples.length === 0 && <span className="sample-loading">Fetching synthetic examples…</span>}
          </div>
        </section>

        <section className="market-panel card">
          <div className="market-intro"><div className="heading-icon"><Waves size={17}/></div><div><div className="section-kicker">MARKET DATA / CURVE SNAPSHOT</div><h2>Select a discount curve</h2><p>Choose a curve or import a sourced CSV snapshot. Demo curve is synthetic; imported snapshots are held in memory until the API restarts.</p></div></div>
          <div className="market-controls">
            <label className="field"><span>DISCOUNTING BASIS</span><div className="select-wrap"><select value={selectedCurve} onChange={(event) => applyCurve(event.target.value)}><option value="">Flat yield entered below</option>{curves.map((curve) => <option value={curve.curve_id} key={curve.curve_id}>{curve.currency} · {curve.is_synthetic ? 'Synthetic demo curve' : curve.source} · {curve.as_of_date}</option>)}</select><ChevronDown size={15}/></div></label>
            <label className="field"><span>CURVE AS-OF DATE</span><div className="input-with-icon"><CalendarDays size={15}/><input type="date" value={curveAsOf} onChange={(event) => setCurveAsOf(event.target.value)} /></div></label>
            <label className="field"><span>CURRENCY</span><input className="plain-input" value={curveCurrency} maxLength={8} onChange={(event) => setCurveCurrency(event.target.value.toUpperCase())}/></label>
            <label className="field"><span>DATA SOURCE LABEL</span><input className="plain-input" value={curveSource} maxLength={160} onChange={(event) => setCurveSource(event.target.value)}/></label>
            <label className="upload-button"><Upload size={15}/><span>{marketBusy ? 'IMPORTING…' : 'IMPORT CURVE CSV'}</span><input type="file" accept=".csv,text/csv" disabled={marketBusy} onChange={(event) => { void importCurveFile(event.target.files?.[0]); event.currentTarget.value = ''; }}/></label>
          </div>
          <div className="market-foot"><span>CSV columns: <code>tenor_years,zero_rate_pct</code> · 2–200 unique positive tenors</span><span>{selectedCurve ? `Selected: ${curves.find((curve) => curve.curve_id === selectedCurve)?.source ?? 'curve'}` : 'Using entered flat yield'}</span></div>
          {marketMessage && <div className="inline-note" role="status">{marketMessage}</div>}
        </section>

        <section className="ccil-comparison-card card">
          <div className="ccil-comparison-head"><div className="card-heading"><div className="heading-icon"><Waves size={17}/></div><div><div className="section-kicker">CCIL ZCYC / MANUAL SNAPSHOT COMPARISON</div><h2>Explain a day-to-day curve move</h2></div></div>
            <label className="upload-button ccil-upload"><Upload size={15}/><span>{ccilBusy ? 'ANALYZING…' : 'UPLOAD CCIL XLSX'}</span><input type="file" accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" disabled={ccilBusy} onChange={(event) => { void analyzeCCILWorkbook(event.target.files?.[0]); event.currentTarget.value = ''; }}/></label>
          </div>
          <p className="ccil-intro">Upload a CCIL <code>ZeroRatesComparison.xlsx</code> downloaded manually. The app reads the two dated rate columns, compares their curve shape, and lets you price from either snapshot. This is a manual import, not a live feed or an automated CCIL connection.</p>
          {ccilMessage && <div className="inline-note" role="status">{ccilMessage}</div>}
          {ccilComparison && <>
            <div className="ccil-kpis"><div><span>COMPARED TENORS</span><b>{ccilComparison.tenor_count}</b><small>{numberFormat(ccilComparison.tenor_min_years, 1)}–{numberFormat(ccilComparison.tenor_max_years, 1)} years</small></div><div><span>AVERAGE MOVE</span><b>{ccilComparison.summary.mean_change_bp > 0 ? '+' : ''}{numberFormat(ccilComparison.summary.mean_change_bp, 2)} bp</b><small>newer minus older date</small></div><div><span>UP / SAME / DOWN</span><b>{ccilComparison.summary.up_count} / {ccilComparison.summary.unchanged_count} / {ccilComparison.summary.down_count}</b><small>tenor points</small></div><div><span>MEDIAN MOVE</span><b>{ccilComparison.summary.median_change_bp > 0 ? '+' : ''}{numberFormat(ccilComparison.summary.median_change_bp, 2)} bp</b><small>basis points</small></div></div>
            <CCILCurveChart comparison={ccilComparison}/>
            <div className="ccil-reasoning"><b>What this comparison suggests</b><p>{ccilComparison.reasoning}</p></div>
            <div className="ccil-table-scroll"><table className="ccil-tenor-table"><thead><tr><th>MATURITY</th><th>{ccilComparison.older_date}</th><th>{ccilComparison.newer_date}</th><th>MOVE (bp)</th></tr></thead><tbody>{[0.5, 1, 2, 5, 10, 20, 30, 50].map((tenor) => {
              const point = ccilComparison.points.find((row) => Math.abs(row.tenor_years - tenor) < 1e-8);
              return point ? <tr key={tenor}><td>{numberFormat(tenor, 1)}y</td><td>{percent(point.older_rate_pct)}</td><td>{percent(point.newer_rate_pct)}</td><td>{point.change_bp > 0 ? '+' : ''}{numberFormat(point.change_bp, 2)}</td></tr> : null;
            })}</tbody></table></div>
            <div className="ccil-actions"><span>Use one dated zero curve in the bond-pricing panel:</span>{ccilComparison.snapshots.map((snapshot) => <button className="secondary-button" key={snapshot.as_of_date} disabled={ccilBusy} onClick={() => void useCCILSnapshot(snapshot)}>USE {snapshot.as_of_date} CURVE</button>)}</div>
            <div className="ccil-source-note">Source: CCIL ZCYC comparison workbook provided by the user. Rates are displayed as uploaded. CCIL says the downloaded curve file is for the download date; retain the source/as-of date. This app does not fetch CCIL or save the uploaded workbook. <a href="https://www.ccilindia.com/operational-aspects" target="_blank" rel="noreferrer">CCIL release notes</a></div>
          </>}
        </section>

        <div className="content-grid">
          <section className="input-card card">
            <div className="card-heading"><div className="heading-icon"><SlidersHorizontal size={17}/></div><div><div className="section-kicker">01 / INSTRUMENT SETUP</div><h2>Bond terms</h2></div><span className="input-tag">INPUTS</span></div>
            <div className="form-grid">
              <label className="field field-wide"><span>FACE VALUE <small>currency units</small></span><div className="input-with-prefix"><i>¤</i><input type="number" min="0.01" step="0.01" value={terms.face_value} onChange={(event) => update('face_value', event.target.value)} /></div></label>
              <label className="field"><span>ANNUAL COUPON</span><div className="input-with-suffix"><input type="number" min="0" max="100" step="0.01" value={terms.annual_coupon_rate_pct} onChange={(event) => update('annual_coupon_rate_pct', event.target.value)} /><i>%</i></div></label>
              <label className="field"><span>YIELD TO MATURITY</span><div className="input-with-suffix"><input type="number" step="0.01" value={terms.yield_rate_pct} onChange={(event) => update('yield_rate_pct', event.target.value)} /><i>%</i></div></label>
              <label className="field"><span>VALUATION DATE</span><div className="input-with-icon"><CalendarDays size={15}/><input type="date" value={terms.valuation_date} onChange={(event) => update('valuation_date', event.target.value)} /></div></label>
              <label className="field"><span>MATURITY DATE</span><div className="input-with-icon"><CalendarDays size={15}/><input type="date" value={terms.maturity_date} onChange={(event) => update('maturity_date', event.target.value)} /></div></label>
              <label className="field"><span>ISSUE DATE <small>for stub schedule</small></span><div className="input-with-icon"><CalendarDays size={15}/><input type="date" value={terms.issue_date} onChange={(event) => update('issue_date', event.target.value)} /></div></label>
              <label className="field"><span>FIRST COUPON DATE <small>for stub schedule</small></span><div className="input-with-icon"><CalendarDays size={15}/><input type="date" value={terms.first_coupon_date} onChange={(event) => update('first_coupon_date', event.target.value)} /></div></label>
              <label className="field"><span>PAYMENT FREQUENCY</span><div className="select-wrap"><select value={terms.frequency} onChange={(event) => update('frequency', event.target.value)}>{Object.entries(freqLabel).map(([value, label]) => <option value={value} key={value}>{label}</option>)}</select><ChevronDown size={15}/></div></label>
              <label className="field"><span>DAY-COUNT CONVENTION</span><div className="select-wrap"><select value={terms.day_count} onChange={(event) => update('day_count', event.target.value as DayCount)}>{(['ACT/ACT ICMA', 'ACT/ACT ISDA', 'ACT/365F', 'ACT/360', '30E/360'] as DayCount[]).map((basis) => <option value={basis} key={basis}>{basis}</option>)}</select><ChevronDown size={15}/></div></label>
            </div>
            <div className="form-foot"><span><i className="required-dot"/> Regular periods; short first/last stubs supported</span><button className="price-button" onClick={() => void fetchPrice({ ...terms, market_curve_id: selectedCurve || undefined })} disabled={busy}>{busy ? <LoaderCircle className="spin" size={16}/> : <Activity size={16}/>}<span>{busy ? 'PRICING…' : 'CALCULATE PRICE'}</span><span className="button-arrow">↗</span></button></div>
            {error && <div className="error-message" role="alert"><span>!</span>{error}</div>}
          </section>

          <section className="result-card card">
            <div className="result-top"><div className="card-heading"><div className="heading-icon result-icon"><CircleDollarSign size={18}/></div><div><div className="section-kicker">02 / VALUATION OUTPUT</div><h2>Price summary</h2></div></div><span className="verified-label"><Check size={12}/> DETERMINISTIC</span></div>
            {result ? <>
              <div className="price-hero"><div className="hero-label">CLEAN PRICE <span>PER 100 FACE</span></div><div className="hero-value">{numberFormat(result.clean_price_per_100, 4)}<small> / 100</small></div><div className="hero-caption">{result.annual_coupon_rate_pct}% coupon <span>·</span> {freqLabel[String(result.frequency)]} <span>·</span> {result.day_count}</div><div className="hero-caption">Discount: {result.discounting_basis === 'market_zero_curve' ? `${result.market_curve_source} · as of ${result.market_curve_as_of_date}` : 'flat entered yield'}</div></div>
              <div className="price-stats"><div><span>DIRTY PRICE</span><b>{numberFormat(result.dirty_price)} <small>units</small></b></div><div><span>ACCRUED INTEREST</span><b>{numberFormat(result.accrued_interest)} <small>units</small></b></div><div><span>COUPON / PERIOD</span><b>{numberFormat(result.coupon_cash_flow)} <small>units</small></b></div></div>
              <div className="result-foot"><span><FileCheck2 size={14}/> {result.cash_flows.length} future cash flows discounted</span><span>AS OF {result.valuation_date}</span></div>
            </> : <div className="empty-result">{busy ? <LoaderCircle className="spin" size={22}/> : <ShieldCheck size={22}/>}<span>{busy ? 'Pricing current terms…' : error ? 'Correct the terms and calculate again.' : 'Enter bond terms and calculate a price.'}</span></div>}
          </section>
        </div>

        {result && <>
          <section className="sensitivity-card card">
            <div className="sensitivity-head"><div className="card-heading"><div className="heading-icon chart-icon"><TrendingDown size={17}/></div><div><div className="section-kicker">03 / RATE RISK</div><h2>Yield sensitivity</h2></div></div><div className={`trend-badge ${chartTrend >= 0 ? 'positive' : 'negative'}`}>{chartTrend >= 0 ? <ArrowUpRight size={14}/> : <ArrowDownRight size={14}/>} {numberFormat(Math.abs(chartTrend), 3)} pts <small>across ±200 bp</small></div></div>
            <div className="chart-caption"><span>Clean price per 100 face against flat-yield shifts</span><span className="chart-rule"><i/>Current yield {percent(result.yield_rate_pct)}</span></div>
            <SensitivityChart points={result.sensitivity} currentYield={result.yield_rate_pct}/>
          </section>

          <section className="cashflow-card card">
            <div className="cashflow-head"><div className="card-heading"><div className="heading-icon table-icon"><Clock3 size={17}/></div><div><div className="section-kicker">04 / DISCOUNTED CASH FLOWS</div><h2>Schedule & present value</h2></div></div><div className="flow-meta"><span>{freqLabel[String(result.frequency)]}</span><i>·</i><span>{result.day_count}</span><i>·</i><span>{result.yield_rate_pct}% flat yield</span></div></div>
            <div className="table-scroll"><table><thead><tr><th>PAYMENT DATE</th><th>ACCRUAL START</th><th>COUPON</th><th>PRINCIPAL</th><th>DISCOUNT PERIODS</th><th>DISCOUNT FACTOR</th><th>PRESENT VALUE</th></tr></thead><tbody>{result.cash_flows.map((flow) => <tr key={flow.payment_date}><td><b>{flow.payment_date}</b>{flow.principal_amount > 0 && <span className="maturity-tag">MATURITY</span>}</td><td>{flow.accrual_start}</td><td>{numberFormat(flow.coupon_amount)}</td><td>{flow.principal_amount > 0 ? numberFormat(flow.principal_amount) : '—'}</td><td>{numberFormat(flow.discount_periods, 4)}</td><td>{numberFormat(flow.discount_factor, 6)}</td><td className="pv-cell">{numberFormat(flow.present_value)}</td></tr>)}</tbody><tfoot><tr><td colSpan={6}>TOTAL DIRTY PRICE</td><td>{numberFormat(result.dirty_price)}</td></tr></tfoot></table></div>
            <div className="formula-box"><span className="formula-label">PRICING IDENTITY</span><code>{result.formula}</code><span className="formula-note">Yield is a flat nominal annual rate compounded at the coupon frequency. Accrued interest is subtracted from dirty price to derive clean price.</span></div>
          </section>
        </>}

        <section className="analysis-grid">
          <article className="analysis-card card"><div className="card-heading"><div className="heading-icon chart-icon"><Gauge size={17}/></div><div><div className="section-kicker">PERFORMANCE / BATCH</div><h2>Throughput check</h2></div></div><p>Times 2,000 repeat valuations on this API runtime. This is a local observation, not a hardware-independent guarantee.</p><button className="secondary-button" onClick={() => void runBenchmark()}><Activity size={15}/> RUN 2,000-PRICE BENCHMARK</button>{benchmark && <div className="analysis-result"><b>{numberFormat(benchmark.throughput_per_second, 0)} prices/sec</b><span>{benchmark.count} runs · {numberFormat(benchmark.elapsed_ms, 2)} ms</span></div>}</article>
          <article className="analysis-card card"><div className="card-heading"><div className="heading-icon"><TrendingDown size={17}/></div><div><div className="section-kicker">DEMAND / ILLUSTRATIVE ONLY</div><h2>Price elasticity</h2></div></div><p>Separately estimates how quantity demanded changes with price from sample demand observations. It is not part of bond cash-flow pricing.</p><button className="secondary-button" onClick={() => void runElasticity()}><Activity size={15}/> CALCULATE DEMO ELASTICITY</button>{elasticity && <div className="analysis-result"><b>Elasticity {numberFormat(elasticity.elasticity, 3)}</b><span>{elasticity.observation_count} synthetic observations · R² {numberFormat(elasticity.r_squared, 3)}</span></div>}</article>
        </section>
        {analysisMessage && <div className="error-message analysis-error" role="alert"><span>!</span>{analysisMessage}</div>}

        <footer className="page-footer"><span><ShieldCheck size={14}/> Transparent by design</span><span>Imported market snapshots require a recorded source · no investment recommendation</span><span>FASTAPI <i>×</i> REACT</span></footer>
      </main>
    </div>
  );
}
