import { Combobox } from "@base-ui/react/combobox";
import { Select } from "@base-ui/react/select";
import { sorts, type Sort } from "./catalog";

interface TagPickerProps {
  tags: Map<string, number>;
  value: string;
  onChange: (tag: string) => void;
  disabled: boolean;
}

export function TagPicker({ tags, value, onChange, disabled }: TagPickerProps) {
  return <Combobox.Root items={[...tags.keys()]} value={value} onValueChange={tag => onChange(tag ?? "")}
    disabled={disabled} autoHighlight>
    <Combobox.Trigger id="tag-toggle" className={value ? "selected" : ""}>
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 3v9l9 9 9-9-9-9Z"/><circle cx="8" cy="8" r="1"/></svg>
      {value || "App tags"}
    </Combobox.Trigger>
    <Combobox.Portal>
      <Combobox.Positioner className="positioner" align="start" sideOffset={6}>
        <Combobox.Popup className="menu">
          <Combobox.Input type="search" aria-label="Find an app tag" placeholder="Find an app tag…" />
          <Combobox.Empty>No matching tags.</Combobox.Empty>
          <Combobox.List>
            {(tag: string) => <Combobox.Item key={tag} value={tag}>
              {tag || "Any tag"} <span className="count">{tags.get(tag)}</span>
            </Combobox.Item>}
          </Combobox.List>
        </Combobox.Popup>
      </Combobox.Positioner>
    </Combobox.Portal>
  </Combobox.Root>;
}

export function SortPicker({ value, onChange }: { value: Sort; onChange: (value: Sort) => void }) {
  return <Select.Root<Sort> items={sorts} value={value} onValueChange={sort => sort && onChange(sort)}>
    <Select.Trigger className="choice" aria-label={`Sort: ${sorts[value]}`}>
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 3v18m-4-4 4 4 4-4M17 21V3l-4 4m4-4 4 4"/></svg>
      <span>Sort: <Select.Value /></span>
    </Select.Trigger>
    <Select.Portal>
      <Select.Positioner className="positioner" align="end" sideOffset={6} alignItemWithTrigger={false}>
        <Select.Popup className="menu">
          <Select.List>
            {Object.entries(sorts).map(([key, label]) => <Select.Item key={key} value={key}>
              <Select.ItemText>{label}</Select.ItemText>
              <Select.ItemIndicator>✓</Select.ItemIndicator>
            </Select.Item>)}
          </Select.List>
        </Select.Popup>
      </Select.Positioner>
    </Select.Portal>
  </Select.Root>;
}
