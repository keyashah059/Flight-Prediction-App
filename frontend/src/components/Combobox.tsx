import { useEffect, useId, useRef, useState, type KeyboardEvent } from "react";

export interface Item {
  code: string;
  label: string; // what the box shows once chosen
  detail?: string;
}

interface Props {
  label: string;
  placeholder: string;
  items: Item[]; // most likely choices first
  value: string | null;
  onChange: (code: string | null) => void;
}

const plain = (s: string) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

/** Best matches first: exact code, start of the name, start of a word, then anywhere. */
function search(items: Item[], text: string): Item[] {
  const typed = plain(text.trim());
  if (!typed) return items;
  const rank = (item: Item) => {
    const label = plain(item.label);
    const all = `${label} ${plain(item.detail ?? "")}`;
    if (plain(item.code) === typed || label === typed) return 0;
    if (label.startsWith(typed)) return 1;
    if (plain(item.code).startsWith(typed)) return 2;
    if (all.split(/[\s(/-]+/).some((word) => word.startsWith(typed)) || all.includes(` ${typed}`)) return 3;
    return all.includes(typed) ? 4 : 9;
  };
  return items
    .map((item) => ({ item, rank: rank(item) }))
    .filter((x) => x.rank < 9)
    .sort((a, b) => a.rank - b.rank)
    .map((x) => x.item);
}

/** A text box with a list that narrows as you type. Enter, Tab or leaving the box takes the top match. */
export default function Combobox({ label, placeholder, items, value, onChange }: Props) {
  const id = useId();
  const input = useRef<HTMLInputElement>(null);
  const list = useRef<HTMLUListElement>(null);
  const chosen = items.find((item) => item.code === value);
  const [text, setText] = useState(chosen?.label ?? "");
  const [typing, setTyping] = useState(false); // false right after focusing, so the whole list shows
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);

  const matches = search(items, typing ? text : "").slice(0, 60);
  const showing = open && (matches.length > 0 || typing);

  // Follow changes made elsewhere, such as swapping airports or picking a suggested flight.
  const chosenLabel = chosen?.label;
  useEffect(() => {
    if (chosenLabel) setText(chosenLabel);
    else if (document.activeElement !== input.current) setText("");
  }, [value, chosenLabel]);

  useEffect(() => {
    if (showing) list.current?.children[active]?.scrollIntoView({ block: "nearest" });
  }, [active, showing]);

  function choose(item: Item) {
    setText(item.label);
    setTyping(false);
    setOpen(false);
    if (item.code !== value) onChange(item.code);
  }

  function show() {
    if (open) return;
    setTyping(false);
    setActive(Math.max(0, items.findIndex((item) => item.code === value)));
    setOpen(true);
  }

  function leave() {
    const match = matches[active] ?? matches[0];
    if (typing && text.trim() && match) choose(match);
    setOpen(false);
  }

  function onKeyDown(event: KeyboardEvent) {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      if (!open) return show();
      const step = event.key === "ArrowDown" ? 1 : -1;
      if (matches.length) setActive((active + step + matches.length) % matches.length);
    } else if (event.key === "Enter" && showing && matches[active]) {
      event.preventDefault();
      choose(matches[active]);
    } else if (event.key === "Escape") {
      setOpen(false);
    }
  }

  return (
    <div className="field combo">
      <label htmlFor={id}>{label}</label>
      <input
        id={id} ref={input} role="combobox" aria-expanded={showing} aria-controls={`${id}-list`}
        aria-autocomplete="list" aria-activedescendant={showing && matches[active] ? `${id}-${active}` : undefined}
        autoComplete="off" spellCheck={false} placeholder={placeholder} value={text}
        onFocus={(e) => { e.target.select(); show(); }} onClick={show} onBlur={leave} onKeyDown={onKeyDown}
        onChange={(e) => {
          setText(e.target.value);
          setTyping(true);
          setActive(0);
          setOpen(true);
          if (value) onChange(null);
        }}
      />
      {showing && (
        <ul id={`${id}-list`} ref={list} role="listbox" aria-label={label} onMouseDown={(e) => e.preventDefault()}>
          {matches.map((item, i) => (
            <li key={item.code} id={`${id}-${i}`} role="option" aria-selected={i === active}
              onMouseMove={() => i !== active && setActive(i)} onClick={() => choose(item)}>
              <strong>{item.label}</strong>
              {item.detail && <small>{item.detail}</small>}
            </li>
          ))}
          {!matches.length && <li className="none">No match. Check the spelling.</li>}
        </ul>
      )}
    </div>
  );
}
