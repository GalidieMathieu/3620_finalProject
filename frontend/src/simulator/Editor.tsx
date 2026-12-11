import { Field, TextField, SelectField, NumericField, AmountField, RateField } from '../components/FinancialFields';
import type { ReactNode } from 'react';
import {
  homeStrategies, referenceLabels, strategyLabels,
  type Allocation, type Baseline, type Bucket, type Constraints, type EventKind, type Growth, type Home,
  type Pay, type Plan, type PlannedEvent, type ReferenceKind, type Scenario, type Strategy, type TransferBucket,
} from './model';

const frequencies = [
  ['weekly', 'Weekly'], ['biweekly', 'Every two weeks'], ['semimonthly', 'Twice a month'],
  ['monthly', 'Monthly'], ['quarterly', 'Quarterly'], ['annual', 'Yearly'],
] as const;
const growthLabels: Record<keyof Growth, string> = {
  savings: 'Savings interest', investment: 'Investment return', inflation: 'Inflation',
  rent: 'Rent growth', home_value: 'Home appreciation',
};
const bucketLabels: Record<Bucket, string> = {
  cash: 'Keep in cash', emergency: 'Emergency savings', down_payment: 'Down-payment savings',
  investment: 'Investments', goal: 'Savings goal', debt: 'Extra debt principal', mortgage: 'Extra mortgage principal',
};
const eventLabels: Record<EventKind, string> = {
  income: 'Change take-home income', gross_income: 'Change gross income', essential: 'Change essential expenses',
  discretionary: 'Change discretionary expenses', rent: 'Change monthly rent', allocate: 'Replace allocations',
  purchase: 'Purchase a home', sell: 'Sell owned home', transfer: 'Transfer existing funds', extra_debt: 'Extra debt payment',
};

function WholeField({ label, value, onChange, min = 1, max = 600 }: {
  label: string; value: number | undefined; onChange: (value: number | undefined) => void; min?: number; max?: number;
}) {
  return <NumericField label={label} value={value ?? ''} min={min} max={max} onChange={v => onChange(v === '' ? undefined : Number(v))} />;
}

function Disclosure({ title, children }: { title: string; children: ReactNode }) {
  return <details className="disclosure"><summary>{title}<span aria-hidden="true">⌄</span></summary>
    <div className="disclosure-body">{children}</div>
  </details>;
}

function replace<T>(items: T[], index: number, value: T) {
  return items.map((item, i) => i === index ? value : item);
}

function uniqueKey(prefix: string, keys: string[]) {
  let index = 1;
  while (keys.includes(prefix + '-' + index)) index++;
  return prefix + '-' + index;
}

function IncomeList({ label, values, set }: { label: string; values: Pay[]; set: (values: Pay[]) => void }) {
  return <div className="form-list">
    {values.map((pay, index) => <div key={index} className="line-item">
      <AmountField label={label + (values.length > 1 ? ' ' + (index + 1) : '')} value={pay.amount} onChange={amount => set(replace(values, index, { ...pay, amount }))} />
      <SelectField label="Pay frequency" value={pay.frequency} options={frequencies} onChange={frequency => set(replace(values, index, { ...pay, frequency }))} />
      <button type="button" className="icon-button" aria-label={'Remove ' + label.toLowerCase() + ' ' + (index + 1)}
        onClick={() => set(values.filter((_, i) => i !== index))}>×</button>
    </div>)}
    <button type="button" className="button subtle small" disabled={values.length >= 20}
      onClick={() => set([...values, { amount: '0', frequency: 'monthly' }])}>+ Add {label.toLowerCase()}</button>
  </div>;
}

export function StartingPoint({ plan, set, projectionSettings = true }: {
  plan: Plan; set: (value: Plan) => void; projectionSettings?: boolean;
}) {
  const baseline = plan.baseline;
  const edit = (changes: Partial<Baseline>) => set({ ...plan, baseline: { ...baseline, ...changes } });
  const mainPay = baseline.income[0];
  const horizons = [12, 36, 60, 120, 240, 360];
  return <div className="form-stack">
    <div className="field-grid">
      <AmountField label="Take-home pay" value={mainPay?.amount} onChange={amount => edit({ income: [{ amount, frequency: mainPay?.frequency ?? 'monthly' }, ...baseline.income.slice(1)] })} />
      <SelectField label="Pay frequency" value={mainPay?.frequency ?? 'monthly'} options={frequencies}
        onChange={frequency => edit({ income: [{ amount: mainPay?.amount ?? '0', frequency }, ...baseline.income.slice(1)] })} />
      <AmountField label="Monthly rent" value={baseline.rent} onChange={rent => edit({ rent })} />
      <AmountField label="Available cash" value={baseline.cash} onChange={cash => edit({ cash })} />
      <AmountField label="Monthly essentials" value={baseline.essential_expenses} onChange={essential_expenses => edit({ essential_expenses })} />
      <AmountField label="Other monthly expenses" value={baseline.discretionary_expenses} onChange={discretionary_expenses => edit({ discretionary_expenses })} />
    </div>
    <p className="field-note">Enter rent and debt payments separately from other expenses.</p>
    {projectionSettings && <Disclosure title={'Dates and duration · ' + plan.horizon_months + ' months'}>
    <fieldset className="horizon"><legend>Planning horizon</legend>
      <div className="horizon-options">{horizons.map(months =>
        <button type="button" key={months} aria-pressed={months === plan.horizon_months}
          onClick={() => set({ ...plan, horizon_months: months })}>{months / 12} yr</button>
      )}</div>
      <div className="field-grid">
        <Field label="Starting month"><input type="month" value={plan.start_period.slice(0, 7)}
          onChange={e => set({ ...plan, start_period: e.target.value ? e.target.value + '-01' : '' })} /></Field>
        <WholeField label="Horizon in months" value={plan.horizon_months || undefined}
          onChange={horizon_months => set({ ...plan, horizon_months: horizon_months ?? 0 })} />
      </div>
    </fieldset>
    </Disclosure>}
    <Disclosure title="More financial details">
    <Disclosure title="Savings & investments">
      <div className="field-grid">
        <AmountField label="Emergency savings" value={baseline.emergency} onChange={emergency => edit({ emergency })} />
        <AmountField label="Down-payment savings" value={baseline.down_payment} onChange={down_payment => edit({ down_payment })} />
        <AmountField label="Accessible investments" value={baseline.investments} onChange={investments => edit({ investments })} />
        <AmountField label="Restricted investments" value={baseline.restricted_investments} onChange={restricted_investments => edit({ restricted_investments })} />
      </div>
      <p className="field-note">List each balance once.</p>
    </Disclosure>
    <Disclosure title="Additional & gross income">
      <IncomeList label="Additional take-home pay" values={baseline.income.slice(1)}
        set={income => edit({ income: [mainPay ?? { amount: '0', frequency: 'monthly' }, ...income] })} />
      <IncomeList label="Gross pay" values={baseline.gross_income ?? []} set={gross_income => edit({ gross_income })} />
      <p className="field-note">Gross pay is used for debt-to-income checks.</p>
    </Disclosure>
    <Disclosure title="Debts & savings goals">
      {baseline.debts.map((debt, index) => <div className="nested-card" key={index}>
        <div className="nested-header"><strong>Debt {index + 1}</strong><button className="button subtle small" type="button"
          onClick={() => edit({ debts: baseline.debts.filter((_, i) => i !== index) })}>Remove debt</button></div>
        <div className="field-grid">
          <TextField label="Debt key" value={debt.key} onChange={key => edit({ debts: replace(baseline.debts, index, { ...debt, key }) })} />
          <AmountField label="Balance" value={debt.balance} onChange={balance => edit({ debts: replace(baseline.debts, index, { ...debt, balance }) })} />
          <RateField label="APR" value={debt.apr} onChange={apr => edit({ debts: replace(baseline.debts, index, { ...debt, apr }) })} />
          <AmountField label="Monthly payment" value={debt.monthly_payment} onChange={monthly_payment => edit({ debts: replace(baseline.debts, index, { ...debt, monthly_payment }) })} />
        </div>
      </div>)}
      <button type="button" className="button subtle small" disabled={baseline.debts.length >= 30}
        onClick={() => edit({ debts: [...baseline.debts, { key: uniqueKey('debt', baseline.debts.map(x => x.key)), balance: '0', apr: '0', monthly_payment: '0' }] })}>+ Add debt</button>
      {baseline.goals.map((goal, index) => <div className="nested-card" key={index}>
        <div className="nested-header"><strong>Goal {index + 1}</strong><button type="button" className="button subtle small"
          onClick={() => edit({ goals: baseline.goals.filter((_, i) => i !== index) })}>Remove goal</button></div>
        <div className="field-grid">
          <TextField label="Goal key" value={goal.key} onChange={key => edit({ goals: replace(baseline.goals, index, { ...goal, key }) })} />
          <AmountField label="Target" value={goal.target} onChange={target => edit({ goals: replace(baseline.goals, index, { ...goal, target }) })} />
          <AmountField label="Starting balance" value={goal.balance} onChange={balance => edit({ goals: replace(baseline.goals, index, { ...goal, balance }) })} />
        </div>
      </div>)}
      <button type="button" className="button subtle small" disabled={baseline.goals.length >= 20}
        onClick={() => edit({ goals: [...baseline.goals, { key: uniqueKey('goal', baseline.goals.map(x => x.key)), target: '1000', balance: '0' }] })}>+ Add savings goal</button>
    </Disclosure>
    </Disclosure>
    {projectionSettings && <Disclosure title="Annual growth assumptions">
      <div className="field-grid">{(Object.keys(growthLabels) as (keyof Growth)[]).map(key =>
        <RateField key={key} label={growthLabels[key]} min={key === 'inflation' ? -20 : -99} value={plan.growth[key]}
          onChange={value => set({ ...plan, growth: { ...plan.growth, [key]: value } })} />)}</div>
    </Disclosure>}
  </div>;
}

export function AllocationList({ values, set, baseline }: {
  values: Allocation[]; set: (values: Allocation[]) => void; baseline: Baseline;
}) {
  return <div className="form-list">
    {values.map((rule, index) => {
      const edit = (value: Allocation) => set(replace(values, index, value));
      const keys = rule.bucket === 'goal' ? baseline.goals : baseline.debts;
      return <div className="nested-card" key={index}>
        <div className="nested-header"><strong>Allocation {index + 1}</strong>
          <button type="button" className="button subtle small" onClick={() => set(values.filter((_, i) => i !== index))}>Remove</button></div>
        <div className="field-grid">
          <SelectField label="Send surplus to" value={rule.bucket} options={Object.entries(bucketLabels)}
            onChange={value => edit({ ...rule, bucket: value as Bucket, key: value === 'goal' ? baseline.goals[0]?.key : value === 'debt' ? baseline.debts[0]?.key : undefined })} />
          <SelectField label="Allocation type" value={rule.amount !== undefined ? 'amount' : 'fraction'}
            options={ [['amount', 'Fixed monthly amount'], ['fraction', 'Share of surplus']] }
            onChange={kind => edit({ ...rule, amount: kind === 'amount' ? '0' : undefined, fraction: kind === 'fraction' ? '1' : undefined })} />
          {rule.amount !== undefined
            ? <AmountField label="Monthly amount" value={rule.amount} onChange={amount => edit({ ...rule, amount })} />
            : <RateField label="Share of surplus" value={rule.fraction} onChange={fraction => edit({ ...rule, fraction })} />}
          <AmountField label="Cap" optional value={rule.cap} onChange={cap => edit({ ...rule, cap: cap || undefined })} />
          {['goal', 'debt'].includes(rule.bucket) && <SelectField label="Select account" value={rule.key ?? ''} options={ [['', 'Select an account'], ...keys.map(x => [x.key, x.key] as const)] }
            onChange={key => edit({ ...rule, key: key || undefined })} />}
        </div>
      </div>;
    })}
    <button type="button" className="button subtle small" disabled={values.length >= 30}
      onClick={() => set([...values, { bucket: 'investment', fraction: '1' }])}>+ Add allocation</button>
  </div>;
}

const homeAmounts: [keyof Home, string][] = [
  ['price', 'Home price'], ['down_payment', 'Down payment'], ['closing_costs', 'Closing costs'],
  ['monthly_property_tax', 'Monthly property tax'], ['monthly_insurance', 'Monthly insurance'],
  ['monthly_pmi', 'Monthly PMI'], ['monthly_hoa', 'Monthly HOA'], ['monthly_maintenance', 'Monthly maintenance'],
];

export function HomeLoanFields({ value, set, includePrice = true }: {
  value?: Home; set: (value: Home) => void; includePrice?: boolean;
}) {
  const edit = (changes: Home) => set({ ...value, ...changes });
  const amounts = includePrice ? homeAmounts : homeAmounts.slice(1);
  return <div className="form-stack">
    <div className="field-grid">
      {amounts.slice(0, includePrice ? 3 : 2).map(([key, label]) => <AmountField key={key} label={label}
        value={String(value?.[key] ?? '')} onChange={amount => edit({ [key]: amount || undefined })} />)}
      <RateField label="Mortgage APR" value={value?.apr} onChange={apr => edit({ apr: apr || undefined })} />
      <WholeField label="Term in months" value={value?.term_months} onChange={term_months => edit({ term_months })} />
    </div>
    <div>
      <h4>Monthly ownership costs</h4>
      <p className="field-note">Enter 0 for any cost that does not apply.</p>
    </div>
    <div className="field-grid">
      {homeAmounts.slice(3).map(([key, label]) => <AmountField key={key} label={label} value={String(value?.[key] ?? '')}
        onChange={amount => edit({ [key]: amount || undefined })} />)}
    </div>
    <Disclosure title="Mortgage insurance and selling details">
      <div className="field-grid">
        <RateField label="PMI cancellation LTV" value={value?.pmi_cancellation_ltv} optional
          onChange={pmi_cancellation_ltv => edit({ pmi_cancellation_ltv: pmi_cancellation_ltv || undefined })} />
        <RateField label="Selling cost rate" value={value?.selling_cost_rate} optional
          onChange={selling_cost_rate => edit({ selling_cost_rate: selling_cost_rate || undefined })} />
      </div>
    </Disclosure>
  </div>;
}
const constraintsLabels: [keyof Constraints, string][] = [
  ['emergency_minimum', 'Emergency reserve minimum'], ['minimum_cash', 'Cash minimum'],
  ['minimum_monthly_surplus', 'Monthly surplus minimum'],
];
const transfers: [string, string][] = [['cash', 'Cash'], ['down_payment', 'Down-payment savings'], ['investment', 'Accessible investments']];

function newEvent(kind: EventKind, month = 1, baseline: Baseline): PlannedEvent {
  if (kind === 'allocate') return { month, kind, allocations: [] };
  if (kind === 'transfer') return { month, kind, source: 'investment', destination: 'cash', amount: '0' };
  if (kind === 'extra_debt') return { month, kind, debt_key: baseline.debts[0]?.key, amount: '0' };
  if (kind === 'purchase' || kind === 'sell') return { month, kind };
  return { month, kind, amount: '0' };
}

export function StrategyEditor({ name, setName, value, set, baseline, horizon }: {
  name: string; setName: (name: string) => void; value: Scenario; set: (value: Scenario) => void;
  baseline: Baseline; horizon: number;
}) {
  const edit = (changes: Partial<Scenario>) => set({ ...value, ...changes });
  const canPurchase = homeStrategies.has(value.strategy) || value.events.some(event => event.kind === 'purchase');
  return <div className="form-stack">
    <TextField label="Scenario name" value={name} onChange={setName} />
    <SelectField label="Strategy" value={value.strategy} options={Object.entries(strategyLabels)}
      onChange={strategy => edit({ strategy: strategy as Strategy, purchase_month: strategy === 'scheduled' ? value.purchase_month ?? Math.min(37, Math.max(1, horizon)) : undefined })} />
    {value.strategy === 'scheduled' && <WholeField label="Purchase in month" value={value.purchase_month} max={Math.max(horizon, 1)}
      onChange={purchase_month => edit({ purchase_month })} />}
    {canPurchase && <div className="nested-card">
      <h3>Home & mortgage</h3>
      <HomeLoanFields value={value.home} set={home => edit({ home })} />
    </div>}
    <Disclosure title="Monthly allocations">
      <p className="field-note">Rules use available surplus in order. Unallocated amounts stay in cash.</p>
      <AllocationList values={value.allocations} set={allocations => edit({ allocations })} baseline={baseline} />
    </Disclosure>
    <Disclosure title="Purchase constraints">
      <div className="field-grid">
        {constraintsLabels.map(([key, label]) => <AmountField key={key} label={label} value={value.constraints[key]}
          onChange={amount => edit({ constraints: { ...value.constraints, [key]: amount } })} />)}
        <RateField label="Maximum debt-to-income" optional value={value.constraints.maximum_dti}
          onChange={maximum_dti => edit({ constraints: { ...value.constraints, maximum_dti: maximum_dti || undefined } })} />
      </div>
    </Disclosure>
    <Disclosure title="Scheduled events">
      {value.events.map((event, index) => {
        const update = (item: PlannedEvent) => edit({ events: replace(value.events, index, item) });
        const kinds = Object.entries(eventLabels).filter(([key]) => key !== 'purchase' || !homeStrategies.has(value.strategy) || event.kind === key);
        return <div className="nested-card" key={index}>
          <div className="nested-header"><strong>Event {index + 1}</strong><button className="button subtle small" type="button"
            onClick={() => edit({ events: value.events.filter((_, i) => i !== index) })}>Remove</button></div>
          <div className="field-grid">
            <SelectField label="Event" value={event.kind} options={kinds} onChange={kind => update(newEvent(kind as EventKind, event.month, baseline))} />
            <WholeField label="Effective month" value={event.month || undefined} max={Math.max(1, horizon)}
              onChange={month => update({ ...event, month: month ?? 0 })} />
            {event.amount !== undefined && <AmountField label="Amount" value={event.amount} onChange={amount => update({ ...event, amount })} />}
            {event.kind === 'transfer' && <>
              <SelectField label="From" value={event.source ?? ''} options={transfers} onChange={source => update({ ...event, source: source as TransferBucket })} />
              <SelectField label="To" value={event.destination ?? ''} options={transfers} onChange={destination => update({ ...event, destination: destination as TransferBucket })} />
            </>}
            {event.kind === 'extra_debt' && <SelectField label="Debt" value={event.debt_key ?? ''} options={ [['', 'Select debt'], ...baseline.debts.map(debt => [debt.key, debt.key] as const)] }
              onChange={debt_key => update({ ...event, debt_key })} />}
          </div>
          {event.kind === 'allocate' && <AllocationList baseline={baseline} values={event.allocations ?? []} set={allocations => update({ ...event, allocations })} />}
        </div>;
      })}
      <button type="button" className="button subtle small" disabled={value.events.length >= 100}
        onClick={() => edit({ events: [...value.events, newEvent('income', 1, baseline)] })}>+ Add event</button>
    </Disclosure>
    {!!value.references.length && <Disclosure title="Market references">
      {value.references.map((ref, index) => <div className="reference-row" key={ref.kind + ':' + ref.series_id}>
        <p>{referenceLabels[ref.kind as ReferenceKind] ?? ref.kind} · Series {ref.series_id}</p>
        <button type="button" className="icon-button" aria-label={'Remove reference ' + (index + 1)}
          onClick={() => edit({ references: value.references.filter((_, i) => i !== index) })}>×</button>
      </div>)}
    </Disclosure>}
  </div>;
}
