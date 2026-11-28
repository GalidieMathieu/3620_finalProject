import { useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react';
import { api, RequestError, type Session } from './simulator/api';
import { Field, SelectField, StartingPoint, StrategyEditor } from './simulator/Editor';
import { Results, TimingResults } from './simulator/Results';
import {
  configure, homeStrategies, newScenario, periodLabel, slug, strategyLabels,
  type Configuration, type DisplayScenario, type Page, type Plan, type Result, type Saved, type SavedRow, type Timing,
} from './simulator/model';
import sampleData from './simulator/example.json';
import './simulator/simulator.css';

const example = sampleData as { plan: Plan; scenarios: DisplayScenario[]; results: Result[] };
const templates = [
  ['housing', 'Rent vs. buy', 'Compare two ways to fund housing.', '⌂'],
  ['savings', 'Save vs. invest', 'See how different returns affect your surplus.', '◈'],
  ['goals', 'Debt & goals', 'Explore debt payoff and savings priorities.', '◎'],
] as const;

type View = 'builder' | 'saved';
type Step = 'baseline' | 'scenarios' | 'timing';
type Preset = typeof templates[number][0];
type DialogState =
  | { kind: 'signIn' | 'guide' | 'new' }
  | { kind: 'save'; configuration: Configuration; name: string }
  | { kind: 'rename' | 'duplicate' | 'delete'; row: SavedRow };

function blankPlan(): Plan {
  const now = new Date();
  const start = now.getFullYear() + '-' + String(now.getMonth() + 1).padStart(2, '0') + '-01';
  return {
    start_period: start, horizon_months: 60,
    baseline: { income: [{ amount: '', frequency: 'monthly' }], cash: '', rent: '',
      essential_expenses: '', discretionary_expenses: '', emergency: '0', down_payment: '0',
      investments: '0', restricted_investments: '0', debts: [], goals: [] },
    growth: { savings: '0', investment: '0', inflation: '0', rent: '0', home_value: '0' },
  };
}

function Modal({ title, close, children }: { title: string; close: () => void; children: ReactNode }) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const element = dialog.current;
    if (element && !element.open) element.showModal();
    return () => { if (element?.open) element.close(); };
  }, []);
  return <dialog ref={dialog} className="modal" aria-labelledby="modal-title" onCancel={e => { e.preventDefault(); close(); }}>
    <div className="modal-heading"><h2 id="modal-title">{title}</h2><button type="button" className="icon-button"
      aria-label="Close dialog" onClick={close}>×</button></div>
    {children}
  </dialog>;
}

function ErrorNotice({ message }: { message: string }) {
  return message ? <div className="error" role="alert">{message}</div> : null;
}

function SavedScenarios({ session, data, page, loading, busy, revision, setRevision, setPage, open, act, signIn, retry }: {
  session: Session | null; data: Page | null; page: number; loading: boolean; busy: boolean;
  revision: Record<number, string>; setRevision: (id: number, value: string) => void;
  setPage: (value: number) => void; open: (row: SavedRow) => void;
  act: (kind: 'rename' | 'duplicate' | 'delete', row: SavedRow) => void; signIn: () => void; retry: () => void;
}) {
  if (!session?.authenticated) return <section className="surface empty-state"><div className="panel-icon">▤</div>
    <h2>Your saved scenarios</h2><p className="muted">Sign in to access your private plans.</p>
    <button type="button" className="button primary" onClick={signIn}>Sign in</button></section>;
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

export default function App() {
  const [view, setView] = useState<View>('builder');
  const [step, setStep] = useState<Step>('baseline');
  const [preset, setPreset] = useState<Preset | null>('housing');
  const [plan, setPlan] = useState<Plan>(example.plan);
  const [scenarios, setScenarios] = useState<DisplayScenario[]>(example.scenarios);
  const [active, setActive] = useState(0);
  const [resultScenarios, setResultScenarios] = useState<DisplayScenario[]>(example.scenarios);
  const [results, setResults] = useState<Result[]>(example.results);
  const [sample, setSample] = useState(true);
  const [stale, setStale] = useState(false);
  const [timingMonths, setTimingMonths] = useState('1, 19, 37');
  const [timing, setTiming] = useState<Timing | null>(null);
  const [session, setSession] = useState<Session | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [dialog, setDialog] = useState<DialogState | null>(null);
  const [dialogError, setDialogError] = useState('');
  const [name, setName] = useState('');
  const [replaceSaved, setReplaceSaved] = useState(false);
  const [saved, setSaved] = useState<Saved | null>(null);
  const [page, setPage] = useState<Page | null>(null);
  const [pageNumber, setPageNumber] = useState(1);
  const [pageLoading, setPageLoading] = useState(false);
  const [refresh, setRefresh] = useState(0);
  const [revisions, setRevisions] = useState<Record<number, string>>({});
  const idCounter = useRef(1);

  useEffect(() => {
    let running = true;
    api.session().then(value => { if (running) setSession(value); }).catch(() => undefined);
    return () => { running = false; };
  }, []);

  useEffect(() => {
    if (view !== 'saved' || !session?.authenticated) return;
    let running = true;
    setPageLoading(true);
    setPage(null);
    api.list(pageNumber).then(value => { if (running) setPage(value); })
      .catch(problem => { if (running) setError(problem.message); })
      .finally(() => { if (running) setPageLoading(false); });
    return () => { running = false; };
  }, [view, session?.authenticated, pageNumber, refresh]);

  function navigate(next: View) {
    setView(next); setError(''); setNotice('');
    window.scrollTo({ top: 0 });
  }

  function openDialog(value: DialogState) {
    setDialogError(''); setReplaceSaved(false);
    setName(value.kind === 'save' ? value.name :
      value.kind === 'rename' ? value.row.name : value.kind === 'duplicate' ? value.row.name.slice(0, 143) + ' (copy)' : '');
    setDialog(value);
  }

  function edited() {
    setStale(true); setTiming(null); setNotice(''); setError('');
  }

  function reset(useExample: boolean) {
    setPlan(useExample ? example.plan : blankPlan());
    setScenarios(useExample ? example.scenarios : [{ name: 'Continue renting', inputs: newScenario('continue-renting') }]);
    setResults(useExample ? example.results : []);
    setResultScenarios(useExample ? example.scenarios : []);
    setPreset(useExample ? 'housing' : null);
    setSample(useExample); setStale(false); setTiming(null); setTimingMonths('1, 19, 37');
    setSaved(null); setActive(0); setStep('baseline'); setDialog(null); navigate('builder');
  }

  function applyPreset(next: Preset) {
    if (next === preset) return;
    setPreset(next); setSaved(null); setActive(0); edited();
    if (next === 'housing') {
      setScenarios(example.scenarios);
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
      api.session().then(setSession).catch(() => undefined);
    }
  }

  async function runPlan() {
    if (!session?.authenticated) { openDialog({ kind: 'signIn' }); return; }
    setBusy(true); setError(''); setNotice('');
    const configured = scenarios.map(scenario => configure(plan, scenario.inputs));
    try {
      const next = configured.length === 1 ? [await api.run(session.csrf_token, configured[0])] :
        (await api.compare(session.csrf_token, { ...plan, baseline: configured[0].baseline, scenarios: configured.map(configuration => configuration.scenario) })).scenarios;
      setResults(next); setResultScenarios(scenarios); setSample(false); setStale(false);
      setNotice('Projection updated.');
    } catch (problem) { showProblem(problem); }
    finally { setBusy(false); }
  }

  async function runTiming() {
    if (!session?.authenticated) { openDialog({ kind: 'signIn' }); return; }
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
      setTiming(await api.timing(session.csrf_token, { ...configuration, purchase_months: months }));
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
      const record = await api.saved(row.id, revision);
      if (!record.configuration) throw new Error('This revision has no compatible Simulator configuration.');
      const { scenario, ...common } = record.configuration;
      const editable = [{ name: record.name, inputs: scenario }];
      setPlan(common); setScenarios(editable); setResultScenarios(editable); setResults([]);
      setSaved(record); setSample(false); setStale(false); setPreset(null); setTiming(null);
      setActive(0); setStep('scenarios'); navigate('builder');
      setResults([await api.replay(session.csrf_token, row.id, revision)]);
      setNotice('Opened revision ' + revision + '.');
    } catch (problem) { showProblem(problem); }
    finally { setBusy(false); }
  }

  async function signOut() {
    if (!session?.authenticated) return;
    setBusy(true); setError('');
    try {
      setSession(await api.signOut(session.csrf_token));
      setPage(null); setRevisions({}); setPageNumber(1);
      reset(true);
    } catch (problem) { showProblem(problem); }
    finally { setBusy(false); }
  }

  async function submitDialog(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!dialog) return;
    const data = new FormData(event.currentTarget);
    setBusy(true); setDialogError('');
    try {
      if (dialog.kind === 'signIn') {
        const token = (await api.session()).csrf_token;
        const value = await api.signIn(token, String(data.get('username') ?? ''), String(data.get('password') ?? ''));
        setSession(value); setNotice('Signed in. Your plan is ready to run.');
      } else {
        if (!session?.authenticated) throw new Error('Sign in to manage saved scenarios.');
        const csrf = session.csrf_token;
        if (dialog.kind === 'save') {
          const record = replaceSaved && saved
            ? await api.update(csrf, saved.id, { name: name.trim(), configuration: dialog.configuration })
            : await api.save(csrf, name.trim(), dialog.configuration);
          setSaved(record);
          setNotice(replaceSaved ? 'Saved as revision ' + record.revision + '.' : 'Scenario saved.');
        } else if (dialog.kind === 'rename') {
          await api.update(csrf, dialog.row.id, { name: name.trim() });
          setNotice('Scenario renamed.');
        } else if (dialog.kind === 'duplicate') {
          await api.duplicate(csrf, dialog.row.id, name.trim());
          setNotice('Scenario duplicated.');
        } else if (dialog.kind === 'delete') {
          await api.remove(csrf, dialog.row.id);
          if (saved?.id === dialog.row.id) setSaved(null);
          setPageNumber(1); setNotice('Scenario deleted.');
        }
        setRefresh(value => value + 1);
      }
      setDialog(null);
    } catch (problem) { showProblem(problem, true); }
    finally { setBusy(false); }
  }

  const current = scenarios[active] ?? scenarios[0];
  const canTime = homeStrategies.has(current.inputs.strategy) || current.inputs.events.some(event => event.kind === 'purchase');
  const dialogTitle = dialog ? ({
    signIn: 'Sign in to Northstar', guide: 'How the Simulator works', new: 'Start a new plan',
    save: 'Save scenario', rename: 'Rename scenario', duplicate: 'Duplicate scenario', delete: 'Delete scenario',
  }[dialog.kind]) : '';

  return <div className="northstar">
    <a className="skip-link" href="#main">Skip to simulator</a>
    <aside className="sidebar">
      <div className="brand"><div className="brand-mark" aria-hidden="true">✦</div><div><strong>Northstar</strong><span>Financial planning</span></div></div>
      <nav aria-label="Workspace">
        <span className="nav-caption">Workspace</span>
        <button type="button" aria-current={view === 'builder' ? 'page' : undefined} onClick={() => navigate('builder')}><span aria-hidden="true">◫</span>Simulator</button>
        <button type="button" aria-current={view === 'saved' ? 'page' : undefined} onClick={() => navigate('saved')}><span aria-hidden="true">▤</span>Saved scenarios</button>
      </nav>
      <div className="sidebar-bottom"><button type="button" onClick={() => openDialog({ kind: 'guide' })}><span aria-hidden="true">ⓘ</span>How it works</button></div>
    </aside>
    <div className="main-shell">
      <header className="topbar">
        <div className="breadcrumb"><span>Workspace</span><span aria-hidden="true">/</span><strong>{view === 'builder' ? 'Simulator' : 'Saved scenarios'}</strong></div>
        <div className="account">
          <button type="button" className="button subtle small mobile-help" onClick={() => openDialog({ kind: 'guide' })}>Help</button>
          {session?.authenticated
            ? <><span className="account-state"><i/>Signed in</span><button type="button" className="button secondary small" disabled={busy} onClick={signOut}>Sign out</button></>
            : <button type="button" className="button secondary small" onClick={() => openDialog({ kind: 'signIn' })}>Sign in</button>}
        </div>
      </header>
      <main id="main" className="workspace">
        <div className="page-heading">
          <div><h1>{view === 'builder' ? 'Financial Simulator' : 'Saved scenarios'}</h1>
            <p>{view === 'builder' ? 'Compare financial decisions from the same starting point.' : 'Open and manage your private financial plans.'}</p></div>
          {view === 'builder' && <div className="page-actions">
            <button type="button" className="button secondary" disabled={busy} onClick={() => openDialog({ kind: 'new' })}>+ New plan</button>
            <button type="button" className="button primary" disabled={busy || step === 'timing' && !canTime}
              onClick={step === 'timing' ? runTiming : runPlan}>
              {busy ? 'Working…' : step === 'timing' ? 'Evaluate purchase dates' : scenarios.length > 1 ? 'Run comparison' : 'Run simulation'}
            </button>
          </div>}
        </div>
        <ErrorNotice message={error} />
        {notice && <div className="notice" role="status">{notice}</div>}
        {view === 'saved' ? <SavedScenarios session={session} data={page} page={pageNumber} loading={pageLoading} busy={busy}
          revision={revisions} setRevision={(id, value) => setRevisions({ ...revisions, [id]: value })}
          setPage={value => { setError(''); setPageNumber(value); }} open={openSaved}
          act={(kind, row) => openDialog({ kind, row })}
          signIn={() => openDialog({ kind: 'signIn' })} retry={() => setRefresh(value => value + 1)} /> : <>
          <div className="templates" aria-label="Decision templates">
            {templates.map(([key, title, subtitle, icon]) => <button type="button" key={key} className="template"
              aria-pressed={preset === key} disabled={busy} onClick={() => applyPreset(key)}>
              <span className="template-icon" aria-hidden="true">{icon}</span><span><strong>{title}</strong><small>{subtitle}</small></span>
            </button>)}
          </div>
          <div className="workspace-grid">
            <section className="surface editor-panel" aria-label="Plan builder">
              <div className="panel-heading"><div className="panel-icon">≛</div><div><h2>Plan builder</h2>
                <p className="muted">{saved ? saved.name + ' · Revision ' + saved.revision : sample ? 'Editable example inputs' : 'Private planning inputs'}</p></div></div>
              <div className="step-tabs" aria-label="Plan editor">
                <button type="button" aria-pressed={step === 'baseline'} onClick={() => setStep('baseline')}>Starting point</button>
                <button type="button" aria-pressed={step === 'scenarios'} onClick={() => setStep('scenarios')}>Scenarios</button>
                <button type="button" aria-pressed={step === 'timing'} onClick={() => {
                  const eligible = scenarios.findIndex(item => homeStrategies.has(item.inputs.strategy) || item.inputs.events.some(event => event.kind === 'purchase'));
                  if (!canTime && eligible >= 0) setActive(eligible);
                  setStep('timing');
                }}>Purchase timing</button>
              </div>
              <fieldset className="editor-fields" disabled={busy}>
                {step === 'baseline' && <StartingPoint plan={plan} set={value => { setPlan(value); edited(); }} />}
                {step === 'scenarios' && <div className="form-stack">
                  <div className="scenario-picker" aria-label="Scenarios to edit">
                    {scenarios.map((scenario, index) => <button type="button" className="button small secondary"
                      aria-pressed={active === index} key={scenario.inputs.key} onClick={() => setActive(index)}>{scenario.name || 'Untitled scenario'}</button>)}
                  </div>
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
              </fieldset>
            </section>
            <div className="results-column">
              {step === 'timing' && timing ? <TimingResults data={timing} /> :
                <Results results={results} scenarios={resultScenarios} sample={sample} stale={stale}
                  save={index => {
                    if (busy) return;
                    if (!session?.authenticated) { openDialog({ kind: 'signIn' }); return; }
                    const result = results[index];
                    const displayed = resultScenarios.find(item => item.inputs.key === result.scenario_key);
                    openDialog({ kind: 'save', configuration: result.assumption_snapshot, name: displayed?.name || 'Simulation' });
                  }} />}
              <p className="result-footnote"><span aria-hidden="true">ⓘ</span> Projections are illustrative and depend on your assumptions.</p>
            </div>
          </div>
        </>}
      </main>
    </div>
    {dialog && <Modal title={dialogTitle} close={() => { if (!busy) setDialog(null); }}>
      {dialog.kind === 'guide' ? <div className="dialog-content">
        <p>Enter your household income, expenses, and balances. Add alternatives to compare them on the same starting point.</p>
        <p>Purchase month 1 is immediate. To rent for three years first, schedule the purchase in month 37.</p>
        <p>Review both net worth and liquidity. Purchase feasibility reflects your constraints and doesn’t establish lender approval.</p>
        <button type="button" className="button primary" onClick={() => setDialog(null)}>Back to simulator</button>
      </div> : dialog.kind === 'new' ? <div className="dialog-content">
        <p>Start with your own figures or reopen the illustrative example.</p>
        <div className="modal-actions"><button type="button" className="button secondary" onClick={() => reset(true)}>Use example</button>
          <button type="button" className="button primary" onClick={() => reset(false)}>Start blank</button></div>
      </div> : <form className="dialog-content" onSubmit={submitDialog}>
        <ErrorNotice message={dialogError} />
        {dialog.kind === 'signIn' ? <>
          <p className="muted">Use your existing Northstar account to run and save private projections.</p>
          <Field label="Username"><input name="username" autoComplete="username" required maxLength={150} /></Field>
          <Field label="Password"><input type="password" name="password" autoComplete="current-password" required /></Field>
        </> : dialog.kind === 'delete' ? <p>This permanently deletes “{dialog.row.name}” and its revisions.</p> :
          <Field label="Scenario name"><input value={name} onChange={e => setName(e.target.value)} required maxLength={150} /></Field>}
        {dialog.kind === 'save' && saved && <label className="checkbox">
          <input type="checkbox" checked={replaceSaved} onChange={e => setReplaceSaved(e.target.checked)} /> Append a revision to “{saved.name}”
        </label>}
        <div className="modal-actions">
          <button type="button" className="button secondary" disabled={busy} onClick={() => setDialog(null)}>Cancel</button>
          <button type="submit" className={'button ' + (dialog.kind === 'delete' ? 'danger' : 'primary')} disabled={busy ||
            ['save', 'rename', 'duplicate'].includes(dialog.kind) && !name.trim()}>
            {busy ? 'Working…' : dialog.kind === 'signIn' ? 'Sign in' : dialog.kind === 'delete' ? 'Delete scenario' :
              dialog.kind === 'duplicate' ? 'Duplicate' : 'Save'}
          </button>
        </div>
      </form>}
    </Modal>}
  </div>;
}
