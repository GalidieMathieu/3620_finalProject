import { useState } from 'react';
import { AmountField, RateField, SelectField, TextField } from '../components/FinancialFields';
import { ErrorNotice, Modal } from '../components/Feedback';
import { chartPalette } from '../styles/theme';
import './gallery.css';

export default function ComponentGallery() {
  const [amount, setAmount] = useState('18500.25');
  const [rate, setRate] = useState('0.04');
  const [name, setName] = useState('Home purchase');
  const [frequency, setFrequency] = useState('monthly');
  const [open, setOpen] = useState(false);
  return (
    <main className="workspace gallery">
      <header className="page-heading">
        <div>
          <h1>Northstar component gallery</h1>
          <p>Development only · synthetic examples · no financial calculations</p>
        </div>
      </header>
      <section className="surface gallery-section" aria-labelledby="fields-heading">
        <h2 id="fields-heading">Financial inputs</h2>
        <div className="field-grid">
          <TextField label="Scenario name" value={name} onChange={setName} />
          <AmountField label="Emergency savings" value={amount} onChange={setAmount} />
          <RateField label="Annual savings rate" value={rate} onChange={setRate} optional />
          <SelectField
            label="Contribution frequency"
            value={frequency}
            onChange={setFrequency}
            options={[
              ['monthly', 'Monthly'],
              ['annual', 'Yearly'],
            ]}
          />
        </div>
        <p className="field-note">
          Cleared optional fields stay empty. Rates display as percentages.
        </p>
        <output aria-label="Rate transport value">{rate || 'Empty'}</output>
      </section>
      <section className="surface gallery-section" aria-labelledby="feedback-heading">
        <h2 id="feedback-heading">Feedback and actions</h2>
        <ErrorNotice message="Enter a purchase amount before comparing scenarios." />
        <div className="notice" role="status">
          Synthetic scenario saved.
        </div>
        <p className="tag caution">Market reference unavailable</p>
        <div className="page-actions">
          <button type="button" className="button primary" onClick={() => setOpen(true)}>
            Review scenario
          </button>
          <button type="button" className="button secondary">
            Secondary action
          </button>
          <button type="button" className="button subtle small">
            Small action
          </button>
          <button type="button" className="button danger" disabled>
            Delete unavailable
          </button>
        </div>
      </section>
      <section className="surface gallery-section" aria-labelledby="chart-heading">
        <h2 id="chart-heading">Chart series</h2>
        <p>Series always have names; colors alone do not convey meaning.</p>
        <div className="legend">
          {chartPalette.map((color, index) => (
            <span key={color}>
              <i aria-hidden="true" style={{ background: color }} />
              Scenario {index + 1}
            </span>
          ))}
        </div>
      </section>
      {open && (
        <Modal title="Review synthetic scenario" close={() => setOpen(false)}>
          <p>This example does not submit data.</p>
          <button type="button" className="button secondary" onClick={() => setOpen(false)}>
            Return to inputs
          </button>
        </Modal>
      )}
    </main>
  );
}
