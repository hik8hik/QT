#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Q8.py — add the Verse Studio (Arabic + translation OLED viewer)
on top of the existing @quranbrain project.

- Writes ONLY the new files.
- Appends new CSS to globals.css behind a marker (idempotent).
- Patches ReaderShell.tsx and SettingsPanel.tsx to add a link.
- Never touches your existing reader, Mushaf, or Script Studio logic.
"""
import os, json

ROOT = "quran-tweed-app"          # <- same as Q7.py

def w(path, content):
    p = os.path.join(ROOT, path)
    d = os.path.dirname(p)
    if d: os.makedirs(d, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(content)
    print("  + " + path)

def patch_file(path, old, new, label):
    p = os.path.join(ROOT, path)
    if not os.path.exists(p):
        print(f"  ! {path} not found, skipping {label}")
        return
    with open(p, "r", encoding="utf-8") as f:
        c = f.read()
    if new in c:
        print(f"  = {path}: {label} already present")
        return
    if old not in c:
        print(f"  ! {path}: marker not found for {label}, skipping")
        return
    c = c.replace(old, new, 1)
    with open(p, "w", encoding="utf-8") as f:
        f.write(c)
    print(f"  + patched {path}: {label}")


# ═══════════════════════════════════════════════════════════════
# 1. Context — data + settings, both with localStorage + JSON
# ═══════════════════════════════════════════════════════════════
w("src/context/VerseStudioContext.tsx", r'''"use client";
import {
  createContext, useContext, useEffect, useState, useCallback, ReactNode,
} from "react";

export interface VerseItem { id: string; arabic: string; translation: string; }

export type SepStyle = "line" | "dots" | "ornament" | "none";
export type Align = "left" | "center" | "right";

export interface VerseSettings {
  /* Arabic */
  arabicFont: string;
  arabicSize: number;
  arabicWeight: number;
  arabicLineHeight: number;
  arabicLetterSpacing: number;
  arabicColor: string;
  arabicAlign: Align;
  /* Translation */
  translationFont: string;
  translationSize: number;
  translationWeight: number;
  translationLineHeight: number;
  translationLetterSpacing: number;
  translationColor: string;
  translationAlign: Align;
  /* Separator */
  separatorStyle: SepStyle;
  separatorColor: string;
  separatorWidth: number;
  separatorGap: number;
  /* Layout */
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
    arabic: "بِسْمِ ٱللَّهِ ٱلرَّحْمَـٰنِ ٱلرَّحِيمِ",
    translation: "In the name of Allah, the Entirely Merciful, the Especially Merciful.",
  }];
}

interface CtxValue {
  verses: VerseItem[];
  addVerse: () => void;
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
  verses: [], addVerse: () => {}, updateVerse: () => {}, removeVerse: () => {}, moveVerse: () => {},
  settings: VERSE_SETTINGS_DEFAULTS,
  updateSettings: () => {}, resetSettings: () => {}, resetAll: () => {},
  exportJSON: () => "", importJSON: () => ({ ok: false }), hydrated: false,
});

export function VerseStudioProvider({ children }: { children: ReactNode }) {
  const [verses, setVerses] = useState<VerseItem[]>(sampleVerses);
  const [settings, setSettings] = useState<VerseSettings>(VERSE_SETTINGS_DEFAULTS);
  const [hydrated, setHydrated] = useState(false);

  /* hydrate */
  useEffect(() => {
    try {
      const rawV = localStorage.getItem(VERSES_KEY);
      if (rawV) {
        const parsed = JSON.parse(rawV);
        if (Array.isArray(parsed) && parsed.length) {
          setVerses(parsed.map((v: any) => ({
            id: v?.id || newId(),
            arabic: typeof v?.arabic === "string" ? v.arabic : "",
            translation: typeof v?.translation === "string" ? v.translation : "",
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

  /* persist */
  useEffect(() => {
    if (!hydrated) return;
    try { localStorage.setItem(VERSES_KEY, JSON.stringify(verses)); } catch {}
  }, [verses, hydrated]);

  useEffect(() => {
    if (!hydrated) return;
    try { localStorage.setItem(SETTINGS_KEY, JSON.stringify(settings)); } catch {}
  }, [settings, hydrated]);

  const addVerse = useCallback(() => {
    setVerses((vs) => [...vs, { id: newId(), arabic: "", translation: "" }]);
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
      [copy[i], copy[j]] = [copy[j], copy[i]];
      return copy;
    });
  }, []);
  const updateSettings = useCallback((p: Partial<VerseSettings>) => {
    setSettings((s) => ({ ...s, ...p }));
  }, []);
  const resetSettings = useCallback(() => setSettings(VERSE_SETTINGS_DEFAULTS), []);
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