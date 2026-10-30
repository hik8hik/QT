#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
patch_verse_studio.py
Adds the Verse Studio (Arabic + translation OLED viewer) to @quranbrain.

Safe to run multiple times. Only:
  - writes new files under src/
  - patches ReaderShell.tsx and SettingsPanel.tsx with a link each
  - appends CSS to globals.css (behind a marker)

Usage:
    python patch_verse_studio.py            # auto-detect root
    python patch_verse_studio.py ./QT7      # explicit root
"""
import os
import sys


# ─────────────────────────────────────────────────────────────
# Root detection
# ─────────────────────────────────────────────────────────────
def detect_root():
    candidates = [
        ".",
        "quran-tweed-app",
        "quran-tajweed-app",
        "QT7",
        "quranbrain",
    ]
    for c in candidates:
        if os.path.isfile(os.path.join(c, "src", "app", "globals.css")):
            return c
    return None


if len(sys.argv) > 1:
    ROOT = sys.argv[1]
    if not os.path.isfile(os.path.join(ROOT, "src", "app", "globals.css")):
        print("ERROR: %s does not look like the project root (no src/app/globals.css)" % ROOT)
        sys.exit(1)
else:
    ROOT = detect_root()

if not ROOT:
    print("ERROR: could not find project root.")
    print("  Run this script from your project folder, or pass the path:")
    print("  python patch_verse_studio.py ./QT7")
    sys.exit(1)

print("Project root: %s" % os.path.abspath(ROOT))
print("")


# ─────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────
def write_file(path, content):
    full = os.path.join(ROOT, path)
    d = os.path.dirname(full)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content)
    print("  + wrote %s" % path)


def patch_file(path, old, new, label):
    """Replace old -> new exactly once. Idempotent."""
    full = os.path.join(ROOT, path)
    if not os.path.isfile(full):
        print("  ! MISSING: %s (skipping: %s)" % (path, label))
        return False
    with open(full, "r", encoding="utf-8") as f:
        content = f.read()
    if new in content:
        print("  = already patched: %s (%s)" % (path, label))
        return True
    if old not in content:
        print("  ! anchor not found in %s (%s)" % (path, label))
        return False
    content = content.replace(old, new, 1)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content)
    print("  + patched %s (%s)" % (path, label))
    return True


def append_once(path, marker, content):
    full = os.path.join(ROOT, path)
    if not os.path.isfile(full):
        print("  ! MISSING: %s (skipping CSS append)" % path)
        return False
    with open(full, "r", encoding="utf-8") as f:
        existing = f.read()
    if marker in existing:
        print("  = already has CSS marker in %s" % path)
        return True
    with open(full, "a", encoding="utf-8") as f:
        f.write("\n\n" + marker + "\n" + content + "\n")
    print("  + appended CSS to %s" % path)
    return True


# ═════════════════════════════════════════════════════════════
# 1. CONTEXT
# ═════════════════════════════════════════════════════════════
write_file("src/context/VerseStudioContext.tsx", r'''"use client";
import {
  createContext, useContext, useEffect, useState, useCallback, ReactNode,
} from "react";

export interface VerseItem { id: string; arabic: string; translation: string; }

export type SepStyle = "line" | "dots" | "ornament" | "none";
export type Align = "left" | "center" | "right";

export interface VerseSettings {
  arabicFont: string;
  arabicSize: number;
  arabicWeight: number;
  arabicLineHeight: number;
  arabicLetterSpacing: number;
  arabicColor: string;
  arabicAlign: Align;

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

  padding: number;
  showCounter: boolean;
}

export const VERSE_SETTINGS_DEFAULTS: VerseSettings = {
  arabicFont: "UthmanicHafs",
  arabicSize: 56,
  arabicWeight: 400,
  arabicLineHeight: 2,
  arabicLetterSpacing: 0,
  arabicColor: "#ffffff",
  arabicAlign: "center",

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

  padding: 64,
  showCounter: true,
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
      version: 1,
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
# 2. SETTINGS MODAL (inside the player)
# ═════════════════════════════════════════════════════════════
write_file("src/components/VerseSettingsModal.tsx", r'''"use client";
import { useVerseStudio, SepStyle, Align } from "@/context/VerseStudioContext";

const ARABIC_FONTS = ["UthmanicHafs", "Amiri", "Scheherazade New"];
const LATIN_FONTS = ["Inter", "Roboto", "Playfair Display", "Merriweather", "Lora", "Nunito", "Poppins", "Montserrat"];
const WEIGHTS = [300, 400, 500, 600, 700] as const;
const SEPARATORS: SepStyle[] = ["line", "dots", "ornament", "none"];
const ALIGNS: Align[] = ["left", "center", "right"];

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
# 3. PLAYER (fullscreen OLED view)
# ═════════════════════════════════════════════════════════════
write_file("src/components/VersePlayer.tsx", r'''"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { useVerseStudio } from "@/context/VerseStudioContext";
import VerseSettingsModal from "./VerseSettingsModal";

export default function VersePlayer({ onClose }: { onClose: () => void }) {
  const { verses, settings } = useVerseStudio();
  const [index, setIndex] = useState(0);
  const [chromeVisible, setChromeVisible] = useState(true);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const hideTimer = useRef<number | null>(null);

  const total = verses.length;
  const safeIndex = total === 0 ? 0 : Math.min(index, total - 1);
  const verse = verses[safeIndex];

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
    if (index > total - 1) setIndex(Math.max(0, total - 1));
  }, [total, index]);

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
  };

  return (
    <div
      className="vs-player"
      data-chrome={(chromeVisible && !settingsOpen) ? "visible" : "hidden"}
      data-settings-open={settingsOpen ? "true" : "false"}
      onMouseMove={poke}
      onTouchStart={poke}
    >
      <div className="vs-player-main">
        <div key={safeIndex} className="vs-player-verse" style={{ padding: settings.padding + "px" }}>
          <p className="vs-arabic" style={arabicStyle}>{verse.arabic || "\u2014"}</p>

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
                <span style={{ color: settings.separatorColor }}>&#10022;</span>
              )}
            </div>
          )}

          <p className="vs-translation" style={transStyle}>{verse.translation || "\u2014"}</p>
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
          <div className="vs-chrome vs-counter">{safeIndex + 1} / {total}</div>
        )}
      </div>

      <VerseSettingsModal open={settingsOpen} onClose={() => setSettingsOpen(false)} />
    </div>
  );
}
''')


# ═════════════════════════════════════════════════════════════
# 4. EDITOR
# ═════════════════════════════════════════════════════════════
write_file("src/components/VerseStudio.tsx", r'''"use client";
import { useRef, useState } from "react";
import Link from "next/link";
import { useVerseStudio } from "@/context/VerseStudioContext";
import VersePlayer from "./VersePlayer";

export default function VerseStudio() {
  const {
    verses, addVerse, updateVerse, removeVerse, moveVerse,
    exportJSON, importJSON, resetAll, hydrated,
  } = useVerseStudio();

  const [playing, setPlaying] = useState(false);
  const [fetchKey, setFetchKey] = useState("");
  const [fetchBusy, setFetchBusy] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  const downloadJSON = () => {
    const blob = new Blob([exportJSON()], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "quran-verses-" + new Date().toISOString().slice(0, 10) + ".json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1500);
  };

  const loadFile = (file: File | null) => {
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      const res = importJSON(String(reader.result || ""));
      if (!res.ok) alert("Import failed: " + (res.error || "unknown error"));
    };
    reader.readAsText(file);
  };

  const fetchVerse = async () => {
    const m = fetchKey.trim().match(/^(\d{1,3})\s*[:.\s\-]\s*(\d{1,3})$/);
    if (!m) { alert("Enter a reference like 2:255"); return; }
    const chapter = m[1];
    const ayah = m[2];
    setFetchBusy(true);
    try {
      const res = await fetch(
        "https://api.quran.com/api/v4/verses/by_key/" + chapter + ":" + ayah +
        "?translations=20&fields=text_uthmani"
      );
      if (!res.ok) throw new Error("HTTP " + res.status);
      const data = await res.json();
      const v = data && data.verse;
      if (!v) throw new Error("Verse not found");
      const arabic = typeof v.text_uthmani === "string" ? v.text_uthmani : "";
      const rawT = (v.translations && v.translations[0] && v.translations[0].text) || "";
      const translation = String(rawT).replace(/<[^>]+>/g, "").trim();
      addVerse({ arabic, translation });
      setFetchKey("");
    } catch (e) {
      alert("Fetch failed: " + (e as Error).message);
    } finally {
      setFetchBusy(false);
    }
  };

  if (!hydrated) {
    return (
      <main className="page-wrapper">
        <div className="loading-container">
          <div className="spinner" />
          <p>Loading verse studio...</p>
        </div>
      </main>
    );
  }

  return (
    <>
      <main className="page-wrapper">
        <header className="header">
          <Link href="/" className="brand" aria-label="Back to reader">
            <span className="brand-icon">&#1758;</span>
            <span>@quranbrain</span>
          </Link>
          <div className="header-meta">
            Verse Studio &middot; {verses.length} verse{verses.length === 1 ? "" : "s"}
          </div>
          <div className="header-actions">
            <button className="icon-btn" onClick={() => setPlaying(true)}
              title="Open production view" aria-label="Play">&#9654;</button>
            <Link href="/" className="icon-btn" aria-label="Close studio">&#10005;</Link>
          </div>
        </header>

        <section className="script-input-card vs-editor">
          <div>
            {verses.map((v, i) => (
              <div className="vs-verse-row" key={v.id}>
                <textarea
                  value={v.arabic}
                  onChange={(e) => updateVerse(v.id, { arabic: e.target.value })}
                  placeholder="Arabic text - paste here"
                  spellCheck={false}
                  rows={3}
                />
                <textarea
                  data-role="translation"
                  value={v.translation}
                  onChange={(e) => updateVerse(v.id, { translation: e.target.value })}
                  placeholder="English translation"
                  spellCheck={false}
                  rows={3}
                />
                <div className="vs-verse-actions">
                  <button type="button" onClick={() => moveVerse(v.id, -1)}
                    disabled={i === 0} title="Move up">&#8593;</button>
                  <button type="button" onClick={() => moveVerse(v.id, 1)}
                    disabled={i === verses.length - 1} title="Move down">&#8595;</button>
                  <button type="button" className="vs-danger"
                    onClick={() => removeVerse(v.id)}
                    disabled={verses.length <= 1} title="Remove verse">&#10005;</button>
                </div>
              </div>
            ))}
          </div>

          <div className="vs-toolbar">
            <button className="btn" onClick={() => addVerse()}>&#43; Add verse</button>
            <button className="btn" onClick={() => setPlaying(true)}>&#9654; Production view</button>
            <button className="btn" onClick={downloadJSON} title="Save all verses to a .json file">&#8681; Export JSON</button>
            <button className="btn" onClick={() => fileRef.current && fileRef.current.click()}
              title="Load a .json file">&#8679; Import JSON</button>
            <input
              ref={fileRef}
              type="file"
              accept=".json,application/json"
              style={{ display: "none" }}
              onChange={(e) => { loadFile(e.target.files ? e.target.files[0] : null); e.target.value = ""; }}
            />
            <button className="btn btn-danger"
              onClick={() => { if (confirm("Reset all verses and settings?")) resetAll(); }}>
              Reset all
            </button>
          </div>

          <div className="vs-fetch">
            <span className="vs-fetch-hint">Optional &middot; fetch from quran.com</span>
            <input
              value={fetchKey}
              onChange={(e) => setFetchKey(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter") fetchVerse(); }}
              placeholder="2:255"
              aria-label="Verse reference"
            />
            <button className="btn" onClick={fetchVerse} disabled={fetchBusy}>
              {fetchBusy ? "..." : "Fetch + Add"}
            </button>
          </div>
        </section>
      </main>

      {playing && <VersePlayer onClose={() => setPlaying(false)} />}
    </>
  );
}
''')


# ═════════════════════════════════════════════════════════════
# 5. ROUTES
# ═════════════════════════════════════════════════════════════
write_file("src/app/verses/page.tsx", r'''import { VerseStudioProvider } from "@/context/VerseStudioContext";
import VerseStudio from "@/components/VerseStudio";

export default function VersesPage() {
  return (
    <VerseStudioProvider>
      <VerseStudio />
    </VerseStudioProvider>
  );
}
''')

write_file("src/app/verses/layout.tsx", r'''export default function VersesLayout({ children }: { children: React.ReactNode }) {
  return (
    <>
      <link rel="preconnect" href="https://fonts.googleapis.com" />
      <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
      <link
        href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=Roboto:wght@300;400;500;700;900&family=Playfair+Display:wght@400;500;600;700;900&family=Merriweather:wght@300;400;700;900&family=Lora:wght@400;500;600;700&family=Nunito:wght@300;400;500;600;700&family=Poppins:wght@300;400;500;600;700&family=Montserrat:wght@300;400;500;600;700&display=swap"
        rel="stylesheet"
      />
      {children}
    </>
  );
}
''')


# ═════════════════════════════════════════════════════════════
# 6. PATCH ReaderShell — add 📖 link before ✎
# ═════════════════════════════════════════════════════════════
OLD_SCRIPT_LINK = '<Link href="/script" className="icon-btn" title="Script studio">\u270e</Link>'
NEW_SCRIPT_LINK = (
    '<Link href="/verses" className="icon-btn" title="Verse studio">\U0001F4D6</Link>\n'
    '          <Link href="/script" className="icon-btn" title="Script studio">\u270e</Link>'
)
patch_file("src/components/ReaderShell.tsx", OLD_SCRIPT_LINK, NEW_SCRIPT_LINK,
           "add verse-studio link")


# ═════════════════════════════════════════════════════════════
# 7. PATCH SettingsPanel — add Verse Studio row after Script studio
# ═════════════════════════════════════════════════════════════
OLD_STUDIO_ROW = (
    '<Row label="Script studio" hint="Paste text, export each line as a PNG">\n'
    '          <Link href="/script" className="btn">Open \u2197</Link>\n'
    '        </Row>'
)
NEW_STUDIO_ROW = (
    '<Row label="Script studio" hint="Paste text, export each line as a PNG">\n'
    '          <Link href="/script" className="btn">Open \u2197</Link>\n'
    '        </Row>\n'
    '        <Row label="Verse studio" hint="Arabic + translation, OLED-black fullscreen player">\n'
    '          <Link href="/verses" className="btn">Open \u2197</Link>\n'
    '        </Row>'
)
patch_file("src/components/SettingsPanel.tsx", OLD_STUDIO_ROW, NEW_STUDIO_ROW,
           "add verse-studio settings row")


# ═════════════════════════════════════════════════════════════
# 8. APPEND CSS
# ═════════════════════════════════════════════════════════════
VERSE_STUDIO_CSS = r'''
/* ========== Verse Studio: editor (neomorphic) ========== */
.vs-editor .vs-verse-row {
  display: grid;
  grid-template-columns: 1fr 1fr auto;
  gap: .75rem;
  margin-bottom: .85rem;
  align-items: stretch;
}
.vs-editor .vs-verse-row textarea {
  width: 100%;
  min-height: 96px;
  padding: .85rem 1rem;
  border-radius: 14px;
  border: none;
  background: var(--bg);
  box-shadow: var(--shadow-inset-sm);
  color: var(--text-primary);
  font-family: "UthmanicHafs","Amiri","Scheherazade New",serif;
  font-size: 1.15rem;
  line-height: 1.75;
  outline: none;
  resize: vertical;
  direction: rtl;
  text-align: right;
}
.vs-editor .vs-verse-row textarea[data-role="translation"] {
  font-family: "Inter","Segoe UI",system-ui,sans-serif;
  font-size: .95rem;
  line-height: 1.6;
  direction: ltr;
  text-align: left;
}
.vs-editor .vs-verse-actions {
  display: flex;
  flex-direction: column;
  gap: .35rem;
  justify-content: center;
}
.vs-editor .vs-verse-actions button {
  width: 2.5rem;
  height: 2.5rem;
  border-radius: 11px;
  border: none;
  background: var(--bg);
  box-shadow: var(--shadow-soft);
  color: var(--text-primary);
  cursor: pointer;
  font-size: .95rem;
  font-weight: 700;
  transition: box-shadow .15s ease, transform .15s ease;
}
.vs-editor .vs-verse-actions button:hover:not(:disabled) { transform: translateY(-1px); }
.vs-editor .vs-verse-actions button:active:not(:disabled) { box-shadow: var(--shadow-pressed); }
.vs-editor .vs-verse-actions button:disabled { opacity: .35; cursor: not-allowed; }
.vs-editor .vs-verse-actions button.vs-danger { color: #c53030; }
[data-theme="dark"] .vs-editor .vs-verse-actions button.vs-danger,
[data-theme="black"] .vs-editor .vs-verse-actions button.vs-danger { color: #ff7a7a; }

.vs-editor .vs-toolbar {
  display: flex; gap: .6rem; flex-wrap: wrap; align-items: center; margin-top: 1rem;
}
.vs-editor .vs-fetch {
  display: flex; gap: .6rem; align-items: center; flex-wrap: wrap; margin-top: 1rem;
  padding-top: 1rem; border-top: 1px solid rgba(163,177,198,.15);
}
.vs-editor .vs-fetch-hint {
  color: var(--text-muted); font-size: .82rem; direction: ltr;
}
.vs-editor .vs-fetch input {
  padding: .65rem 1rem; border: none; border-radius: 11px;
  background: var(--bg); box-shadow: var(--shadow-inset-sm);
  color: var(--text-primary); font-size: .9rem; width: 140px;
  outline: none; direction: ltr;
}

/* ========== Verse Studio: fullscreen OLED player ========== */
.vs-player {
  position: fixed; inset: 0;
  background: #000; color: #fff;
  z-index: 500;
  display: flex; flex-direction: column;
  overflow: hidden;
  padding-right: 0;
  transition: padding-right .32s cubic-bezier(.4,0,.2,1);
  font-family: "Inter","Segoe UI",system-ui,sans-serif;
}
.vs-player[data-settings-open="true"] { padding-right: 420px; }

.vs-player-main {
  position: relative;
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: auto;
}
.vs-player-verse {
  max-width: 1100px;
  width: 100%;
  display: flex;
  flex-direction: column;
  align-items: stretch;
  animation: vsVerseFade .28s ease;
}
@keyframes vsVerseFade {
  from { opacity: 0; transform: translateY(4px); }
  to   { opacity: 1; transform: translateY(0); }
}
.vs-arabic, .vs-translation {
  margin: 0;
  word-break: break-word;
  overflow-wrap: break-word;
  white-space: pre-wrap;
}
.vs-sep { display: flex; align-items: center; justify-content: center; }
.vs-sep[data-style="dots"]     { font-size: 1.2em; letter-spacing: .25em; opacity: .9; }
.vs-sep[data-style="ornament"] { font-size: 1.4em; opacity: .9; }

/* chrome — hidden until hover */
.vs-chrome { opacity: 0; pointer-events: none; transition: opacity .25s ease; }
.vs-player[data-chrome="visible"] .vs-chrome { opacity: 1; pointer-events: auto; }

.vs-arrow {
  position: absolute; top: 50%; transform: translateY(-50%);
  width: 3rem; height: 3rem; border-radius: 50%;
  background: rgba(255,255,255,.06);
  border: 1px solid rgba(255,255,255,.12);
  color: #fff; font-size: 1.7rem; font-weight: 300; line-height: 1;
  cursor: pointer;
  display: flex; align-items: center; justify-content: center;
  z-index: 3;
}
.vs-arrow:hover:not(:disabled) { background: rgba(255,255,255,.14); }
.vs-arrow:disabled { opacity: .18; cursor: not-allowed; }
.vs-arrow-prev { right: 22px; }
.vs-arrow-next { left: 22px; }

.vs-top {
  position: absolute; top: 18px; left: 18px; right: 18px;
  display: flex; justify-content: space-between; z-index: 3;
  pointer-events: none;
}
.vs-top .vs-btn { pointer-events: auto; }

.vs-btn {
  width: 2.6rem; height: 2.6rem; border-radius: 50%;
  border: 1px solid rgba(255,255,255,.16);
  background: rgba(255,255,255,.06);
  color: #fff; cursor: pointer; font-size: 1rem;
  display: inline-flex; align-items: center; justify-content: center;
  transition: background .15s ease;
}
.vs-btn:hover { background: rgba(255,255,255,.16); }
.vs-btn-wide { width: auto; padding: 0 1.1rem; border-radius: 10px; font-size: .88rem; }
.vs-btn-danger { color: #ff7a7a; }

.vs-counter {
  position: absolute; bottom: 18px; left: 50%; transform: translateX(-50%);
  color: rgba(255,255,255,.5);
  font-size: .82rem; letter-spacing: .12em;
  font-variant-numeric: tabular-nums;
  z-index: 3;
}

/* ========== Verse Studio: settings drawer ========== */
.vs-settings-drawer {
  position: fixed; top: 0; right: 0; bottom: 0;
  width: 420px; max-width: 100vw;
  background: #0a0a0a;
  border-left: 1px solid #1c1c1c;
  padding: 1.4rem 1.2rem; overflow-y: auto; overscroll-behavior: contain;
  transform: translateX(100%);
  transition: transform .32s cubic-bezier(.4,0,.2,1);
  z-index: 501;
  color: #eaeaea;
  box-shadow: -14px 0 40px rgba(0,0,0,.65);
}
.vs-settings-drawer[data-open="true"] { transform: translateX(0); }

.vs-drawer-header {
  display: flex; align-items: center; justify-content: space-between;
  padding-bottom: 1rem; margin-bottom: 1rem;
  border-bottom: 1px solid #1c1c1c;
}
.vs-drawer-header h2 { font-size: 1rem; font-weight: 700; color: #fff; margin: 0; }

.vs-drawer-section { margin-bottom: 1.4rem; }
.vs-drawer-section h3 {
  font-size: .7rem; text-transform: uppercase; letter-spacing: .1em;
  color: #666; margin-bottom: .65rem;
}

.vs-row {
  display: flex; align-items: center; justify-content: space-between;
  gap: .8rem; padding: .5rem 0; border-bottom: 1px solid #161616;
}
.vs-row:last-child { border-bottom: none; }
.vs-row-label {
  font-size: .84rem; color: #cfcfcf; font-weight: 500;
  flex-shrink: 0; direction: ltr; text-align: left;
}

.vs-select {
  appearance: none; -webkit-appearance: none;
  padding: .5rem 1.7rem .5rem .8rem;
  border: 1px solid #222; border-radius: 9px;
  background-color: #121212; color: #eaeaea;
  font-size: .82rem; font-weight: 500; cursor: pointer; outline: none;
  background-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='12' height='8' viewBox='0 0 12 8'><path d='M1 1l5 5 5-5' stroke='%23888' stroke-width='2' fill='none' stroke-linecap='round'/></svg>");
  background-repeat: no-repeat;
  background-position: right .6rem center;
}

.vs-color {
  -webkit-appearance: none; appearance: none;
  width: 34px; height: 34px;
  border: 1px solid #222; border-radius: 8px;
  background: #121212; cursor: pointer; padding: 3px;
}
.vs-color::-webkit-color-swatch-wrapper { padding: 0; }
.vs-color::-webkit-color-swatch { border: none; border-radius: 5px; }
.vs-color::-moz-color-swatch { border: none; border-radius: 5px; }

.vs-slider { display: flex; align-items: center; gap: .55rem; flex: 1; min-width: 130px; }
.vs-slider input[type="range"] {
  flex: 1; -webkit-appearance: none; appearance: none;
  height: 4px; border-radius: 100px; background: #222; outline: none;
}
.vs-slider input[type="range"]::-webkit-slider-thumb {
  -webkit-appearance: none; appearance: none;
  width: 15px; height: 15px; border-radius: 50%;
  background: #fff; cursor: pointer;
}
.vs-slider input[type="range"]::-moz-range-thumb {
  width: 15px; height: 15px; border-radius: 50%;
  background: #fff; border: none; cursor: pointer;
}
.vs-slider-value {
  font-size: .72rem; color: #888; min-width: 3rem;
  text-align: right; font-variant-numeric: tabular-nums;
}

.vs-segment {
  display: inline-flex; padding: 2px; border-radius: 9px;
  background: #121212; border: 1px solid #222; gap: 2px; flex-wrap: wrap;
}
.vs-segment button {
  padding: .35rem .6rem; border: none; border-radius: 7px;
  background: transparent; color: #888;
  font-size: .74rem; font-weight: 600; cursor: pointer;
  text-transform: capitalize; transition: background .15s, color .15s;
}
.vs-segment button[data-active="true"] { background: #2a2a2a; color: #fff; }

.vs-toggle {
  position: relative; width: 2.7rem; height: 1.5rem; border-radius: 100px;
  background: #1a1a1a; border: 1px solid #222; cursor: pointer; padding: 0;
}
.vs-toggle::after {
  content: ""; position: absolute; top: 2px; left: 2px;
  width: 1.05rem; height: 1.05rem; border-radius: 50%;
  background: #888; transition: transform .2s, background .2s;
}
.vs-toggle[data-on="true"]::after {
  transform: translateX(1.15rem); background: #fff;
}

@media (max-width: 700px) {
  .vs-player[data-settings-open="true"] { padding-right: 0; }
  .vs-settings-drawer { width: 100vw; border-left: none; }
  .vs-editor .vs-verse-row { grid-template-columns: 1fr; }
  .vs-editor .vs-verse-actions { flex-direction: row; }
}
'''

append_once("src/app/globals.css", "/* ===== VERSE STUDIO =====", VERSE_STUDIO_CSS)


# ═════════════════════════════════════════════════════════════
# Summary
# ═════════════════════════════════════════════════════════════
print("")
print("Done.")
print("")
print("New route:     http://localhost:3000/verses")
print("Header link:   ReaderShell will show a book icon next to Script Studio")
print("Settings:      /settings will list a 'Verse studio' row")
print("")
print("Next step: run `npm run dev` in your project and visit /verses")