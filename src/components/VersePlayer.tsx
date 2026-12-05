"use client";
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
