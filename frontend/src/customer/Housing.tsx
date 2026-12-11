import { useState, type FormEvent } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { Field } from '../components/FinancialFields';
import { ErrorNotice } from '../components/Feedback';
import { request, type Session } from '../simulator/api';
import { formatAmount } from './api';
import { HousingPlanner } from './HousingPlanner';
import { MarketDataInstall } from './MarketDataInstall';
import { marketPath, useHousingCatalog, useMarketSeries, type HousingReference, type MarketKind, type Series } from './market';

type History = {
  series: Series & { status: 'available' | 'unavailable' };
  observations: { reference_date: string; value: string }[];
  historical_assumptions: { status: 'available'; methodology: string; rates: { central: string } } | { status: 'unavailable' };
};
const percent = new Intl.NumberFormat('en-US', { style: 'percent', maximumFractionDigits: 2 });
const seriesLabel = (series: Series) => [series.source_name, series.segment?.replace(/_/g, ' '), series.seasonal_adjustment?.replace(/_/g, ' ')].filter(Boolean).join(' · ');
const id = (series: Series) => series.series_id + ':' + series.display_geography.id;

function useHistory(series?: Series) {
  const today = new Date().toISOString().slice(0, 10);
  const start = (Number(today.slice(0, 4)) - 10) + '-01-01';
  return useQuery({
    queryKey: ['market-observations', series?.kind, series?.series_id, series?.display_geography.id, series?.release_id, start, today],
    enabled: !!series, staleTime: 5 * 60_000,
    queryFn: ({ signal }) => {
      if (!series) throw new Error('Choose a published series.');
      return request<History>(marketPath + 'history/?' + new URLSearchParams({
        kind: series.kind, series_id: series.series_id, geography_id: series.display_geography.id,
        start_date: start, end_date: today, as_of: today,
      }), 'GET', undefined, undefined, signal);
    },
  });
}

export default function Housing({ session, defaultHorizon }: { session: Session; defaultHorizon: number }) {
  const catalog = useHousingCatalog(true);
  const [measure, setMeasure] = useState<MarketKind | null>(null);
  const kind = measure ?? (!catalog.hasHomes && catalog.hasRents ? 'rent' : 'home_value');
  const [areaFilter, setAreaFilter] = useState('');
  const [after, setAfter] = useState('0');
  const [area, setArea] = useState('');
  const [selected, setSelected] = useState('');
  const [benchmark, setBenchmark] = useState('');
  const [expanded, setExpanded] = useState(false);
  const discovery = useMarketSeries(kind, after, areaFilter);

  const entries = discovery.data?.series ?? [];
  const locations = [...new Map(entries.map(entry => [entry.display_geography.id, {
    ...entry.display_geography, level: entry.geography.level,
  }])).values()]
    .sort((first, second) => first.name.localeCompare(second.name));
  const selectedArea = locations.find(place => place.id === area) ?? locations[0];
  const inArea = entries.filter(entry => entry.display_geography.id === selectedArea?.id);
  const series = inArea.find(entry => id(entry) === selected) ?? inArea[0];
  const comparison = entries.find(entry => id(entry) === benchmark && id(entry) !== (series && id(series)));
  const history = useHistory(series);
  const comparisonHistory = useHistory(comparison);
  const observations = history.data?.observations ?? [];
  const latest = observations.at(-1);
  const benchmarkRows = new Map(comparisonHistory.data?.observations.map(row => [row.reference_date, row.value]));
  const reference: HousingReference | undefined = series && latest ? {
    kind, seriesId: series.series_id, geographyId: series.display_geography.id,
    area: series.display_geography.name, source: series.source_name, date: latest.reference_date, value: latest.value,
  } : undefined;

  function clearSelection() {
    setArea(''); setSelected(''); setBenchmark(''); setExpanded(false);
  }
  function search(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setAreaFilter(String(new FormData(event.currentTarget).get('area') ?? '').trim());
    setAfter('0'); clearSelection();
  }

  return <div className="housing-explorer">
    <div className="page-heading"><div><h1>Housing Explorer</h1><p>Plan a home purchase or browse published housing history.</p></div></div>
    <HousingPlanner session={session} defaultHorizon={defaultHorizon}/>
    {!catalog.hasHousing && <MarketDataInstall session={session}/>}
    <section className="surface workspace-panel housing-selector" aria-label="Housing data selector">
      <h2>Market history</h2>
      <div className="housing-filter-bar">
        <Field label="Measure"><select value={kind} onChange={event => {
          setMeasure(event.target.value as MarketKind); setAfter('0'); clearSelection();
        }}><option value="home_value">Home values</option><option value="rent">Rents</option></select></Field>
        {discovery.data && (entries.length > 0 || discovery.data.next_after || areaFilter) && <form className="housing-search" onSubmit={search}>
          <Field label="Filter by area or ZIP"><input name="area" maxLength={100} placeholder="e.g. Ogden"/></Field>
          <button className="button secondary">Find areas</button>
        </form>}
      </div>
      <ErrorNotice message={discovery.error?.message ?? ''}/>
      {discovery.isError && <button className="button secondary small" onClick={() => void discovery.refetch()}>Try again</button>}
      {discovery.isPending && <p role="status">Looking for published housing data…</p>}
      {discovery.data && entries.length === 0 && <p role="status">{discovery.data.next_after ? 'No matching records on this page.' :
        areaFilter ? 'We have no published records for that search.' : 'We have no published records for this measure.'}</p>}
      {series && <div className="housing-controls">
        <Field label="City, ZIP code, or area"><select value={series.display_geography.id} onChange={event => {
          setArea(event.target.value); setSelected(''); setBenchmark(''); setExpanded(false);
        }}>
          {locations.map(place => <option key={place.id} value={place.id}>{place.name} ({place.level})</option>)}
        </select></Field>
        {inArea.length > 1 && <Field label="Published series"><select value={id(series)} onChange={event => {
          setSelected(event.target.value); setBenchmark(''); setExpanded(false);
        }}>{inArea.map(entry => <option key={id(entry)} value={id(entry)}>{seriesLabel(entry)}</option>)}</select></Field>}
        {entries.length > 1 && <Field label="Compare with"><select value={comparison ? id(comparison) : ''} onChange={event => setBenchmark(event.target.value)}>
          <option value="">One area only</option>{entries.filter(entry => id(entry) !== id(series)).map(entry =>
            <option key={id(entry)} value={id(entry)}>{entry.display_geography.name} · {seriesLabel(entry)}</option>)}
        </select></Field>}
      </div>}
      <div className="public-actions">
        {after !== '0' && <button className="button secondary small" onClick={() => { setAfter('0'); clearSelection(); }}>First page</button>}
        {discovery.data?.next_after && <button className="button secondary small" onClick={() => {
          setAfter(discovery.data?.next_after ?? '0'); clearSelection();
        }}>More published areas</button>}
      </div>
    </section>
    <ErrorNotice message={history.error?.message || comparisonHistory.error?.message || ''}/>
    {series && history.isPending && <p role="status">Loading observations…</p>}
    {series && history.data && <section className="surface workspace-panel housing-results">
      <div className="page-heading"><div><h2>{series.display_geography.name}</h2><p>{series.definition}</p></div>
        {reference && <Link to="/app/simulator" className="button secondary" state={{ market: reference }}>Use in detailed simulation</Link>}
      </div>
      {latest && <div className="housing-latest"><strong>{formatAmount(latest.value)}</strong>
        <span>{kind === 'rent' ? 'Monthly rent' : 'Typical home value'} recorded {latest.reference_date}</span></div>}
      <p className="muted">{series.source_name} · Release {history.data.series.release_id ?? series.release_id} · Source area {series.geography.name} ({series.geography.level})</p>
      {history.data.historical_assumptions.status === 'available' && <p>Historical median annual growth {percent.format(Number(history.data.historical_assumptions.rates.central))}.
        {' '}{history.data.historical_assumptions.methodology}.</p>}
      {!latest && <p>We have no observations for this period.</p>}
      {comparison && comparisonHistory.data && <p>Comparison source {seriesLabel(comparison)} · Release {comparisonHistory.data.series.release_id ?? comparison.release_id}</p>}
      {comparison && comparisonHistory.isPending && <p role="status">Loading comparison…</p>}
      {latest && <>
        <table className="market-table"><thead><tr><th scope="col">Date</th><th scope="col">{series.display_geography.name}</th>
          {comparison && <th scope="col">{comparison.display_geography.name}</th>}</tr></thead><tbody>
          {[...(expanded ? observations : observations.slice(-12))].reverse().map(row => <tr key={row.reference_date}>
            <th scope="row">{row.reference_date}</th><td>{formatAmount(row.value)}</td>
            {comparison && <td>{comparisonHistory.isPending ? 'Loading…' : formatAmount(benchmarkRows.get(row.reference_date))}</td>}
          </tr>)}
        </tbody></table>
        {observations.length > 12 && <button className="button secondary small" onClick={() => setExpanded(!expanded)}>
          {expanded ? 'Show latest 12' : 'Show all observations'}</button>}
      </>}
    </section>}
  </div>;
}
