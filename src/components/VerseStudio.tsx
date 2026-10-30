"use client";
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
