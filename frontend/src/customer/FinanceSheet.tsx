import { useState, type FormEvent } from 'react';
import { useImperativeHandle, useRef, type Ref } from 'react';
import { Field } from '../components/FinancialFields';
import { ErrorNotice } from '../components/Feedback';
import type { Session } from '../simulator/api';
import { formatAmount, type Page, useCustomerMutation, useCustomerQuery } from './api';

const cadences = [
  ['monthly', 'Monthly'], ['weekly', 'Weekly'], ['biweekly', 'Every two weeks'], ['semimonthly', 'Twice a month'],
  ['quarterly', 'Quarterly'], ['annual', 'Yearly'], ['one_off', 'One time'],
] as const;
const accountKinds = [
  ['cash', 'Checking or cash'], ['savings', 'Savings'], ['cd', 'Certificate of deposit'], ['brokerage', 'Investments'],
  ['retirement', 'Retirement'], ['loan', 'Loan'], ['credit', 'Credit card'], ['mortgage', 'Mortgage'],
  ['property', 'Property value'], ['other', 'Other'],
] as const;
const categories = [
  ['other', 'Other'], ['housing_rent', 'Rent'], ['housing_mortgage', 'Mortgage'], ['debt_payment', 'Debt payment'],
  ['utilities', 'Utilities'], ['food', 'Food'], ['transportation', 'Transportation'], ['healthcare', 'Health care'],
] as const;
const balanceSources = [
  ['user_entered', 'Entered by me'], ['statement', 'Statement'], ['documented_estimate', 'Documented estimate'],
] as const;
const interestConventions = [['nominal_monthly', 'Monthly accrual'], ['other_documented', 'Other documented']] as const;
const debtKinds = new Set(['loan', 'credit', 'mortgage']);

type Snapshot = { amount: string; balance_on: string; valuation_basis: string };
type Terms = { apr_percent: string; required_payment: string; interest_convention: string; terms_as_of: string;
  remaining_term_months: number | null; is_variable_rate: boolean };
type SheetRow = { id: number; currency: string; name?: string; account_kind?: string; institution_label?: string;
  opened_on?: string; closed_on?: string; latest_balance?: Snapshot; recorded_terms?: Terms;
  label?: string; amount?: string; cadence?: string; day_of_month?: number; start_on?: string; end_on?: string;
  category_code?: string; essential?: boolean; income_basis?: string; is_active?: boolean };
type SheetResource = 'income' | 'expenses' | 'accounts';
type DraftRow = Omit<SheetRow, 'id' | 'currency'>;
type FinancePage = Omit<Page, 'results'> & { results: SheetRow[] };
const financeTitles = { income: 'Income', expenses: 'Expenses', accounts: 'Accounts & balances' };

export function FinanceReview({ resource, session }: { resource: SheetResource; session: Session }) {
  const records = useCustomerQuery<FinancePage>(session, resource, 1);
  return <section className="setup-review-group">
    <h3>{financeTitles[resource]}</h3>
    <ErrorNotice message={records.error?.message ?? ''}/>
    {records.isPending && <p role="status">Loading records…</p>}
    {records.data?.count === 0 && <p className="muted">No records added.</p>}
    {!!records.data?.results.length && <dl className="setup-review-list">
      {records.data.results.map(row => <div key={row.id}>
        <dt>{row.label ?? row.name}<small>{resource === 'accounts'
          ? accountKinds.find(([key]) => key === row.account_kind)?.[1]
          : cadences.find(([key]) => key === row.cadence)?.[1]}</small></dt>
        <dd>{formatAmount(resource === 'accounts' ? row.latest_balance?.amount : row.amount, row.currency)}</dd>
      </div>)}
    </dl>}
    {records.data?.next && <p className="muted">Showing {records.data.results.length} of {records.data.count}. Open the step to see all records.</p>}
  </section>;
}

function onboardingExamples(today: string): Record<SheetResource, DraftRow[]> {
  return {
    income: [{ label: 'Take-home pay', amount: '4500', day_of_month: 1 }],
    expenses: [
      { label: 'Apartment rent', amount: '1650', category_code: 'housing_rent', day_of_month: 1 },
      { label: 'Groceries', amount: '400', category_code: 'food' },
      { label: 'Utilities and internet', amount: '160', category_code: 'utilities', day_of_month: 15 },
      { label: 'Gas and car insurance', amount: '230', category_code: 'transportation' },
      { label: 'Eating out', amount: '120', category_code: 'other', essential: false },
    ],
    accounts: [
      { name: 'Everyday checking', account_kind: 'cash',
        latest_balance: { amount: '1800', balance_on: today, valuation_basis: 'user_entered' } },
      { name: 'Emergency savings', account_kind: 'savings',
        latest_balance: { amount: '6200', balance_on: today, valuation_basis: 'user_entered' } },
    ],
  };
}

type Option = readonly [string, string];
function Choices({ label, name, value, options, onChange }: {
  label: string; name: string; value: string; options: readonly Option[]; onChange?: (value: string) => void;
}) {
  return <Field label={label}><select name={name} value={onChange ? value : undefined} defaultValue={onChange ? undefined : value}
    onChange={onChange ? event => onChange(event.currentTarget.value) : undefined}>
    {!options.some(([key]) => key === value) && <option value={value}>{value.replace(/_/g, ' ')}</option>}
    {options.map(([key, title]) => <option key={key} value={key}>{title}</option>)}
  </select></Field>;
}

function dateInZone(timezone: string) {
  const parts = new Intl.DateTimeFormat('en-US', { timeZone: timezone, year: 'numeric', month: '2-digit', day: '2-digit' })
    .formatToParts(new Date());
  return ['year', 'month', 'day'].map(part => parts.find(item => item.type === part)?.value).join('-');
}

function CashFlowFields({ resource, row, today }: { resource: 'income' | 'expenses'; row?: DraftRow; today: string }) {
  const [cadence, setCadence] = useState(String(row?.cadence ?? 'monthly'));
  const expense = resource === 'expenses';
  return <>
    <div className="finance-row-fields">
      <Field label="Name"><input name="label" defaultValue={row?.label} required maxLength={150}
        placeholder={expense ? 'e.g. Rent' : 'e.g. Paycheck'}/></Field>
      <Field label="Amount"><input name="amount" defaultValue={row?.amount} required inputMode="decimal" placeholder="0.00"/></Field>
      <Choices label="Frequency" name="cadence" value={cadence} options={cadences} onChange={setCadence}/>
      {cadence === 'monthly' && <Field label="Day of month"><input name="day_of_month" type="number" min={1} max={31}
        defaultValue={row?.day_of_month} placeholder="1–31"/></Field>}
      {cadence === 'one_off' && <Field label="Date"><input name="start_on" type="date" defaultValue={String(row?.start_on ?? today)} required/></Field>}
      {expense && <Choices label="Category" name="category_code" value={String(row?.category_code ?? 'other')} options={categories}/>}
    </div>
    <details className="finance-details"><summary>More details</summary>
      <div className="finance-row-fields">
        {cadence !== 'one_off' && <Field label="Effective from"><input name="start_on" type="date" defaultValue={String(row?.start_on ?? today)} required/></Field>}
        <Field label="Effective through"><input name="end_on" type="date" defaultValue={String(row?.end_on ?? '')}/></Field>
        {!expense && <Choices label="Income basis" name="income_basis" value={String(row?.income_basis ?? 'net')}
          options={[[ 'net', 'Take-home' ], [ 'gross', 'Before tax' ]]}/>}
        <label className="checkbox"><input name={expense ? 'essential' : 'is_active'} type="checkbox"
          defaultChecked={Boolean(expense ? row?.essential ?? true : row?.is_active ?? true)}/>{expense ? 'Essential expense' : 'Active income'}</label>
      </div>
    </details>
  </>;
}

function AccountFields({ row, today, editing }: { row?: DraftRow; today: string; editing: boolean }) {
  const [kind, setKind] = useState(String(row?.account_kind ?? 'cash'));
  const balance = row?.latest_balance;
  const terms = row?.recorded_terms;
  const debt = debtKinds.has(kind);
  return <>
    <div className="finance-row-fields">
      <Field label="Account name"><input name="name" required maxLength={150} defaultValue={String(row?.name ?? '')} placeholder="e.g. Emergency savings"/></Field>
      {editing ? <p className="finance-account-type">{accountKinds.find(([key]) => key === kind)?.[1] ?? kind}</p> :
        <Choices label="Account type" name="account_kind" value={kind} options={accountKinds} onChange={setKind}/>}
      <Field label={debt ? 'Amount owed' : 'Balance'}><input name="balance" defaultValue={balance?.amount} inputMode="decimal" placeholder="0.00"/></Field>
      <Field label="Balance date"><input name="balance_on" type="date" defaultValue={balance?.balance_on ?? today}/></Field>
      {debt && <>
        <Field label="APR (%)"><input name="apr_percent" inputMode="decimal" defaultValue={terms?.apr_percent}/></Field>
        <Field label="Monthly payment"><input name="required_payment" inputMode="decimal" defaultValue={terms?.required_payment}/></Field>
      </>}
    </div>
    <details className="finance-details"><summary>More details</summary>
      <div className="finance-row-fields">
        <Field label="Institution"><input name="institution_label" maxLength={150} defaultValue={String(row?.institution_label ?? '')}/></Field>
        <Field label="Opened on"><input name="opened_on" type="date" defaultValue={String(row?.opened_on ?? '')}/></Field>
        <Field label="Closed on"><input name="closed_on" type="date" defaultValue={String(row?.closed_on ?? '')}/></Field>
        <Choices label="Balance source" name="valuation_basis" value={balance?.valuation_basis ?? 'user_entered'} options={balanceSources}/>
        {debt && <>
          <Choices label="Interest convention" name="interest_convention" value={terms?.interest_convention ?? 'nominal_monthly'}
            options={interestConventions}/>
          <Field label="Terms date"><input name="terms_as_of" type="date" defaultValue={terms?.terms_as_of ?? today}/></Field>
          <Field label="Remaining months"><input name="remaining_term_months" type="number" min={1} defaultValue={terms?.remaining_term_months ?? ''}/></Field>
          <label className="checkbox"><input name="is_variable_rate" type="checkbox" defaultChecked={terms?.is_variable_rate}/>Variable rate</label>
        </>}
      </div>
    </details>
  </>;
}

function serializeRow(form: HTMLFormElement, resource: SheetResource, row?: SheetRow) {
  const data = new FormData(form);
  const value = (field: string) => String(data.get(field) ?? '').trim();
  if (resource !== 'accounts') {
    const day = value('day_of_month');
    return {
      ...(!row && { currency: 'USD' }), label: value('label'), amount: value('amount'), cadence: value('cadence'),
      day_of_month: day ? Number(day) : null, start_on: value('start_on'), end_on: value('end_on') || null,
      ...(resource === 'income' ? { income_basis: value('income_basis'), is_active: data.has('is_active') } :
        { category_code: value('category_code'), essential: data.has('essential') }),
    };
  }
  const balance = value('balance');
  const balanceEntry = { amount: balance, balance_on: value('balance_on'), valuation_basis: value('valuation_basis') };
  const terms = {
    apr_percent: value('apr_percent'), required_payment: value('required_payment'), interest_convention: value('interest_convention'),
    terms_as_of: value('terms_as_of'), remaining_term_months: value('remaining_term_months') || null, is_variable_rate: data.has('is_variable_rate'),
  };
  const previous = row?.recorded_terms;
  const termsChanged = !previous || terms.apr_percent !== previous.apr_percent || terms.required_payment !== previous.required_payment ||
    terms.interest_convention !== previous.interest_convention || terms.terms_as_of !== previous.terms_as_of ||
    terms.remaining_term_months !== (previous.remaining_term_months == null ? null : String(previous.remaining_term_months)) ||
    terms.is_variable_rate !== previous.is_variable_rate;
  return {
    ...(!row && { account_kind: value('account_kind'), currency: 'USD' }), name: value('name'),
    institution_label: value('institution_label') || null, opened_on: value('opened_on') || null, closed_on: value('closed_on') || null,
    ...(balance && (balance !== row?.latest_balance?.amount || balanceEntry.balance_on !== row.latest_balance.balance_on ||
      balanceEntry.valuation_basis !== row.latest_balance.valuation_basis) && { balance_entry: balanceEntry }),
    ...(termsChanged && (terms.apr_percent || terms.required_payment || previous) && { debt_terms: terms }),
  };
}

function EditableRow({ resource, row, example, draftId, today, session, addDraft, trackAllFields, discard, done }: {
  resource: SheetResource; row?: SheetRow; example?: DraftRow; today: string; session: Session;
  draftId?: number;
  addDraft?: () => void; trackAllFields?: boolean; discard?: () => void; done: (message: string) => void;
}) {
  const write = useCustomerMutation(session);
  const [confirmDelete, setConfirmDelete] = useState<'row' | 'terms' | null>(null);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = serializeRow(event.currentTarget, resource, row);
    await change(row?.id ? 'PATCH' : 'POST', data);
  }
  async function change(method: string, data?: unknown, deleteTerms = false) {
    try {
      const path = row?.id ? (deleteTerms ? 'liabilities' : resource) + '/' + row.id : resource;
      await write.mutateAsync({ path, method, data });
      done(deleteTerms ? 'Loan terms removed.' : method === 'DELETE' ? 'Row deleted.' : 'Row saved.');
    } catch {
      // Keep edited fields available so the person can fix the error and retry.
    }
  }
  const fields = row ?? example;
  const formLabel = row ? 'Edit ' + (row.label ?? row.name) : example ? 'Example ' + (example.label ?? example.name) : 'New row';
  return <form className="finance-row" data-onboarding-example={example?.label ?? example?.name}
    data-onboarding-draft={draftId}
    aria-label={formLabel} onSubmit={event => void submit(event)}
    onChange={event => {
      if (trackAllFields || ((event.target instanceof HTMLInputElement) && ['label', 'name', 'amount', 'balance'].includes(event.target.name) && event.target.value.trim())) addDraft?.();
    }}>
    <fieldset disabled={write.isPending}>
      {resource === 'accounts' ? <AccountFields row={fields} today={today} editing={!!row}/> :
        <CashFlowFields resource={resource} row={fields} today={today}/>}
      <ErrorNotice message={write.error?.message ?? ''}/>
      {confirmDelete ? <div className="public-actions">
        <button type="button" className="button danger small" onClick={() => void change('DELETE', undefined, confirmDelete === 'terms')}>
          {confirmDelete === 'terms' ? 'Confirm removal of loan terms' : 'Confirm delete'}
        </button>
        <button type="button" className="button secondary small" onClick={() => setConfirmDelete(null)}>Cancel</button>
      </div> : <div className="public-actions">
        <button className="button secondary small">{write.isPending ? 'Saving…' : 'Save row'}</button>
        {discard && <button type="button" className="button subtle small" onClick={discard}>Discard example</button>}
        {row && <>
          <button type="button" className="button subtle small" onClick={() => done('')}>Cancel</button>
          {row.recorded_terms && <button type="button" className="button subtle small" onClick={() => setConfirmDelete('terms')}>Remove loan terms</button>}
          <button type="button" className="button subtle small danger-text" onClick={() => setConfirmDelete('row')}>Delete row</button>
        </>}
      </div>}
    </fieldset>
  </form>;
}

export function FinanceSheet({ resource, session, timezone, showExamples, saveExamples, childrenForAccount }: {
  resource: SheetResource; session: Session; timezone: string; showExamples?: boolean;
  saveExamples?: Ref<() => Promise<boolean>>;
  childrenForAccount?: (id: number, currency: string) => React.ReactNode;
}) {
  const [page, setPage] = useState(1);
  const records = useCustomerQuery<FinancePage>(session, resource, page);
  const write = useCustomerMutation(session);
  const sheet = useRef<HTMLElement>(null);
  const [savingExamples, setSavingExamples] = useState(false);
  const [drafts, setDrafts] = useState([1]);
  const [examples, setExamples] = useState<DraftRow[] | null>(null);
  const [editing, setEditing] = useState<number | null>(null);
  const [status, setStatus] = useState('');
  const [history, setHistory] = useState<number | null>(null);
  const today = dateInZone(timezone);
  const title = financeTitles[resource];
  useImperativeHandle(saveExamples, () => async () => {
    const forms = Array.from(sheet.current?.querySelectorAll<HTMLFormElement>(
      'form[data-onboarding-example], form[data-onboarding-draft]',
    ) ?? []).filter(form => form.hasAttribute('data-onboarding-example') || ['label', 'name', 'amount', 'balance'].some(field => {
      const input = form.elements.namedItem(field);
      return input instanceof HTMLInputElement && input.value.trim();
    }));
    if (forms.some(form => form.querySelector('fieldset:disabled'))) {
      setStatus('Wait for the current row to finish saving, then try again.');
      return false;
    }
    if (forms.some(form => !form.reportValidity())) return false;
    const rows = forms.map(form => ({
      onboardingExample: form.dataset.onboardingExample,
      onboardingDraft: form.dataset.onboardingDraft,
      data: serializeRow(form, resource),
    }));
    setSavingExamples(true);
    try {
      for (const { onboardingExample, onboardingDraft, data } of rows) {
        await write.mutateAsync({ path: resource, method: 'POST', data });
        if (onboardingExample) {
          setExamples(current => current?.filter(item => (item.label ?? item.name) !== onboardingExample) ?? []);
        } else {
          const id = Number(onboardingDraft);
          setDrafts(current => current.length === 1 ? [id + 1] : current.filter(item => item !== id));
        }
      }
      return true;
    } catch {
      return false;
    } finally {
      setSavingExamples(false);
    }
  });
  return <section className="surface workspace-panel finance-sheet" ref={sheet}>
    <h2>{title}</h2>
    <p className="muted">{resource === 'accounts' ? 'Track cash, savings, investments and debts together.' :
      'Enter the amount you receive or pay each time.'} {showExamples
      ? 'Continue saves new rows. Use Save row when editing a saved entry.' : 'Choose Save row to keep your changes.'}</p>
    <ErrorNotice message={records.error?.message ?? ''}/>
    <ErrorNotice message={write.error?.message ?? ''}/>
    {records.isPending && <p role="status">Loading {title.toLowerCase()}…</p>}
    {showExamples && <p>
      <button type="button" className="button secondary small" aria-disabled={examples !== null}
        onClick={() => { if (examples === null) setExamples(onboardingExamples(today)[resource]); }}>
        Try an example
      </button>
    </p>}
    {!!examples?.length && <p role="status">Edit or discard these examples. Continue saves the rows you keep.</p>}
    <fieldset className="finance-rows" disabled={savingExamples}>
      {records.data?.results.map(row => <div key={row.id}>
          {editing === row.id ? <EditableRow resource={resource} row={row} today={today} session={session} done={message => {
            setEditing(null); setStatus(message);
            if (message === 'Row deleted.' && records.data?.results.length === 1 && page > 1) setPage(page - 1);
          }}/> : <div className="finance-summary">
            <strong>{row.label ?? row.name}</strong>
            <span>{resource === 'accounts' ? formatAmount(row.latest_balance?.amount, row.currency) : formatAmount(row.amount, row.currency)}</span>
            <span>{resource === 'accounts' ? accountKinds.find(([key]) => key === row.account_kind)?.[1] ?? row.account_kind :
              (cadences.find(([key]) => key === row.cadence)?.[1] ?? row.cadence) + (row.day_of_month ? ' · Day ' + row.day_of_month : '')}</span>
            <div className="public-actions">
              <button type="button" className="button subtle small" onClick={() => { setEditing(row.id ?? null); setStatus(''); }}>Edit<span className="sr-only"> {row.label ?? row.name}</span></button>
              {resource === 'accounts' && !!row.id && childrenForAccount && <button type="button" className="button subtle small"
                aria-expanded={history === row.id} onClick={() => setHistory(history === row.id ? null : row.id ?? null)}>
                Balance history<span className="sr-only"> for {row.name}</span></button>}
            </div>
          </div>}
          {!!row.id && history === row.id && childrenForAccount?.(row.id, row.currency)}
        </div>)}
      {records.data && (records.data.previous || records.data.next) && <div className="public-actions">
        <button type="button" className="button secondary small" disabled={!records.data.previous} onClick={() => { setPage(page - 1); setEditing(null); }}>Previous</button>
        <span>Page {page}</span>
        <button type="button" className="button secondary small" disabled={!records.data.next} onClick={() => { setPage(page + 1); setEditing(null); }}>Next</button>
      </div>}
      {drafts.slice(0, examples?.length ? -1 : drafts.length).map(id => <EditableRow resource={resource} key={id}
        today={today} session={session} trackAllFields={showExamples} draftId={showExamples ? id : undefined}
        addDraft={() => setDrafts(current => current[current.length - 1] === id ? [...current, id + 1] : current)}
        done={message => { setStatus(message); setDrafts(current => current.length === 1 ? [id + 1] : current.filter(item => item !== id)); }}/>)}
      {examples?.map(example => <EditableRow resource={resource} key={example.label ?? example.name} example={example}
        today={today} session={session} discard={() => setExamples(current => current?.filter(item => item !== example) ?? [])}
        done={message => { setStatus(message); setExamples(current => current?.filter(item => item !== example) ?? []); }}/>)}
    </fieldset>
    <p className="muted" role="status">{status}</p>
  </section>;
}
