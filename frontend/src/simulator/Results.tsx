import { chartPalette, themeValue } from '../styles/theme';
import { useEffect, useRef, useState } from 'react';
import { currency, humanize, percent, periodLabel, referenceLabels, type DisplayScenario, type MarketReference, type Purchase, type Result, type Timing } from './model';


const metrics = {
  net_worth: 'Net worth', liquid_assets: 'Liquid assets', real_net_worth: 'Real net worth',
  home_equity: 'Home equity', total_liabilities: 'Debt balance', cash: 'Available cash',
} as const;
type Metric = keyof typeof metrics;
const compact = new Intl.NumberFormat('en-US', {
  style: 'currency', currency: 'USD', notation: 'compact', maximumFractionDigits: 1,
});

function axisStep(range: number) {
  const raw = range / 4;
  const magnitude = 10 ** Math.floor(Math.log10(Math.max(raw, 1)));
  return magnitude * ([1, 2, 2.5, 5, 10].find(n => n * magnitude >= raw) ?? 10);
}

function ProjectionChart({ results, metric, names }: { results: Result[]; metric: Metric; names: string[] }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const [width, setWidth] = useState(500);
  const [hover, setHover] = useState<number | null>(null);
  const count = results[0].timeline.length;
  const values = results.map(run => [Number(run.opening[metric === 'real_net_worth' ? 'net_worth' : metric]),
    ...run.timeline.map(row => Number(row[metric]))]);
  const all = values.flat();
  const low = Math.min(...all), high = Math.max(...all);
  const step = axisStep(high - low || Math.max(Math.abs(high) * 0.15, 100));
  const bottom = Math.floor(low / step) * step - (Math.floor(low / step) * step === low ? step : 0);
  const top = Math.ceil(high / step) * step + (Math.ceil(high / step) * step === high ? step : 0);
  const height = width < 450 ? 218 : 256;
  const left = width < 420 ? 56 : 65, right = 18, upper = 15, lower = height - 34;
  const x = (i: number) => left + i * (width - left - right) / count;
  const y = (value: number) => upper + (top - value) * (lower - upper) / (top - bottom);
  const active = hover === null ? null : Math.min(hover, count);

  useEffect(() => {
    const element = canvas.current;
    if (!element || !element.parentElement) return;
    const observer = new ResizeObserver(([entry]) => setWidth(Math.max(150, Math.floor(entry.contentRect.width))));
    observer.observe(element.parentElement);
    return () => observer.disconnect();
  }, []);
  useEffect(() => {
    const element = canvas.current, ctx = element?.getContext('2d');
    if (!element || !ctx) return;
    const scale = window.devicePixelRatio || 1;
    element.width = width * scale;
    element.height = height * scale;
    ctx.scale(scale, scale);
    ctx.font = `12px ${themeValue('--font-body')}`;
    ctx.lineWidth = 1;
    ctx.fillStyle = themeValue('--color-text-muted');
    ctx.textBaseline = 'middle';
    ctx.textAlign = 'right';
    for (let tick = bottom; tick <= top + step / 20; tick += step) {
      const line = y(tick);
      ctx.strokeStyle = themeValue('--color-border');
      ctx.beginPath(); ctx.moveTo(left, line); ctx.lineTo(width - right, line); ctx.stroke();
      ctx.fillText(compact.format(tick), left - 10, line);
    }
    ctx.textAlign = 'center';
    const labels = Math.min(count, width < 420 ? 3 : 5);
    for (let i = 0; i <= labels; i++) {
      const index = Math.round(count * i / labels);
      const label = !index ? 'Start' : periodLabel(results[0].timeline[index - 1].period, true);
      ctx.fillText(label, x(index) - (i === labels ? 12 : 0), lower + 21);
    }
    if (values.length > 0) {
      const path = values[0];
      const fill = ctx.createLinearGradient(0, upper, 0, lower);
      fill.addColorStop(0, themeValue('--chart-fill-start'));
      fill.addColorStop(1, themeValue('--chart-fill-end'));
      ctx.fillStyle = fill;
      ctx.beginPath();
      path.forEach((value, index) => index ? ctx.lineTo(x(index), y(value)) : ctx.moveTo(x(index), y(value)));
      ctx.lineTo(x(count), lower); ctx.lineTo(x(0), lower); ctx.closePath(); ctx.fill();
    }
    if (active !== null) {
      ctx.strokeStyle = themeValue('--color-selected-border'); ctx.setLineDash([4, 4]);
      ctx.beginPath(); ctx.moveTo(x(active), upper); ctx.lineTo(x(active), lower); ctx.stroke();
      ctx.setLineDash([]);
    }
    values.forEach((path, i) => {
      ctx.strokeStyle = themeValue(`--chart-${i % chartPalette.length + 1}`);
      ctx.lineWidth = 2.7;
      ctx.lineJoin = 'round';
      ctx.beginPath();
      path.forEach((value, index) => index ? ctx.lineTo(x(index), y(value)) : ctx.moveTo(x(index), y(value)));
      ctx.stroke();
      const point = active ?? count;
      ctx.beginPath(); ctx.arc(x(point), y(path[point]), 4, 0, 2 * Math.PI);
      ctx.fillStyle = themeValue('--color-surface'); ctx.fill(); ctx.stroke();
    });
  });

  return <div className="chart">
    <canvas ref={canvas} role="img" aria-label={metrics[metric] + ' projection for ' + names.join(' and ')}
      style={{ width: '100%', height }}
      onPointerMove={e => {
        const bounds = e.currentTarget.getBoundingClientRect();
        const position = (e.clientX - bounds.left - left) / (width - left - right);
        setHover(Math.max(0, Math.min(count, Math.round(position * count))));
      }}
      onPointerLeave={() => setHover(null)} />
    {active !== null && <div className="chart-tooltip" aria-hidden="true">
      <strong>{active ? periodLabel(results[0].timeline[active - 1].period) : 'Starting point'}</strong>
      {values.map((row, i) => <span key={i}><i style={{ background: chartPalette[i % chartPalette.length] }}/>{names[i]} <b>{currency(row[active])}</b></span>)}
    </div>}
  </div>;
}

function References({ values }: { values: MarketReference[] }) {
  if (!values.length) return <p className="field-note">This projection uses the inputs and assumptions entered for the scenario.</p>;
  return <div className="reference-list">
    {values.map(ref => <article className="nested-card" key={ref.kind}>
      <div className="nested-header"><strong>{referenceLabels[ref.kind]}</strong>
        <span className={'tag ' + (ref.status === 'available' ? 'positive' : '')}>{humanize(ref.status)}</span></div>
      {ref.status === 'available' ? <>
        <p>{ref.value} {ref.unit?.replace(/_/g, ' ')} · {ref.geography?.name}
          {ref.geography_role === 'national_benchmark' ? ' (national benchmark)' : ''}</p>
        <p className="field-note">{ref.source_name} · {ref.observation_date} · {ref.frequency}</p>
        <p className="field-note">{ref.definition}</p>
        {ref.available_at && <p className="field-note">Available {ref.available_at.slice(0, 10)}</p>}
        {ref.release_fingerprint && <code title={ref.release_fingerprint}>Release {ref.release_fingerprint.slice(0, 12)}</code>}
      </> : <p className="field-note">Series {ref.series_id} has no eligible published observation for this request.</p>}
    </article>)}
  </div>;
}

const statuses: Record<Purchase['status'], string> = {
  feasible: 'Feasible at purchase', not_feasible: 'Constraints unmet', insufficient_information: 'More inputs needed',
};
const warnings: Record<string, string> = {
  payment_shortfall: 'Some months have unfunded payments.',
  purchase_constraints_unmet: 'A purchase attempt did not meet the configured constraints.',
  post_purchase_constraints_unmet: 'The purchase passed at entry, but later months miss a constraint.',
  market_reference_unavailable: 'One or more historical references are unavailable.',
  missing_purchase_inputs: 'Enter the remaining purchase costs and financing details.',
  upfront_cash_shortfall: 'Available purchase funds fall below the upfront cost.',
  cash_below_minimum: 'Remaining cash falls below your minimum.',
  emergency_below_minimum: 'Emergency savings fall below your minimum.',
  monthly_surplus_below_minimum: 'The projected monthly surplus falls below your minimum.',
  dti_above_maximum: 'The projected debt-to-income ratio exceeds your limit.',
  gross_income_required_for_dti: 'Enter gross income to evaluate your debt-to-income limit.',
  down_payment_exceeds_price: 'The down payment exceeds the projected property price.',
};
const warningText = (code: string) => warnings[code] ?? humanize(code);

function PurchaseDetails({ attempt }: { attempt: Purchase }) {
  return <>
    <div className="nested-header"><strong>{periodLabel(attempt.period)} · Month {attempt.month}</strong>
      <span className={'tag ' + (attempt.status === 'feasible' ? 'positive' : 'caution')}>{statuses[attempt.status]}</span></div>
    <dl className="details-grid">
      <div><dt>Purchase funds</dt><dd>{currency(attempt.down_payment_funds)}</dd></div>
      <div><dt>Cash needed up front</dt><dd>{currency(attempt.required_cash)}</dd></div>
      <div><dt>Closing costs</dt><dd>{currency(attempt.closing_costs)}</dd></div>
      <div><dt>Emergency reserves</dt><dd>{currency(attempt.emergency_remaining)}</dd></div>
      <div><dt>Cash after purchase</dt><dd>{currency(attempt.cash_remaining)}</dd></div>
      <div><dt>Mortgage payment</dt><dd>{currency(attempt.mortgage_payment)}</dd></div>
      <div><dt>Monthly ownership cost</dt><dd>{currency(attempt.monthly_ownership_cost)}</dd></div>
      <div><dt>Monthly surplus</dt><dd>{currency(attempt.monthly_surplus)}</dd></div>
      <div><dt>Debt-to-income</dt><dd>{percent(attempt.debt_to_income)}</dd></div>
      <div><dt>Sustainable to plan end</dt><dd>{attempt.sustainable_over_horizon === undefined ? '—' : attempt.sustainable_over_horizon ? 'Yes' : 'No'}</dd></div>
    </dl>
    {attempt.missing_inputs?.length ? <p className="field-note">Missing {attempt.missing_inputs.map(humanize).join(', ')}.</p> : null}
    {attempt.warnings.length > 0 && <ul className="warning-list">{attempt.warnings.map(code => <li key={code}>{warningText(code)}</li>)}</ul>}
  </>;
}

function MonthDetails({ runs, names }: { runs: Result[]; names: string[] }) {
  const [selected, setSelected] = useState(0);
  const [month, setMonth] = useState(1);
  const result = runs[selected] ?? runs[0];
  const effectiveMonth = Math.min(month, result.timeline.length);
  const row = result.timeline[effectiveMonth - 1];
  const loan = row.mortgage_payment;
  return <div className="results-detail">
    <div className="field-grid">
      <label className="field"><span>Scenario</span><select value={selected < runs.length ? selected : 0} onChange={e => setSelected(Number(e.target.value))}>
        {names.map((name, index) => <option value={index} key={index}>{name}</option>)}</select></label>
      <label className="field"><span>Month</span><select value={effectiveMonth} onChange={e => setMonth(Number(e.target.value))}>
        {result.timeline.map(record => <option key={record.month} value={record.month}>{record.month} · {periodLabel(record.period)}</option>)}
      </select></label>
    </div>
    <details className="disclosure"><summary>Year-end balances</summary>
      <div className="disclosure-body table-wrap"><table>
        <thead><tr><th scope="col">Period end</th><th scope="col">Net worth</th><th scope="col">Liquid assets</th>
          <th scope="col">Outstanding debt</th><th scope="col">Home equity</th></tr></thead>
        <tbody>{result.timeline.filter(record => record.month % 12 === 0 || record.month === result.timeline.length)
          .map(record => <tr key={record.month}><th scope="row">{periodLabel(record.period)}</th>
            <td>{currency(record.net_worth, true)}</td><td>{currency(record.liquid_assets, true)}</td>
            <td>{currency(record.total_liabilities, true)}</td><td>{currency(record.home_equity, true)}</td>
          </tr>)}</tbody>
      </table></div>
    </details>
    <dl className="details-grid">
      {([
        ['Take-home pay', row.net_income], ['Cash flow', row.cash_flow], ['Rent', row.rent], ['Housing paid', row.housing_paid],
        ['Housing economic cost', row.housing_economic_cost], ['Transaction costs', row.housing_transaction_costs],
        ['Essential expenses', row.essential_expenses], ['Discretionary expenses', row.discretionary_expenses],
        ['Available cash', row.cash], ['Emergency savings', row.emergency], ['Down-payment savings', row.down_payment],
        ['Accessible investments', row.investments], ['Restricted investments', row.restricted_investments],
        ['Liquid net worth', row.liquid_net_worth], ['Real net worth', row.real_net_worth], ['Home value', row.property_value],
        ['Home equity', row.home_equity], ['Mortgage balance', row.mortgage_balance], ['Arrears', row.arrears],
        ['Shortfall', row.shortfall], ['Mortgage interest paid', loan?.interest_paid], ['Mortgage principal paid', loan?.principal],
      ] as const).map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{currency(value, true)}</dd></div>)}
      <div><dt>Emergency coverage</dt><dd>{row.emergency_months == null ? '—' : Number(row.emergency_months).toLocaleString() + ' months'}</dd></div>
      <div><dt>Debt-to-income</dt><dd>{percent(row.debt_to_income)}</dd></div>
    </dl>
    {Object.keys(row.debt_balances).length > 0 && <div className="nested-card"><h3>Debt balances</h3>
      <dl className="details-grid">{Object.entries(row.debt_balances).map(([key, balance]) =>
        <div key={key}><dt>{key}</dt><dd>{currency(balance, true)}</dd></div>)}</dl></div>}
    {Object.keys(result.goals).length > 0 && <div className="nested-card"><h3>Goal progress</h3>
      <dl className="details-grid">{Object.entries(result.goals).map(([key, goal]) =>
        <div key={key}><dt>{key}</dt><dd>{currency(row.goal_balances[key])} / {currency(goal.target)}</dd>
          <dt>{goal.completion_month === 0 ? 'Funded at opening' : (goal.completion_period ? 'Funded ' + periodLabel(goal.completion_period) : 'Goal not reached in horizon')}</dt>
        </div>)}</dl></div>}
    {result.purchase_attempts.length > 0 && <details className="disclosure"><summary>Purchase attempts <span>{result.purchase_attempts.length}</span></summary>
      <div className="disclosure-body">{result.purchase_attempts.map(attempt =>
        <article className="nested-card" key={attempt.month}><PurchaseDetails attempt={attempt} /></article>)}</div></details>}
    <details className="disclosure"><summary>Market references<span>⌄</span></summary>
      <div className="disclosure-body"><References values={result.market_references} /></div></details>
  </div>;
}

export function TimingResults({ data }: { data: Timing }) {
  return <section className="surface timing-results" aria-label="Purchase timing results">
    <div className="panel-heading"><div className="panel-icon">◷</div><div><h2>Purchase date comparison</h2>
      <p className="muted">Each tested date starts from the same financial position.</p></div></div>
    <dl className="details-grid">
      <div><dt>Earliest feasible month</dt><dd>{data.earliest_feasible_month ?? 'No tested month met the constraints'}</dd></div>
      <div><dt>Earliest sustainable month</dt><dd>{data.earliest_sustainable_month ?? 'No tested month passed through the horizon'}</dd></div>
    </dl>
    {data.candidates.map(({ purchase, summary, warnings: candidateWarnings }) =>
      <article className="nested-card" key={purchase.month}>
        <PurchaseDetails attempt={purchase} />
        <dl className="details-grid">
          <div><dt>Ending net worth</dt><dd>{currency(summary.net_worth)}</dd></div>
          <div><dt>Ending liquid assets</dt><dd>{currency(summary.liquid_assets)}</dd></div>
          <div><dt>Ending mortgage</dt><dd>{currency(summary.mortgage_balance)}</dd></div>
          <div><dt>Ending home equity</dt><dd>{currency(summary.home_equity)}</dd></div>
        </dl>
        {candidateWarnings.includes('post_purchase_constraints_unmet') && <p className="field-note">{warningText('post_purchase_constraints_unmet')}</p>}
      </article>)}
    <References values={data.market_references} />
  </section>;
}

export function Results({ results, scenarios, sample, stale, save }: {
  results: Result[]; scenarios: DisplayScenario[]; sample: boolean; stale: boolean; save?: (index: number) => void;
}) {
  const [tab, setTab] = useState<'projection' | 'details'>('projection');
  const [metric, setMetric] = useState<Metric>('net_worth');
  const names = results.map(result => scenarios.find(scenario => scenario.inputs.key === result.scenario_key)?.name || result.scenario_key);
  const first = results[0];
  const warningsSeen = [...new Set(results.flatMap(result => result.warnings))].filter(code => code !== 'deterministic_projection');
  const summaryRows = [
    ['Ending net worth', 'net_worth'], ['Ending liquid assets', 'liquid_assets'], ['Ending debt', 'ending_debt'],
    ['Home equity', 'home_equity'], ['Housing payments', 'total_housing_paid'],
    ['Housing economic cost', 'total_housing_economic_cost'], ['Transactions', 'total_housing_transaction_costs'],
  ] as const;

  if (!first) return <section className="surface results-empty"><div className="panel-icon">◫</div>
    <h2>Your projection</h2><p className="muted">Run your plan to see projected balances and compare your scenarios.</p></section>;

  return <section className="surface results-panel" aria-label="Simulation results">
    <div className="results-heading">
      <div className="panel-heading"><div className="panel-icon">◫</div><div><h2>Your projection</h2>
        <p className="muted">{sample ? 'Illustrative example' : 'Deterministic projection'} · {first.timeline.length} months</p></div></div>
      {stale && <span className="tag caution">Inputs changed</span>}
    </div>
    <div className="result-tabs" aria-label="Result view">
      <button type="button" aria-pressed={tab === 'projection'} onClick={() => setTab('projection')}>Projection</button>
      <button type="button" aria-pressed={tab === 'details'} onClick={() => setTab('details')}>Monthly details</button>
    </div>
    {tab === 'projection' ? <>
      <div className="chart-heading"><div><h3>Projected {metrics[metric].toLowerCase()}</h3><p className="field-note">Month-end balances in USD</p></div>
        <label className="sr-only" htmlFor="chart-metric">Projection metric</label>
        <select id="chart-metric" className="metric-select" value={metric} onChange={e => setMetric(e.target.value as Metric)}>
          {Object.entries(metrics).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
        </select>
      </div>
      <ProjectionChart results={results} metric={metric} names={names} />
      <div className="legend">{names.map((name, i) => <span key={i}><i style={{ background: chartPalette[i % chartPalette.length] }}/>{name}</span>)}</div>
      <div className="ending-cards">{results.map((run, index) =>
        <div className="ending-card" key={run.scenario_key} style={{ borderLeftColor: chartPalette[index % chartPalette.length] }}>
          <span>{names[index]}</span><strong>{currency(run.timeline[run.timeline.length - 1][metric])}</strong>
          <small>{metrics[metric]} at plan end</small>
        </div>)}</div>
      <details className="disclosure comparison-detail"><summary>Compare ending balances<span>⌄</span></summary>
        <div className="disclosure-body table-wrap"><table>
          <thead><tr><th scope="col">Metric</th>{names.map((name, i) => <th key={i} scope="col">{name}</th>)}</tr></thead>
          <tbody>{summaryRows.map(([label, key]) => <tr key={key}><th scope="row">{label}</th>{results.map(run =>
            <td key={run.scenario_key}>{currency(run.summary[key])}</td>)}</tr>)}
            <tr><th scope="row">Months with shortfall</th>{results.map(run => <td key={run.scenario_key}>{run.summary.months_with_shortfall}</td>)}</tr>
          </tbody>
        </table></div>
      </details>
    </> : <MonthDetails runs={results} names={names} />}
    {warningsSeen.length > 0 && <ul className="warning-list">{warningsSeen.map(code => <li key={code}>{warningText(code)}</li>)}</ul>}
    {save && !sample && !stale && <div className="result-actions">{results.map((run, index) => <button type="button" className="button subtle small" key={run.scenario_key}
      onClick={() => save(index)}>Save {names[index]}</button>)}</div>}
  </section>;
}
