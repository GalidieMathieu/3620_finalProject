# Component catalog

Available shared components are extracted from actual production consumers.
Examples below use synthetic values. Feature components remain local until a second
real use case justifies extraction. No placeholder component files are maintained.

| Component | Purpose and props | Variants/states | Responsive and accessible behavior |
| --- | --- | --- | --- |
| Field | label:string, children:ReactNode, hint?:string | Wrapper for one labelable input | Native label wraps control; hint visible; grid can shrink |
| TextField | label, value:string, onChange(string), placeholder? | Text input | Native text keyboard/label, full width |
| SelectField | label, value:string, onChange(string), readonly options tuples | Native select | Browser keyboard/selection semantics |
| NumericField | label, value:string or number, onChange(string), unit?: $ or %, min/max/placeholder? | Unit prefix/suffix; blank preserved | Decimal keyboard, hidden decorative unit, native bounds |
| AmountField | label, value:string or undefined, onChange(string), optional? | Currency input, nonnegative, optional blank | Decimal text emitted; no projection math |
| RateField | label, value:string or undefined, onChange(string), optional?, min? | Fraction transport ↔ percentage display, max 100% | Existing display conversion retained; no compounding |
| Modal | title:string, close:()=>void, children:ReactNode | Caller mounts/unmounts; native dialog | Unique title ID, contained focus, Escape, return focus; width capped to viewport |
| ErrorNotice | message:string | Empty hides; nonempty alert | role=alert; wraps long text |

FinancialFields.tsx supplies the first six; Feedback.tsx supplies the last two.
Editor and App consume them directly. The development gallery demonstrates real
controls, a disabled action, error, success, unavailable status and modal behavior.

```tsx
<AmountField label="Emergency savings" value={cash} onChange={setCash} />
<RateField label="Annual savings rate" value={rate} onChange={setRate} optional />
<Modal title="Review scenario" close={close}><p>Review your assumptions.</p></Modal>
<ErrorNotice message={error} />
```

## Existing feature patterns

App.tsx owns application shell/sidebar/header, saved-scenario list and page actions.
Editor.tsx owns starting point, strategy configuration, horizon and disclosures.
Results.tsx owns canvas projection, legend, results summaries, tables, reference
provenance, purchase timing and month details. Existing empty/loading/error states
stay with those features. These are not separately exported generic libraries.

CSS button variants: primary, secondary, subtle, small, danger, danger-text.
mobile-help is an existing responsive visibility modifier, not a new button style.
Icon-button is a separate icon-only pattern requiring aria-label.
Status tag variants: positive and caution. Variant use must stay documented here.

## Future catalog targets

Extract only for an actual feature: ApplicationShell/AppSidebar/AppHeader/PageHeader/
ContentContainer/PageSection; FinancialSummaryCard/FinancialMetric/GoalProgressCard/
EmergencyFundCard/FinancialSafetyPanel/PlanningInsightCard/MarketSnapshotCard;
ScenarioCard/ScenarioCategoryFilter/StrategySelector/ScenarioConfigurationPanel/
SimulationHorizonSelector/AssumptionInput/AssumptionSourceIndicator/PurchaseTimeline/
FinancialEventMarker/ScenarioResultCard/ScenarioComparisonTable; FinancialLineChart/
NetWorthChart/CashFlowChart/DebtChart/HousingCostChart/ChartLegend/ChartEmptyState;
CurrencyInput/PercentageInput/RateInput/FinancialFormField/FormSection/FormError/
HelpTooltip; LoadingSkeleton/EmptyState/ErrorState/UnavailableDataState/
ConfirmationDialog/StatusIndicator.

Reuse the current fields, modal and feature patterns before naming a new equivalent.
Document props, variants, states, responsive behavior, accessibility and a Northstar
example whenever a shared export is introduced.
