import { useId } from "react";
import { airportLabel } from "../airports";
import type { Options } from "../api";

interface Props {
  label: string;
  value: string;
  codes: string[];
  options: Options | null;
  onChange: (value: string) => void;
}

export default function AirportInput({ label, value, codes, options, onChange }: Props) {
  const listId = useId();
  const sorted = options
    ? codes
        .map((code) => ({ code, text: airportLabel(options, code), name: options.airports[code]?.name }))
        .sort((a, b) => a.text.localeCompare(b.text))
    : [];
  return (
    <label>
      {label}
      <input list={listId} value={value} onChange={(e) => onChange(e.target.value)}
        placeholder="City or code" autoComplete="off" required />
      <datalist id={listId}>
        {sorted.map(({ code, text, name }) => <option key={code} value={text}>{name}</option>)}
      </datalist>
    </label>
  );
}
