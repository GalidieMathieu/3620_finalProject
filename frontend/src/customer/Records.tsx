import { useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { Field } from '../components/FinancialFields';
import { ErrorNotice } from '../components/Feedback';
import type { Session } from '../simulator/api';
import { formatAmount, type Entry, type Page, useCustomerMutation, useCustomerQuery } from './api';
import { FinanceSheet } from './FinanceSheet';

type FieldSpec = { name: string; label: string; type?: 'decimal' | 'date'; optional?: boolean; options?: string[]; initial?: string };
type Resource = { title: string; singular: string; fields: FieldSpec[]; currency?: boolean; amount?: string };
export const goalKinds = ['emergency', 'home_downpayment', 'retirement', 'saving', 'debt', 'comparison', 'other_documented'];
const schemas: Record<'balances' | 'properties' | 'goals', Resource> = {
  balances: { title: 'Balance history', singular: 'balance', amount: 'amount', fields: [
    { name: 'amount', label: 'Amount', type: 'decimal' },
    { name: 'balance_on', label: 'Balance date', type: 'date' },
    { name: 'valuation_basis', label: 'Source', options: ['user_entered', 'statement', 'documented_estimate'] },
  ] },
  properties: { title: 'Properties', singular: 'property', currency: true, fields: [
    { name: 'label', label: 'Name' },
    { name: 'address_text', label: 'Address', optional: true },
    { name: 'country_code', label: 'Country code', initial: 'US' },
    { name: 'property_type_code', label: 'Property type' },
    { name: 'floor_area_sqft', label: 'Floor area (sq ft)', type: 'decimal', optional: true },
    { name: 'use_context', label: 'Use', options: ['primary_residence', 'rental', 'other'] },
  ] },
  goals: { title: 'Goals', singular: 'goal', amount: 'target_amount', currency: true, fields: [
    { name: 'name', label: 'Name' },
    { name: 'goal_kind', label: 'Goal type', options: goalKinds },
    { name: 'target_amount', label: 'Target amount', type: 'decimal' },
    { name: 'current_amount', label: 'Current progress amount', type: 'decimal', optional: true },
    { name: 'target_on', label: 'Target date', type: 'date', optional: true },
    { name: 'state', label: 'Status', options: ['active', 'paused', 'completed', 'archived'] },
  ] },
};

export function readable(value: string) {
  return value.replace(/_/g, ' ').replace(/^./, character => character.toUpperCase());
}

export function Records({ session, resource, accountId, accountCurrency = 'USD' }: {
  session: Session; resource: keyof typeof schemas; accountId?: number; accountCurrency?: string;
}) {
  const schema = schemas[resource];
  const [page, setPage] = useState(1);
  const records = useCustomerQuery<Page>(session, resource, page, true, accountId);
  const write = useCustomerMutation(session);
  const [editing, setEditing] = useState<Entry | null>(null);
  const [removing, setRemoving] = useState<Entry | null>(null);
  const [error, setError] = useState('');
  const [status, setStatus] = useState('');
  async function run(path: string, method: string, data?: unknown) {
    setError(''); setStatus('');
    try {
      await write.mutateAsync({ path, method, data });
      setEditing(null); setRemoving(null);
      if (method === 'DELETE' && records.data?.results.length === 1 && page > 1) setPage(page - 1);
      setStatus(method === 'DELETE' ? 'Entry deleted.' : 'Entry saved.');
    } catch (problem) {
      setError(problem instanceof Error ? problem.message : 'The entry could not be saved.');
    }
  }
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!editing) return;
    const values = new FormData(event.currentTarget);
    const data: Record<string, string | number | null> = {};
    for (const field of schema.fields) {
      const value = String(values.get(field.name) ?? '');
      data[field.name] = !value && field.optional ? null : value;
    }
    if (!editing.id && schema.currency) data.currency = 'USD';
    if (!editing.id && accountId) data.account = accountId;
    void run(editing.id ? resource + '/' + editing.id : resource, editing.id ? 'PATCH' : 'POST', data);
  }
  const heading = accountId ? <h3>{schema.title}</h3> : <h2>{schema.title}</h2>;
  return <section className={accountId ? 'balance-history workspace-panel' : 'surface workspace-panel'}>
    <div className="page-heading">{heading}
      <button type="button" className="button secondary small" onClick={() => { setEditing({}); setRemoving(null); setError(''); }}>
        {resource === 'balances' ? 'Record a balance' : 'Add ' + schema.singular}</button></div>
    {resource === 'goals' && <p>Update your progress or choose a primary goal.</p>}
    <ErrorNotice message={error || records.error?.message || ''}/>
    {status && <p role="status">{status}</p>}
    {editing && <form className="stack-form" onSubmit={submit} key={editing.id ?? 'new'}>
      <h3>{(editing.id ? 'Edit ' : 'New ') + schema.singular}</h3>
      {schema.fields.map(field => {
        const value = String(editing[field.name] ?? field.initial ?? '');
        if (field.options) return <Field label={field.label} key={field.name}>
          <select name={field.name} defaultValue={value || field.options[0]}>
            {value && !field.options.includes(value) && <option value={value}>{readable(value)}</option>}
            {field.options.map(option => <option key={option} value={option}>{readable(option)}</option>)}
          </select></Field>;
        return <Field label={field.label} key={field.name}><input name={field.name} defaultValue={value}
          type={field.type === 'date' ? 'date' : 'text'} inputMode={field.type === 'decimal' ? 'decimal' : undefined}
          required={!field.optional}/></Field>;
      })}
      <div className="public-actions"><button className="button primary" disabled={write.isPending}>Save {schema.singular}</button>
        <button type="button" className="button secondary" onClick={() => setEditing(null)}>Cancel</button></div>
    </form>}
    {removing && <div><p>Delete {removing.name ?? removing.label ?? removing.balance_on ?? 'this entry'}?</p>
      <button className="button danger" disabled={write.isPending} onClick={() => void run(resource + '/' + removing.id, 'DELETE')}>Confirm delete</button>{' '}
      <button className="button secondary" onClick={() => setRemoving(null)}>Cancel</button></div>}
    {records.isPending && <p role="status">Loading…</p>}
    {records.data?.count === 0 && <p className="muted">No {resource} recorded yet.</p>}
    <ul className="record-grid">
      {records.data?.results.map(row => <li key={row.id}>
        <h3>{row.name ?? row.label ?? row.balance_on}</h3>
        {schema.amount && <p>{formatAmount(row[schema.amount], String(row.currency ?? accountCurrency))}
          {row.valuation_basis && ' · ' + readable(String(row.valuation_basis))}</p>}
        {resource === 'goals' && <p>{readable(String(row.state))}{row.priority === 32767 ? ' · Primary' : ''} · Progress {formatAmount(row.current_amount)}
          {row.target_on ? ' · Target ' + row.target_on : ''}</p>}
        <div className="public-actions">
          <button className="button secondary small" onClick={() => { setEditing(row); setRemoving(null); }}>Edit</button>
          <button className="button subtle small danger-text" onClick={() => { setRemoving(row); setEditing(null); }}>Delete</button>
          {resource === 'goals' && row.state === 'active' && <>
            {row.priority !== 32767 && <button className="button subtle small" disabled={write.isPending}
              onClick={() => void run('goals/' + row.id + '/primary', 'POST')}>Make primary</button>}
            <Link to="/app/simulator" className="button subtle small">Open Simulator</Link>
          </>}
        </div>
      </li>)}
    </ul>
    {records.data && (records.data.previous || records.data.next) && <div className="public-actions">
      <button className="button secondary small" disabled={!records.data.previous} onClick={() => setPage(page - 1)}>Previous</button>
      <span>Page {page}</span>
      <button className="button secondary small" disabled={!records.data.next} onClick={() => setPage(page + 1)}>Next</button>
    </div>}
  </section>;
}

export function FinancialRecords({ session, resource, timezone, showExamples, saveExamples }: {
  session: Session; resource: 'income' | 'expenses' | 'accounts'; timezone: string; showExamples?: boolean;
  saveExamples?: React.Ref<() => Promise<boolean>>;
}) {
  return <FinanceSheet resource={resource} session={session} timezone={timezone} showExamples={showExamples} saveExamples={saveExamples}
    childrenForAccount={(id, currency) =>
    <Records key={id} session={session} resource="balances" accountId={id} accountCurrency={currency}/>}/>;
}

export function Finances({ session, timezone }: { session: Session; timezone: string }) {
  const resources = [['income', 'Income'], ['expenses', 'Expenses'], ['accounts', 'Accounts & balances'], ['properties', 'Properties']] as const;
  const [tab, setTab] = useState<typeof resources[number][0]>('income');
  return <><div className="page-heading"><div><h1>My finances</h1><p>Manage what comes in, what goes out, and what you own or owe.</p></div></div>
    <nav className="finance-nav" aria-label="Financial records">{resources.map(([resource, title]) =>
      <button key={resource} type="button" className="button secondary small" aria-pressed={tab === resource}
        onClick={() => setTab(resource)}>{title}</button>)}</nav>
    {tab === 'properties' ? <Records key="properties" session={session} resource={tab}/> :
      <FinancialRecords key={tab} session={session} resource={tab} timezone={timezone}/>}</>;
}
