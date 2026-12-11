import type { ReactNode } from 'react';

export function Field({
  label,
  children,
  hint,
}: {
  label: string;
  children: ReactNode;
  hint?: string;
}) {
  return (
    <label className="field">
      <span>{label}</span>
      {children}
      {hint && <small>{hint}</small>}
    </label>
  );
}

export function TextField({
  label,
  value,
  onChange,
  placeholder,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
}) {
  return (
    <Field label={label}>
      <input
        type="text"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
      />
    </Field>
  );
}

export function SelectField({
  label,
  value,
  onChange,
  options,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  options: readonly (readonly [string, string])[];
}) {
  return (
    <Field label={label}>
      <select value={value} onChange={(e) => onChange(e.target.value)}>
        {options.map(([key, text]) => (
          <option key={key} value={key}>
            {text}
          </option>
        ))}
      </select>
    </Field>
  );
}

export function NumericField({
  label,
  value,
  onChange,
  unit,
  min,
  max,
  placeholder,
}: {
  label: string;
  value: string | number;
  onChange: (value: string) => void;
  unit?: '$' | '%';
  min?: number;
  max?: number;
  placeholder?: string;
}) {
  return (
    <Field label={label}>
      <span
        className={unit ? 'number-wrap ' + (unit === '$' ? 'prefix' : 'suffix') : 'number-wrap'}
      >
        {unit && <span aria-hidden="true">{unit}</span>}
        <input
          type="number"
          inputMode="decimal"
          step={unit ? 'any' : '1'}
          min={min}
          max={max}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={placeholder}
        />
      </span>
    </Field>
  );
}

export function AmountField({
  label,
  value,
  onChange,
  optional,
}: {
  label: string;
  value: string | undefined;
  onChange: (value: string) => void;
  optional?: boolean;
}) {
  return (
    <NumericField
      label={label}
      value={value ?? ''}
      onChange={onChange}
      unit="$"
      min={0}
      placeholder={optional ? 'Optional' : '0.00'}
    />
  );
}

export function RateField({
  label,
  value,
  onChange,
  optional,
  min = 0,
}: {
  label: string;
  value: string | undefined;
  onChange: (value: string) => void;
  optional?: boolean;
  min?: number;
}) {
  return (
    <NumericField
      label={label}
      unit="%"
      value={value == null || value === '' ? '' : Number((Number(value) * 100).toFixed(6))}
      onChange={(v) => onChange(v === '' ? '' : (Number(v) / 100).toFixed(8))}
      min={min}
      max={100}
      placeholder={optional ? 'Optional' : '0'}
    />
  );
}
