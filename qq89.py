#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, sys

def detect_root():
    for c in [".", "quran-tweed-app", "quran-tajweed-app", "QT7"]:
        if os.path.isfile(os.path.join(c, "src", "app", "globals.css")):
            return c
    return None

ROOT = detect_root()
if not ROOT:
    print("ERROR: could not find project root.")
    sys.exit(1)

def write_file(path, content):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content)
    print("  + wrote %s" % path)

def append_once(path, marker, content):
    full = os.path.join(ROOT, path)
    with open(full, "r", encoding="utf-8") as f:
        existing = f.read()
    if marker in existing:
        print("  = already has CSS marker in %s" % path)
        return
    with open(full, "a", encoding="utf-8") as f:
        f.write("\n\n" + marker + "\n" + content + "\n")
    print("  + appended CSS to %s" % path)

# ═════════════════════════════════════════════════════════════
# 1. UPDATE CONTEXT
# ═════════════════════════════════════════════════════════════
write_file("src/context/VerseStudioContext.tsx", r'''"use client";
import {
  createContext, useContext, useEffect, useState, useCallback, ReactNode,
} from "react";

export interface VerseItem { id: string; arabic: string; translation: string; }

export type SepStyle = "line" | "dots" | "ornament" | "none";
export type Align = "left" | "center" | "right";
export type AnimType = "none" | "fade" | "blur" | "dust";

export interface VerseSettings {
  arabicFont: string;
  arabicSize: number;
  arabicWeight: number;
  arabicLineHeight: number;
  arabicLetterSpacing: number;
  arabicColor: string;
  arabicAlign: Align;
  cleanArabic: boolean;

  translationFont: string;
  translationSize: number;
  translationWeight: number;
  translationLineHeight: number;
  translationLetterSpacing: number;
  translationColor: string;
  translationAlign: Align;

  separatorStyle: SepStyle;
  separatorColor: string;
  separatorWidth: number;
  separatorGap: number;
  separatorOrnamentCount: number;

  padding: number;
  showCounter: boolean;
  animationType: AnimType;
  animationDuration: number;
}

export const VERSE_SETTINGS_DEFAULTS: VerseSettings = {
  arabicFont: "UthmanicHafs",
  arabicSize: 56,
  arabicWeight: 400,
  arabicLineHeight: 2,
  arabicLetterSpacing: 0,
  arabicColor: "#ffffff",
  arabicAlign: "center",
  cleanArabic: true,

  translationFont: "Inter",
  translationSize: 22,
  translationWeight: 400,
  translationLineHeight: 1.65,
  translationLetterSpacing: 0,
  translationColor: "#a8a8a8",
  translationAlign: "center",

  separatorStyle: "line",
  separatorColor: "#2a2a2a",
  separatorWidth: 1,
  separatorGap: 36,
  separatorOrnamentCount: 3,

  padding: 64,
  showCounter: true,
  animationType: "dust",
  animationDuration: 800,
};

const VERSES_KEY   = "quranbrain-verse-data";
const SETTINGS_KEY = "quranbrain-verse-settings";

function newId(): string {
  return "v" + Math.random().toString(36).slice(2, 10) + Date.now().toString(36).slice(-4);
}

function sampleVerses(): VerseItem[] {
  return [{
    id: newId(),
    arabic: "\u0628\u0650\u0633\u0652\u0645\u0650 \u0671\u0644\u0644\u064e\u0651\u0647\u0650 \u0671\u0644\u0631\u064e\u0651\u062d\u0652\u0645\u064e\u0640\u0670\u0646\u0650 \u0671\u0644\u0631\u064e\u0651\u062d\u0650\u064a\u0645\u0650",
    translation: "In the name of Allah, the Entirely Merciful, the Especially Merciful.",
  }];
}

interface CtxValue {
  verses: VerseItem[];
  addVerse: (data?: Partial<Omit<VerseItem, "id">>) => string;
  updateVerse: (id: string, patch: Partial<Omit<VerseItem, "id">>) => void;
  removeVerse: (id: string) => void;
  moveVerse: (id: string, dir: -1 | 1) => void;

  settings: VerseSettings;
  updateSettings: (p: Partial<VerseSettings>) => void;
  resetSettings: () => void;
  resetAll: () => void;

  exportJSON: () => string;
  importJSON: (json: string) => { ok: boolean; error?: string };
  hydrated: boolean;
}

const Ctx = createContext<CtxValue>({
  verses: [],
  addVerse: () => "",
  updateVerse: () => {},
  removeVerse: () => {},
  moveVerse: () => {},
  settings: VERSE_SETTINGS_DEFAULTS,
  updateSettings: () => {},
  resetSettings: () => {},
  resetAll: () => {},
  exportJSON: () => "",
  importJSON: () => ({ ok: false }),
  hydrated: false,
});

export function VerseStudioProvider({ children }: { children: ReactNode }) {
  const [verses, setVerses] = useState<VerseItem[]>(sampleVerses);
  const [settings, setSettings] = useState<VerseSettings>(VERSE_SETTINGS_DEFAULTS);
  const [hydrated, setHydrated] = useState(false);

  useEffect(() => {
    try {
      const rawV = localStorage.getItem(VERSES_KEY);
      if (rawV) {
        const parsed = JSON.parse(rawV);
        if (Array.isArray(parsed) && parsed.length) {
          setVerses(parsed.map((v: any) => ({
            id: (v && typeof v.id === "string" && v.id) ? v.id : newId(),
            arabic: typeof (v && v.arabic) === "string" ? v.arabic : "",
            translation: typeof (v && v.translation) === "string" ? v.translation : "",
          })));
        }
      }
      const rawS = localStorage.getItem(SETTINGS_KEY);
      if (rawS) {
        setSettings({ ...VERSE_SETTINGS_DEFAULTS, ...JSON.parse(rawS) });
      }
    } catch {}
    setHydrated(true);
  }, []);

  useEffect(() => {
    if (!hydrated) return;
    try { localStorage.setItem(VERSES_KEY, JSON.stringify(verses)); } catch {}
  }, [verses, hydrated]);

  useEffect(() => {
    if (!hydrated) return;
    try { localStorage.setItem(SETTINGS_KEY, JSON.stringify(settings)); } catch {}
  }, [settings, hydrated]);

  const addVerse = useCallback((data?: Partial<Omit<VerseItem, "id">>) => {
    const id = newId();
    setVerses((vs) => [...vs, {
      id,
      arabic: (data && data.arabic) || "",
      translation: (data && data.translation) || "",
    }]);
    return id;
  }, []);

  const updateVerse = useCallback((id: string, patch: Partial<Omit<VerseItem, "id">>) => {
    setVerses((vs) => vs.map((v) => (v.id === id ? { ...v, ...patch } : v)));
  }, []);

  const removeVerse = useCallback((id: string) => {
    setVerses((vs) => (vs.length <= 1 ? vs : vs.filter((v) => v.id !== id)));
  }, []);

  const moveVerse = useCallback((id: string, dir: -1 | 1) => {
    setVerses((vs) => {
      const i = vs.findIndex((v) => v.id === id);
      if (i < 0) return vs;
      const j = i + dir;
      if (j < 0 || j >= vs.length) return vs;
      const copy = vs.slice();
      const tmp = copy[i];
      copy[i] = copy[j];
      copy[j] = tmp;
      return copy;
    });
  }, []);

  const updateSettings = useCallback((p: Partial<VerseSettings>) => {
    setSettings((s) => ({ ...s, ...p }));
  }, []);

  const resetSettings = useCallback(() => {
    setSettings(VERSE_SETTINGS_DEFAULTS);
  }, []);

  const resetAll = useCallback(() => {
    setVerses(sampleVerses());
    setSettings(VERSE_SETTINGS_DEFAULTS);
  }, []);

  const exportJSON = useCallback(() => {
    return JSON.stringify({
      app: "quranbrain-verse-studio",
      version: 2,
      exportedAt: new Date().toISOString(),
      verses: verses.map((v) => ({ arabic: v.arabic, translation: v.translation })),
      settings,
    }, null, 2);
  }, [verses, settings]);

  const importJSON = useCallback((json: string): { ok: boolean; error?: string } => {
    try {
      const parsed = JSON.parse(json);
      if (!parsed || typeof parsed !== "object") return { ok: false, error: "not a JSON object" };
      const vs = Array.isArray(parsed.verses) ? parsed.verses : [];
      if (!vs.length) return { ok: false, error: "no verses found in file" };
      const next: VerseItem[] = vs.map((v: any) => ({
        id: newId(),
        arabic: typeof (v && v.arabic) === "string" ? v.arabic : "",
        translation: typeof (v && v.translation) === "string" ? v.translation : "",
      }));
      setVerses(next);
      if (parsed.settings && typeof parsed.settings === "object") {
        setSettings({ ...VERSE_SETTINGS_DEFAULTS, ...parsed.settings });
      }
      return { ok: true };
    } catch (e) {
      return { ok: false, error: (e as Error).message };
    }
  }, []);

  return (
    <Ctx.Provider value={{
      verses, addVerse, updateVerse, removeVerse, moveVerse,
      settings, updateSettings, resetSettings, resetAll,
      exportJSON, importJSON, hydrated,
    }}>
      {children}
    </Ctx.Provider>
  );
}

export const useVerseStudio = () => useContext(Ctx);
''')

# ═════════════════════════════════════════════════════════════
# 2. UPDATE SETTINGS MODAL
# ═════════════════════════════════════════════════════════════
write_file("src/components/VerseSettingsModal.tsx", r'''"use client";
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
''')

# ═════════════════════════════════════════════════════════════
# 3. UPDATE PLAYER
# ═════════════════════════════════════════════════════════════
write_file("src/components/VersePlayer.tsx", r'''"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { useVerseStudio } from "@/context/VerseStudioContext";
import VerseSettingsModal from "./VerseSettingsModal";

function cleanArabicText(text: string): string {
  return text
    .replace(/<[^>]+>/g, "")       // strip HTML/tajweed tags
    .replace(/\u06DD/g, "")        // strip End of Ayah
    .replace(/\u06DE/g, "")        // strip Rub el Hizb
    .replace(/\u200c/g, "")        // strip ZWNJ
    .trim();
}

export default function VersePlayer({ onClose }: { onClose: () => void }) {
  const { verses, settings } = useVerseStudio();
  const [index, setIndex] = useState(0);
  const [chromeVisible, setChromeVisible] = useState(true);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const hideTimer = useRef<number | null>(null);

  const total = verses.length;
  const safeIndex = total === 0 ? 0 : Math.min(index, total - 1);
  const verse = verses[safeIndex];

  // Force index back into bounds if verses are deleted
  useEffect(() => {
    if (index > total - 1) {
      setIndex(Math.max(0, total - 1));
    }
  }, [total, index]);

  const next = useCallback(() => setIndex((i) => Math.min(i + 1, Math.max(0, total - 1))), [total]);
  const prev = useCallback(() => setIndex((i) => Math.max(i - 1, 0)), []);

  const poke = useCallback(() => {
    setChromeVisible(true);
    if (hideTimer.current) window.clearTimeout(hideTimer.current);
    hideTimer.current = window.setTimeout(() => setChromeVisible(false), 2500);
  }, []);

  useEffect(() => { poke(); }, [poke]);
  useEffect(() => () => {
    if (hideTimer.current) window.clearTimeout(hideTimer.current);
  }, []);

  useEffect(() => {
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => { document.body.style.overflow = prev; };
  }, []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        if (settingsOpen) setSettingsOpen(false);
        else onClose();
        return;
      }
      if (settingsOpen) return;
      if (total > 1) {
        if (e.key === "ArrowLeft") next();
        else if (e.key === "ArrowRight") prev();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [next, prev, onClose, settingsOpen, total]);

  if (!verse) {
    return (
      <div className="vs-player" data-settings-open="false" data-chrome="visible">
        <div style={{ color: "#fff", padding: "2rem", textAlign: "center" }}>
          <p style={{ marginBottom: "1rem" }}>No verses to display.</p>
          <button className="vs-btn" onClick={onClose}>Close</button>
        </div>
      </div>
    );
  }

  const displayArabic = settings.cleanArabic ? cleanArabicText(verse.arabic) : verse.arabic;

  const arabicStyle: React.CSSProperties = {
    fontFamily: `"${settings.arabicFont}", "UthmanicHafs", "Amiri", "Scheherazade New", serif`,
    fontSize: settings.arabicSize + "px",
    fontWeight: settings.arabicWeight,
    lineHeight: settings.arabicLineHeight,
    letterSpacing: settings.arabicLetterSpacing + "px",
    color: settings.arabicColor,
    textAlign: settings.arabicAlign,
    direction: "rtl",
  };

  const transStyle: React.CSSProperties = {
    fontFamily: `"${settings.translationFont}", "Inter", "Roboto", system-ui, sans-serif`,
    fontSize: settings.translationSize + "px",
    fontWeight: settings.translationWeight,
    lineHeight: settings.translationLineHeight,
    letterSpacing: settings.translationLetterSpacing + "px",
    color: settings.translationColor,
    textAlign: settings.translationAlign,
    direction: "ltr",
    minHeight: "1.5em",
  };

  return (
    <div
      className="vs-player"
      data-chrome={(chromeVisible && !settingsOpen) ? "visible" : "hidden"}
      data-settings-open={settingsOpen ? "true" : "false"}
      onMouseMove={poke}
      onTouchStart={poke}
      style={{ "--vs-anim-duration": `${settings.animationDuration}ms` } as React.CSSProperties}
    >
      <div className="vs-player-main">
        <div 
          key={safeIndex} 
          className="vs-player-verse" 
          data-animation={settings.animationType}
          style={{ padding: settings.padding + "px" }}
        >
          <p className="vs-arabic" style={arabicStyle}>
            {displayArabic || "\u2014"}
          </p>

          {settings.separatorStyle !== "none" && (
            <div className="vs-sep" data-style={settings.separatorStyle}
              style={{ marginTop: settings.separatorGap + "px", marginBottom: settings.separatorGap + "px" }}>
              {settings.separatorStyle === "line" && (
                <span style={{
                  display: "block",
                  width: "100%",
                  maxWidth: "320px",
                  height: settings.separatorWidth + "px",
                  background: settings.separatorColor,
                  borderRadius: "100px",
                }} />
              )}
              {settings.separatorStyle === "dots" && (
                <span style={{ color: settings.separatorColor }}>&middot;&nbsp;&middot;&nbsp;&middot;</span>
              )}
              {settings.separatorStyle === "ornament" && (
                <span style={{ color: settings.separatorColor, display: "inline-flex", gap: "0.4em" }}>
                  {Array.from({ length: settings.separatorOrnamentCount }).map((_, i) => (
                    <span key={i} style={{ fontSize: "1.4em", opacity: 0.9 }}>&#10022;</span>
                  ))}
                </span>
              )}
            </div>
          )}

          <p className="vs-translation" style={transStyle}>
            {verse.translation.trim() ? verse.translation : (
              <span style={{ opacity: 0.3, fontStyle: "italic" }}>No translation provided</span>
            )}
          </p>
        </div>

        <button className="vs-chrome vs-arrow vs-arrow-prev"
          onClick={prev} disabled={safeIndex === 0} aria-label="Previous verse">&#8249;</button>
        <button className="vs-chrome vs-arrow vs-arrow-next"
          onClick={next} disabled={safeIndex >= total - 1} aria-label="Next verse">&#8250;</button>

        <div className="vs-chrome vs-top">
          <button className="vs-btn" onClick={onClose} title="Close (Esc)" aria-label="Close player">&#10005;</button>
          <button className="vs-btn" onClick={() => setSettingsOpen(true)} title="Settings" aria-label="Settings">&#9881;</button>
        </div>

        {settings.showCounter && (
          <div className="vs-chrome vs-counter">
            {safeIndex + 1} / {total}
          </div>
        )}
      </div>

      <VerseSettingsModal open={settingsOpen} onClose={() => setSettingsOpen(false)} />
    </div>
  );
}
''')

# ═════════════════════════════════════════════════════════════
# 4. APPEND CSS FOR ANIMATIONS
# ═════════════════════════════════════════════════════════════
CSS = r'''
/* ========== Verse Studio: Animations ========== */
@keyframes vs-enter-fade {
  0%   { opacity: 0; }
  100% { opacity: 1; }
}
@keyframes vs-enter-blur {
  0%   { opacity: 0; filter: blur(12px); transform: scale(0.98); }
  100% { opacity: 1; filter: blur(0); transform: scale(1); }
}
@keyframes vs-enter-dust {
  0%   { opacity: 0; filter: blur(24px); transform: scale(0.9) translateY(20px); }
  100% { opacity: 1; filter: blur(0); transform: scale(1) translateY(0); }
}

.vs-player-verse {
  animation-duration: var(--vs-anim-duration, 800ms);
  animation-timing-function: cubic-bezier(0.2, 0.8, 0.2, 1);
  animation-fill-mode: both;
}

.vs-player-verse[data-animation="fade"] {
  animation-name: vs-enter-fade;
}
.vs-player-verse[data-animation="blur"] {
  animation-name: vs-enter-blur;
}
.vs-player-verse[data-animation="dust"] {
  animation-name: vs-enter-dust;
}
.vs-player-verse[data-animation="none"] {
  animation: none;
}
'''

append_once("src/app/globals.css", "/* ========== Verse Studio: Animations ========== */", CSS)

print("")
print("✅ Done. Files updated:")
print("  - src/context/VerseStudioContext.tsx")
print("  - src/components/VerseSettingsModal.tsx")
print("  - src/components/VersePlayer.tsx")
print("  - src/app/globals.css (appended animations)")
print("")
print("The verse player will now animate on every verse change.")
print("Open the settings drawer (gear icon) in the player to adjust the animation and fix the Uthmanic font.")