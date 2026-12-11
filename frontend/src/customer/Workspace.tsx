import { useEffect, useId, useRef, useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Field } from '../components/FinancialFields';
import { ErrorNotice } from '../components/Feedback';
import { api, request, type Session } from '../simulator/api';
import { formatAmount, type Dashboard as DashboardData, type Profile, useCustomerMutation, useCustomerQuery } from './api';
import { FinancialRecords, goalKinds, readable } from './Records';
import { FinanceReview } from './FinanceSheet';
import { commitSession, sessionKey, useAccountAction, useSessionAction } from './session';

export function Dashboard({ session, profile, hasHousing }: { session: Session; profile: Profile; hasHousing: boolean }) {
  const dashboard = useCustomerQuery<DashboardData>(session, 'dashboard');
  const saved = useQuery({
    queryKey: ['saved-scenarios', session.user?.id, 1],
    queryFn: ({ signal }) => api.list(1, signal, session.user?.id),
  });
  const values = dashboard.data;
  return <>
    <div className="page-heading"><div><h1>{profile.preferred_name ? `Welcome, ${profile.preferred_name}` : 'Dashboard'}</h1>
      <p>Your financial overview</p></div><div className="page-actions">
        <Link className="button secondary" to="/example">Try an example</Link>
        <Link className="button primary" to="/app/simulator">Open Simulator</Link>
      </div></div>
    <ErrorNotice message={dashboard.error?.message ?? ''}/>
    {dashboard.isPending && <p role="status">Loading dashboard…</p>}
    {values && <section className="surface workspace-panel"><h2>Household snapshot</h2>
      <p className="muted">As of {values.as_of}. Cash flow uses active, recurring take-home income and recorded expenses in USD. Enter required debt payments as expenses to include them here.</p>
      {values.unvalued_accounts > 0 && <p>{values.unvalued_accounts} open account(s) need a usable balance. Valuation totals are partial.</p>}
      <dl className="metric-grid">
        {([
          ['Net worth', values.net_worth], ['Assets', values.assets], ['Debt', values.liabilities],
          ['Monthly income', values.monthly_income], ['Monthly expenses', values.monthly_expenses],
          ['Monthly cash flow', values.monthly_cash_flow], ['Liquid savings', values.liquid_savings], ['Investments', values.investments],
        ] as const).map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{formatAmount(value)}</dd></div>)}
        <div><dt>Recorded essential-expense coverage</dt><dd>{values.emergency_months == null ? 'Not enough data' :
          new Intl.NumberFormat('en-US', { maximumFractionDigits: 1 }).format(values.emergency_months as unknown as number) + ' months'}</dd></div>
      </dl>
      {values.monthly_income == null && values.net_worth == null && <Link to="/app/finances">Add financial records</Link>}
    </section>}
    <section className="surface workspace-panel"><h2>Active goals</h2>
      {values && (values.goals.length ? <ul>{values.goals.map(goal => <li key={goal.id}>{goal.name} · {formatAmount(goal.current_amount)} of {formatAmount(goal.target_amount)}</li>)}</ul> : <p>No active goals yet.</p>)}
      <Link to="/app/goals">Manage goals</Link>
    </section>
    <section className="surface workspace-panel"><h2>Saved scenarios</h2>
      {saved.error && <ErrorNotice message={saved.error.message}/>}
      {saved.isPending && <p role="status">Loading saved scenarios…</p>}
      {saved.data?.count === 0 && <p>No saved scenarios yet.</p>}
      {!!saved.data?.count && <p>{saved.data.count} saved {saved.data.count === 1 ? 'scenario' : 'scenarios'}</p>}
      <Link to="/app/saved">Open saved scenarios</Link>
    </section>
    {hasHousing && <section className="surface workspace-panel"><h2>Utah housing</h2><Link to="/app/housing">Explore published housing data</Link></section>}
  </>;
}

const utahCities = ['American Fork', 'Bountiful', 'Clearfield', 'Draper', 'Farmington', 'Layton', 'Lehi', 'Midvale',
  'Murray', 'Ogden', 'Orem', 'Provo', 'Salt Lake City', 'Sandy', 'South Jordan', 'Taylorsville', 'West Jordan', 'West Valley City'];

function LocationField({ location }: { location: string }) {
  const cityList = useId();
  return <div>
    <Field label="Preferred city" hint="Choose a northern Utah city or enter your city and state.">
      <input name="preferred_location" list={cityList} defaultValue={location} maxLength={150} placeholder="Salt Lake City, UT"/>
    </Field>
    <datalist id={cityList}>{utahCities.map(city => <option key={city} value={city + ', UT'}/>)}</datalist>
  </div>;
}

export function ProfilePage({ session, profile }: { session: Session; profile: Profile }) {
  const write = useCustomerMutation(session);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const values = Object.fromEntries(form);
    if (values.primary_goal_code === '') Object.assign(values, { primary_goal_code: null });
    write.mutate({ path: 'profile', method: 'PATCH', data: values });
  }
  return <><div className="page-heading"><div><h1>Profile & settings</h1><p>Manage your personal details and planning preferences.</p></div></div>
    <section className="surface workspace-panel profile-panel">
    <ErrorNotice message={write.error?.message ?? ''}/>
    {write.isSuccess && <p role="status">Changes saved.</p>}
    <form className="stack-form" onSubmit={submit}>
      <div className="profile-grid">
        <fieldset className="stack-form"><legend>Personal details</legend>
          <p><strong>{profile.username}</strong>{profile.email && <><br/>{profile.email}</>}</p>
          <Field label="Display name"><input name="preferred_name" defaultValue={profile.preferred_name ?? ''} maxLength={150}/></Field>
          <LocationField location={profile.preferred_location}/>
          <Field label="Time zone (IANA)"><input name="timezone" defaultValue={profile.timezone} required maxLength={100}/></Field>
        </fieldset>
        <fieldset className="stack-form"><legend>Planning preferences</legend>
        <Field label="Default simulation horizon in months"><input name="default_horizon_months" type="number"
          min={1} max={600} defaultValue={profile.default_horizon_months} required/></Field>
        <Field label="Planning focus"><select name="primary_goal_code" defaultValue={profile.primary_goal_code ?? ''}>
          <option value="">Choose a focus</option>
          {goalKinds.map(value => <option key={value} value={value}>{readable(value)}</option>)}</select></Field>
        <p className="muted">Currency {profile.base_currency}</p>
        </fieldset>
      </div>
      <div className="public-actions"><button className="button primary" disabled={write.isPending}>Save changes</button>
        <Link to="/app/security">Account security</Link></div>
    </form>
  </section></>;
}

const steps = ['Planning focus', 'Preferred city', 'Income', 'Expenses', 'Accounts & balances', 'Review'];
const entries = { 2: 'income', 3: 'expenses', 4: 'accounts' } as const;
const stepDescriptions = [
  'Choose what you want to plan for.',
  'Set your preferred city.',
  'Add your take-home income.',
  'Add rent and regular expenses.',
  'Record savings, accounts, and balances.',
  'Review your saved information before finishing setup.',
];

export function Onboarding({ session, profile }: { session: Session; profile: Profile }) {
  const write = useCustomerMutation(session);
  const formRef = useRef<HTMLFormElement>(null);
  const saveExamples = useRef<(() => Promise<boolean>) | null>(null);
  const [exampleStep, setExampleStep] = useState<number | null>(null);
  const step = profile.onboarding_step === 6 ? 5 : Math.min(4, Math.max(0, profile.onboarding_step));
  const [furthestStep, setFurthestStep] = useState(step);
  const [moving, setMoving] = useState(false);
  const pending = moving || write.isPending;
  const resource = entries[step as keyof typeof entries];
  if (profile.onboarding_state === 'complete') return <><h1>Onboarding complete</h1><Link to="/app">Go to dashboard</Link></>;
  async function move(next: number, save = false, complete = false) {
    if (pending) return;
    setMoving(true);
    try {
      if (save && saveExamples.current && !(await saveExamples.current())) return;
      const form = formRef.current;
      if (save && step < 2 && form) {
        const values = new FormData(form);
        const data = step === 0 ? { primary_goal_code: values.get('primary_goal_code') || null } :
          { preferred_location: values.get('preferred_location') };
        await write.mutateAsync({ path: 'profile', method: 'PATCH', data });
      }
      await write.mutateAsync({ path: 'onboarding', method: 'PUT', data: { step: next === 5 ? 6 : next, complete } });
      setFurthestStep(previous => Math.max(previous, step, next));
      setExampleStep(null);
    } catch {
      // The mutation provides the error shown below.
    } finally {
      setMoving(false);
    }
  }
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void move(Math.min(step + 1, 5), true, step === 5);
  }
  function applyExample() {
    const name = step === 0 ? 'primary_goal_code' : 'preferred_location';
    const field = formRef.current?.elements.namedItem(name);
    if (field instanceof HTMLInputElement || field instanceof HTMLSelectElement) {
      field.value = step === 0 ? 'home_downpayment' : 'Lehi, UT';
      setExampleStep(step);
      field.focus();
    }
  }
  return <>
    <div className="page-heading"><div><h1>Set up your workspace</h1>
      <p>Step {step + 1} of {steps.length} · {steps[step]}</p></div></div>
    <nav className="setup-progress" aria-label="Workspace setup progress">
      {steps.map((label, index) => <button type="button" key={label}
        className={'setup-progress-step' + (index === step ? ' current' : '') + (index < step ? ' completed' : '')}
        aria-current={index === step ? 'step' : undefined}
        disabled={pending || index === step || index > Math.max(step, furthestStep)}
        onClick={() => void move(index, index > step)}>
        <span className="setup-progress-number">{index + 1}</span>
        <span className="setup-progress-label">{label}</span>
      </button>)}
    </nav>
    <p className="setup-step-description">{stepDescriptions[step]}</p>
    {resource && <FinancialRecords key={resource} resource={resource} session={session} timezone={profile.timezone}
      showExamples saveExamples={saveExamples}/>}
    <section className={resource ? 'setup-footer' : 'surface workspace-panel'}>
      {!resource && <h2>{step + 1}. {steps[step]}</h2>}
      <ErrorNotice message={write.error?.message ?? ''}/>
      {step === 5 && <div className="setup-review">
        <section className="setup-review-group">
          <h3>Planning details</h3>
          <dl className="setup-review-list">
            <div><dt>Planning focus</dt><dd>{profile.primary_goal_code ? readable(profile.primary_goal_code) : 'Not set'}</dd></div>
            <div><dt>Preferred city</dt><dd>{profile.preferred_location || 'Not set'}</dd></div>
          </dl>
        </section>
        {Object.values(entries).map(item => <FinanceReview key={item} resource={item} session={session}/>)}
      </div>}
      <form className="stack-form" onSubmit={submit} key={step} ref={formRef}>
        {step === 0 && <Field label="What are you planning for?"><select name="primary_goal_code" defaultValue={profile.primary_goal_code ?? ''}>
          <option value="">Choose later</option>
          {goalKinds.map(value => <option key={value} value={value}>{readable(value)}</option>)}</select></Field>}
        {step === 1 && <LocationField location={profile.preferred_location}/>}
        {exampleStep === step && <p role="status">Example filled in. You can edit it before saving.</p>}
        <div className="public-actions setup-actions">
          {step > 0 && <button type="button" className="button subtle" disabled={pending} onClick={() => void move(step - 1)}>Back</button>}
          <button className="button primary" disabled={pending}>{pending ? 'Saving…' : step === 5 ? 'Finish setup' : resource ? 'Continue' : 'Save and continue'}</button>
          {step < 2 && <button type="button" className="button secondary" disabled={pending} onClick={applyExample}>
            Try an example
          </button>}
        </div>
      </form>
    </section>
  </>;
}

export function SecurityPage({ session }: { session: Session }) {
  const client = useQueryClient();
  const exportRequest = useRef<AbortController | null>(null);
  const change = useAccountAction('password/change', session.user?.id);
  const signOut = useSessionAction();
  const download = useMutation({
    gcTime: 0,
    mutationFn: ({ data, signal }: { data: Record<string, string>; signal: AbortSignal }) =>
      request('/api/customer/export/', 'POST', session.csrf_token, data, signal, session.user?.id, 'blob'),
  });
  const erase = useMutation({
    gcTime: 0,
    mutationFn: (data: Record<string, string>) =>
      request<Session>('/api/customer/delete/', 'POST', session.csrf_token, data, undefined, session.user?.id),
  });
  const pending = change.isPending || signOut.isPending || download.isPending || erase.isPending;
  const [error, setError] = useState('');
  const [status, setStatus] = useState('');
  useEffect(() => () => exportRequest.current?.abort(), []);
  async function submit(event: FormEvent<HTMLFormElement>, action: 'password' | 'export' | 'delete') {
    event.preventDefault();
    const form = event.currentTarget;
    const data = Object.fromEntries(new FormData(form)) as Record<string, string>;
    setError(''); setStatus('');
    try {
      if (action === 'password') {
        await change.mutateAsync(data);
        await signOut.mutateAsync({ kind: 'logout', owner: session.user?.id });
      } else if (action === 'export') {
        const controller = new AbortController();
        exportRequest.current = controller;
        const result = await download.mutateAsync({ data, signal: controller.signal });
        if (controller.signal.aborted || client.getQueryData<Session>(sessionKey)?.user?.id !== session.user?.id) return;
        const href = URL.createObjectURL(result);
        const link = document.createElement('a');
        link.href = href; link.download = 'northstar-data.json'; link.click();
        setTimeout(() => URL.revokeObjectURL(href), 1000);
        setStatus('Data export downloaded.');
      } else {
        const result = await erase.mutateAsync(data);
        if (client.getQueryData<Session>(sessionKey)?.user?.id === session.user?.id) {
          await commitSession(client, result);
          window.location.replace('/');
        }
      }
      form.reset();
    } catch (problem) {
      setError(problem instanceof Error ? problem.message : 'The request could not be completed.');
    } finally {
      exportRequest.current = null;
      change.reset(); download.reset(); erase.reset();
    }
  }
  return <><h1>Account security</h1><ErrorNotice message={error}/>{status && <p role="status">{status}</p>}
    <section className="surface workspace-panel"><h2>Change password</h2><p>You’ll sign in again after changing your password.</p>
      <form className="stack-form" onSubmit={event => void submit(event, 'password')}>
        <Field label="Current password"><input name="old_password" type="password" autoComplete="current-password" required/></Field>
        <Field label="New password"><input name="new_password1" type="password" autoComplete="new-password" required/></Field>
        <Field label="Confirm new password"><input name="new_password2" type="password" autoComplete="new-password" required/></Field>
        <button className="button primary" disabled={pending}>Change password</button>
      </form></section>
    <section className="surface workspace-panel"><h2>Export your data</h2>
      <form className="stack-form" onSubmit={event => void submit(event, 'export')}>
        <Field label="Current password"><input name="password" type="password" autoComplete="current-password" required/></Field>
        <button className="button secondary" disabled={pending}>Download data</button>
      </form></section>
    <section className="surface workspace-panel"><h2>Delete your account</h2>
      <p>This permanently deletes your workspace and saved scenarios.</p>
      <form className="stack-form" onSubmit={event => void submit(event, 'delete')}>
        <Field label="Current password"><input name="password" type="password" autoComplete="current-password" required/></Field>
        <label className="checkbox"><input type="checkbox" required/> I understand this action is permanent.</label>
        <button className="button danger" disabled={pending}>Delete account</button>
      </form></section>
  </>;
}
