import type { RagSettings } from "../types";

interface SettingsPanelProps {
  settings: RagSettings;
  onChange: (settings: RagSettings) => void;
  disabled?: boolean;
}

export function SettingsPanel({
  settings,
  onChange,
  disabled = false,
}: SettingsPanelProps) {
  const update = (key: keyof RagSettings, value: number) => {
    onChange({ ...settings, [key]: value });
  };

  return (
    <section className="card">
      <h2>Advanced Settings</h2>
      <p className="hint">Applied on upload (chunk settings) and ask (top_k).</p>
      <div className="settings-grid">
        <label>
          chunk_size
          <input
            type="number"
            min={100}
            value={settings.chunk_size}
            disabled={disabled}
            onChange={(e) => update("chunk_size", Number(e.target.value))}
          />
        </label>
        <label>
          chunk_overlap
          <input
            type="number"
            min={0}
            value={settings.chunk_overlap}
            disabled={disabled}
            onChange={(e) => update("chunk_overlap", Number(e.target.value))}
          />
        </label>
        <label>
          top_k
          <input
            type="number"
            min={1}
            value={settings.top_k}
            disabled={disabled}
            onChange={(e) => update("top_k", Number(e.target.value))}
          />
        </label>
      </div>
    </section>
  );
}
