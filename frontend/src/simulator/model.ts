export type Pay = { amount: string; frequency: string };
export type Debt = { key: string; balance: string; apr: string; monthly_payment: string };
export type Goal = { key: string; target: string; balance: string };
export type Baseline = {
  income: Pay[]; gross_income?: Pay[]; cash: string; essential_expenses: string;
  discretionary_expenses: string; rent: string; emergency: string; down_payment: string;
  investments: string; restricted_investments: string; debts: Debt[]; goals: Goal[];
};
export type Growth = Record<'savings' | 'investment' | 'inflation' | 'rent' | 'home_value', string>;
export type Strategy = 'rent' | 'buy' | 'scheduled' | 'when_ready' | 'allocate';
export type Bucket = 'cash' | 'emergency' | 'down_payment' | 'investment' | 'goal' | 'debt' | 'mortgage';
export type Allocation = { bucket: Bucket; key?: string; amount?: string; fraction?: string; cap?: string };
export type TransferBucket = 'cash' | 'down_payment' | 'investment';
export type EventKind = 'income' | 'gross_income' | 'essential' | 'discretionary' | 'rent' | 'allocate' | 'purchase' | 'sell' | 'transfer' | 'extra_debt';
export type PlannedEvent = {
  month: number; kind: EventKind; amount?: string; allocations?: Allocation[];
  source?: TransferBucket; destination?: TransferBucket; debt_key?: string;
};
export type Home = Partial<{
  price: string; down_payment: string; apr: string; term_months: number;
  closing_costs: string; monthly_property_tax: string; monthly_insurance: string;
  monthly_pmi: string; monthly_hoa: string; monthly_maintenance: string;
  pmi_cancellation_ltv: string; selling_cost_rate: string;
}>;
export type Constraints = { emergency_minimum: string; minimum_cash: string; minimum_monthly_surplus: string; maximum_dti?: string };
export type ReferenceKind = 'home_value' | 'rent' | 'mortgage' | 'inflation' | 'regional_income';
export type Selector = { kind: ReferenceKind; series_id: number | string };
export type Scenario = {
  key: string; strategy: Strategy; home?: Home; purchase_month?: number;
  allocations: Allocation[]; events: PlannedEvent[]; constraints: Constraints;
  geography_id?: number | string; references: Selector[];
};
export type Plan = { start_period: string; horizon_months: number; baseline: Baseline; growth: Growth };
export type Configuration = Plan & { scenario: Scenario };
export type DisplayScenario = { name: string; inputs: Scenario };
export function blankPlan(horizon_months = 60): Plan {
  const now = new Date();
  return {
    start_period: now.getFullYear() + '-' + String(now.getMonth() + 1).padStart(2, '0') + '-01',
    horizon_months,
    baseline: { income: [{ amount: '', frequency: 'monthly' }], cash: '', rent: '',
      essential_expenses: '', discretionary_expenses: '', emergency: '0', down_payment: '0',
      investments: '0', restricted_investments: '0', debts: [], goals: [] },
    growth: { savings: '0', investment: '0', inflation: '0', rent: '0', home_value: '0' },
  };
}
export const strategyLabels: Record<Strategy, string> = {
  rent: 'Continue renting', buy: 'Buy now', scheduled: 'Buy in a future month',
  when_ready: 'Buy when feasible', allocate: 'Allocate monthly surplus',
};
export const referenceLabels: Record<ReferenceKind, string> = {
  home_value: 'Home values', rent: 'Market rent', mortgage: 'Mortgage benchmark',
  inflation: 'Consumer price index', regional_income: 'Regional income',
};
export type Balance = {
  net_worth: string; liquid_assets: string; liquid_net_worth: string; cash: string;
  home_equity: string; total_liabilities: string; emergency: string;
  down_payment: string; investments: string; restricted_investments: string;
  mortgage_balance: string; property_value: string; arrears: string;
  goal_balances: Record<string, string>; debt_balances: Record<string, string>;
};
export type Month = Balance & {
  month: number; period: string; housing_tenure: string; housing_paid: string;
  housing_cost: string; housing_transaction_costs: string; housing_economic_cost: string;
  real_net_worth: string; cash_flow: string; shortfall: string; emergency_months: string | null;
  net_income: string; rent: string; essential_expenses?: string; discretionary_expenses?: string;
  debt_to_income?: string | null;
  mortgage_payment?: { paid: string; interest_paid: string; principal: string } | null;
  debt_payments?: Record<string, { paid: string; interest_paid: string; principal: string }>;
};
export type Summary = {
  net_worth: string; liquid_assets: string; ending_debt: string; home_equity: string;
  mortgage_balance: string; ending_emergency: string; months_with_shortfall: number;
  total_housing_paid: string; total_housing_transaction_costs: string; total_housing_economic_cost: string;
  purchase_month: number | null; purchase_sustainable: boolean | null;
};
export type Purchase = {
  month: number; period: string; status: 'feasible' | 'not_feasible' | 'insufficient_information';
  down_payment_funds: string; required_cash: string | null; closing_costs: string | null;
  emergency_remaining: string; cash_remaining: string | null; mortgage_payment: string | null;
  monthly_ownership_cost: string | null; monthly_surplus: string | null; debt_to_income: string | null;
  sustainable_over_horizon?: boolean; warnings: string[]; missing_inputs?: string[];
};
export type MarketReference = Selector & {
  status: 'available' | 'unavailable'; value?: string; unit?: string; definition?: string;
  geography?: { name: string }; geography_role?: string; observation_date?: string;
  available_at?: string; source_name?: string; frequency?: string; release_fingerprint?: string;
};
export type Result = {
  scenario_key: string; engine_version: string; opening: Balance; ending: Balance;
  assumption_snapshot: Configuration; timeline: Month[]; summary: Summary; warnings: string[];
  purchase_attempts: Purchase[]; market_references: MarketReference[];
  goals: Record<string, { target: string; balance: string; completion_month: number | null; completion_period: string | null }>;
};
export type Timing = {
  earliest_feasible_month: number | null; earliest_sustainable_month: number | null;
  candidates: { purchase: Purchase; summary: Summary; warnings: string[] }[];
  market_references: MarketReference[];
};
export type SavedRow = { id: number; name: string; scenario_type: Strategy; revision: number | null; updated_at: string };
export type Saved = { id: number; name: string; configuration: Configuration; revision: number; run_id: number };
export type Page = { count: number; next: string | null; previous: string | null; results: SavedRow[] };

export const emptyConstraints = (): Constraints => ({
  emergency_minimum: '0', minimum_cash: '0', minimum_monthly_surplus: '0',
});
export const newScenario = (key: string, strategy: Strategy = 'rent'): Scenario => ({
  key, strategy, constraints: emptyConstraints(), allocations: [], events: [], references: [],
});
export const homeStrategies = new Set<Strategy>(['buy', 'scheduled', 'when_ready']);
export function configure(plan: Plan, scenario: Scenario): Configuration {
  const { purchase_month, home, ...rest } = scenario;
  const baseline = { ...plan.baseline, gross_income: plan.baseline.gross_income?.length ? plan.baseline.gross_income : undefined };
  return { ...plan, baseline, scenario: {
    ...rest, home: homeStrategies.has(scenario.strategy) || scenario.events.some(e => e.kind === 'purchase') ? home : undefined,
    purchase_month: scenario.strategy === 'scheduled' ? purchase_month : undefined,
  }};
}

const dollars = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 });
const cents = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', minimumFractionDigits: 2 });
export const currency = (value?: string | number | null, precise = false) =>
  value == null ? '—' : (precise ? cents : dollars).format(value as number);
export const percent = (value?: string | null) =>
  value == null ? '—' : new Intl.NumberFormat('en-US', { style: 'percent', maximumFractionDigits: 1 }).format(Number(value));
export const periodLabel = (date: string, short = false) =>
  new Intl.DateTimeFormat('en-US', { month: 'short', year: short ? '2-digit' : 'numeric', timeZone: 'UTC' })
    .format(new Date(date.length === 7 ? date + '-01' : date.slice(0, 10)));
export const humanize = (value: string) => value.replace(/_/g, ' ').replace(/^./, c => c.toUpperCase());
export const slug = (label: string, index: number) =>
  (label.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 32) || 'scenario') + '-' + index;
