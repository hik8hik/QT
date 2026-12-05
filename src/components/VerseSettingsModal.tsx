"use client";
import { useVerseStudio, SepStyle, Align, AnimType } from "@/context/VerseStudioContext";

const ARABIC_FONTS = ["UthmanicHafs", "Amiri", "Scheherazade New"];
const LATIN_FONTS = ["Inter", "Roboto", "Playfair Display", "Merriweather", "Lora", "Nunito", "Poppins", "Montserrat"];
const WEIGHTS = [300, 400, 500, 600, 700] as const;
const SEPARATORS: SepStyle[] = ["line", "dots", "ornament", "none"];
const ALIGNS: Align[] = ["left", "center", "right"];
const ANIMS: AnimType[] = ["none", "fade", "blur", "dust"];

function Toggle({ on, onChange }: { on: boolean; onChange: (v: boolean) => void }) {
  return (
    <button type="button" className="vs-toggle"
      data-on={on ? "true" : "false"} aria-pressed={on}
      onClick={() => onChange(!on)} />
  );
}
function Segment<T extends string | number>({ value, options, onChange, format }: {
  value: T; options: readonly T[]; onChange: (v: T) => void; format?: (v: T) => string;
}) {
  return (
    <div className="vs-segment">
      {options.map((o) => (
        <button key={String(o)} type="button"
          data-active={o === value ? "true" : "false"}
          onClick={() => onChange(o)}>{format ? format(o) : String(o)}</button>
      ))}
    </div>
  );
}
function Slider({ value, min, max, step, onChange, format }: {
  value: number; min: number; max: number; step: number;
  onChange: (v: number) => void; format?: (v: number) => string;
}) {
  return (
    <div className="vs-slider">
      <input type="range" min={min} max={max} step={step}
        value={value} onChange={(e) => onChange(parseFloat(e.target.value))} />
      <span className="vs-slider-value">{format ? format(value) : String(value)}</span>
    </div>
  );
}
function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="vs-row">
      <div className="vs-row-label">{label}</div>
      {children}
    </div>
  );
}

export default function VerseSettingsModal({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { settings, updateSettings, resetSettings } = useVerseStudio();
  return (
    <aside className="vs-settings-drawer" data-open={open ? "true" : "false"} aria-label="Verse settings">
      <div className="vs-drawer-header">
        <h2>Verse Settings</h2>
        <button className="vs-btn" onClick={onClose} aria-label="Close settings">&#10005;</button>
      </div>

      <section className="vs-drawer-section">
        <h3>Animation</h3>
        <Row label="Effect">
          <Segment<AnimType> value={settings.animationType} options={ANIMS}
            onChange={(v) => updateSettings({ animationType: v })} />
        </Row>
        <Row label="Duration">
          <Slider value={settings.animationDuration} min={100} max={2000} step={50}
            onChange={(v) => updateSettings({ animationDuration: v })} format={(v) => v + "ms"} />
        </Row>
      </section>

      <section className="vs-drawer-section">
        <h3>Arabic</h3>
        <Row label="Font">
          <select className="vs-select" value={settings.arabicFont}
            onChange={(e) => updateSettings({ arabicFont: e.target.value })}>
            {ARABIC_FONTS.map((f) => <option key={f} value={f}>{f}</option>)}
          </select>
        </Row>
        <Row label="Size">
          <Slider value={settings.arabicSize} min={16} max={180} step={1}
            onChange={(v) => updateSettings({ arabicSize: v })} format={(v) => v + "px"} />
        </Row>
        <Row label="Weight">
          <Segment<number> value={settings.arabicWeight} options={WEIGHTS}
            onChange={(v) => updateSettings({ arabicWeight: v })} />
        </Row>
        <Row label="Line height">
          <Slider value={settings.arabicLineHeight} min={1.2} max={3.5} step={0.05}
            onChange={(v) => updateSettings({ arabicLineHeight: v })} format={(v) => v.toFixed(2)} />
        </Row>
        <Row label="Letter spacing">
          <Slider value={settings.arabicLetterSpacing} min={-3} max={20} step={0.5}
            onChange={(v) => updateSettings({ arabicLetterSpacing: v })} format={(v) => v.toFixed(1) + "px"} />
        </Row>
        <Row label="Colour">
          <input type="color" className="vs-color" value={settings.arabicColor}
            onChange={(e) => updateSettings({ arabicColor: e.target.value })} />
        </Row>
        <Row label="Align">
          <Segment<Align> value={settings.arabicAlign} options={ALIGNS}
            onChange={(v) => updateSettings({ arabicAlign: v })} />
        </Row>
        <Row label="Clean text">
          <Toggle on={settings.cleanArabic} onChange={(v) => updateSettings({ cleanArabic: v })} />
        </Row>
      </section>

      <section className="vs-drawer-section">
        <h3>Translation</h3>
        <Row label="Font">
          <select className="vs-select" value={settings.translationFont}
            onChange={(e) => updateSettings({ translationFont: e.target.value })}>
            {LATIN_FONTS.map((f) => <option key={f} value={f}>{f}</option>)}
          </select>
        </Row>
        <Row label="Size">
          <Slider value={settings.translationSize} min={10} max={80} step={1}
            onChange={(v) => updateSettings({ translationSize: v })} format={(v) => v + "px"} />
        </Row>
        <Row label="Weight">
          <Segment<number> value={settings.translationWeight} options={WEIGHTS}
            onChange={(v) => updateSettings({ translationWeight: v })} />
        </Row>
        <Row label="Line height">
          <Slider value={settings.translationLineHeight} min={1.1} max={2.6} step={0.05}
            onChange={(v) => updateSettings({ translationLineHeight: v })} format={(v) => v.toFixed(2)} />
        </Row>
        <Row label="Letter spacing">
          <Slider value={settings.translationLetterSpacing} min={-2} max={10} step={0.25}
            onChange={(v) => updateSettings({ translationLetterSpacing: v })} format={(v) => v.toFixed(2) + "px"} />
        </Row>
        <Row label="Colour">
          <input type="color" className="vs-color" value={settings.translationColor}
            onChange={(e) => updateSettings({ translationColor: e.target.value })} />
        </Row>
        <Row label="Align">
          <Segment<Align> value={settings.translationAlign} options={ALIGNS}
            onChange={(v) => updateSettings({ translationAlign: v })} />
        </Row>
      </section>

      <section className="vs-drawer-section">
        <h3>Separator</h3>
        <Row label="Style">
          <Segment<SepStyle> value={settings.separatorStyle} options={SEPARATORS}
            onChange={(v) => updateSettings({ separatorStyle: v })} />
        </Row>
        {settings.separatorStyle === "ornament" && (
          <Row label="Count">
            <Slider value={settings.separatorOrnamentCount} min={1} max={10} step={1}
              onChange={(v) => updateSettings({ separatorOrnamentCount: v })} />
          </Row>
        )}
        <Row label="Colour">
          <input type="color" className="vs-color" value={settings.separatorColor}
            onChange={(e) => updateSettings({ separatorColor: e.target.value })} />
        </Row>
        <Row label="Thickness">
          <Slider value={settings.separatorWidth} min={1} max={8} step={0.5}
            onChange={(v) => updateSettings({ separatorWidth: v })} format={(v) => v.toFixed(1) + "px"} />
        </Row>
        <Row label="Gap">
          <Slider value={settings.separatorGap} min={8} max={160} step={4}
            onChange={(v) => updateSettings({ separatorGap: v })} format={(v) => v + "px"} />
        </Row>
      </section>

      <section className="vs-drawer-section">
        <h3>Layout</h3>
        <Row label="Padding">
          <Slider value={settings.padding} min={12} max={200} step={4}
            onChange={(v) => updateSettings({ padding: v })} format={(v) => v + "px"} />
        </Row>
        <Row label="Show counter">
          <Toggle on={settings.showCounter} onChange={(v) => updateSettings({ showCounter: v })} />
        </Row>
      </section>

      <section className="vs-drawer-section">
        <button className="vs-btn vs-btn-wide vs-btn-danger" onClick={resetSettings}>
          Reset settings
        </button>
      </section>
    </aside>
  );
}
