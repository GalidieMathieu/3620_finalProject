import { Field, SelectField } from './components/FinancialFields';
import { Modal, ErrorNotice } from './components/Feedback';
import { useRef, useState, type FormEvent } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { sessionKey, useSession } from './customer/session';
import { useCustomerQuery } from './customer/api';
import type { HousingReference } from './customer/market';
import { api, RequestError, type ComparisonRow, type Sensitivity, type Session } from './simulator/api';
import { StartingPoint, StrategyEditor } from './simulator/Editor';
import { Results, TimingResults } from './simulator/Results';
import {
  blankPlan, configure, currency, homeStrategies, newScenario, periodLabel, slug, strategyLabels,
  type Configuration, type DisplayScenario, type Page, type Plan, type Result, type Scenario, type Saved, type SavedRow, type Timing,
} from './simulator/model';
import { classroomExamples } from './simulator/classroomData';
import { exampleChoices, exampleKind, type ExampleKind } from './simulator/examples';
import './simulator/simulator.css';

const estimateAmount = new Intl.NumberFormat('en-US', { useGrouping: false, maximumFractionDigits: 2 });

type View = 'builder' | 'saved';
type Step = 'baseline' | 'scenarios' | 'timing' | 'stress';
type Preset = ExampleKind;
type ExampleMode = 'preview' | 'draft';
type DialogState =
  | { kind: 'guide' | 'new' | 'example' }
  | { kind: 'save'; configuration: Configuration; name: string }
  | { kind: 'saveComparison'; name: string }
  | { kind: 'rename' | 'duplicate' | 'delete'; row: SavedRow }
  | { kind: 'deleteComparison'; row: ComparisonRow };

function withMarket(scenario: Scenario, market: HousingReference): Scenario {
  return {
    ...scenario,
    geography_id: market.geographyId,
    references: [{ kind: market.kind, series_id: market.seriesId }],
    ...(market.kind === 'home_value' && homeStrategies.has(scenario.strategy) &&
      { home: { price: estimateAmount.format(market.value as unknown as number) } }),
  };
}

function SavedScenarios({ session, data, page, loading, busy, revision, setRevision, setPage, open, act, retry }: {
  session: Session | null; data: Page | null; page: number; loading: boolean; busy: boolean;
  revision: Record<number, string>; setRevision: (id: number, value: string) => void;
  setPage: (value: number) => void; open: (row: SavedRow) => void;
  act: (kind: 'rename' | 'duplicate' | 'delete', row: SavedRow) => void; retry: () => void;
}) {
  if (!session?.authenticated) return null;
  if (loading) return <p className="muted" role="status">Loading saved scenarios…</p>;
  if (!data) return <section className="surface empty-state"><h2>Could not load saved scenarios</h2>
    <button type="button" className="button secondary" onClick={retry}>Try again</button></section>;
  if (!data.count) return <section className="surface empty-state"><div className="panel-icon">▤</div><h2>No saved scenarios yet</h2>
    <p className="muted">Run a plan and save a scenario to revisit or duplicate it later.</p></section>;
  return <section className="surface saved-surface">
    <div className="panel-heading"><div className="panel-icon">▤</div><div><h2>Saved scenarios</h2><p className="muted">{data.count} private {data.count === 1 ? 'scenario' : 'scenarios'}</p></div></div>
    <div className="saved-items">{data.results.map(row => <article key={row.id} className="saved-row">
      <div><h3>{row.name}</h3><p className="muted">{strategyLabels[row.scenario_type] ?? row.scenario_type} · Updated {periodLabel(row.updated_at)}</p></div>
      <div className="saved-actions">
        {row.revision != null && <label className="revision-input"><span>Revision</span><input type="number" min={1} max={row.revision}
          aria-label={'Revision for ' + row.name} value={revision[row.id] ?? row.revision}
          onChange={e => setRevision(row.id, e.target.value)} /></label>}
        <button type="button" className="button secondary small" disabled={busy} onClick={() => open(row)}>Open</button>
        <button type="button" className="button subtle small" disabled={busy} onClick={() => act('rename', row)}>Rename</button>
        <button type="button" className="button subtle small" disabled={busy} onClick={() => act('duplicate', row)}>Duplicate</button>
        <button type="button" className="button subtle small danger-text" disabled={busy} onClick={() => act('delete', row)}>Delete</button>
      </div>
    </article>)}</div>
    <div className="pager"><button type="button" className="button secondary small" disabled={!data.previous} onClick={() => setPage(page - 1)}>Previous</button>
      <span>Page {page}</span>
      <button type="button" className="button secondary small" disabled={!data.next} onClick={() => setPage(page + 1)}>Next</button></div>
  </section>;
}

export default function App({ defaultHorizon = 60, hasHousing }: { defaultHorizon?: number; hasHousing: boolean }) {
  const location = useLocation();
  const navigateRoute = useNavigate();
  const view: View = location.pathname.endsWith('/saved') ? 'saved' : 'builder';
  const session = useSession().data ?? null;
  const client = useQueryClient();
  const owner = session?.user?.id;
  const initialKind = view === 'builder' ? exampleKind(location.search) : undefined;
  const startBuying = view === 'builder' && new URLSearchParams(location.search).get('buy') === '1';
  const initialExample = initialKind ? classroomExamples[initialKind] : undefined;
  const initialMode = initialExample ? new URLSearchParams(location.search).get('draft') === '1' ? 'draft' : 'preview' : null;
  const [selectedMarket, setSelectedMarket] = useState(() => (location.state as { market?: HousingReference } | null)?.market);
  const [step, setStep] = useState<Step>(initialMode === 'preview' || selectedMarket?.kind === 'home_value' ? 'scenarios' : 'baseline');
  const [preset, setPreset] = useState<Preset | null>(initialKind ?? (selectedMarket?.kind === 'home_value' ? 'housing' : null));
  const [plan, setPlan] = useState<Plan>(() => {
    if (initialExample) return initialExample.plan;
    const draft = { ...blankPlan(), horizon_months: defaultHorizon };
    if (selectedMarket?.kind === 'rent') draft.baseline.rent = estimateAmount.format(selectedMarket.value as unknown as number);
    return draft;
  });
  const [scenarios, setScenarios] = useState<DisplayScenario[]>(() => {
    if (initialExample) return initialExample.scenarios;
    if (startBuying) return [{ name: 'Buy a home', inputs: newScenario('buy-now', 'buy') }];
    const rent = newScenario('continue-renting');
    const start = [{ name: 'Continue renting', inputs: selectedMarket ? withMarket(rent, selectedMarket) : rent }];
    return selectedMarket?.kind === 'home_value' ?
      [...start, { name: 'Buy a home', inputs: withMarket(newScenario('buy-now', 'buy'), selectedMarket) }] : start;
  });
  const [active, setActive] = useState(initialKind === 'housing' || selectedMarket?.kind === 'home_value' ? 1 : 0);
  const [resultScenarios, setResultScenarios] = useState<DisplayScenario[]>(initialMode === 'preview' ? initialExample?.scenarios ?? [] : []);
  const [results, setResults] = useState<Result[]>(initialMode === 'preview' ? initialExample?.results ?? [] : []);
  const [exampleMode, setExampleMode] = useState<ExampleMode | null>(initialMode);
  const sample = exampleMode === 'preview';
  const [stale, setStale] = useState(false);
  const [timingMonths, setTimingMonths] = useState('1, 19, 37');
  const [timing, setTiming] = useState<Timing | null>(null);
  const [stress, setStress] = useState<Sensitivity | null>(null);
  const [stressMonth, setStressMonth] = useState('1');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [dialog, setDialog] = useState<DialogState | null>(null);
  const [dialogError, setDialogError] = useState('');
  const [name, setName] = useState('');
  const [replaceSaved, setReplaceSaved] = useState(false);
  const [saved, setSaved] = useState<Saved | null>(null);
  const [pageNumber, setPageNumber] = useState(1);
  const [comparisonPage, setComparisonPage] = useState(1);
  const [revisions, setRevisions] = useState<Record<number, string>>({});
  const [submitted, setSubmitted] = useState<Configuration[]>([]);
  const idCounter = useRef(1);
  const savedKey = ['saved-scenarios', owner] as const;
  const page = useQuery({
    queryKey: [...savedKey, pageNumber], enabled: view === 'saved' && !!owner,
    queryFn: ({ signal }) => api.list(pageNumber, signal, owner),
  });
  const comparisonList = useQuery({
    queryKey: [...savedKey, 'comparisons', comparisonPage], enabled: view === 'saved' && !!owner,
    queryFn: ({ signal }) => api.comparisons(comparisonPage, signal, owner),
  });
  const baseline = useCustomerQuery<{ baseline: Plan['baseline']; notes: string[]; as_of: string; start_period: string }>(
    session, 'simulation-baseline', undefined, false,
  );
  const runMutation = useMutation({
    gcTime: 0,
    mutationFn: async ({ csrf, configurations }: { csrf: string; configurations: Configuration[] }) =>
      configurations.length === 1 ? [await api.run(csrf, configurations[0], owner)] :
        (await api.compare(csrf, { ...configurations[0], scenario: undefined,
          scenarios: configurations.map(configuration => configuration.scenario) }, owner)).scenarios,
  });
  const timingMutation = useMutation({
    gcTime: 0,
    mutationFn: ({ csrf, configuration, months }: { csrf: string; configuration: Configuration; months: number[] }) =>
      api.timing(csrf, { ...configuration, purchase_months: months }, owner),
  });
  const replayMutation = useMutation({
    gcTime: 0,
    mutationFn: ({ csrf, id, revision }: { csrf: string; id: number; revision: number }) => api.replay(csrf, id, revision, owner),
  });
  const stressMutation = useMutation({
    gcTime: 0,
    mutationFn: ({ csrf, configuration, month }: { csrf: string; configuration: Configuration; month: number }) =>
      api.sensitivity(csrf, { configuration, cases: [
        { key: 'three-month-income-interruption', events: [{ kind: 'income_interruption', month, duration_months: 3 }] },
      ] }, owner),
  });
  const saveMutation = useMutation({
    gcTime: 0,
    mutationFn: async (action: { dialog: DialogState; csrf: string; name: string; recent: Saved | null }) => {
      const { dialog: task, csrf, name: label, recent } = action;
      if (task.kind === 'save') return recent ?
        api.update(csrf, recent.id, { name: label, configuration: task.configuration }, owner) :
        api.save(csrf, label, task.configuration, owner);
      if (task.kind === 'rename') return api.update(csrf, task.row.id, { name: label }, owner);
      if (task.kind === 'duplicate') return api.duplicate(csrf, task.row.id, label, owner);
      if (task.kind === 'delete') return api.remove(csrf, task.row.id, owner);
    },
    onSuccess: () => client.invalidateQueries({ queryKey: savedKey }),
  });
  const comparisonMutation = useMutation({
    gcTime: 0,
    mutationFn: async ({ csrf, label, id }: { csrf: string; label: string; id?: number }): Promise<ComparisonRow | void> => {
      if (id) return api.removeComparison(csrf, id, owner);
      const { scenario: _, ...common } = submitted[0];
      return api.saveComparison(csrf, { ...common, name: label,
        labels: resultScenarios.map(item => item.name || 'Untitled scenario'),
        scenarios: submitted.map(item => item.scenario) }, owner);
    },
    onSuccess: () => client.invalidateQueries({ queryKey: savedKey }),
  });

  async function loadBaseline() {
    const value = await baseline.refetch();
    if (value.error) { showProblem(value.error); return; }
    if (!value.data) return;
    const snapshot = value.data;
    setPlan(draft => ({ ...(sample ? { ...blankPlan(), horizon_months: defaultHorizon } : draft),
      start_period: snapshot.start_period, baseline: snapshot.baseline }));
    if (sample) {
      setScenarios([{ name: 'Continue renting', inputs: newScenario('continue-renting') }]);
      setPreset(null); setActive(0);
    }
    setStep('baseline');
    edited(); setResults([]); setSubmitted([]); setSaved(null);
    if (sample) setExampleMode(null);
    setNotice([`Loaded finances recorded as of ${snapshot.as_of}. Review all fields before running a projection.`, ...snapshot.notes].join(' '));
  }

  function navigate(next: View) {
    navigateRoute(next === 'saved' ? '/app/saved' : '/app/simulator'); setError(''); setNotice('');
    window.scrollTo({ top: 0 });
  }

  function openDialog(value: DialogState) {
    setDialogError(''); setReplaceSaved(false);
    setName(value.kind === 'save' || value.kind === 'saveComparison' ? value.name :
      value.kind === 'rename' ? value.row.name : value.kind === 'duplicate' ? value.row.name.slice(0, 143) + ' (copy)' : '');
    setDialog(value);
  }

  function edited() {
    setStale(true); setTiming(null); setStress(null); setNotice(''); setError('');
  }

  function reset(kind?: Preset, mode: ExampleMode = 'preview') {
    const example = kind && classroomExamples[kind];
    setPlan(example ? example.plan : { ...blankPlan(), horizon_months: defaultHorizon });
    setScenarios(example ? example.scenarios : [{ name: 'Continue renting', inputs: newScenario('continue-renting') }]);
    setResults(example && mode === 'preview' ? example.results : []);
    setResultScenarios(example && mode === 'preview' ? example.scenarios : []);
    setPreset(kind ?? null); setSelectedMarket(undefined);
    setExampleMode(kind ? mode : null); setStale(false); setTiming(null); setStress(null); setTimingMonths('1, 19, 37');
    setSaved(null); setSubmitted([]); setActive(kind === 'housing' ? 1 : 0);
    setStep(kind && mode === 'preview' ? 'scenarios' : 'baseline'); setDialog(null); navigate('builder');
  }

  function applyPreset(next: Preset) {
    if (next === preset) return;
    if (sample) { reset(next); return; }
    setPreset(next); setSaved(null); setActive(0); edited();
    if (next === 'housing') {
      const housing = [
        { name: 'Continue renting', inputs: newScenario('continue-renting') },
        { name: 'Buy a home', inputs: newScenario('buy-now', 'buy') },
      ];
      setScenarios(selectedMarket ? housing.map(item => ({ ...item, inputs: withMarket(item.inputs, selectedMarket) })) : housing);
      setActive(1);
    } else if (next === 'savings') {
      setScenarios([
        { name: 'Save in cash', inputs: { ...newScenario('save-in-cash', 'allocate'), allocations: [{ bucket: 'cash', fraction: '1' }] } },
        { name: 'Invest the surplus', inputs: { ...newScenario('invest-surplus', 'allocate'), allocations: [{ bucket: 'investment', fraction: '1' }] } },
      ]);
    } else {
      const key = plan.baseline.debts[0]?.key;
      const goal = plan.baseline.goals[0]?.key;
      setScenarios([
        { name: 'Pay debt faster', inputs: { ...newScenario('pay-debt', 'allocate'),
          allocations: key ? [{ bucket: 'debt', key, fraction: '1' }] : [] } },
        { name: 'Build savings', inputs: { ...newScenario('build-savings', 'allocate'),
          allocations: [{ bucket: goal ? 'goal' : 'emergency', key: goal, fraction: '1' }] } },
      ]);
      if (!key) setNotice('Add a debt at your starting point, then assign extra principal in the scenario’s monthly allocations.');
    }
    setStep(next === 'goals' && !plan.baseline.debts.length ? 'baseline' : 'scenarios');
  }

  function addScenario() {
    if (scenarios.length >= 10) return;
    const label = 'Scenario ' + (scenarios.length + 1);
    setScenarios([...scenarios, { name: label, inputs: newScenario(slug(label, idCounter.current++)) }]);
    setActive(scenarios.length); edited();
  }

  function editScenario(value: DisplayScenario) {
    setScenarios(scenarios.map((item, i) => i === active ? value : item));
    edited();
  }

  function showProblem(problem: unknown, inDialog = false) {
    const message = problem instanceof Error ? problem.message : 'Something went wrong. Try again.';
    if (inDialog) setDialogError(message); else setError(message);
    if (problem instanceof RequestError && problem.status === 403) {
      void client.invalidateQueries({ queryKey: sessionKey });
    }
  }

  async function runPlan() {
    if (!session?.authenticated) return;
    setBusy(true); setError(''); setNotice('');
    const configured = scenarios.map(scenario => configure(plan, scenario.inputs));
    try {
      const next = await runMutation.mutateAsync({ csrf: session.csrf_token, configurations: configured });
      setResults(next); setSubmitted(configured); setResultScenarios(scenarios); setStale(false);
      setNotice('Projection updated.');
    } catch (problem) { showProblem(problem); }
    finally { setBusy(false); }
  }

  async function runTiming() {
    if (!session?.authenticated) return;
    const tokens = timingMonths.split(',').map(token => token.trim());
    const months = tokens.map(Number);
    if (!tokens.every(token => /^\d+$/.test(token)) || months.length > 24 || new Set(months).size !== months.length
      || months.some(month => month < 1 || month > plan.horizon_months)) {
      setError('Enter up to 24 unique whole months within your horizon, separated by commas.'); return;
    }
    const { purchase_month: _month, ...inputs } = scenarios[active].inputs;
    const configuration = configure(plan, { ...inputs, strategy: 'buy',
      events: inputs.events.filter(event => event.kind !== 'purchase') });
    setBusy(true); setError(''); setNotice('');
    try {
      setTiming(await timingMutation.mutateAsync({ csrf: session.csrf_token, configuration, months }));
      setNotice('Purchase dates evaluated.');
    } catch (problem) { showProblem(problem); }
    finally { setBusy(false); }
  }

  async function openSaved(row: SavedRow) {
    if (!session?.authenticated) return;
    const revision = Number(revisions[row.id] ?? row.revision);
    if (!Number.isInteger(revision) || revision < 1 || revision > (row.revision ?? 0)) {
      setError('Choose a revision between 1 and ' + row.revision + '.'); return;
    }
    setBusy(true); setError(''); setNotice('');
    try {
      const record = await client.fetchQuery({
        queryKey: [...savedKey, 'detail', row.id, revision],
        queryFn: ({ signal }) => api.saved(row.id, revision, signal, owner),
      });
      if (!record.configuration) throw new Error('This revision has no compatible Simulator configuration.');
      const { scenario, ...common } = record.configuration;
      const editable = [{ name: record.name, inputs: scenario }];
      setPlan(common); setScenarios(editable); setResultScenarios(editable); setResults([]);
      setSaved(record); setExampleMode(null); setStale(false); setPreset(null); setTiming(null); setSelectedMarket(undefined);
      setActive(0); setStep('scenarios'); navigate('builder');
      setResults([await replayMutation.mutateAsync({ csrf: session.csrf_token, id: row.id, revision })]);
      setSubmitted([record.configuration]);
      setNotice('Opened revision ' + revision + '.');
    } catch (problem) { showProblem(problem); }
    finally { setBusy(false); }
  }

  async function runStress() {
    if (!session?.authenticated) return;
    const month = Number(stressMonth);
    if (!/^\d+$/.test(stressMonth) || month < 1 || month + 2 > plan.horizon_months) {
      setError('Choose a month with room for a three-month interruption.'); return;
    }
    setBusy(true); setError(''); setStress(null);
    try {
      const configuration = configure(plan, scenarios[active].inputs);
      setStress(await stressMutation.mutateAsync({ csrf: session.csrf_token, configuration, month }));
    } catch (problem) { showProblem(problem); }
    finally { setBusy(false); }
  }

  async function openComparison(row: ComparisonRow) {
    setBusy(true); setError(''); setNotice('');
    try {
      const record = await client.fetchQuery({
        queryKey: [...savedKey, 'comparison', row.id],
        queryFn: ({ signal }) => api.comparison(row.id, signal, owner),
        staleTime: 0,
      });
      const { scenario: _, ...common } = record.members[0].scenario.configuration;
      const editable = record.members.map(({ scenario }) => ({ name: scenario.name, inputs: scenario.configuration.scenario }));
      setPlan(common); setScenarios(editable); setResultScenarios(editable);
      setResults(record.members.map(member => member.result));
      setSubmitted(record.members.map(member => member.scenario.configuration));
      setSaved(null); setExampleMode(null); setStale(false); setPreset(null); setTiming(null); setStress(null);
      setActive(0); setStep('scenarios'); navigate('builder');
      setNotice('Opened comparison “' + record.name + '”.');
    } catch (problem) { showProblem(problem); }
    finally { setBusy(false); }
  }

  async function submitDialog(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!dialog || !session?.authenticated) return;
    setBusy(true); setDialogError('');
    try {
      if (dialog.kind === 'saveComparison' || dialog.kind === 'deleteComparison') {
        await comparisonMutation.mutateAsync({ csrf: session.csrf_token, label: name.trim(),
          id: dialog.kind === 'deleteComparison' ? dialog.row.id : undefined });
        if (dialog.kind === 'deleteComparison' && comparisonList.data?.results.length === 1 && comparisonPage > 1) {
          setComparisonPage(comparisonPage - 1);
        }
        setNotice(dialog.kind === 'saveComparison' ? 'Comparison saved.' : 'Comparison deleted.');
        setDialog(null);
        return;
      }
      const record = await saveMutation.mutateAsync({
        csrf: session.csrf_token, dialog, name: name.trim(), recent: replaceSaved ? saved : null,
      });
      if (dialog.kind === 'save' && record) {
        setSaved(record);
        setNotice(replaceSaved ? 'Saved as revision ' + record.revision + '.' : 'Scenario saved.');
      } else if (dialog.kind === 'rename') {
        setNotice('Scenario renamed.');
      } else if (dialog.kind === 'duplicate') {
        setNotice('Scenario duplicated.');
      } else if (dialog.kind === 'delete') {
        if (saved?.id === dialog.row.id) setSaved(null);
        setPageNumber(1); setNotice('Scenario deleted.');
      }
      setDialog(null);
    } catch (problem) { showProblem(problem, true); }
    finally { setBusy(false); }
  }

  const current = scenarios[active] ?? scenarios[0];
  const canTime = homeStrategies.has(current.inputs.strategy) || current.inputs.events.some(event => event.kind === 'purchase');
  const showResults = results.length > 0 || step === 'timing' || step === 'stress';
  const dialogTitle = dialog ? ({
    guide: 'How the Simulator works', new: 'Start a new plan', example: 'Load an example',
    save: 'Save scenario', saveComparison: 'Save comparison', deleteComparison: 'Delete comparison',
    rename: 'Rename scenario', duplicate: 'Duplicate scenario', delete: 'Delete scenario',
  }[dialog.kind]) : '';

  return <div>
        <div className="page-heading">
          <div><h1>{view === 'builder' ? 'Financial Simulator' : 'Saved scenarios'}</h1>
            <p>{view === 'builder' ? 'Start with your finances, then choose what you want to compare.' : 'Open and manage your private financial plans.'}</p></div>
          {view === 'builder' && <div className="page-actions">
            <button type="button" className="button subtle small" onClick={() => openDialog({ kind: 'guide' })}>Help</button>
            <button type="button" className="button secondary" disabled={busy} onClick={() => openDialog({ kind: 'new' })}>+ New plan</button>
          </div>}
          {view === 'saved' && <div className="page-actions">
            <button type="button" className="button secondary" disabled={busy} onClick={() => {
              if (stale || submitted.length || selectedMarket) openDialog({ kind: 'example' });
              else reset('housing', 'draft');
            }}>Try rent vs. buy</button>
            <button type="button" className="button primary" disabled={busy} onClick={() => openDialog({ kind: 'new' })}>Create scenario</button>
          </div>}
        </div>
        <ErrorNotice message={error} />
        {notice && <div className="notice" role="status">{notice}</div>}
        {view === 'saved' ? <><SavedScenarios session={session} data={page.data ?? null} page={pageNumber} loading={page.isPending} busy={busy}
          revision={revisions} setRevision={(id, value) => setRevisions({ ...revisions, [id]: value })}
          setPage={value => { setError(''); setPageNumber(value); }} open={openSaved}
          act={(kind, row) => openDialog({ kind, row })}
          retry={() => void page.refetch()} />
          <section className="surface workspace-panel"><h2>Saved comparisons</h2>
            <ErrorNotice message={comparisonList.error?.message ?? ''}/>
            {comparisonList.isPending && <p role="status">Loading comparisons…</p>}
            {comparisonList.data?.count === 0 && <p>No saved comparisons yet.</p>}
            <ul className="record-grid">{comparisonList.data?.results.map(row => <li key={row.id}>
              <h3>{row.name}</h3><div className="public-actions">
                <button className="button secondary small" disabled={busy} onClick={() => void openComparison(row)}>Open comparison</button>
                <button className="button subtle small danger-text" disabled={busy} onClick={() => openDialog({ kind: 'deleteComparison', row })}>Delete comparison</button>
              </div></li>)}</ul>
            {comparisonList.data && (comparisonList.data.previous || comparisonList.data.next) && <div className="public-actions">
              <button className="button secondary small" disabled={!comparisonList.data.previous} onClick={() => setComparisonPage(comparisonPage - 1)}>Previous comparisons</button>
              <button className="button secondary small" disabled={!comparisonList.data.next} onClick={() => setComparisonPage(comparisonPage + 1)}>Next comparisons</button>
            </div>}
          </section></> : <>
          <section className="surface simulator-setup" aria-label="Plan setup">
            <fieldset disabled={busy || baseline.isFetching}>
              {step === 'scenarios' && <Field label={sample ? 'Example comparison' : 'Choose a comparison'}>
                <select value={preset ?? ''} onChange={event => applyPreset(event.target.value as Preset)}>
                  {!preset && <option value="" disabled>Choose a comparison</option>}
                  {exampleChoices.map(([key, label]) => <option value={key} key={key}>{label}</option>)}
                </select>
              </Field>}
              <div className="public-actions">
                {!sample && <button type="button" className="button secondary" onClick={() => {
                  if (stale || submitted.length || selectedMarket) openDialog({ kind: 'example' });
                  else reset(preset ?? 'housing', 'draft');
                }}>Load example</button>}
                <button type="button" className="button secondary" onClick={() => void loadBaseline()}>
                  {baseline.isFetching ? 'Loading finances…' : 'Use my finances'}
                </button>
                {hasHousing && step === 'scenarios' && <Link to="/app/housing">Browse housing data</Link>}
                {submitted.length > 1 && !stale && !sample && <button type="button" className="button secondary"
                  onClick={() => openDialog({ kind: 'saveComparison', name: 'Scenario comparison' })}>Save comparison</button>}
              </div>
            </fieldset>
            {sample && <p className="muted">Sample finances and editable assumptions for a fictional household.</p>}
            {exampleMode === 'draft' && <p className="muted">This draft uses fictional assumptions. Edit the starting point or scenarios, then run the comparison to save it.</p>}
            {selectedMarket && <p className="muted">{selectedMarket.area} {selectedMarket.kind === 'rent' ? 'monthly rent' : 'typical home value'}
              {' '}{currency(selectedMarket.value, true)} · {selectedMarket.source} · {periodLabel(selectedMarket.date)}. Review the estimate for your plan.</p>}
          </section>
          <div className={'workspace-grid simulator-workspace' + (showResults ? '' : ' simulator-editor-only')}>
            <section className="surface editor-panel" aria-label="Plan builder">
              <div className="panel-heading"><div><h2>{step === 'baseline' ? 'Your finances' : step === 'scenarios' ? 'Your scenarios' :
                step === 'timing' ? 'Purchase timing' : 'Stress test'}</h2>
                {saved && <p className="muted">{saved.name} · Revision {saved.revision}</p>}</div></div>
              <div className="step-tabs" aria-label="Plan editor">
                <button type="button" aria-pressed={step === 'baseline'} onClick={() => setStep('baseline')}>Starting point</button>
                <button type="button" aria-pressed={step === 'scenarios'} onClick={() => setStep('scenarios')}>Scenarios</button>
              </div>
              <fieldset className="editor-fields" disabled={busy || baseline.isFetching}>
                {step === 'baseline' && <StartingPoint plan={plan} set={value => { setPlan(value); edited(); }} />}
                {step === 'scenarios' && <div className="form-stack">
                  <SelectField label="Scenario to edit" value={String(active)} options={scenarios.map((item, i) =>
                    [String(i), item.name || 'Untitled scenario'])} onChange={value => setActive(Number(value))}/>
                  <div className="scenario-actions">
                    <button type="button" className="button subtle small" disabled={scenarios.length >= 10} onClick={addScenario}>+ Add scenario</button>
                    {scenarios.length > 1 && <button type="button" className="button subtle small danger-text"
                      onClick={() => { setScenarios(scenarios.filter((_, i) => i !== active)); setActive(0); edited(); }}>Remove scenario</button>}
                  </div>
                  <StrategyEditor key={current.inputs.key} name={current.name} setName={value => editScenario({ ...current, name: value })}
                    value={current.inputs} set={value => editScenario({ ...current, inputs: value })}
                    baseline={plan.baseline} horizon={plan.horizon_months} />
                </div>}
                {step === 'timing' && <div className="form-stack">
                  <SelectField label="Home scenario" value={String(active)} options={scenarios.map((item, i) => [String(i), item.name || 'Untitled scenario'])}
                    onChange={value => { setActive(Number(value)); setTiming(null); }} />
                  <Field label="Purchase months" hint="Enter month numbers separated by commas. Month 1 is the first month of the plan.">
                    <input value={timingMonths} onChange={e => { setTimingMonths(e.target.value); setTiming(null); }} placeholder="1, 19, 37" />
                  </Field>
                  {!canTime && <p className="field-note">Choose a buying strategy under Scenarios to evaluate purchase dates.</p>}
                </div>}
                {step === 'stress' && <div className="form-stack">
                  <SelectField label="Scenario to test" value={String(active)} options={scenarios.map((item, i) => [String(i), item.name || 'Untitled scenario'])}
                    onChange={value => { setActive(Number(value)); setStress(null); }}/>
                  <Field label="Income interruption starts in month"><input inputMode="numeric" value={stressMonth}
                    onChange={event => { setStressMonth(event.target.value); setStress(null); }}/></Field>
                  <p>Compare the scenario with a hypothetical three-month interruption to household income.</p>
                </div>}
              </fieldset>
              <div className="public-actions simulator-run-actions">
                {step === 'baseline' && <button type="button" className="button secondary" disabled={busy} onClick={() => setStep('scenarios')}>
                  Review scenarios
                </button>}
                <button type="button" className="button primary" disabled={busy || baseline.isFetching || (step === 'timing' && !canTime)}
                  onClick={step === 'timing' ? runTiming : step === 'stress' ? runStress : runPlan}>
                  {busy ? 'Working…' : step === 'timing' ? 'Evaluate purchase dates' : step === 'stress' ? 'Run stress test' : scenarios.length > 1 ? 'Run comparison' : 'Run simulation'}
                </button>
              </div>
              <details className="disclosure simulator-more-tools" open={step === 'timing' || step === 'stress' || undefined}>
                <summary>More tools</summary>
                <div className="disclosure-body">
                  <div className="public-actions">
                    <button type="button" className="button secondary small" aria-pressed={step === 'timing'} onClick={() => {
                      const eligible = scenarios.findIndex(item => homeStrategies.has(item.inputs.strategy) || item.inputs.events.some(event => event.kind === 'purchase'));
                      if (!canTime && eligible >= 0) setActive(eligible);
                      setStep('timing');
                    }}>Purchase timing</button>
                    <button type="button" className="button secondary small" aria-pressed={step === 'stress'}
                      onClick={() => setStep('stress')}>Stress test</button>
                  </div>
                </div>
              </details>
            </section>
            {showResults && <div className="results-column">
              {step === 'stress' ? <section className="surface workspace-panel"><h2>Stress test results</h2>
                {stress ? stress.cases.map(item => <dl className="metric-grid" key={item.key}>
                  <div><dt>Ending net worth change</dt><dd>{currency(item.net_worth_difference, true)}</dd></div>
                  <div><dt>Ending liquid assets change</dt><dd>{currency(item.liquid_assets_difference, true)}</dd></div>
                </dl>) : <p>Run the stress test to see how ending liquidity and net worth change.</p>}
              </section> : step === 'timing' && timing ? <TimingResults data={timing} /> :
                <Results results={results} scenarios={resultScenarios} sample={sample} stale={stale}
                  save={index => {
                    if (busy) return;
                    if (!session?.authenticated) return;
                    const result = results[index];
                    const displayed = resultScenarios.find(item => item.inputs.key === result.scenario_key);
                    const configuration = submitted[index];
                    if (configuration) openDialog({ kind: 'save', configuration, name: displayed?.name || 'Simulation' });
                  }} />}
              <p className="result-footnote"><span aria-hidden="true">ⓘ</span> Projections are illustrative and depend on your assumptions.</p>
            </div>}
          </div>
        </>}
    {dialog && <Modal title={dialogTitle} close={() => { if (!busy) setDialog(null); }}>
      {dialog.kind === 'guide' ? <div className="dialog-content">
        <p>Enter your household income, expenses, and balances. Add alternatives to compare them on the same starting point.</p>
        <p>Purchase month 1 is immediate. To rent for three years first, schedule the purchase in month 37.</p>
        <p>Review both net worth and liquidity. Purchase feasibility reflects your constraints and doesn’t establish lender approval.</p>
        <button type="button" className="button primary" onClick={() => setDialog(null)}>Back to simulator</button>
      </div> : dialog.kind === 'new' || dialog.kind === 'example' ? <div className="dialog-content">
        <p>{dialog.kind === 'example' ? 'Replace the current draft with sample finances and assumptions?' :
          'Start a blank draft, or load sample finances and assumptions.'}</p>
        <div className="modal-actions">
          {dialog.kind === 'new' ? <button type="button" className="button secondary" onClick={() => reset()}>Start blank</button> :
            <button type="button" className="button secondary" onClick={() => setDialog(null)}>Keep draft</button>}
          <button type="button" className="button primary" onClick={() =>
            reset(view === 'saved' ? 'housing' : preset ?? 'housing', 'draft')}>Load example</button>
        </div>
      </div> : <form className="dialog-content" onSubmit={submitDialog}>
        <ErrorNotice message={dialogError} />
        {dialog.kind === 'delete' ? <p>This permanently deletes “{dialog.row.name}” and its revisions.</p> :
          dialog.kind === 'deleteComparison' ? <p>Delete “{dialog.row.name}”? Its individual scenarios will remain available.</p> :
          <Field label="Scenario name"><input value={name} onChange={e => setName(e.target.value)} required maxLength={150} /></Field>}
        {dialog.kind === 'save' && saved && <label className="checkbox">
          <input type="checkbox" checked={replaceSaved} onChange={e => setReplaceSaved(e.target.checked)} /> Append a revision to “{saved.name}”
        </label>}
        <div className="modal-actions">
          <button type="button" className="button secondary" disabled={busy} onClick={() => setDialog(null)}>Cancel</button>
          <button type="submit" className={'button ' + (dialog.kind === 'delete' || dialog.kind === 'deleteComparison' ? 'danger' : 'primary')} disabled={busy ||
            ['save', 'saveComparison', 'rename', 'duplicate'].includes(dialog.kind) && !name.trim()}>
            {busy ? 'Working…' : dialog.kind === 'delete' ? 'Delete scenario' :
              dialog.kind === 'deleteComparison' ? 'Delete comparison' : dialog.kind === 'duplicate' ? 'Duplicate' : 'Save'}
          </button>
        </div>
      </form>}
    </Modal>}
  </div>;
}
