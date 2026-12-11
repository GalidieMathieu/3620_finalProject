import { useMutation } from '@tanstack/react-query';
import { ErrorNotice } from '../components/Feedback';
import { api, type AffordabilityInput, type Session } from './api';
import { currency } from './model';

const limits: Record<string, string> = {
  upfront_cash_shortfall: 'Available cash and down payment savings do not cover the down payment and closing costs.',
  cash_below_minimum: 'The purchase leaves less cash than your minimum.',
  emergency_below_minimum: 'Your emergency savings are below your minimum.',
  monthly_surplus_below_minimum: 'Monthly costs leave less money than your required surplus.',
  dti_above_maximum: 'The debt-to-income ratio exceeds your limit.',
  gross_income_required_for_dti: 'Enter gross income to check your debt-to-income limit.',
};

export function BuyingBudget({ input, session, apply, applyLabel = 'Use this price', save, busy }: {
  input: AffordabilityInput; session: Session; apply?: (price: string) => void; applyLabel?: string;
  save: (price: string) => void; busy?: boolean;
}) {
  // A price already entered in the editor must not influence the search.
  const terms = { ...input, home: { ...input.home, price: undefined } };
  const estimate = useMutation({
    gcTime: 0,
    mutationFn: (values: AffordabilityInput) => api.affordability(session.csrf_token, values, session.user?.id),
  });
  const current = JSON.stringify(estimate.variables) === JSON.stringify(terms);
  const result = current ? estimate.data : undefined;
  const price = result?.maximum_price;

  return <section className="form-stack" aria-label="Buying budget">
    <div>
      <h4>Buying budget</h4>
      <p className="field-note">Estimate the highest price that fits your finances, loan terms, and ownership costs.</p>
    </div>
    <div className="scenario-actions">
      <button type="button" className="button primary" disabled={busy || estimate.isPending} onClick={() => estimate.mutate(terms)}>
        {estimate.isPending ? 'Calculating…' : 'Calculate buying budget'}
      </button>
    </div>
    {current && <ErrorNotice message={estimate.error?.message ?? ''}/>}
    {estimate.data && !current && <p className="field-note" role="status">Inputs changed. Recalculate your buying budget.</p>}
    {result && <div className="form-stack" aria-live="polite">
      {price ? <>
        <dl className="details-grid">
          <div><dt>{result.at_limit ? 'Price at the calculator limit' : 'Estimated maximum price'}</dt><dd>{currency(price, true)}</dd></div>
          <div><dt>Monthly ownership cost</dt><dd>{currency(result.purchase.monthly_ownership_cost, true)}</dd></div>
          <div><dt>Cash needed up front</dt><dd>{currency(result.purchase.required_cash, true)}</dd></div>
          <div><dt>Monthly cash left over</dt><dd>{currency(result.purchase.monthly_surplus, true)}</dd></div>
        </dl>
        <p className="field-note">This estimate uses the first month of the plan and assumes the costs you entered stay fixed as price changes. A lender determines actual approval.</p>
        <div className="scenario-actions">
          {apply && <button type="button" className="button secondary" disabled={busy} onClick={() => apply(price)}>{applyLabel}</button>}
          <button type="button" className="button primary" disabled={busy} onClick={() => save(price)}>Save as scenario</button>
        </div>
      </> : <>
        <p>No purchase price fits these inputs.</p>
        <ul className="warning-list">{result.purchase.warnings.map(code => <li key={code}>{limits[code] ?? 'Review your purchase inputs.'}</li>)}</ul>
      </>}
    </div>}
  </section>;
}
