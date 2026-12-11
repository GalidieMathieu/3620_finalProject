import { useState, type FormEvent } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { ErrorNotice, Modal } from '../components/Feedback';
import { AmountField, TextField } from '../components/FinancialFields';
import { api, type Session } from '../simulator/api';
import { BuyingBudget } from '../simulator/BuyingBudget';
import { classroomExamples } from '../simulator/classroomData';
import { HomeLoanFields, StartingPoint } from '../simulator/Editor';
import { blankPlan, configure, emptyConstraints, newScenario, type Configuration, type Home } from '../simulator/model';
import { Results } from '../simulator/Results';
import { useCustomerQuery } from './api';

const renter = { name: 'Keep renting', inputs: newScenario('housing-rent') };
const buy = newScenario('housing-buy', 'buy');

export function HousingPlanner({ session, defaultHorizon }: { session: Session; defaultHorizon: number }) {
  const client = useQueryClient();
  const owner = session.user?.id;
  const [plan, setPlan] = useState(() => blankPlan(defaultHorizon));
  const [home, setHome] = useState<Home>({ term_months: 360 });
  const [constraints, setConstraints] = useState(emptyConstraints);
  const [example, setExample] = useState(false);
  const [notice, setNotice] = useState('');
  const [saveDraft, setSaveDraft] = useState<{ configuration: Configuration; comparison: boolean } | null>(null);
  const [name, setName] = useState('');
  const household = useCustomerQuery<{ baseline: Configuration['baseline']; notes: string[]; start_period: string }>(
    session, 'simulation-baseline', undefined, false,
  );
  const compare = useMutation({
    gcTime: 0,
    mutationFn: (configuration: Configuration) => {
      const { scenario, ...common } = configuration;
      return api.compare(session.csrf_token, { ...common, scenarios: [renter.inputs, scenario] }, owner);
    },
  });
  const save = useMutation({
    gcTime: 0,
    mutationFn: ({ configuration, comparison, label }: { configuration: Configuration; comparison: boolean; label: string }) => {
      if (!comparison) return api.save(session.csrf_token, label, configuration, owner);
      const { scenario, ...common } = configuration;
      return api.saveComparison(session.csrf_token, { ...common, name: label,
        labels: [renter.name, 'Buy now'], scenarios: [renter.inputs, scenario] }, owner);
    },
    onSuccess: async () => {
      setSaveDraft(null);
      setNotice('Saved to Saved scenarios.');
      await client.invalidateQueries({ queryKey: ['saved-scenarios', owner] });
    },
  });
  const busy = household.isFetching || compare.isPending || save.isPending;
  const buyer = (price: string) => configure(plan, { ...buy, home: { ...home, price }, constraints });
  const { price: enteredPrice, ...terms } = home;
  const comparedPrice = compare.variables?.scenario.home?.price;
  const comparisonCurrent = !!comparedPrice && enteredPrice === comparedPrice &&
    JSON.stringify(compare.variables) === JSON.stringify(buyer(comparedPrice));
  function loadExample() {
    const sample = classroomExamples.housing;
    setPlan(sample.plan);
    setHome(sample.scenarios[1].inputs.home ?? {});
    setConstraints(emptyConstraints());
    setExample(true);
    setNotice('');
  }
  async function loadFinances() {
    const result = await household.refetch();
    if (!result.data || result.error) return;
    const { baseline, start_period, notes } = result.data;
    setPlan(current => ({ ...current, baseline, start_period }));
    setNotice(notes.length ? notes.join(' ') : 'Loaded your saved finances.');
  }
  function openSave(configuration: Configuration, comparison = false) {
    save.reset();
    setName(comparison ? 'Rent vs. buy' : 'Home buying budget');
    setSaveDraft({ configuration, comparison });
    setNotice('');
  }
  function comparePrice(price: string) {
    setHome(current => ({ ...current, price }));
    setNotice('');
    compare.mutate(buyer(price));
  }
  function submitSave(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (saveDraft && name.trim()) save.mutate({ ...saveDraft, label: name.trim() });
  }

  return <section className="surface workspace-panel housing-planner" aria-labelledby="housing-plan">
    <div className="page-heading">
      <div><h2 id="housing-plan">What can I afford?</h2><p>Estimate a purchase price from your budget and loan terms.</p></div>
      <div className="page-actions">
        <button type="button" className="button secondary" disabled={busy} onClick={() => void loadFinances()}>Use my finances</button>
        <button type="button" className="button subtle" disabled={busy} onClick={loadExample}>Try an example</button>
      </div>
    </div>
    {example && <p className="field-note">The example uses fictional figures. Replace any sample numbers that don’t match your situation.</p>}
    <ErrorNotice message={household.error?.message ?? compare.error?.message ?? ''}/>
    {notice && <p role="status">{notice} {notice === 'Saved to Saved scenarios.' && <Link to="/app/saved">View saved scenarios</Link>}</p>}
    <fieldset className="housing-planner-fields" disabled={busy}>
      <section className="form-stack" aria-labelledby="housing-finances">
        <h3 id="housing-finances">Your finances</h3>
        <StartingPoint plan={plan} set={setPlan} projectionSettings={false}/>
      </section>
      <section className="form-stack" aria-labelledby="housing-loan">
        <h3 id="housing-loan">Loan and ownership costs</h3>
        <HomeLoanFields value={home} set={setHome} includePrice={false}/>
        <details className="disclosure">
          <summary>Cash and savings limits</summary>
          <div className="disclosure-body field-grid">
            <AmountField label="Minimum cash after closing" value={constraints.minimum_cash}
              onChange={minimum_cash => setConstraints(current => ({ ...current, minimum_cash }))}/>
            <AmountField label="Minimum monthly cash left over" value={constraints.minimum_monthly_surplus}
              onChange={minimum_monthly_surplus => setConstraints(current => ({ ...current, minimum_monthly_surplus }))}/>
            <AmountField label="Minimum emergency savings" value={constraints.emergency_minimum}
              onChange={emergency_minimum => setConstraints(current => ({ ...current, emergency_minimum }))}/>
          </div>
        </details>
      </section>
    </fieldset>
    <div className="housing-planner-result">
      <BuyingBudget session={session} busy={busy}
        input={{ baseline: buyer(enteredPrice ?? '').baseline, home: terms, constraints }}
        apply={comparePrice} applyLabel="Compare with renting" save={price => openSave(buyer(price))}/>
    </div>
    <details className="disclosure housing-price-comparison">
      <summary>Compare at a specific home price</summary>
      <div className="disclosure-body">
        <AmountField label="Home price" value={enteredPrice}
          onChange={price => setHome(current => ({ ...current, price }))}/>
        <button type="button" className="button secondary" disabled={busy || !enteredPrice}
          onClick={() => { if (enteredPrice) comparePrice(enteredPrice); }}>Run rent vs. buy comparison</button>
      </div>
    </details>
    {compare.data && compare.variables && <div className="housing-comparison-results">
      {comparisonCurrent && <button type="button" className="button secondary"
        onClick={() => { if (compare.variables) openSave(compare.variables, true); }}>Save comparison</button>}
      <Results results={compare.data.scenarios} scenarios={[renter, { name: 'Buy now', inputs: compare.variables.scenario }]}
        sample={false} stale={!comparisonCurrent}/>
    </div>}
    {saveDraft && <Modal title={saveDraft.comparison ? 'Save comparison' : 'Save scenario'} close={() => { if (!save.isPending) setSaveDraft(null); }}>
      <form className="dialog-content" onSubmit={submitSave}>
        <ErrorNotice message={save.error?.message ?? ''}/>
        <TextField label="Scenario name" value={name} onChange={setName}/>
        <div className="modal-actions">
          <button type="button" className="button secondary" disabled={save.isPending} onClick={() => setSaveDraft(null)}>Cancel</button>
          <button type="submit" className="button primary" disabled={save.isPending || !name.trim()}>{save.isPending ? 'Saving…' : 'Save'}</button>
        </div>
      </form>
    </Modal>}
  </section>;
}
