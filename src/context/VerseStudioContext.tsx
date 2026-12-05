"use client";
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
