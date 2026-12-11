import { useState } from 'react';
import { Link } from 'react-router-dom';
import { SelectField } from '../components/FinancialFields';
import { PublicLayout } from '../customer/Public';
import { classroomExamples } from './classroomData';
import { exampleChoices, type ExampleKind } from './examples';
import { currency, percent } from './model';
import { Results } from './Results';

export default function ClassroomDemo() {
  const [kind, setKind] = useState<ExampleKind>('housing');
  const { plan, scenarios, results } = classroomExamples[kind];
  const buyer = scenarios.find(scenario => scenario.inputs.home)?.inputs.home;
  function surprise() {
    const others = exampleChoices.filter(([key]) => key !== kind);
    setKind(others[Math.floor(Math.random() * others.length)][0]);
  }
  return <PublicLayout><div className="workspace classroom">
    <div className="page-heading"><div><h1>Try a financial plan</h1>
      <p>Compare decisions for a fictional household using sample figures.</p></div></div>
    <section className="surface classroom-picker" aria-label="Choose a classroom example">
      <SelectField label="Example comparison" value={kind} onChange={value => setKind(value as ExampleKind)} options={exampleChoices}/>
      <button type="button" className="button secondary" onClick={surprise}>Try another example</button>
    </section>
    <div className="workspace-grid">
      <section className="surface workspace-panel classroom-inputs">
        <h2>Starting finances</h2>
        <dl className="metric-grid">
          <div><dt>Monthly take-home pay</dt><dd>{currency(plan.baseline.income[0].amount)}</dd></div>
          <div><dt>Monthly rent</dt><dd>{currency(plan.baseline.rent)}</dd></div>
          <div><dt>Available cash</dt><dd>{currency(plan.baseline.cash)}</dd></div>
          <div><dt>Planning horizon</dt><dd>{plan.horizon_months / 12} years</dd></div>
          {buyer && <>
            <div><dt>Home price</dt><dd>{currency(buyer.price)}</dd></div>
            <div><dt>Mortgage APR</dt><dd>{percent(buyer.apr)}</dd></div>
          </>}
          {kind === 'savings' && <>
            <div><dt>Assumed savings interest</dt><dd>{percent(plan.growth.savings)}</dd></div>
            <div><dt>Assumed investment return</dt><dd>{percent(plan.growth.investment)}</dd></div>
          </>}
          {kind === 'goals' && <>
            <div><dt>Loan balance</dt><dd>{currency(plan.baseline.debts[0].balance)}</dd></div>
            <div><dt>Loan APR</dt><dd>{percent(plan.baseline.debts[0].apr)}</dd></div>
          </>}
        </dl>
        <Link className="button secondary" to={'/app/simulator?example=' + kind}>Open the Simulator to edit inputs</Link>
      </section>
      <Results key={kind} results={results} scenarios={scenarios} sample stale={false}/>
    </div>
  </div></PublicLayout>;
}
