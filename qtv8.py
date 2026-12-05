#!/usr/bin/env python3
"""
patch_studio.py
---------------
Adds a "Film Studio" feature to an existing Next.js (App Router, TS) project.

Run from the project root:
    python patch_studio.py

Then:
    npm run dev
    open http://localhost:3000/studio

Idempotent: existing files are skipped; patches are only applied once.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).parent.resolve()
SRC = (ROOT / "src").exists()
APP = "src/app" if SRC else "app"
LIB = "src/lib" if SRC else "lib"
COMP = "src/components" if SRC else "components"


def ensure(p: Path) -> None:
    p.mkdir(parents=True, exist_ok=True)


def write(rel: str, content: str, force: bool = False) -> bool:
    p = ROOT / rel
    ensure(p.parent)
    if p.exists() and not force:
        print(f"  SKIP    {rel} (already exists)")
        return False
    p.write_text(content, encoding="utf-8")
    print(f"  WROTE   {rel}")
    return True


def append(rel: str, marker: str, content: str) -> bool:
    p = ROOT / rel
    if not p.exists():
        print(f"  SKIP    {rel} (file missing)")
        return False
    txt = p.read_text(encoding="utf-8")
    if marker in txt:
        print(f"  SKIP    {rel} (already patched)")
        return False
    p.write_text(txt.rstrip() + "\n\n" + content + "\n", encoding="utf-8")
    print(f"  PATCHED {rel}")
    return True


# --------------------------------------------------------------------------
# 1. lib/captions.ts
# --------------------------------------------------------------------------
CAPTIONS_TS = r"""export type Caption = { start: number; end: number; text: string };

const INLINE_TS = /<\d{1,2}:\d{2}:\d{2}[.,]\d{1,3}>/g;
const HTML_TAG = /<[^>]*>/g;

function cleanText(s: string): string {
  return s
    .replace(INLINE_TS, "")
    .replace(HTML_TAG, "")
    .replace(/\s+/g, " ")
    .trim();
}

function parseTimestamp(s: string): number {
  const parts = s.trim().split(":");
  let h = 0, m = 0, sec = 0;
  if (parts.length === 3) {
    h = parseFloat(parts[0]);
    m = parseFloat(parts[1]);
    sec = parseFloat(parts[2].replace(",", "."));
  } else if (parts.length === 2) {
    m = parseFloat(parts[0]);
    sec = parseFloat(parts[1].replace(",", "."));
  } else {
    return NaN;
  }
  return h * 3600 + m * 60 + sec;
}

export function parseSRT(content: string): Caption[] {
  const caps: Caption[] = [];
  const blocks = content.replace(/\r\n/g, "\n").split(/\n\s*\n/);
  const tsRe = /(\d{1,2}:\d{2}:\d{2}[.,]\d{1,3})\s*-->\s*(\d{1,2}:\d{2}:\d{2}[.,]\d{1,3})/;
  for (const block of blocks) {
    const lines = block.split("\n").map((l) => l.trim()).filter(Boolean);
    if (!lines.length) continue;
    let tsIdx = -1;
    for (let i = 0; i < lines.length; i++) {
      if (tsRe.test(lines[i])) { tsIdx = i; break; }
    }
    if (tsIdx === -1) continue;
    const m = lines[tsIdx].match(tsRe);
    if (!m) continue;
    const start = parseTimestamp(m[1]);
    const end = parseTimestamp(m[2]);
    const text = cleanText(lines.slice(tsIdx + 1).join(" "));
    if (isFinite(start) && isFinite(end) && end > start && text) {
      caps.push({ start, end, text });
    }
  }
  caps.sort((a, b) => a.start - b.start);
  return caps;
}

export function parseSBV(content: string): Caption[] {
  const caps: Caption[] = [];
  const lines = content.replace(/\r\n/g, "\n").split("\n");
  const tsRe = /^(\d{1,2}:\d{2}:\d{2}\.\d{1,3})\s*,\s*(\d{1,2}:\d{2}:\d{2}\.\d{1,3})\s*$/;
  let i = 0;
  while (i < lines.length) {
    const line = lines[i].trim();
    const m = line.match(tsRe);
    if (!m) { i++; continue; }
    const start = parseTimestamp(m[1]);
    const end = parseTimestamp(m[2]);
    const textLines: string[] = [];
    i++;
    while (i < lines.length && lines[i].trim() !== "") {
      textLines.push(lines[i]);
      i++;
    }
    const text = cleanText(textLines.join(" "));
    if (isFinite(start) && isFinite(end) && end > start && text) {
      caps.push({ start, end, text });
    }
  }
  caps.sort((a, b) => a.start - b.start);
  return caps;
}

export function parseCaptions(filename: string, content: string): Caption[] {
  const ext = filename.toLowerCase().split(".").pop() || "";
  if (ext === "srt") return parseSRT(content);
  if (ext === "sbv") return parseSBV(content);
  const a = parseSRT(content);
  return a.length ? a : parseSBV(content);
}
"""


# --------------------------------------------------------------------------
# 2. lib/arabic.ts
# --------------------------------------------------------------------------
ARABIC_TS = r"""const TASHKEEL = /[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u08D3-\u08E1]/g;
const TATWEEL = /\u0640/g;
const NON_ARABIC = /[^\u0621-\u064A\u0660-\u0669\u06F0-\u06F9\s]/g;

export function normalizeArabic(text: string): string {
  return text
    .replace(TASHKEEL, "")
    .replace(TATWEEL, "")
    .replace(/\u0625|\u0623|\u0622|\u0671/g, "\u0627")
    .replace(/\u0649/g, "\u064A")
    .replace(NON_ARABIC, "")
    .replace(/\s+/g, " ")
    .trim();
}

const ARABIC_DIGITS = "٠١٢٣٤٥٦٧٨٩";
const EXT_ARABIC_DIGITS = "۰۱۲۳۴۵۶۷۸۹";

function toLatinDigits(s: string): string {
  return s
    .replace(/[٠-٩]/g, (d) => String(ARABIC_DIGITS.indexOf(d)))
    .replace(/[۰-۹]/g, (d) => String(EXT_ARABIC_DIGITS.indexOf(d)));
}

export function detectReference(
  text: string,
): { chapter: number; from: number; to: number } | null {
  const normalized = toLatinDigits(text);
  const m = normalized.match(
    /(?:^|[\[\(\s])(\d{1,3})\s*[:：]\s*(\d{1,3})(?:\s*[-–—]\s*(\d{1,3}))?/,
  );
  if (!m) return null;
  const chapter = parseInt(m[1], 10);
  const from = parseInt(m[2], 10);
  const to = m[3] ? parseInt(m[3], 10) : from;
  if (chapter < 1 || chapter > 114) return null;
  if (from < 1 || from > 286) return null;
  if (to < from || to > 286) return null;
  return { chapter, from, to };
}
"""


# --------------------------------------------------------------------------
# 3. lib/wordTiming.ts
# --------------------------------------------------------------------------
WORDTIMING_TS = r"""export type WordTiming = { word: string; start: number; end: number };

export function estimateWordTimes(
  text: string,
  start: number,
  end: number,
): WordTiming[] {
  const words = text.split(/\s+/).filter(Boolean);
  if (!words.length) return [];
  const weights = words.map((w) => Math.max(1, w.length));
  const totalW = weights.reduce((a, b) => a + b, 0);
  const duration = Math.max(0, end - start);
  const out: WordTiming[] = [];
  let cursor = start;
  for (let i = 0; i < words.length; i++) {
    const w = (weights[i] / totalW) * duration;
    out.push({ word: words[i], start: cursor, end: cursor + w });
    cursor += w;
  }
  return out;
}
"""


# --------------------------------------------------------------------------
# 4. lib/match.ts
# --------------------------------------------------------------------------
MATCH_TS = r"""import { normalizeArabic } from "./arabic";

export type AyahMap = Record<number, { text: string; translation: string }>;

export type MatchResult = {
  verseKey: string | null;
  text: string;
  translation: string | null;
  confidence: number;
};

function bigrams(s: string): Map<string, number> {
  const m = new Map<string, number>();
  for (let i = 0; i < s.length - 1; i++) {
    const bg = s.slice(i, i + 2);
    m.set(bg, (m.get(bg) || 0) + 1);
  }
  return m;
}

export function similarity(a: string, b: string): number {
  if (!a || !b) return 0;
  if (a === b) return 1;
  const A = bigrams(a);
  const B = bigrams(b);
  let inter = 0, totalA = 0, totalB = 0;
  for (const v of A.values()) totalA += v;
  for (const v of B.values()) totalB += v;
  const [small, large] = A.size < B.size ? [A, B] : [B, A];
  for (const [bg, count] of small) {
    const other = large.get(bg);
    if (other) inter += Math.min(count, other);
  }
  return (2 * inter) / (totalA + totalB || 1);
}

export function matchToSurah(
  captionText: string,
  chapter: number,
  ayahs: AyahMap,
): MatchResult {
  const nc = normalizeArabic(captionText);
  const nums = Object.keys(ayahs).map(Number).sort((a, b) => a - b);
  const norm = new Map<number, string>();
  for (const n of nums) norm.set(n, normalizeArabic(ayahs[n].text));

  let best = { score: 0, from: 0, to: 0 };
  for (let wi = 0; wi < nums.length; wi++) {
    for (const size of [1, 2, 3]) {
      if (wi + size > nums.length) continue;
      const wn = nums.slice(wi, wi + size);
      const combined = wn.map((n) => norm.get(n)!).join(" ");
      const score = similarity(nc, combined);
      if (score > best.score) {
        best = { score, from: wn[0], to: wn[wn.length - 1] };
      }
    }
  }

  if (best.score >= 0.40) {
    const verseKey =
      best.from === best.to
        ? `${chapter}:${best.from}`
        : `${chapter}:${best.from}-${best.to}`;
    const texts: string[] = [];
    const translations: string[] = [];
    for (let n = best.from; n <= best.to; n++) {
      const a = ayahs[n];
      if (a) {
        texts.push(a.text);
        if (a.translation) translations.push(a.translation);
      }
    }
    return {
      verseKey,
      text: texts.join(" "),
      translation: translations.length ? translations.join(" ") : null,
      confidence: best.score,
    };
  }

  return {
    verseKey: null,
    text: captionText,
    translation: null,
    confidence: best.score,
  };
}
"""


# --------------------------------------------------------------------------
# 5. lib/quranCache.ts
# --------------------------------------------------------------------------
QURANCACHE_TS = r"""import { promises as fs } from "fs";
import path from "path";

const CACHE_DIR = path.join(process.cwd(), ".quran-cache");
const TTL_MS = 30 * 24 * 60 * 60 * 1000;
const FETCH_TIMEOUT = 30_000;
const MAX_RETRIES = 3;

export type AyahEntry = { text: string; translation: string };

async function ensureDir() {
  try {
    await fs.mkdir(CACHE_DIR, { recursive: true });
  } catch {}
}

function cacheKey(kind: string, key: string, editions: string[]): string {
  const ed = editions.slice().sort().join(",");
  const edHash = Buffer.from(ed).toString("hex").slice(0, 16);
  const safeKey = key.replace(/[^a-zA-Z0-9._-]/g, "_");
  return `${kind}__${safeKey}__${edHash}.json`;
}

async function readCache<T>(file: string): Promise<T | null> {
  try {
    const full = path.join(CACHE_DIR, file);
    const stat = await fs.stat(full);
    if (Date.now() - stat.mtimeMs > TTL_MS) return null;
    return JSON.parse(await fs.readFile(full, "utf-8")) as T;
  } catch {
    return null;
  }
}

async function writeCache<T>(file: string, data: T): Promise<void> {
  await ensureDir();
  try {
    await fs.writeFile(path.join(CACHE_DIR, file), JSON.stringify(data), "utf-8");
  } catch {}
}

async function fetchJson(url: string): Promise<unknown> {
  let lastErr: unknown;
  for (let attempt = 0; attempt < MAX_RETRIES; attempt++) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), FETCH_TIMEOUT);
    try {
      const res = await fetch(url, { signal: controller.signal });
      clearTimeout(timer);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return await res.json();
    } catch (e) {
      clearTimeout(timer);
      lastErr = e;
      if (attempt < MAX_RETRIES - 1) {
        await new Promise((r) => setTimeout(r, 250 * Math.pow(2, attempt)));
      }
    }
  }
  throw lastErr;
}

export async function getSurah(
  number: number,
  editions: string[],
): Promise<Record<number, AyahEntry>> {
  const file = cacheKey("surah", String(number), editions);
  const cached = await readCache<Record<number, AyahEntry>>(file);
  if (cached) return cached;

  const all = ["quran-uthmani", ...editions];
  const url = `https://api.alquran.cloud/v1/surah/${number}/editions/${all.join(",")}`;
  const json = (await fetchJson(url)) as {
    data?: Array<{ ayahs: Array<{ numberInSurah: number; text: string }> }>;
  };
  if (!json.data || !json.data.length) throw new Error("No data returned");

  const primary = json.data[0];
  const rest = json.data.slice(1);
  const result: Record<number, AyahEntry> = {};

  for (const ayah of primary.ayahs) {
    const n = ayah.numberInSurah;
    const trans = rest
      .map((e) => e.ayahs.find((a) => a.numberInSurah === n)?.text)
      .filter(Boolean)
      .join(" ");
    result[n] = { text: ayah.text, translation: trans };
  }

  await writeCache(file, result);
  return result;
}

export async function getAyah(
  key: string,
  editions: string[],
): Promise<AyahEntry | null> {
  const file = cacheKey("ayah", key, editions);
  const cached = await readCache<AyahEntry>(file);
  if (cached) return cached;

  const [chapter, verse] = key.split(":");
  if (!chapter || !verse) return null;

  const all = ["quran-uthmani", ...editions];
  const url = `https://api.alquran.cloud/v1/ayah/${chapter}:${verse}/editions/${all.join(",")}`;
  const json = (await fetchJson(url)) as { data?: Array<{ text: string }> };
  if (!json.data || !json.data.length) return null;

  const result: AyahEntry = {
    text: json.data[0].text,
    translation: json.data.slice(1).map((d) => d.text).join(" "),
  };
  await writeCache(file, result);
  return result;
}
"""


# --------------------------------------------------------------------------
# 6. lib/studioTypes.ts
# --------------------------------------------------------------------------
STUDIOTYPES_TS = r"""export type Segment = {
  start: number;
  end: number;
  text: string;
  verseKey: string | null;
  translation: string | null;
  confidence?: number;
  words: { word: string; start: number; end: number }[];
};

export type ViewMode = "upload" | "edit" | "play";
"""


# --------------------------------------------------------------------------
# 7. API route: surah
# --------------------------------------------------------------------------
API_SURAH_TS = r"""import { NextResponse } from "next/server";
import { getSurah } from "@/lib/quranCache";

export async function GET(
  request: Request,
  { params }: { params: Promise<{ number: string }> },
) {
  const { number } = await params;
  const n = parseInt(number, 10);
  if (!Number.isFinite(n) || n < 1 || n > 114) {
    return NextResponse.json({ error: "Invalid surah number" }, { status: 400 });
  }
  const url = new URL(request.url);
  const editions = (url.searchParams.get("editions") || "en.sahih,en.pickthall")
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
  try {
    const ayahs = await getSurah(n, editions);
    return NextResponse.json({ ayahs });
  } catch {
    return NextResponse.json(
      { error: "Quran API unavailable", ayahs: {} },
      { status: 502 },
    );
  }
}
"""


# --------------------------------------------------------------------------
# 8. API route: ayah
# --------------------------------------------------------------------------
API_AYAH_TS = r"""import { NextResponse } from "next/server";
import { getAyah } from "@/lib/quranCache";

export async function GET(
  request: Request,
  { params }: { params: Promise<{ key: string }> },
) {
  const { key } = await params;
  const url = new URL(request.url);
  const editions = (url.searchParams.get("editions") || "en.sahih")
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
  try {
    const ayah = await getAyah(key, editions);
    if (!ayah) return NextResponse.json({ error: "Not found" }, { status: 404 });
    return NextResponse.json(ayah);
  } catch {
    return NextResponse.json({ error: "Quran API unavailable" }, { status: 502 });
  }
}
"""


# --------------------------------------------------------------------------
# 9. Studio page (server component)
# --------------------------------------------------------------------------
STUDIO_PAGE_TSX = r"""import dynamic from "next/dynamic";

const StudioClient = dynamic(() => import("./StudioClient"));

export const metadata = { title: "Film Studio" };

export default function StudioPage() {
  return (
    <>
      <link rel="preconnect" href="https://fonts.googleapis.com" />
      <link
        rel="preconnect"
        href="https://fonts.gstatic.com"
        crossOrigin="anonymous"
      />
      <link
        href="https://fonts.googleapis.com/css2?family=Amiri+Quran&family=Scheherazade+New:wght@400;700&family=Noto+Naskh+Arabic:wght@400;700&family=Reem+Kufi:wght@400;700&display=swap"
        rel="stylesheet"
      />
      <StudioClient />
    </>
  );
}
"""


# --------------------------------------------------------------------------
# 10. StudioClient
# --------------------------------------------------------------------------
STUDIO_CLIENT_TSX = r""""use client";
import { useCallback, useEffect, useState } from "react";
import type { Segment, ViewMode } from "@/lib/studioTypes";
import { UploadView } from "./upload/UploadView";
import { EditTimelineView } from "./edit/EditTimelineView";
import { PlayerView } from "./play/PlayerView";
import { DEFAULT_STYLE, type PlayerStyle } from "./play/StylePanel";

const STORAGE_KEY = "studio:lastTimeline";

type Stored = { segments: Segment[]; style: PlayerStyle };

export default function StudioClient() {
  const [view, setView] = useState<ViewMode>("upload");
  const [segments, setSegments] = useState<Segment[]>([]);
  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  const [style, setStyle] = useState<PlayerStyle>(DEFAULT_STYLE);

  useEffect(() => {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return;
      const parsed = JSON.parse(raw) as Stored;
      if (parsed.segments?.length) setSegments(parsed.segments);
      if (parsed.style) setStyle({ ...DEFAULT_STYLE, ...parsed.style });
    } catch {}
  }, []);

  useEffect(() => {
    if (!segments.length) return;
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify({ segments, style }));
    } catch {}
  }, [segments, style]);

  const handleDone = useCallback(
    (segs: Segment[], audio: string | null, play: boolean) => {
      setSegments(segs);
      setAudioUrl(audio);
      setView(play ? "play" : "edit");
    },
    [],
  );

  const clearSaved = useCallback(() => {
    try {
      localStorage.removeItem(STORAGE_KEY);
    } catch {}
    setSegments([]);
    setAudioUrl(null);
    setView("upload");
  }, []);

  if (view === "upload") {
    return <UploadView onDone={handleDone} onClearSaved={clearSaved} />;
  }
  if (view === "edit") {
    return (
      <EditTimelineView
        segments={segments}
        onSave={setSegments}
        onPlay={() => setView("play")}
        onBack={() => setView("upload")}
      />
    );
  }
  return (
    <PlayerView
      segments={segments}
      audioUrl={audioUrl}
      initialStyle={style}
      onBackToUpload={() => setView("upload")}
      onBackToEdit={() => setView("edit")}
      onStyleChange={setStyle}
    />
  );
}
"""


# --------------------------------------------------------------------------
# 11. UploadView
# --------------------------------------------------------------------------
UPLOAD_TSX = r""""use client";
import { useState } from "react";
import type { CSSProperties, ReactNode } from "react";
import type { Segment } from "@/lib/studioTypes";
import { parseCaptions } from "@/lib/captions";
import { matchToSurah, type AyahMap } from "@/lib/match";
import { estimateWordTimes } from "@/lib/wordTiming";
import { detectReference } from "@/lib/arabic";

type Props = {
  onDone: (segments: Segment[], audioUrl: string | null, play: boolean) => void;
  onClearSaved: () => void;
};

const DEMO_SRT = `1
00:00:00,000 --> 00:00:06,000
بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ

2
00:00:06,500 --> 00:00:10,000
الْحَمْدُ لِلَّهِ رَبِّ الْعَالَمِينَ

3
00:00:10,500 --> 00:00:14,000
الرَّحْمَٰنِ الرَّحِيمِ

4
00:00:14,500 --> 00:00:18,000
مَالِكِ يَوْمِ الدِّينِ

5
00:00:18,500 --> 00:00:22,000
إِيَّاكَ نَعْبُدُ وَإِيَّاكَ نَسْتَعِينُ

6
00:00:22,500 --> 00:00:26,000
اهْدِنَا الصِّرَاطَ الْمُسْتَقِيمَ

7
00:00:26,500 --> 00:00:31,000
صِرَاطَ الَّذِينَ أَنْعَمْتَ عَلَيْهِمْ غَيْرِ الْمَغْضُوبِ عَلَيْهِمْ وَلَا الضَّالِّينَ
`;

function readFileAsText(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const r = new FileReader();
    r.onload = () => resolve(String(r.result || ""));
    r.onerror = () => reject(r.error);
    r.readAsText(file, "utf-8");
  });
}

async function fetchSurah(
  number: number,
  editions: string,
): Promise<AyahMap | null> {
  try {
    const res = await fetch(
      `/api/quran/surah/${number}?editions=${encodeURIComponent(editions)}`,
    );
    if (!res.ok) return null;
    const data = await res.json();
    return (data.ayahs as AyahMap) || null;
  } catch {
    return null;
  }
}

export function UploadView({ onDone, onClearSaved }: Props) {
  const [captionFile, setCaptionFile] = useState<File | null>(null);
  const [audioFile, setAudioFile] = useState<File | null>(null);
  const [surah, setSurah] = useState<string>("");
  const [editions, setEditions] = useState("en.sahih,en.pickthall");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);

  const process = async (mode: "play" | "edit") => {
    setError(null);
    setInfo(null);
    if (!captionFile) {
      setError("Please choose a captions file (.srt or .sbv).");
      return;
    }
    setBusy(true);
    try {
      const text = await readFileAsText(captionFile);
      const captions = parseCaptions(captionFile.name, text);
      if (!captions.length) throw new Error("No captions found in file.");

      const surahNum = parseInt(surah, 10);
      const ayahs =
        Number.isFinite(surahNum) && surahNum >= 1 && surahNum <= 114
          ? await fetchSurah(surahNum, editions)
          : null;

      const segments: Segment[] = captions.map((c) => {
        let text = c.text;
        let verseKey: string | null = null;
        let translation: string | null = null;
        let confidence = 0;

        if (ayahs) {
          const m = matchToSurah(c.text, surahNum, ayahs);
          text = m.text;
          verseKey = m.verseKey;
          translation = m.translation;
          confidence = m.confidence;
        } else {
          const ref = detectReference(c.text);
          if (ref) {
            verseKey =
              ref.from === ref.to
                ? `${ref.chapter}:${ref.from}`
                : `${ref.chapter}:${ref.from}-${ref.to}`;
          }
        }

        return {
          start: c.start,
          end: c.end,
          text,
          verseKey,
          translation,
          confidence,
          words: estimateWordTimes(text, c.start, c.end),
        };
      });

      const audioUrl = audioFile ? URL.createObjectURL(audioFile) : null;
      onDone(segments, audioUrl, mode === "play");
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  };

  const loadDemo = async () => {
    setError(null);
    setInfo(null);
    setBusy(true);
    try {
      const captions = parseCaptions("demo.srt", DEMO_SRT);
      const ayahs = await fetchSurah(1, editions);
      const segments: Segment[] = captions.map((c) => {
        let text = c.text;
        let verseKey: string | null = null;
        let translation: string | null = null;
        let confidence = 0;
        if (ayahs) {
          const m = matchToSurah(c.text, 1, ayahs);
          text = m.text;
          verseKey = m.verseKey;
          translation = m.translation;
          confidence = m.confidence;
        }
        return {
          start: c.start,
          end: c.end,
          text,
          verseKey,
          translation,
          confidence,
          words: estimateWordTimes(text, c.start, c.end),
        };
      });
      setInfo("Al-Fatiha demo loaded.");
      onDone(segments, null, true);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Demo failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div
      style={{
        maxWidth: 720,
        margin: "40px auto",
        padding: 24,
        fontFamily: "system-ui, sans-serif",
      }}
    >
      <h1 style={{ fontSize: 28, marginBottom: 8 }}>Film Studio</h1>
      <p style={{ color: "#666", marginBottom: 24 }}>
        Upload a caption file (.srt / .sbv) and optionally an audio file. Match
        to verified Uthmani text by picking a surah.
      </p>

      <Field label="Captions file (.srt or .sbv) — required">
        <input
          type="file"
          accept=".srt,.sbv"
          onChange={(e) => setCaptionFile(e.target.files?.[0] ?? null)}
        />
      </Field>

      <Field label="Audio file (optional)">
        <input
          type="file"
          accept="audio/*"
          onChange={(e) => setAudioFile(e.target.files?.[0] ?? null)}
        />
      </Field>

      <Field label="Surah number (1–114, optional)">
        <input
          type="number"
          min={1}
          max={114}
          value={surah}
          onChange={(e) => setSurah(e.target.value)}
          style={inp}
        />
      </Field>

      <Field label="Translation editions (comma-separated)">
        <input
          type="text"
          value={editions}
          onChange={(e) => setEditions(e.target.value)}
          style={inp}
        />
      </Field>

      {error && <div style={{ color: "#b00", marginBottom: 12 }}>{error}</div>}
      {info && <div style={{ color: "#070", marginBottom: 12 }}>{info}</div>}

      <div
        style={{
          display: "flex",
          gap: 12,
          flexWrap: "wrap",
          marginTop: 16,
        }}
      >
        <button disabled={busy} onClick={() => process("play")} style={btnPrimary}>
          {busy ? "Processing…" : "▶ Process & Play"}
        </button>
        <button disabled={busy} onClick={() => process("edit")} style={btn}>
          ✎ Process & Edit Timeline
        </button>
        <button disabled={busy} onClick={loadDemo} style={btn}>
          Load Al-Fatiha demo
        </button>
        <button
          onClick={onClearSaved}
          style={{ ...btn, marginLeft: "auto", background: "#fee", borderColor: "#f99" }}
        >
          Clear saved data
        </button>
      </div>
    </div>
  );
}

function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div style={{ marginBottom: 14 }}>
      <label
        style={{ display: "block", fontSize: 13, marginBottom: 4, color: "#444" }}
      >
        {label}
      </label>
      {children}
    </div>
  );
}

const btn: CSSProperties = {
  padding: "10px 16px",
  background: "#f0f0f0",
  border: "1px solid #ccc",
  borderRadius: 8,
  cursor: "pointer",
  fontSize: 14,
};
const btnPrimary: CSSProperties = {
  ...btn,
  background: "#111",
  color: "#fff",
  borderColor: "#111",
};
const inp: CSSProperties = {
  width: "100%",
  maxWidth: 300,
  padding: 8,
  border: "1px solid #ccc",
  borderRadius: 6,
  fontSize: 14,
};
"""


# --------------------------------------------------------------------------
# 12. EditTimelineView
# --------------------------------------------------------------------------
EDIT_TSX = r""""use client";
import { useMemo, useState } from "react";
import type { CSSProperties } from "react";
import type { Segment } from "@/lib/studioTypes";
import { estimateWordTimes } from "@/lib/wordTiming";

type Props = {
  segments: Segment[];
  onSave: (segments: Segment[]) => void;
  onPlay: () => void;
  onBack: () => void;
};

const PAGE_SIZE = 100;

export function EditTimelineView({ segments, onSave, onPlay, onBack }: Props) {
  const [rows, setRows] = useState<Segment[]>(() => segments.map((s) => ({ ...s })));
  const [page, setPage] = useState(0);
  const totalPages = Math.max(1, Math.ceil(rows.length / PAGE_SIZE));

  const visible = useMemo(
    () => rows.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE),
    [rows, page],
  );

  const update = (idx: number, patch: Partial<Segment>) => {
    setRows((prev) => prev.map((s, i) => (i === idx ? { ...s, ...patch } : s)));
  };

  const remove = (idx: number) => {
    setRows((prev) => prev.filter((_, i) => i !== idx));
  };

  const save = () => {
    const cleaned = rows
      .filter((s) => s.end > s.start && s.text.trim())
      .map((s) => ({ ...s, words: estimateWordTimes(s.text, s.start, s.end) }));
    onSave(cleaned);
  };

  return (
    <div style={{ padding: 20, fontFamily: "system-ui, sans-serif", fontSize: 13 }}>
      <div
        style={{
          display: "flex",
          gap: 12,
          marginBottom: 16,
          alignItems: "center",
          flexWrap: "wrap",
        }}
      >
        <button onClick={onBack} style={btn}>← Back to Upload</button>
        <button onClick={save} style={{ ...btn, background: "#2a7", color: "#fff" }}>
          💾 Save
        </button>
        <button onClick={onPlay} style={{ ...btn, background: "#25a", color: "#fff" }}>
          ▶ Play without saving
        </button>
        <span style={{ marginLeft: "auto", color: "#666" }}>
          {rows.length} segments
        </span>
      </div>

      <div
        style={{
          overflow: "auto",
          maxHeight: "calc(100vh - 160px)",
          border: "1px solid #ddd",
          borderRadius: 8,
        }}
      >
        <table style={{ width: "100%", borderCollapse: "collapse" }}>
          <thead style={{ position: "sticky", top: 0, background: "#f5f5f5", zIndex: 1 }}>
            <tr>
              <th style={th}>#</th>
              <th style={th}>Start (s)</th>
              <th style={th}>End (s)</th>
              <th style={th}>Arabic text</th>
              <th style={th}>Verse</th>
              <th style={th}>Del</th>
            </tr>
          </thead>
          <tbody>
            {visible.map((seg, vi) => {
              const idx = page * PAGE_SIZE + vi;
              return (
                <tr key={idx} style={{ borderTop: "1px solid #eee" }}>
                  <td style={td}>{idx + 1}</td>
                  <td style={td}>
                    <input
                      type="number"
                      step="0.001"
                      min="0"
                      value={seg.start}
                      onChange={(e) => update(idx, { start: Number(e.target.value) })}
                      style={numInp}
                    />
                  </td>
                  <td style={td}>
                    <input
                      type="number"
                      step="0.001"
                      min="0"
                      value={seg.end}
                      onChange={(e) => update(idx, { end: Number(e.target.value) })}
                      style={numInp}
                    />
                  </td>
                  <td style={td}>
                    <textarea
                      dir="rtl"
                      lang="ar"
                      value={seg.text}
                      onChange={(e) => update(idx, { text: e.target.value })}
                      rows={2}
                      style={{
                        ...numInp,
                        fontFamily: "'Amiri Quran', 'Noto Naskh Arabic', serif",
                        fontSize: 16,
                        width: "100%",
                      }}
                    />
                  </td>
                  <td style={{ ...td, color: "#666", whiteSpace: "nowrap" }}>
                    {seg.verseKey || "—"}
                  </td>
                  <td style={td}>
                    <button onClick={() => remove(idx)} style={btn} aria-label="Delete row">
                      🗑
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {totalPages > 1 && (
        <div style={{ marginTop: 12, display: "flex", gap: 8, alignItems: "center" }}>
          <button
            onClick={() => setPage((p) => Math.max(0, p - 1))}
            disabled={page === 0}
            style={btn}
          >
            ← Prev
          </button>
          <span>
            Page {page + 1} / {totalPages}
          </span>
          <button
            onClick={() => setPage((p) => Math.min(totalPages - 1, p + 1))}
            disabled={page >= totalPages - 1}
            style={btn}
          >
            Next →
          </button>
        </div>
      )}
    </div>
  );
}

const btn: CSSProperties = {
  padding: "6px 12px",
  background: "#eee",
  border: "1px solid #ccc",
  borderRadius: 6,
  cursor: "pointer",
};
const th: CSSProperties = {
  padding: 8,
  textAlign: "left",
  fontSize: 12,
  color: "#333",
  borderBottom: "1px solid #ddd",
};
const td: CSSProperties = { padding: 6, verticalAlign: "top" };
const numInp: CSSProperties = {
  padding: 4,
  border: "1px solid #ccc",
  borderRadius: 4,
  fontSize: 12,
};
"""


# --------------------------------------------------------------------------
# 13. usePlayerClock
# --------------------------------------------------------------------------
CLOCK_TS = r""""use client";
import { useCallback, useEffect, useRef, useState } from "react";

type Opts = {
  totalDuration: number;
  audioEl: HTMLAudioElement | null;
  playing: boolean;
  speed: number;
  onEnded?: () => void;
};

export function usePlayerClock({
  totalDuration,
  audioEl,
  playing,
  speed,
  onEnded,
}: Opts) {
  const [currentTime, setCurrentTime] = useState(0);
  const timeRef = useRef(0);
  const rafRef = useRef<number | null>(null);
  const lastRef = useRef<number | null>(null);
  const endedRef = useRef(false);

  const onEndedRef = useRef(onEnded);
  useEffect(() => {
    onEndedRef.current = onEnded;
  }, [onEnded]);

  useEffect(() => {
    if (!audioEl) return;
    const sync = () => {
      timeRef.current = audioEl.currentTime;
      setCurrentTime(audioEl.currentTime);
    };
    const onEnd = () => {
      if (!endedRef.current) {
        endedRef.current = true;
        onEndedRef.current?.();
      }
    };
    audioEl.addEventListener("timeupdate", sync);
    audioEl.addEventListener("seeked", sync);
    audioEl.addEventListener("ended", onEnd);
    return () => {
      audioEl.removeEventListener("timeupdate", sync);
      audioEl.removeEventListener("seeked", sync);
      audioEl.removeEventListener("ended", onEnd);
    };
  }, [audioEl]);

  useEffect(() => {
    if (!playing) {
      if (rafRef.current) cancelAnimationFrame(rafRef.current);
      rafRef.current = null;
      lastRef.current = null;
      return;
    }
    endedRef.current = false;
    const tick = (t: number) => {
      if (lastRef.current == null) lastRef.current = t;
      const delta = (t - lastRef.current) / 1000;
      lastRef.current = t;

      if (audioEl) {
        timeRef.current = audioEl.currentTime;
        setCurrentTime(audioEl.currentTime);
        if (audioEl.ended || audioEl.currentTime >= totalDuration) {
          if (!endedRef.current) {
            endedRef.current = true;
            onEndedRef.current?.();
          }
        }
      } else {
        let next = timeRef.current + delta * speed;
        if (next >= totalDuration) {
          next = totalDuration;
          timeRef.current = next;
          setCurrentTime(next);
          if (!endedRef.current) {
            endedRef.current = true;
            onEndedRef.current?.();
          }
          return;
        }
        timeRef.current = next;
        setCurrentTime(next);
      }
      rafRef.current = requestAnimationFrame(tick);
    };
    rafRef.current = requestAnimationFrame(tick);
    return () => {
      if (rafRef.current) cancelAnimationFrame(rafRef.current);
      rafRef.current = null;
      lastRef.current = null;
    };
  }, [playing, audioEl, speed, totalDuration]);

  const seek = useCallback(
    (t: number) => {
      const clamped = Math.max(0, Math.min(totalDuration, t));
      timeRef.current = clamped;
      setCurrentTime(clamped);
      if (audioEl) {
        try {
          audioEl.currentTime = clamped;
        } catch {}
      }
    },
    [audioEl, totalDuration],
  );

  return { currentTime, seek };
}
"""


# --------------------------------------------------------------------------
# 14. StylePanel
# --------------------------------------------------------------------------
STYLE_TSX = r""""use client";
import type { CSSProperties, ReactNode } from "react";

export type ThemePreset = "dark" | "night" | "sepia" | "light" | "gold";
export type LayoutMode = "highlight" | "cumulative" | "single";

export type PlayerStyle = {
  theme: ThemePreset;
  fontFamily: string;
  fontSize: number;
  lineHeight: number;
  verseColor: string;
  spokenColor: string;
  translationColor: string;
  bgColor: string;
  layout: LayoutMode;
  separator: string;
  wordByWord: boolean;
  showTranslation: boolean;
  speed: number;
};

export const FONT_OPTIONS: { label: string; value: string }[] = [
  { label: "Amiri Quran", value: "'Amiri Quran', serif" },
  { label: "Scheherazade New", value: "'Scheherazade New', serif" },
  { label: "Noto Naskh Arabic", value: "'Noto Naskh Arabic', serif" },
  { label: "Reem Kufi", value: "'Reem Kufi', sans-serif" },
  { label: "Uthmanic Hafs", value: "'UthmanicHafs', serif" },
  { label: "KFGQPC HAFS Uthmanic Script", value: "'KFGQPC HAFS Uthmanic Script', serif" },
  { label: "IndoPak Nastaleeq", value: "'IndoPak Nastaleeq', serif" },
  { label: "QCF V2", value: "'QCF V2', serif" },
];

export const SEPARATORS: { label: string; value: string }[] = [
  { label: "Rub el Hizb", value: "۞" },
  { label: "End of Ayah", value: "۝" },
  { label: "Flower", value: "❁" },
  { label: "Star", value: "✦" },
  { label: "Dot", value: "•" },
  { label: "Pipe", value: "|" },
  { label: "None", value: "" },
];

export const THEMES: Record<
  ThemePreset,
  Pick<PlayerStyle, "bgColor" | "verseColor" | "spokenColor" | "translationColor">
> = {
  dark: { bgColor: "#0b0b0f", verseColor: "#f5f5f5", spokenColor: "#ffd166", translationColor: "#9aa0a6" },
  night: { bgColor: "#1a1206", verseColor: "#ffcf6b", spokenColor: "#ff8c42", translationColor: "#b08d57" },
  sepia: { bgColor: "#f4ecd8", verseColor: "#3b2f1e", spokenColor: "#a0522d", translationColor: "#6b5a3e" },
  light: { bgColor: "#ffffff", verseColor: "#1a1a1a", spokenColor: "#0066cc", translationColor: "#555555" },
  gold: { bgColor: "#0f0a02", verseColor: "#e8c974", spokenColor: "#ffd700", translationColor: "#b08d57" },
};

export const DEFAULT_STYLE: PlayerStyle = {
  theme: "dark",
  fontFamily: FONT_OPTIONS[0].value,
  fontSize: 56,
  lineHeight: 1.8,
  verseColor: "#f5f5f5",
  spokenColor: "#ffd166",
  translationColor: "#9aa0a6",
  bgColor: "#0b0b0f",
  layout: "highlight",
  separator: "۞",
  wordByWord: true,
  showTranslation: true,
  speed: 1,
};

type Props = {
  style: PlayerStyle;
  onChange: (s: PlayerStyle) => void;
  onClose: () => void;
  onBackToEdit: () => void;
};

export function StylePanel({ style, onChange, onClose, onBackToEdit }: Props) {
  const set = <K extends keyof PlayerStyle>(k: K, v: PlayerStyle[K]) =>
    onChange({ ...style, [k]: v });
  const applyTheme = (t: ThemePreset) =>
    onChange({ ...style, theme: t, ...THEMES[t] });

  return (
    <aside
      style={{
        position: "fixed",
        top: 0,
        right: 0,
        width: 320,
        height: "100vh",
        background: "#111",
        color: "#eee",
        padding: 16,
        overflowY: "auto",
        zIndex: 100,
        boxShadow: "-4px 0 24px rgba(0,0,0,0.5)",
        fontFamily: "system-ui, sans-serif",
        fontSize: 13,
      }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          marginBottom: 16,
        }}
      >
        <strong>Style</strong>
        <button onClick={onClose} aria-label="Close style panel" style={btn}>
          ✕
        </button>
      </div>

      <Section title="Theme">
        <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
          {(Object.keys(THEMES) as ThemePreset[]).map((t) => (
            <button
              key={t}
              onClick={() => applyTheme(t)}
              style={{
                ...btn,
                background: style.theme === t ? "#ffd166" : "#222",
                color: style.theme === t ? "#111" : "#eee",
              }}
            >
              {t}
            </button>
          ))}
        </div>
      </Section>

      <Section title="Typography">
        <label style={lbl}>Font</label>
        <select
          value={style.fontFamily}
          onChange={(e) => set("fontFamily", e.target.value)}
          style={inp}
        >
          {FONT_OPTIONS.map((o) => (
            <option key={o.value} value={o.value}>
              {o.label}
            </option>
          ))}
        </select>
        <label style={lbl}>Size: {style.fontSize}px</label>
        <input
          type="range"
          min={24}
          max={140}
          value={style.fontSize}
          onChange={(e) => set("fontSize", Number(e.target.value))}
          style={{ width: "100%" }}
        />
        <label style={lbl}>Line height: {style.lineHeight.toFixed(2)}</label>
        <input
          type="range"
          min={1.2}
          max={3}
          step={0.05}
          value={style.lineHeight}
          onChange={(e) => set("lineHeight", Number(e.target.value))}
          style={{ width: "100%" }}
        />
      </Section>

      <Section title="Colors">
        <ColorRow label="Verse" value={style.verseColor} onChange={(v) => set("verseColor", v)} />
        <ColorRow label="Spoken word" value={style.spokenColor} onChange={(v) => set("spokenColor", v)} />
        <ColorRow label="Translation" value={style.translationColor} onChange={(v) => set("translationColor", v)} />
        <ColorRow label="Background" value={style.bgColor} onChange={(v) => set("bgColor", v)} />
      </Section>

      <Section title="Layout">
        <label style={lbl}>Mode</label>
        <select
          value={style.layout}
          onChange={(e) => set("layout", e.target.value as LayoutMode)}
          style={inp}
        >
          <option value="highlight">Highlight</option>
          <option value="cumulative">Cumulative</option>
          <option value="single">Single</option>
        </select>
        <label style={lbl}>Separator</label>
        <select
          value={style.separator}
          onChange={(e) => set("separator", e.target.value)}
          style={inp}
        >
          {SEPARATORS.map((s) => (
            <option key={s.label} value={s.value}>
              {s.label}
            </option>
          ))}
        </select>
      </Section>

      <Section title="Playback">
        <label style={chk}>
          <input
            type="checkbox"
            checked={style.wordByWord}
            onChange={(e) => set("wordByWord", e.target.checked)}
          />
          Word-by-word highlight
        </label>
        <label style={chk}>
          <input
            type="checkbox"
            checked={style.showTranslation}
            onChange={(e) => set("showTranslation", e.target.checked)}
          />
          Show translation
        </label>
        <label style={lbl}>Speed: {style.speed.toFixed(2)}×</label>
        <input
          type="range"
          min={0.25}
          max={3}
          step={0.05}
          value={style.speed}
          onChange={(e) => set("speed", Number(e.target.value))}
          style={{ width: "100%" }}
        />
      </Section>

      <button
        onClick={onBackToEdit}
        style={{ ...btn, width: "100%", marginTop: 16, padding: 10, background: "#2a2a2a" }}
      >
        ← Back to Edit Timeline
      </button>
    </aside>
  );
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div style={{ marginBottom: 18 }}>
      <div
        style={{
          fontSize: 11,
          textTransform: "uppercase",
          letterSpacing: 1,
          color: "#888",
          marginBottom: 8,
        }}
      >
        {title}
      </div>
      {children}
    </div>
  );
}

function ColorRow({
  label,
  value,
  onChange,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
}) {
  return (
    <div
      style={{
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        marginBottom: 6,
      }}
    >
      <span>{label}</span>
      <input
        type="color"
        value={value}
        onChange={(e) => onChange(e.target.value)}
      />
    </div>
  );
}

const btn: CSSProperties = {
  padding: "6px 10px",
  border: "1px solid #333",
  borderRadius: 6,
  background: "#222",
  color: "#eee",
  cursor: "pointer",
};
const inp: CSSProperties = {
  width: "100%",
  padding: 6,
  marginBottom: 8,
  background: "#1a1a1a",
  color: "#eee",
  border: "1px solid #333",
  borderRadius: 6,
};
const lbl: CSSProperties = {
  display: "block",
  marginTop: 6,
  marginBottom: 4,
  color: "#bbb",
};
const chk: CSSProperties = {
  display: "flex",
  gap: 6,
  alignItems: "center",
  marginBottom: 6,
};
"""


# --------------------------------------------------------------------------
# 15. PlayerView
# --------------------------------------------------------------------------
PLAYER_TSX = r""""use client";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { CSSProperties } from "react";
import type { Segment } from "@/lib/studioTypes";
import { usePlayerClock } from "./usePlayerClock";
import { StylePanel, type PlayerStyle } from "./StylePanel";

type Props = {
  segments: Segment[];
  audioUrl: string | null;
  initialStyle: PlayerStyle;
  onBackToUpload: () => void;
  onBackToEdit: () => void;
  onStyleChange: (s: PlayerStyle) => void;
};

function fmt(t: number): string {
  if (!isFinite(t) || t < 0) t = 0;
  const m = Math.floor(t / 60);
  const s = Math.floor(t % 60);
  return `${m}:${s.toString().padStart(2, "0")}`;
}

export function PlayerView({
  segments,
  audioUrl,
  initialStyle,
  onBackToUpload,
  onBackToEdit,
  onStyleChange,
}: Props) {
  const [playing, setPlaying] = useState(false);
  const [style, setStyle] = useState<PlayerStyle>(initialStyle);
  const [styleOpen, setStyleOpen] = useState(false);
  const [toolbarVisible, setToolbarVisible] = useState(true);
  const [audioEl, setAudioEl] = useState<HTMLAudioElement | null>(null);
  const [viewportW, setViewportW] = useState(1200);
  const containerRef = useRef<HTMLDivElement | null>(null);
  const hideTimerRef = useRef<number | null>(null);

  useEffect(() => {
    onStyleChange(style);
  }, [style, onStyleChange]);

  const totalDuration = segments.length ? segments[segments.length - 1].end : 0;

  const handleEnded = useCallback(() => setPlaying(false), []);
  const { currentTime, seek } = usePlayerClock({
    totalDuration,
    audioEl,
    playing,
    speed: style.speed,
    onEnded: handleEnded,
  });

  const activeIndex = useMemo(() => {
    if (!segments.length) return -1;
    for (let i = 0; i < segments.length; i++) {
      if (currentTime < segments[i].end) return i;
    }
    return segments.length - 1;
  }, [segments, currentTime]);

  useEffect(() => {
    if (!audioEl) return;
    audioEl.playbackRate = style.speed;
  }, [audioEl, style.speed]);

  useEffect(() => {
    if (!audioEl) return;
    if (playing) {
      audioEl.play().catch(() => setPlaying(false));
    } else {
      audioEl.pause();
    }
  }, [playing, audioEl, audioUrl]);

  useEffect(() => {
    if (!playing) {
      setToolbarVisible(true);
      return;
    }
    if (hideTimerRef.current) window.clearTimeout(hideTimerRef.current);
    hideTimerRef.current = window.setTimeout(() => setToolbarVisible(false), 3000);
    return () => {
      if (hideTimerRef.current) window.clearTimeout(hideTimerRef.current);
    };
  }, [playing]);

  const showToolbar = useCallback(() => {
    setToolbarVisible(true);
    if (hideTimerRef.current) window.clearTimeout(hideTimerRef.current);
    if (playing) {
      hideTimerRef.current = window.setTimeout(() => setToolbarVisible(false), 3000);
    }
  }, [playing]);

  useEffect(() => {
    if (style.layout === "single") return;
    const el = containerRef.current?.querySelector(`[data-seg="${activeIndex}"]`);
    if (el && el instanceof HTMLElement) {
      el.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }, [activeIndex, style.layout]);

  const togglePlay = useCallback(() => setPlaying((p) => !p), []);

  const prevVerse = useCallback(() => {
    if (activeIndex <= 0) return;
    seek(segments[activeIndex - 1].start);
  }, [activeIndex, segments, seek]);

  const nextVerse = useCallback(() => {
    if (activeIndex >= segments.length - 1) return;
    seek(segments[activeIndex + 1].start);
  }, [activeIndex, segments, seek]);

  const toggleFullscreen = useCallback(() => {
    if (!document.fullscreenElement) {
      document.documentElement.requestFullscreen().catch(() => {});
    } else {
      document.exitFullscreen().catch(() => {});
    }
  }, []);

  useEffect(() => {
    const onResize = () => setViewportW(window.innerWidth);
    setViewportW(window.innerWidth);
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement)?.tagName;
      if (["INPUT", "TEXTAREA", "SELECT"].includes(tag)) return;
      switch (e.key) {
        case " ":
          e.preventDefault();
          togglePlay();
          break;
        case "ArrowLeft":
          e.preventDefault();
          seek(currentTime - 5);
          break;
        case "ArrowRight":
          e.preventDefault();
          seek(currentTime + 5);
          break;
        case "ArrowUp":
          e.preventDefault();
          seek(currentTime - 1);
          break;
        case "ArrowDown":
          e.preventDefault();
          seek(currentTime + 1);
          break;
        case "f":
        case "F":
          toggleFullscreen();
          break;
        case "s":
        case "S":
          setStyleOpen((o) => !o);
          break;
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [currentTime, togglePlay, seek, toggleFullscreen]);

  const effectiveFontSize = viewportW < 600 ? style.fontSize / 2 : style.fontSize;

  const containerStyle = {
    "--verse-color": style.verseColor,
    "--spoken-color": style.spokenColor,
    "--translation-color": style.translationColor,
    "--bg": style.bgColor,
    "--font-family": style.fontFamily,
    "--font-size": `${effectiveFontSize}px`,
    "--line-height": style.lineHeight,
    background: style.bgColor,
    minHeight: "100vh",
    position: "relative",
    overflow: "hidden",
  } as CSSProperties;

  const visible = segments
    .map((seg, idx) => ({ seg, idx }))
    .filter(({ idx }) => {
      if (style.layout === "single") return idx === activeIndex;
      if (style.layout === "cumulative") return idx <= activeIndex;
      return true;
    });

  return (
    <div
      style={containerStyle}
      onMouseMove={showToolbar}
      onTouchStart={showToolbar}
      tabIndex={0}
    >
      <div
        ref={containerRef}
        style={{
          height: "calc(100vh - 100px)",
          overflowY: "auto",
          padding: "60px 5vw",
          direction: "rtl",
          fontFamily: "var(--font-family)",
          fontSize: "var(--font-size)",
          lineHeight: "var(--line-height)",
        }}
      >
        {visible.map(({ seg, idx }) => {
          const isActive = idx === activeIndex;
          const isPast = idx < activeIndex;
          const opacity =
            style.layout === "highlight" ? (isActive ? 1 : isPast ? 0.65 : 0.35) : 1;
          return (
            <div
              key={idx}
              data-seg={idx}
              style={{ opacity, marginBottom: "1em", color: "var(--verse-color)" }}
            >
              <div>
                {seg.words.map((w, wi) => {
                  const spoken =
                    style.wordByWord && isActive && currentTime >= w.start;
                  return (
                    <span
                      key={wi}
                      style={{
                        color: spoken ? "var(--spoken-color)" : undefined,
                        transition: "color 120ms",
                      }}
                    >
                      {w.word}{" "}
                    </span>
                  );
                })}
              </div>
              {style.showTranslation && seg.translation && (
                <div
                  style={{
                    direction: "ltr",
                    fontSize: "0.4em",
                    fontStyle: "italic",
                    color: "var(--translation-color)",
                    marginTop: "0.3em",
                  }}
                >
                  {seg.translation}
                </div>
              )}
              {idx < segments.length - 1 && style.separator && (
                <div
                  style={{
                    textAlign: "center",
                    opacity: 0.4,
                    color: "var(--translation-color)",
                    margin: "0.5em 0",
                  }}
                >
                  {style.separator}
                </div>
              )}
            </div>
          );
        })}
      </div>

      {audioUrl && <audio ref={setAudioEl} src={audioUrl} style={{ display: "none" }} />}

      <div
        style={{
          position: "absolute",
          bottom: 0,
          left: 0,
          right: 0,
          background: "rgba(0,0,0,0.78)",
          color: "#fff",
          padding: "10px 16px",
          display: "flex",
          alignItems: "center",
          gap: 12,
          transition: "opacity 250ms, transform 250ms",
          opacity: toolbarVisible ? 1 : 0,
          transform: toolbarVisible ? "translateY(0)" : "translateY(100%)",
          width: viewportW < 600 ? "95vw" : "auto",
          margin: viewportW < 600 ? "0 auto 8px" : 0,
          borderRadius: 8,
          fontFamily: "system-ui, sans-serif",
          fontSize: 14,
        }}
      >
        <button onClick={prevVerse} aria-label="Previous verse" style={tb}>
          ⏮
        </button>
        <button onClick={togglePlay} aria-label={playing ? "Pause" : "Play"} style={tb}>
          {playing ? "⏸" : "▶"}
        </button>
        <button onClick={nextVerse} aria-label="Next verse" style={tb}>
          ⏭
        </button>
        <input
          type="range"
          min={0}
          max={Math.max(totalDuration, 0.01)}
          step={0.01}
          value={currentTime}
          onChange={(e) => seek(Number(e.target.value))}
          style={{ flex: 1 }}
          aria-label="Seek"
        />
        <span style={{ fontVariantNumeric: "tabular-nums" }}>
          {fmt(currentTime)} / {fmt(totalDuration)}
        </span>
        <button
          onClick={() => setStyleOpen((o) => !o)}
          aria-label="Toggle style panel"
          style={tb}
        >
          ⚙
        </button>
        <button
          onClick={toggleFullscreen}
          aria-label="Toggle fullscreen"
          style={tb}
        >
          ⛶
        </button>
      </div>

      <div
        style={{
          position: "absolute",
          top: 10,
          left: 10,
          display: "flex",
          gap: 8,
          zIndex: 10,
        }}
      >
        <button onClick={onBackToUpload} style={tb}>
          ← Upload
        </button>
        <button onClick={onBackToEdit} style={tb}>
          ✎ Edit
        </button>
      </div>

      {styleOpen && (
        <StylePanel
          style={style}
          onChange={setStyle}
          onClose={() => setStyleOpen(false)}
          onBackToEdit={onBackToEdit}
        />
      )}
    </div>
  );
}

const tb: CSSProperties = {
  padding: "6px 12px",
  background: "rgba(255,255,255,0.12)",
  color: "#fff",
  border: "none",
  borderRadius: 6,
  cursor: "pointer",
  fontSize: 16,
};
"""


# --------------------------------------------------------------------------
# 16. StudioTabLink component (optional helper)
# --------------------------------------------------------------------------
TABLINK_TSX = r""""use client";
import Link from "next/link";

export function StudioTabLink({ className }: { className?: string }) {
  return (
    <Link href="/studio" className={className}>
      Film Studio
    </Link>
  );
}
"""


# --------------------------------------------------------------------------
# 17. public/fonts/README.md
# --------------------------------------------------------------------------
FONTS_README = r"""# Self-hosted Arabic fonts

Drop `.woff2` files here to enable the corresponding fonts in the Film
Studio's font dropdown. The `@font-face` rules are declared in
`app/globals.css`.

Expected filenames:

| File                                       | Font family                        |
|--------------------------------------------|------------------------------------|
| `UthmanicHafs.woff2`                       | `'UthmanicHafs'`                   |
| `KFGQPC-Hafs-Uthmanic-Script.woff2`        | `'KFGQPC HAFS Uthmanic Script'`    |
| `IndoPakNastaleeq.woff2`                   | `'IndoPak Nastaleeq'`              |
| `QCFV2.woff2`                              | `'QCF V2'`                         |

If a font file isn't present, the browser falls back to the specified serif
fallback — the layout will not break.
"""


FONTS_CSS = """/* studio-fonts */
@font-face {
  font-family: 'UthmanicHafs';
  src: url('/fonts/UthmanicHafs.woff2') format('woff2');
  font-display: swap;
}
@font-face {
  font-family: 'KFGQPC HAFS Uthmanic Script';
  src: url('/fonts/KFGQPC-Hafs-Uthmanic-Script.woff2') format('woff2');
  font-display: swap;
}
@font-face {
  font-family: 'IndoPak Nastaleeq';
  src: url('/fonts/IndoPakNastaleeq.woff2') format('woff2');
  font-display: swap;
}
@font-face {
  font-family: 'QCF V2';
  src: url('/fonts/QCFV2.woff2') format('woff2');
  font-display: swap;
}
"""


# --------------------------------------------------------------------------
# Patching helpers
# --------------------------------------------------------------------------
def patch_gitignore() -> None:
    p = ROOT / ".gitignore"
    if not p.exists():
        print("  SKIP    .gitignore (missing)")
        return
    txt = p.read_text(encoding="utf-8")
    if ".quran-cache" in txt:
        print("  SKIP    .gitignore (already has .quran-cache)")
        return
    p.write_text(txt.rstrip() + "\n.quran-cache/\n", encoding="utf-8")
    print("  PATCHED .gitignore (+ .quran-cache/)")


def patch_globals_css() -> None:
    candidates = [
        f"{APP}/globals.css",
        "app/globals.css",
        "styles/globals.css",
        "src/styles/globals.css",
    ]
    for rel in candidates:
        p = ROOT / rel
        if p.exists():
            append(rel, "/* studio-fonts */", FONTS_CSS)
            return
    print("  MISS    globals.css (create one and paste @font-face rules from FONTS_CSS)")
    # Write a standalone css just in case
    write(f"{APP}/studio-fonts.css", FONTS_CSS)


def patch_nav() -> None:
    """Try to find a nav file and add a Film Studio link."""
    candidates: list[Path] = []
    for base in ["app", "src/app", "components", "src/components"]:
        p = ROOT / base
        if not p.exists():
            continue
        for f in p.rglob("*.tsx"):
            if f.name in {
                "StudioClient.tsx",
                "UploadView.tsx",
                "EditTimelineView.tsx",
                "PlayerView.tsx",
                "StylePanel.tsx",
                "StudioTabLink.tsx",
                "page.tsx",
            } and ("studio" in str(f)):
                continue
            name = f.name.lower()
            if any(k in name for k in ["nav", "header", "tab", "sidebar", "layout"]):
                candidates.append(f)

    link_re = re.compile(
        r'(<Link\s+[^>]*?href=["\'](/[^"\']*)["\'][^>]*>)([^<]{1,80})(</Link>)',
    )

    for f in candidates:
        txt = f.read_text(encoding="utf-8")
        if "/studio" in txt and "Film Studio" in txt:
            print(f"  SKIP    {f.relative_to(ROOT)} (already has Film Studio)")
            return
        matches = link_re.findall(txt)
        if len(matches) < 2:
            continue

        # Clone the first simple-text link as a Film Studio entry
        for open_tag, href, label, close_tag in matches:
            if "{" in label or "}" in label:
                continue
            clone = (
                open_tag.replace(href, "/studio").replace(f'href="{href}"', 'href="/studio"')
                + "Film Studio"
                + close_tag
            )
            # insert after the first Link
            first = open_tag + label + close_tag
            new_txt = txt.replace(first, first + "\n        " + clone, 1)
            if new_txt != txt:
                f.write_text(new_txt, encoding="utf-8")
                print(f"  PATCHED {f.relative_to(ROOT)} (added Film Studio link)")
                return

    print(
        "  NO NAV AUTO-PATCH. Manually add this to your nav:\n"
        "     <Link href=\"/studio\">Film Studio</Link>\n"
        "  (Or use: import { StudioTabLink } from "
        f"\"@/{COMP}/StudioTabLink\";)"
    )


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
def main() -> None:
    print("=== Film Studio patch ===")
    print(f"  project root: {ROOT}")
    print(f"  app root:     {APP}")
    print(f"  lib root:     {LIB}")
    print(f"  components:   {COMP}")

    print("\n[1/10] Writing lib files…")
    write(f"{LIB}/captions.ts", CAPTIONS_TS)
    write(f"{LIB}/arabic.ts", ARABIC_TS)
    write(f"{LIB}/wordTiming.ts", WORDTIMING_TS)
    write(f"{LIB}/match.ts", MATCH_TS)
    write(f"{LIB}/quranCache.ts", QURANCACHE_TS)
    write(f"{LIB}/studioTypes.ts", STUDIOTYPES_TS)

    print("\n[2/10] Writing API routes…")
    write(f"{APP}/api/quran/surah/[number]/route.ts", API_SURAH_TS)
    write(f"{APP}/api/quran/ayah/[key]/route.ts", API_AYAH_TS)

    print("\n[3/10] Writing studio page…")
    write(f"{APP}/studio/page.tsx", STUDIO_PAGE_TSX)
    write(f"{APP}/studio/StudioClient.tsx", STUDIO_CLIENT_TSX)

    print("\n[4/10] Writing studio views…")
    write(f"{APP}/studio/upload/UploadView.tsx", UPLOAD_TSX)
    write(f"{APP}/studio/edit/EditTimelineView.tsx", EDIT_TSX)
    write(f"{APP}/studio/play/PlayerView.tsx", PLAYER_TSX)
    write(f"{APP}/studio/play/StylePanel.tsx", STYLE_TSX)
    write(f"{APP}/studio/play/usePlayerClock.ts", CLOCK_TS)

    print("\n[5/10] Writing helper component…")
    write(f"{COMP}/StudioTabLink.tsx", TABLINK_TSX)

    print("\n[6/10] Writing fonts README…")
    write("public/fonts/README.md", FONTS_README)

    print("\n[7/10] Patching .gitignore…")
    patch_gitignore()

    print("\n[8/10] Patching globals.css…")
    patch_globals_css()

    print("\n[9/10] Patching navigation…")
    patch_nav()

    print("\n[10/10] Patching package.json…")
    pkg_path = ROOT / "package.json"
    if pkg_path.exists():
        pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
        deps = pkg.setdefault("dependencies", {})
        # no new deps required — we implemented similarity ourselves
        pkg_path.write_text(json.dumps(pkg, indent=2) + "\n", encoding="utf-8")
        print("  OK      package.json (no new dependencies needed)")

    print("\n=== Done ===")
    print("Next steps:")
    print("  1. npm run dev")
    print("  2. open http://localhost:3000/studio")
    print("  3. If the nav link wasn't auto-added, add:")
    print("         <Link href=\"/studio\">Film Studio</Link>")
    print("  4. (Optional) drop self-hosted Arabic .woff2 fonts into public/fonts/")
    print("     — see public/fonts/README.md")


if __name__ == "__main__":
    main()