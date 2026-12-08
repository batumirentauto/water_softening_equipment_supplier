#!/usr/bin/env python3
"""
Generates all 150 English + 150 Russian static HTML showcase pages + National Directory
using the approved 7-band multi-surface editorial/industrial architecture:

  Band 1 (Dark Asphalt + Blueprint Grid, 100dvh - 64px on Desktop):
      Offer Left + Contrasting Warm-Paper Reputation Dossier Right
  Band 2 (Warm Stone #F5F3EE):
      Sticky Split + Numbered Hairline Services Ledger (NO cards)
  Band 3 (Dark Industrial Blueprint #0E131D):
      Horizontal Equipment Specification Matrix (STRICTLY NO PHOTOS)
  Band 4 (Pure White #FFFFFF):
      Open 2x2 Editorial Work Standards with Unique Reviewer Pull-Quotes
  Band 5 (Warm Stone + Floating Dark Console):
      Interactive Ballpark Calculator + Live Itemized Paper Receipt
  Band 6 (Soft Stone #EBE7DE):
      Featured Photo-Backed Review Spotlight + Symmetrical Subgrid Reviews
      (Photos attached EXCLUSIVELY to their exact reviews!)
  Band 7 (Dark Asphalt #0C1017):
      Direct Closing Contact Banner + Footer

Ironclad Rules Enforced (AGENTS.md):
- Zero Duplication: Rating/review count shown ONCE on Screen 1; Hero quote != Spotlight quote;
  no reviewer quoted twice in Standards; no repeated Hero bullets/scope/phone rows.
- Zero Meta-Copy: Zero "Google Maps", "Google Verified", "Взято из Google Maps",
  "Подтверждено отзывом", "Без стоковых фото", "В отзыве отмечено".
- Zero Fabrication & Zero Clichés.
- Single-line desktop top menu (zero text wrapping).
- English pages have NO language switcher and NO catalog link.
- Russian pages include EN/RU switcher and Catalog link for internal QA.
- CSS/JS content-hash cache-busting (?v=<hash>).
"""

import hashlib
import html
import json
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "site_data" / "leads_17.json"
OUT_PAGES = ROOT / "site_data" / "pages"
OUT_ASSETS = ROOT / "site_data" / "assets"

# High-contrast, WCAG-safe accent palettes for Water Softening & Filtration contractors
ACCENT_PALETTES = {
    "aqua":    {"accent": "#22d3ee", "hover": "#67e8f9", "dark": "#0e7490", "ctaText": "#0c1017", "glow": "rgba(34, 211, 238, 0.16)", "grid": "rgba(34, 211, 238, 0.04)", "kicker": "#67e8f9"},
    "teal":    {"accent": "#2dd4bf", "hover": "#5eead4", "dark": "#0f766e", "ctaText": "#0c1017", "glow": "rgba(45, 212, 191, 0.15)", "grid": "rgba(45, 212, 191, 0.04)", "kicker": "#5eead4"},
    "cobalt":  {"accent": "#60a5fa", "hover": "#93c5fd", "dark": "#1d4ed8", "ctaText": "#0c1017", "glow": "rgba(96, 165, 250, 0.15)", "grid": "rgba(96, 165, 250, 0.04)", "kicker": "#93c5fd"},
    "steel":   {"accent": "#38bdf8", "hover": "#7dd3fc", "dark": "#0369a1", "ctaText": "#0c1017", "glow": "rgba(56, 189, 248, 0.15)", "grid": "rgba(56, 189, 248, 0.04)", "kicker": "#7dd3fc"},
    "emerald": {"accent": "#34d399", "hover": "#6ee7b7", "dark": "#047857", "ctaText": "#0c1017", "glow": "rgba(52, 211, 153, 0.15)", "grid": "rgba(52, 211, 153, 0.04)", "kicker": "#6ee7b7"},
    "slate":   {"accent": "#818cf8", "hover": "#a5b4fc", "dark": "#4338ca", "ctaText": "#0c1017", "glow": "rgba(129, 140, 248, 0.15)", "grid": "rgba(129, 140, 248, 0.04)", "kicker": "#a5b4fc"},
    "amber":   {"accent": "#22d3ee", "hover": "#67e8f9", "dark": "#0e7490", "ctaText": "#0c1017", "glow": "rgba(34, 211, 238, 0.16)", "grid": "rgba(34, 211, 238, 0.04)", "kicker": "#67e8f9"},
}


def esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=True)


def render_stars_svg(rating: float, size: int = 16) -> str:
    empty_fill = "#cbd5e1"
    stars = []
    for i in range(5):
        fill_pct = max(0.0, min(1.0, rating - i))
        if fill_pct >= 0.99:
            stars.append(
                f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" aria-hidden="true" class="star-icon">'
                f'<path fill="#f59e0b" d="M12 2.4l2.92 5.92 6.53.95-4.72 4.6 1.11 6.5L12 17.3l-5.84 3.07 1.11-6.5-4.72-4.6 6.53-.95L12 2.4z"/></svg>'
            )
        elif fill_pct <= 0.01:
            stars.append(
                f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" aria-hidden="true" class="star-icon">'
                f'<path fill="{empty_fill}" d="M12 2.4l2.92 5.92 6.53.95-4.72 4.6 1.11 6.5L12 17.3l-5.84 3.07 1.11-6.5-4.72-4.6 6.53-.95L12 2.4z"/></svg>'
            )
        else:
            clip_w = round(24 * fill_pct, 1)
            cid = f"st_{int(rating * 10)}_{i}_{size}"
            stars.append(
                f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" aria-hidden="true" class="star-icon">'
                f'<defs><clipPath id="{cid}"><rect x="0" y="0" width="{clip_w}" height="24"/></clipPath></defs>'
                f'<path fill="{empty_fill}" d="M12 2.4l2.92 5.92 6.53.95-4.72 4.6 1.11 6.5L12 17.3l-5.84 3.07 1.11-6.5-4.72-4.6 6.53-.95L12 2.4z"/>'
                f'<path fill="#f59e0b" clip-path="url(#{cid})" d="M12 2.4l2.92 5.92 6.53.95-4.72 4.6 1.11 6.5L12 17.3l-5.84 3.07 1.11-6.5-4.72-4.6 6.53-.95L12 2.4z"/></svg>'
            )
    return f'<span class="stars-row" aria-label="Rating {rating:.1f} out of 5">{"".join(stars)}</span>'


SHARED_CSS = r"""
*, *::before, *::after { box-sizing: border-box; }
html {
  scroll-behavior: smooth;
  overflow-x: clip;
  -webkit-text-size-adjust: 100%;
}
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  background: #0c1017;
  color: #0f172a;
  line-height: 1.55;
  overflow-x: clip;
  inline-size: 100%;
  max-inline-size: 100%;
  padding-block-end: 82px;
}
@media (min-width: 1024px) {
  body { padding-block-end: 0; }
}
img { display: block; max-inline-size: 100%; block-size: auto; }
a { color: inherit; text-decoration: none; }
h1, h2, h3, h4 { margin: 0; text-wrap: balance; overflow-wrap: break-word; }
p, li, blockquote { text-wrap: pretty; overflow-wrap: break-word; }
button { font-family: inherit; }

:root {
  --ink: #0c1017;
  --stone: #f5f3ee;
  --stone-deep: #ebe7de;
  --paper: #ffffff;
  --paper-warm: #faf9f6;
  --line-light: #dad5c9;
  --text-dark: #0f172a;
  --text-muted: #475569;
  --accent: #f59e0b;
  --accent-hover: #fbbf24;
  --accent-dark: #b45309;
  --accent-cta-text: #0c1017;
  --accent-glow: rgba(245, 158, 11, 0.16);
  --accent-grid: rgba(245, 158, 11, 0.04);
  --accent-kicker: #fcd34d;
}

.wrap {
  inline-size: 100%;
  max-inline-size: 1200px;
  margin-inline: auto;
  padding-inline: 16px;
}
@media (min-width: 640px) { .wrap { padding-inline: 28px; } }

/* Internal RU Review Micro-bar (ONLY rendered on /ru pages) */
.ru-bar {
  background: #161d2b;
  border-block-end: 1px solid #263248;
  font-size: 12px;
  color: #cbd5e1;
}
.ru-bar-inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding-block: 6px;
}
.ru-back {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 3px 10px;
  border-radius: 6px;
  background: #0c1017;
  border: 1px solid #334155;
  color: #f8fafc;
  font-weight: 700;
  white-space: nowrap;
}
.ru-back:hover { background: #1e293b; }
.ru-lang-switch {
  display: inline-flex;
  gap: 3px;
  padding: 2px;
  background: #0c1017;
  border: 1px solid #334155;
  border-radius: 7px;
  white-space: nowrap;
}
.ru-lang-switch a {
  padding: 2px 9px;
  border-radius: 5px;
  font-size: 11px;
  font-weight: 800;
  color: #94a3b8;
}
.ru-lang-switch a.active { background: var(--accent); color: var(--accent-cta-text); }

/* SINGLE-LINE ARCHITECTURAL HEADER */
.p-header {
  position: sticky;
  inset-block-start: 0;
  z-index: 40;
  background: rgba(12, 16, 23, 0.96);
  backdrop-filter: blur(12px);
  border-block-end: 1px solid rgba(255, 255, 255, 0.09);
  color: #f8fafc;
}
.p-header-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: nowrap;
  gap: 16px;
  block-size: 64px;
}
.p-brand {
  display: flex;
  align-items: center;
  gap: 11px;
  min-inline-size: 0;
  flex: 0 1 auto;
}
.p-mark {
  inline-size: 36px;
  block-size: 36px;
  border-radius: 8px;
  background: var(--accent);
  color: var(--accent-cta-text);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.p-brand-meta {
  min-inline-size: 0;
  display: flex;
  flex-direction: column;
}
.p-brand-name {
  font-size: 15px;
  font-weight: 900;
  letter-spacing: -0.02em;
  color: #ffffff;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-inline-size: 185px;
}
@media (min-width: 640px) { .p-brand-name { max-inline-size: 260px; font-size: 15.5px; } }
@media (min-width: 1024px) { .p-brand-name { max-inline-size: 245px; } }
@media (min-width: 1200px) { .p-brand-name { max-inline-size: 295px; } }
.p-brand-loc {
  font-size: 11px;
  color: #94a3b8;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.p-nav {
  display: none;
  align-items: center;
  flex-wrap: nowrap;
  gap: 22px;
  flex-shrink: 0;
}
@media (min-width: 1024px) { .p-nav { display: flex; } }
.p-nav a {
  font-size: 13px;
  font-weight: 600;
  color: #cbd5e1;
  white-space: nowrap;
  flex-shrink: 0;
  transition: color 0.15s;
}
.p-nav a:hover { color: var(--accent-hover); }

.p-head-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}
.p-call-btn {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  background: var(--accent);
  color: var(--accent-cta-text);
  font-weight: 900;
  font-size: 13px;
  padding: 9px 15px;
  border-radius: 8px;
  white-space: nowrap;
  flex-shrink: 0;
  transition: background 0.15s, transform 0.15s;
}
.p-call-btn:hover { background: var(--accent-hover); transform: translateY(-1px); }
.p-call-btn .ph-full { display: none; }
@media (min-width: 640px) {
  .p-call-btn .ph-full { display: inline; }
  .p-call-btn .ph-short { display: none; }
}
.p-menu-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  inline-size: 38px;
  block-size: 38px;
  border-radius: 8px;
  border: 1px solid #334155;
  background: #141c29;
  color: #f8fafc;
  cursor: pointer;
}
@media (min-width: 1024px) { .p-menu-btn { display: none; } }

.p-drawer {
  display: none;
  border-block-start: 1px solid #1e293b;
  background: #101622;
  padding: 14px 16px 18px;
}
.p-drawer.open { display: block; }
@media (min-width: 1024px) { .p-drawer.open { display: none; } }
.p-drawer-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
  margin-block-end: 12px;
}
.p-drawer-grid a {
  padding: 10px 12px;
  border-radius: 8px;
  background: #182132;
  border: 1px solid #2b3950;
  font-size: 13px;
  font-weight: 700;
  color: #f8fafc;
  text-align: center;
}

/* =========================================================
   BAND 1: FULL-VIEWPORT DARK ASPHALT HERO + WARM PAPER DOSSIER
   ========================================================= */
.p-hero {
  position: relative;
  background-color: #0c1017;
  background-image:
    linear-gradient(to right, rgba(255, 255, 255, 0.032) 1px, transparent 1px),
    linear-gradient(to bottom, rgba(255, 255, 255, 0.032) 1px, transparent 1px),
    radial-gradient(ellipse 760px 360px at 14% 0%, var(--accent-glow), transparent 72%);
  background-size: 40px 40px, 40px 40px, 100% 100%;
  color: #f8fafc;
  padding-block: 28px 34px;
  border-block-end: 3px solid var(--accent);
}
@media (min-width: 1024px) {
  .p-hero {
    min-block-size: calc(100dvh - 64px);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding-block: 44px 26px;
  }
  body[data-page-lang="ru"] .p-hero {
    min-block-size: calc(100dvh - 96px);
  }
}
.p-hero-main {
  display: flex;
  align-items: center;
  flex: 1 0 auto;
}
.p-hero-grid {
  inline-size: 100%;
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 26px;
  align-items: center;
}
@media (min-width: 1024px) {
  .p-hero-grid {
    grid-template-columns: minmax(0, 1.16fr) minmax(0, 0.84fr);
    gap: 44px;
  }
}
.p-hero-left {
  min-inline-size: 0;
  display: flex;
  flex-direction: column;
  gap: 18px;
}
.p-kicker-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  font-size: 12.5px;
  font-weight: 800;
  letter-spacing: 0.09em;
  text-transform: uppercase;
  color: var(--accent-kicker);
}
.p-kicker-bar {
  inline-size: 32px;
  block-size: 2px;
  background: var(--accent);
  flex-shrink: 0;
}
.p-hero-h1 {
  font-size: clamp(1.95rem, 3.55vw, 3.35rem);
  font-weight: 900;
  letter-spacing: -0.03em;
  line-height: 1.07;
  color: #ffffff;
}
.p-hero-sub {
  margin: 0;
  font-size: clamp(0.98rem, 1.2vw, 1.12rem);
  color: #cbd5e1;
  max-inline-size: 56ch;
  line-height: 1.56;
}
.p-hero-ctas {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  padding-block-start: 4px;
}
.p-btn-amber {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  background: var(--accent);
  color: var(--accent-cta-text);
  font-weight: 900;
  font-size: 15.5px;
  padding: 14px 24px;
  border-radius: 9px;
  border: 0;
  cursor: pointer;
  transition: background 0.15s, transform 0.15s;
}
.p-btn-amber:hover { background: var(--accent-hover); transform: translateY(-1px); }
.p-btn-ghost {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  background: transparent;
  color: #f8fafc;
  font-weight: 700;
  font-size: 15px;
  padding: 14px 20px;
  border-radius: 9px;
  border: 1px solid rgba(255, 255, 255, 0.26);
  transition: background 0.15s, border-color 0.15s;
}
.p-btn-ghost:hover { background: rgba(255, 255, 255, 0.08); border-color: rgba(255, 255, 255, 0.48); }
@media (max-width: 520px) {
  .p-btn-amber, .p-btn-ghost { inline-size: 100%; }
}

.p-hero-foot { display: none; }
@media (min-width: 1024px) {
  .p-hero-foot {
    display: flex;
    align-items: center;
    justify-content: flex-end;
    gap: 16px;
    padding-block-start: 18px;
    margin-block-start: 16px;
    border-block-start: 1px solid rgba(255, 255, 255, 0.09);
    font-size: 12.5px;
    color: #94a3b8;
  }
  .p-hero-foot a {
    color: var(--accent-kicker);
    font-weight: 700;
  }
  .p-hero-foot a:hover { text-decoration: underline; }
}

/* Warm-Paper Contrast Dossier Card on Dark Hero */
.p-dossier {
  min-inline-size: 0;
  background: var(--paper-warm);
  color: var(--text-dark);
  border-radius: 15px;
  padding: 24px 26px;
  box-shadow: 0 28px 56px rgba(0, 0, 0, 0.52);
  border-block-start: 4px solid var(--accent);
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.p-dossier-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
}
.p-dossier-score-wrap {
  display: flex;
  align-items: center;
  gap: 11px;
}
.p-dossier-score {
  font-size: 36px;
  font-weight: 900;
  line-height: 1;
  color: #0c1017;
  letter-spacing: -0.03em;
}
.stars-row { display: inline-flex; align-items: center; gap: 2px; }
.star-icon { flex-shrink: 0; }
.p-dossier-cnt {
  font-size: 12px;
  color: #475569;
  font-weight: 600;
  margin-block-start: 3px;
}
.p-dossier-quote {
  margin: 0;
  padding-inline-start: 13px;
  border-inline-start: 3px solid var(--accent);
  font-size: 13.5px;
  color: #1e293b;
  font-style: italic;
  line-height: 1.52;
  display: -webkit-box;
  -webkit-line-clamp: 4;
  -webkit-box-orient: vertical;
  line-clamp: 4;
  overflow: clip;
}
.p-dossier-author {
  font-size: 12px;
  font-weight: 800;
  color: #0f172a;
  margin-block-start: -8px;
}
.p-dossier-rows {
  border-block-start: 1px solid var(--line-light);
  padding-block-start: 12px;
  display: flex;
  flex-direction: column;
  gap: 7px;
  font-size: 12.5px;
}
.p-dossier-row {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
}
.p-dossier-k { color: #64748b; font-weight: 600; flex-shrink: 0; }
.p-dossier-v { color: #0f172a; font-weight: 800; text-align: end; overflow-wrap: anywhere; }
.p-dossier-v a { color: var(--accent-dark); }
.p-dossier-v a:hover { text-decoration: underline; }

/* =========================================================
   BAND 2: SERVICES — WARM STONE · STICKY SPLIT + NUMBERED LEDGER
   ========================================================= */
.band-services {
  background: var(--stone);
  color: var(--text-dark);
  padding-block: 64px;
  border-block-end: 1px solid var(--line-light);
}
.split-ledger {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 28px;
  align-items: start;
}
@media (min-width: 960px) {
  .split-ledger {
    grid-template-columns: minmax(0, 0.38fr) minmax(0, 0.62fr);
    gap: 52px;
  }
}
.ledger-sticky { min-inline-size: 0; }
@media (min-width: 960px) {
  .ledger-sticky {
    position: sticky;
    inset-block-start: 92px;
  }
}
.eyebrow-dark {
  display: inline-block;
  font-size: 11.5px;
  font-weight: 900;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--accent-dark);
  margin-block-end: 10px;
}
.h2-dark {
  font-size: clamp(1.6rem, 2.5vw, 2.25rem);
  font-weight: 900;
  letter-spacing: -0.025em;
  line-height: 1.15;
  color: #0c1017;
  margin-block-end: 12px;
}
.lead-dark {
  margin: 0 0 20px;
  font-size: 14.5px;
  color: var(--text-muted);
  line-height: 1.6;
}
.btn-ink {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  background: #0c1017;
  color: #ffffff;
  font-weight: 800;
  font-size: 13.5px;
  padding: 11px 18px;
  border-radius: 8px;
  transition: background 0.15s;
}
.btn-ink:hover { background: #1e293b; }

.ledger-list { border-block-start: 2px solid #0c1017; }
.ledger-row {
  display: grid;
  grid-template-columns: 44px minmax(0, 1fr);
  gap: 14px;
  padding-block: 22px;
  border-block-end: 1px solid var(--line-light);
  align-items: start;
}
@media (min-width: 640px) {
  .ledger-row { grid-template-columns: 60px minmax(0, 1fr); gap: 20px; }
}
.ledger-num {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 22px;
  font-weight: 900;
  color: var(--accent-dark);
  line-height: 1.1;
}
.ledger-body { min-inline-size: 0; display: flex; flex-direction: column; gap: 7px; }
.ledger-top-line {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
}
.ledger-title {
  font-size: 18px;
  font-weight: 900;
  color: #0c1017;
  letter-spacing: -0.015em;
}
.ledger-spec {
  font-size: 11.5px;
  font-weight: 700;
  color: #475569;
  background: #e6e1d6;
  padding: 3px 9px;
  border-radius: 999px;
}
.ledger-desc {
  margin: 0;
  font-size: 14px;
  color: #334155;
  line-height: 1.6;
}

/* =========================================================
   BAND 3: EQUIPMENT — DARK BLUEPRINT SPEC SHEET (ZERO PHOTOS!)
   ========================================================= */
.band-equipment {
  background-color: #0e131d;
  background-image:
    linear-gradient(to right, var(--accent-grid) 1px, transparent 1px),
    linear-gradient(to bottom, var(--accent-grid) 1px, transparent 1px);
  background-size: 32px 32px;
  color: #f8fafc;
  padding-block: 64px;
  border-block-end: 1px solid #1e293b;
}
.eq-head-row {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 16px;
  margin-block-end: 28px;
}
.eyebrow-amber {
  display: inline-block;
  font-size: 11.5px;
  font-weight: 900;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--accent-kicker);
  margin-block-end: 8px;
}
.h2-light {
  font-size: clamp(1.6rem, 2.5vw, 2.2rem);
  font-weight: 900;
  letter-spacing: -0.025em;
  line-height: 1.15;
  color: #ffffff;
}
.spec-matrix {
  border-block-start: 2px solid var(--accent);
  background: rgba(12, 16, 23, 0.82);
  border-inline: 1px solid #243044;
  border-block-end: 1px solid #243044;
}
.spec-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 18px;
  padding: 24px 22px;
  border-block-end: 1px solid #1e293b;
  align-items: start;
}
.spec-row:last-child { border-block-end: 0; }
@media (min-width: 900px) {
  .spec-row {
    grid-template-columns: minmax(0, 0.34fr) minmax(0, 0.33fr) minmax(0, 0.33fr);
    gap: 28px;
    padding: 26px 28px;
  }
}
.spec-code {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 11px;
  font-weight: 800;
  color: var(--accent-kicker);
  letter-spacing: 0.08em;
  margin-block-end: 6px;
}
.spec-title {
  font-size: 17.5px;
  font-weight: 800;
  color: #ffffff;
  line-height: 1.25;
}
.spec-desc {
  margin: 0;
  font-size: 13.8px;
  color: #cbd5e1;
  line-height: 1.6;
}
.spec-checks {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
  font-size: 13px;
  color: #e2e8f0;
}
.spec-checks li {
  display: flex;
  align-items: flex-start;
  gap: 8px;
}
.spec-tick { color: var(--accent); font-weight: 900; flex-shrink: 0; }

/* =========================================================
   BAND 4: WORK STANDARDS — PURE WHITE · OPEN EDITORIAL COLUMNS
   ========================================================= */
.band-standards {
  background: var(--paper);
  color: var(--text-dark);
  padding-block: 68px;
  border-block-end: 1px solid #e2e8f0;
}
.std-header {
  max-inline-size: 680px;
  margin-block-end: 34px;
}
.std-matrix {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 32px;
}
@media (min-width: 768px) {
  .std-matrix {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 0;
    border-block-start: 1px solid #e2e8f0;
  }
}
.std-item {
  min-inline-size: 0;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 14px;
  padding-block-start: 20px;
  border-block-start: 1px solid #e2e8f0;
}
@media (min-width: 768px) {
  .std-item {
    border-block-start: 0;
    border-block-end: 1px solid #e2e8f0;
    padding: 28px 32px 28px 0;
  }
  .std-item:nth-child(even) {
    padding: 28px 0 28px 32px;
    border-inline-start: 1px solid #e2e8f0;
  }
}
.std-num-line {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-block-end: 8px;
}
.std-num {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 13px;
  font-weight: 900;
  color: #ffffff;
  background: #0c1017;
  padding: 2px 8px;
  border-radius: 5px;
}
.std-badge {
  font-size: 11.5px;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--accent-dark);
}
.std-title {
  font-size: 18px;
  font-weight: 900;
  color: #0c1017;
  margin-block-end: 8px;
  line-height: 1.25;
}
.std-desc {
  margin: 0;
  font-size: 14px;
  color: #475569;
  line-height: 1.6;
}
.std-quote {
  margin: 0;
  padding: 10px 14px;
  background: var(--stone);
  border-inline-start: 3px solid var(--accent);
  font-size: 12.8px;
  color: #334155;
  font-style: italic;
}
.std-quote strong { font-style: normal; color: #0c1017; }

/* =========================================================
   BAND 5: INTERACTIVE ESTIMATING CONSOLE (FLOATING DARK + RECEIPT)
   ========================================================= */
.band-calc {
  background: var(--stone);
  color: var(--text-dark);
  padding-block: 64px;
  border-block-end: 1px solid var(--line-light);
}
.calc-console {
  background: #0e1420;
  color: #f8fafc;
  border-radius: 18px;
  overflow: clip;
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  box-shadow: 0 24px 50px rgba(12, 16, 23, 0.16);
}
@media (min-width: 900px) {
  .calc-console { grid-template-columns: minmax(0, 1.25fr) minmax(0, 0.75fr); }
}
.calc-left {
  padding: 24px 22px;
  min-inline-size: 0;
}
@media (min-width: 640px) { .calc-left { padding: 32px; } }
.calc-step-lbl {
  display: block;
  font-size: 12px;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: #94a3b8;
  margin-block-end: 9px;
}
.calc-grp { margin-block-end: 18px; }
.calc-grp:last-child { margin-block-end: 0; }
.calc-opts {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
}
@media (max-width: 480px) { .calc-opts { grid-template-columns: minmax(0, 1fr); } }
.calc-btn {
  padding: 10px 12px;
  border-radius: 9px;
  background: #161f30;
  border: 1px solid #28354c;
  color: #cbd5e1;
  font-size: 13px;
  font-weight: 700;
  text-align: start;
  cursor: pointer;
  transition: border-color 0.15s, background 0.15s, color 0.15s;
}
.calc-btn:hover { border-color: #64748b; }
.calc-btn.active {
  background: var(--accent);
  border-color: var(--accent);
  color: var(--accent-cta-text);
}

.calc-receipt {
  background: var(--paper-warm);
  color: #0c1017;
  padding: 26px 24px;
  border-block-start: 4px solid var(--accent);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 16px;
  min-inline-size: 0;
}
@media (min-width: 900px) {
  .calc-receipt {
    padding: 32px 28px;
    border-block-start: 0;
    border-inline-start: 4px solid var(--accent);
  }
}
.receipt-kicker {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 11px;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--accent-dark);
}
.receipt-price {
  font-size: clamp(1.9rem, 2.7vw, 2.4rem);
  font-weight: 900;
  letter-spacing: -0.03em;
  color: #0c1017;
  margin-block: 4px 10px;
}
.receipt-lines {
  border-block: 1px dashed #cbd5e1;
  padding-block: 10px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 12.5px;
}
.receipt-line {
  display: flex;
  justify-content: space-between;
  gap: 10px;
}
.receipt-line span:first-child { color: #64748b; }
.receipt-line strong { color: #0f172a; text-align: end; }
.receipt-note {
  margin: 0;
  font-size: 12.5px;
  color: #475569;
  line-height: 1.5;
}

/* =========================================================
   BAND 6: CUSTOMER REVIEWS — FEATURED SPOTLIGHT + SUBGRID
   (Photos strictly attached ONLY to their own reviews!)
   ========================================================= */
.band-reviews {
  background: var(--stone-deep);
  color: var(--text-dark);
  padding-block: 68px;
}
.rev-head-flex {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 16px;
  margin-block-end: 28px;
}
.rev-spotlight {
  background: #ffffff;
  border: 1px solid #d7d2c6;
  border-radius: 16px;
  padding: 24px;
  margin-block-end: 22px;
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 22px;
  align-items: center;
  box-shadow: 0 10px 28px rgba(12, 16, 23, 0.06);
}
.rev-spotlight.has-photos {
  grid-template-columns: minmax(0, 1fr);
}
@media (min-width: 860px) {
  .rev-spotlight.has-photos {
    padding: 30px;
    grid-template-columns: minmax(0, 1.08fr) minmax(0, 0.92fr);
    gap: 32px;
  }
}
.spot-quote {
  margin: 12px 0 16px;
  font-size: clamp(1rem, 1.35vw, 1.15rem);
  color: #0f172a;
  font-weight: 600;
  line-height: 1.6;
}
.spot-photos {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}
.spot-photos.single-photo {
  grid-template-columns: minmax(0, 1fr);
}
.spot-photos .rev-img-btn:first-child:nth-last-child(3) {
  grid-column: 1 / -1;
  aspect-ratio: 16 / 9;
}
.rev-img-btn {
  padding: 0;
  border: 1px solid #cbd5e1;
  border-radius: 10px;
  overflow: clip;
  aspect-ratio: 4 / 3;
  background: #e2e8f0;
  cursor: pointer;
}
.rev-img-btn img {
  inline-size: 100%;
  block-size: 100%;
  object-fit: cover;
  transition: transform 0.25s;
}
.rev-img-btn:hover img { transform: scale(1.05); }

/* Balanced CSS Subgrid Review Grid (2x2 for 4, 3-col for 3 — zero orphan cards) */
.rev-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 18px;
}
@media (min-width: 720px) { .rev-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (min-width: 1024px) { .rev-grid.cols-3 { grid-template-columns: repeat(3, minmax(0, 1fr)); } }

.rev-card {
  min-inline-size: 0;
  background: #ffffff;
  border: 1px solid #dad5c9;
  border-radius: 14px;
  padding: 20px;
  grid-row: span 3;
  display: grid;
  grid-template-rows: auto 1fr auto;
  grid-template-rows: subgrid;
  gap: 12px;
}
.rev-card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}
.rev-date { font-size: 11.5px; color: #64748b; font-weight: 600; }
.rev-body-col { display: flex; flex-direction: column; gap: 10px; min-inline-size: 0; }
.rev-text {
  margin: 0;
  font-size: 13.5px;
  color: #334155;
  line-height: 1.58;
}
.rev-thumb-strip {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 7px;
}
.rev-card-foot {
  padding-block-start: 10px;
  border-block-start: 1px solid #e2e8f0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  font-size: 12.5px;
}
.rev-author { font-weight: 800; color: #0f172a; }

/* =========================================================
   BAND 7: BOLD CLOSING CONTACT BANNER + FOOTER
   ========================================================= */
.band-contact {
  background: #0c1017;
  color: #f8fafc;
  padding-block: 60px 44px;
  border-block-start: 4px solid var(--accent);
}
.contact-banner {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 28px;
  align-items: center;
  padding-block-end: 36px;
  border-block-end: 1px solid #1e293b;
}
@media (min-width: 860px) {
  .contact-banner { grid-template-columns: minmax(0, 1.15fr) minmax(0, 0.85fr); }
}
.big-phone-link {
  display: inline-block;
  font-size: clamp(1.75rem, 3.4vw, 2.9rem);
  font-weight: 900;
  letter-spacing: -0.03em;
  color: var(--accent);
  margin-block: 10px 6px;
  transition: color 0.15s;
}
.big-phone-link:hover { color: var(--accent-hover); }
.contact-box {
  background: #141b27;
  border: 1px solid #263348;
  border-radius: 14px;
  padding: 22px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  font-size: 13.5px;
  color: #cbd5e1;
}
.footer-bottom {
  padding-block-start: 22px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  font-size: 12.5px;
  color: #64748b;
}

/* Sticky Mobile Bar */
.p-mobile-bar {
  position: fixed;
  inset-inline: 0;
  inset-block-end: 0;
  z-index: 35;
  background: rgba(12, 16, 23, 0.96);
  backdrop-filter: blur(10px);
  border-block-start: 1px solid #263348;
  padding: 10px 14px;
  display: grid;
  grid-template-columns: 1.35fr 0.85fr;
  gap: 8px;
}
@media (min-width: 1024px) { .p-mobile-bar { display: none; } }
.p-mobile-bar a {
  padding: 11px 12px;
  border-radius: 9px;
  font-size: 13.5px;
  font-weight: 900;
  text-align: center;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* Native <dialog> Lightbox */
dialog.lightbox-dialog {
  padding: 0;
  border: 1px solid #334155;
  border-radius: 14px;
  background: #0f1623;
  color: #f8fafc;
  max-inline-size: min(92vw, 900px);
  max-block-size: 90dvh;
  overflow: auto;
  box-shadow: 0 25px 60px rgba(0, 0, 0, 0.72);
}
dialog.lightbox-dialog:modal { overscroll-behavior: contain; }
dialog.lightbox-dialog::backdrop {
  background: rgba(2, 6, 23, 0.82);
  backdrop-filter: blur(4px);
  overflow: hidden;
  overscroll-behavior: contain;
}
.lightbox-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 14px 16px;
  border-block-end: 1px solid #1e293b;
}
.lightbox-title { font-size: 14px; font-weight: 800; color: #f8fafc; margin: 0; }
.lightbox-close {
  background: #1e293b;
  border: 1px solid #334155;
  color: #f8fafc;
  font-weight: 800;
  font-size: 12.5px;
  padding: 6px 12px;
  border-radius: 7px;
  cursor: pointer;
}
.lightbox-body { padding: 14px 16px 18px; }
.lightbox-img {
  inline-size: 100%;
  max-block-size: 68dvh;
  object-fit: contain;
  border-radius: 9px;
  background: #020617;
}
.lightbox-caption { margin: 10px 0 0; font-size: 13px; color: #94a3b8; }

/* =========================================================
   GM1 DYNAMIC EVIDENCE-BACKED BLOCKS
   ========================================================= */

/* Compact Verified Identity Badges in Hero Dossier */
.p-dossier-badges {
  display: flex;
  flex-wrap: wrap;
  flex-wrap: balance;
  gap: 6px;
  margin-block-start: -6px;
}
.p-trust-pill {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 0.02em;
  color: #0f172a;
  background: #ede9df;
  border: 1px solid #d6d0c2;
  padding: 3px 9px;
  border-radius: 999px;
  white-space: nowrap;
}
.p-trust-dot {
  inline-size: 6px;
  block-size: 6px;
  border-radius: 50%;
  background: var(--accent-dark);
  flex-shrink: 0;
}

/* Dynamic Band 4.5: Operational Highlights (Dark Industrial Slate) */
.band-highlights {
  background-color: #111723;
  background-image:
    linear-gradient(to right, rgba(255, 255, 255, 0.024) 1px, transparent 1px),
    linear-gradient(to bottom, rgba(255, 255, 255, 0.024) 1px, transparent 1px);
  background-size: 36px 36px;
  color: #f8fafc;
  padding-block: 60px;
  border-block-end: 1px solid #1e293b;
}
.hl-head {
  max-inline-size: 680px;
  margin-block-end: 28px;
}
.hl-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 18px;
}
@media (min-width: 768px) {
  .hl-grid.cols-2 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .hl-grid.cols-3 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (min-width: 1024px) {
  .hl-grid.cols-3 { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}
.hl-card {
  min-inline-size: 0;
  background: rgba(15, 22, 35, 0.9);
  border: 1px solid #263348;
  border-block-start: 3px solid var(--accent);
  border-radius: 14px;
  padding: 22px 22px 20px;
  grid-row: span 3;
  display: grid;
  grid-template-rows: auto 1fr auto;
  grid-template-rows: subgrid;
  gap: 12px;
}
.hl-tag {
  display: inline-block;
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 11px;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--accent-kicker);
  margin-block-end: 6px;
}
.hl-title {
  font-size: 17.5px;
  font-weight: 900;
  color: #ffffff;
  line-height: 1.25;
}
.hl-desc {
  margin: 0;
  font-size: 13.8px;
  color: #cbd5e1;
  line-height: 1.58;
}
.hl-quote {
  margin: 0;
  padding: 10px 12px;
  background: rgba(255, 255, 255, 0.04);
  border-inline-start: 2px solid var(--accent);
  border-radius: 0 8px 8px 0;
  font-size: 12.5px;
  color: #e2e8f0;
  font-style: italic;
  line-height: 1.48;
}
.hl-quote strong { font-style: normal; color: var(--accent-kicker); }

/* Calculator Dynamic Online Estimate Strip */
.receipt-online-badge {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 11px;
  border-radius: 8px;
  background: #ede9df;
  border: 1px solid #d6d0c2;
  font-size: 12px;
  font-weight: 700;
  color: #0f172a;
  line-height: 1.4;
}

/* Band 6: Craft Topic Chips */
.topic-bar {
  display: flex;
  flex-wrap: wrap;
  flex-wrap: balance;
  gap: 8px;
  margin-block: -10px 22px;
}
.topic-pill {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 6px 12px;
  border-radius: 999px;
  background: #ffffff;
  border: 1px solid #d7d2c6;
  color: #1e293b;
  font-size: 12.5px;
  font-weight: 700;
  cursor: pointer;
  transition: border-color 0.15s, background 0.15s, color 0.15s;
}
.topic-pill:hover { border-color: #0c1017; }
.topic-pill.active {
  background: #0c1017;
  border-color: #0c1017;
  color: #ffffff;
}
.topic-cnt {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 11px;
  font-weight: 800;
  color: var(--accent-dark);
  background: #f5f3ee;
  padding: 1px 6px;
  border-radius: 999px;
}
.topic-pill.active .topic-cnt {
  background: var(--accent);
  color: var(--accent-cta-text);
}
.rev-card.topic-match,
.rev-spotlight.topic-match {
  border-color: var(--accent-dark);
  box-shadow: 0 0 0 2px var(--accent-glow), 0 10px 24px rgba(12, 16, 23, 0.08);
}

/* Owner Reply Block inside Reviews */
.owner-reply {
  margin-block-start: 10px;
  padding: 10px 13px;
  background: var(--stone);
  border-inline-start: 3px solid var(--accent-dark);
  border-radius: 0 8px 8px 0;
  font-size: 12.5px;
  color: #334155;
  line-height: 1.5;
}
.owner-reply-label {
  display: block;
  font-size: 11px;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--accent-dark);
  margin-block-end: 3px;
}

/* Native <details> Disclosures (More Reviews & Weekly Hours) */
details.gm1-disclosure {
  margin-block-start: 22px;
}
details.gm1-disclosure > summary {
  list-style: none;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 11px 18px;
  border-radius: 9px;
  background: #ffffff;
  border: 1px solid #cbd5e1;
  color: #0c1017;
  font-size: 13.5px;
  font-weight: 800;
  cursor: pointer;
  transition: border-color 0.15s, background 0.15s;
}
details.gm1-disclosure > summary::-webkit-details-marker { display: none; }
details.gm1-disclosure > summary:hover { border-color: #0c1017; background: var(--paper-warm); }
details.gm1-disclosure > summary::before {
  content: "▸";
  display: inline-block;
  font-size: 13px;
  color: var(--accent-dark);
  transform: rotate(0deg);
}
details.gm1-disclosure[open] > summary::before { transform: rotate(90deg); }
@media (prefers-reduced-motion: no-preference) {
  details.gm1-disclosure > summary::before { transition: transform 0.2s ease; }
  details.gm1-disclosure::details-content {
    interpolate-size: allow-keywords;
    overflow: clip;
    contain: layout;
    transition: block-size 0.28s ease-in-out, content-visibility 0.28s ease-in-out;
    transition-behavior: allow-discrete;
  }
  details.gm1-disclosure:not([open])::details-content { block-size: 0; }
}
.more-rev-wrap {
  padding-block-start: 18px;
}

/* Contact Hours Disclosure & Social Links */
.contact-hours-line {
  display: flex;
  align-items: center;
  gap: 7px;
  color: #e2e8f0;
  font-weight: 700;
}
details.hours-disclosure {
  margin-block-start: 2px;
}
details.hours-disclosure > summary {
  list-style: none;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12.5px;
  font-weight: 700;
  color: var(--accent-kicker);
  cursor: pointer;
}
details.hours-disclosure > summary::-webkit-details-marker { display: none; }
details.hours-disclosure > summary::before {
  content: "▸";
  display: inline-block;
  font-size: 11px;
  transform: rotate(0deg);
}
details.hours-disclosure[open] > summary::before { transform: rotate(90deg); }
@media (prefers-reduced-motion: no-preference) {
  details.hours-disclosure > summary::before { transition: transform 0.2s ease; }
}
.hours-table {
  margin-block-start: 8px;
  padding-block-start: 8px;
  border-block-start: 1px solid #263348;
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 12.5px;
}
.hours-row {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  color: #cbd5e1;
}
.hours-row.is-closed span:last-child { color: #64748b; }
.contact-links-row {
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
  margin-block-start: 4px;
}
.contact-links-row a {
  color: var(--accent-kicker);
  font-weight: 800;
  font-size: 13px;
}
.contact-links-row a:hover { text-decoration: underline; }
""".strip()

SHARED_JS = r"""
(function () {
  // Mobile menu toggle
  const toggleBtn = document.getElementById('menuToggleBtn');
  const drawer = document.getElementById('mobileDrawer');
  if (toggleBtn && drawer) {
    toggleBtn.addEventListener('click', () => {
      const open = drawer.classList.toggle('open');
      toggleBtn.setAttribute('aria-expanded', String(open));
    });
    drawer.querySelectorAll('a').forEach((a) => a.addEventListener('click', () => {
      drawer.classList.remove('open');
      toggleBtn.setAttribute('aria-expanded', 'false');
    }));
  }

  // Live Itemized Quote Console
  const calc = document.getElementById('waterCalc');
  if (calc) {
    const state = { service: 'water_softener', area: 'std', cond: 'city' };
    const labels = { service: '', area: '', cond: '' };
    const priceTable = {
      water_softener:         { small: [1450, 2200], std: [1950, 2950], large: [2650, 3950], comm: [4200, 7800] },
      whole_house_filtration: { small: [1350, 2100], std: [1850, 2850], large: [2500, 3800], comm: [3900, 7200] },
      combo_softener_filter:  { small: [2400, 3500], std: [3200, 4800], large: [4300, 6400], comm: [6800, 12500] },
      reverse_osmosis:        { small: [550, 900],   std: [750, 1250],  large: [950, 1550],  comm: [1800, 3600] },
      iron_sulfur:            { small: [1850, 2900], std: [2450, 3850], large: [3200, 4950], comm: [5200, 9500] },
      uv_sterilization:       { small: [950, 1550],  std: [1250, 1950], large: [1650, 2600], comm: [2800, 5200] },
      salt_delivery:          { small: [120, 240],   std: [180, 340],   large: [260, 480],   comm: [480, 950] },
      water_testing:          { small: [95, 195],    std: [125, 245],   large: [175, 320],   comm: [290, 550] },
      well_pumps:             { small: [850, 1650],  std: [1250, 2400], large: [1850, 3400], comm: [3200, 6200] },
      arsenic_pfas:           { small: [1950, 3100], std: [2650, 4200], large: [3500, 5400], comm: [5600, 10200] },
      water_refill_store:     { small: [35, 75],     std: [65, 130],    large: [110, 220],   comm: [240, 520] },
      water_heater_plumbing:  { small: [1100, 1850], std: [1550, 2550], large: [2200, 3600], comm: [3800, 6900] },
    };
    const condMult = { city: 1.0, well_std: 1.15, well_iron: 1.28 };

    const syncLabels = () => {
      ['service', 'area', 'cond'].forEach((g) => {
        const activeBtn = calc.querySelector('.calc-btn.active[data-group="' + g + '"]');
        if (activeBtn) {
          state[g] = activeBtn.dataset.val;
          labels[g] = activeBtn.textContent.trim();
        }
      });
    };

    const update = () => {
      const base = (priceTable[state.service] && priceTable[state.service][state.area]) || [450, 780];
      const mult = condMult[state.cond] || 1.0;
      const lo = Math.round((base[0] * mult) / 10) * 10;
      const hi = Math.round((base[1] * mult) / 10) * 10;
      const out = document.getElementById('calcRangeVal');
      if (out) out.textContent = '$' + lo.toLocaleString('en-US') + ' – $' + hi.toLocaleString('en-US');
      const rSvc = document.getElementById('rcptSvc');
      const rArea = document.getElementById('rcptArea');
      const rCond = document.getElementById('rcptCond');
      if (rSvc) rSvc.textContent = labels.service;
      if (rArea) rArea.textContent = labels.area;
      if (rCond) rCond.textContent = labels.cond;
    };

    calc.querySelectorAll('.calc-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        const g = btn.dataset.group;
        calc.querySelectorAll('.calc-btn[data-group="' + g + '"]').forEach((b) => b.classList.toggle('active', b === btn));
        syncLabels();
        update();
      });
    });
    syncLabels();
    update();
  }

  // Native <dialog closedby="any"> Lightbox + Safari fallback
  const dialog = document.getElementById('photoLightbox');
  const lbImg = document.getElementById('lightboxImg');
  const lbTitle = document.getElementById('lightboxTitle');
  const lbCaption = document.getElementById('lightboxCaption');

  if (dialog && lbImg) {
    document.querySelectorAll('[data-lightbox-src]').forEach((btn) => {
      btn.addEventListener('click', () => {
        lbImg.src = btn.getAttribute('data-lightbox-src') || '';
        lbImg.alt = btn.getAttribute('data-lightbox-title') || 'Customer review photo';
        if (lbTitle) lbTitle.textContent = btn.getAttribute('data-lightbox-title') || '';
        if (lbCaption) lbCaption.textContent = btn.getAttribute('data-lightbox-caption') || '';
        dialog.showModal();
      });
    });
    if (!('closedBy' in HTMLDialogElement.prototype)) {
      const outside = (e) => {
        const r = dialog.getBoundingClientRect();
        return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
      };
      let pressedOutside = false;
      dialog.addEventListener('pointerdown', (e) => { pressedOutside = outside(e); });
      dialog.addEventListener('pointerup', (e) => { if (pressedOutside && outside(e)) dialog.close(); });
    }
  }

  // Interactive Topic Chips (highlight matching reviews & auto-open extra reviews if matched there)
  const topicPills = Array.from(document.querySelectorAll('.topic-pill[data-topic]'));
  if (topicPills.length > 0) {
    const revCards = Array.from(document.querySelectorAll('#reviews .rev-spotlight, #reviews .rev-card'));
    const moreDisc = document.querySelector('#reviews details.gm1-disclosure');
    let activeTopic = '';
    topicPills.forEach((pill) => {
      pill.addEventListener('click', () => {
        const topic = (pill.getAttribute('data-topic') || '').toLowerCase();
        activeTopic = activeTopic === topic ? '' : topic;
        topicPills.forEach((p) => {
          const isAct = activeTopic !== '' && (p.getAttribute('data-topic') || '').toLowerCase() === activeTopic;
          p.classList.toggle('active', isAct);
          p.setAttribute('aria-pressed', String(isAct));
        });
        let matchedInMore = false;
        const words = activeTopic ? activeTopic.split(/\s+/).filter((w) => w.length >= 3) : [];
        revCards.forEach((card) => {
          if (!activeTopic) {
            card.classList.remove('topic-match');
            return;
          }
          const txt = (card.textContent || '').toLowerCase();
          const hit = txt.includes(activeTopic) || (words.length > 0 && words.every((w) => txt.includes(w)));
          card.classList.toggle('topic-match', hit);
          if (hit && moreDisc && moreDisc.contains(card)) matchedInMore = true;
        });
        if (matchedInMore && moreDisc && !moreDisc.open) moreDisc.open = true;
      });
    });
  }

  // Silent Visitor Radar (English showcase pages only)
  const slug = document.body.getAttribute('data-radar-slug');
  const lang = document.body.getAttribute('data-page-lang');
  if (slug && lang === 'en') {
    try {
      fetch('/api/radar', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          slug,
          referrer: document.referrer || '',
          screen: window.innerWidth + 'x' + window.innerHeight,
        }),
        keepalive: true,
      }).catch(() => {});
    } catch (_) {}
  }
})();
""".strip()


def render_contractor_page(lead: Dict[str, Any], css_v: str, js_v: str, is_ru: bool = False, total_leads: int = 211) -> str:
    pal = ACCENT_PALETTES.get(lead.get("palette", "amber"), ACCENT_PALETTES["amber"])
    loc_en = f"{lead['city']}, {lead['state']}" if lead["city"] else lead["state"]
    loc_ru = f"{lead['city']}, {lead['stateRu']}" if lead["city"] else lead["stateRu"]
    loc = loc_ru if is_ru else loc_en

    has_equipment = bool(lead.get("equipment"))
    nav_items = [
        ("#services", "Услуги" if is_ru else "Services"),
        *( [("#equipment", "Техника" if is_ru else "Equipment")] if has_equipment else [] ),
        ("#standards", "Стандарты" if is_ru else "Standards"),
        ("#calculator", "Расчёт" if is_ru else "Estimate"),
        ("#reviews", "Отзывы" if is_ru else "Reviews"),
    ]
    nav_html = "\n".join(f'<a href="{href}">{esc(label)}</a>' for href, label in nav_items)

    # RU-only internal review micro-bar (strictly OMITTED on EN pages!)
    ru_bar_html = ""
    if is_ru:
        ru_bar_html = f"""
        <div class="ru-bar">
          <div class="wrap ru-bar-inner">
            <a class="ru-back" href="/">← Все {total_leads} компаний</a>
            <div class="ru-lang-switch" aria-label="Переключатель языка">
              <a href="/{esc(lead['slug'])}">EN</a>
              <a href="/{esc(lead['slug'])}/ru" class="active">RU</a>
            </div>
          </div>
        </div>
        """

    headline = lead["offer"]["headlineRu"] if is_ru else lead["offer"]["headlineEn"]
    copy_pack = lead.get("copy") or {}
    subhead = (
        copy_pack.get("heroSubRu") if is_ru else copy_pack.get("heroSubEn")
    ) or (lead["offer"]["subRu"] if is_ru else lead["offer"]["subEn"])
    svc_lead = (
        copy_pack.get("servicesLeadRu") if is_ru else copy_pack.get("servicesLeadEn")
    ) or (f"Системы умягчения, фильтрации и обратного осмоса в {loc}." if is_ru else f"Whole-house water softeners, filtration, and drinking water systems across {loc}.")

    # Distinct Hero quote vs Featured Spotlight review (strictly zero duplication!)
    all_revs = lead.get("reviews") or []
    featured_idx = lead.get("featuredReviewIdx")
    hero_idx = lead.get("heroReviewIdx")
    featured_rev = all_revs[featured_idx] if (featured_idx is not None and featured_idx < len(all_revs)) else (all_revs[0] if all_revs else None)
    hero_rev = all_revs[hero_idx] if (hero_idx is not None and hero_idx < len(all_revs)) else featured_rev
    hero_quote_text = f"“{hero_rev['text']}”" if hero_rev else ""

    # Band 2: Numbered Architectural Services Ledger (ZERO boxed cards, ZERO meta-copy!)
    svc_rows = []
    for idx, s in enumerate(lead["services"], start=1):
        svc_rows.append(f"""
        <div class="ledger-row">
          <div class="ledger-num">{idx:02d}</div>
          <div class="ledger-body">
            <div class="ledger-top-line">
              <h3 class="ledger-title">{esc(s['titleRu'] if is_ru else s['titleEn'])}</h3>
              <span class="ledger-spec">{esc(s['specRu'] if is_ru else s['specEn'])}</span>
            </div>
            <p class="ledger-desc">{esc(s['descRu'] if is_ru else s['descEn'])}</p>
          </div>
        </div>
        """)

    # Band 3: Equipment Blueprint Spec Matrix (STRICTLY NO PHOTOS, ZERO meta-copy!)
    eq_section_html = ""
    if has_equipment:
        eq_rows = []
        for idx, eq in enumerate(lead["equipment"], start=1):
            pts = eq["pointsRu"] if is_ru else eq["pointsEn"]
            pts_html = "\n".join(f'<li><span class="spec-tick" aria-hidden="true">▸</span><span>{esc(pt)}</span></li>' for pt in pts)
            eq_rows.append(f"""
            <div class="spec-row">
              <div>
                <div class="spec-code">0{idx} · {esc(eq['badgeRu'] if is_ru else eq['badgeEn']).upper()}</div>
                <h3 class="spec-title">{esc(eq['titleRu'] if is_ru else eq['titleEn'])}</h3>
              </div>
              <p class="spec-desc">{esc(eq['descRu'] if is_ru else eq['descEn'])}</p>
              <ul class="spec-checks">{pts_html}</ul>
            </div>
            """)
        eq_section_html = f"""
        <section id="equipment" class="band-equipment">
          <div class="wrap">
            <div class="eq-head-row">
              <div>
                <span class="eyebrow-amber">{'Техническое оснащение' if is_ru else 'Equipment & Methods'}</span>
                <h2 class="h2-light">{'Чем и как работает бригада' if is_ru else 'How We Prep & Apply'}</h2>
              </div>
            </div>
            <div class="spec-matrix">
              {''.join(eq_rows)}
            </div>
          </div>
        </section>
        """

    # Band 4: Standards Open Editorial Matrix — UNIQUE REVIEWER QUOTES ONLY (zero repetition!)
    used_std_authors = {hero_rev["author"]} if hero_rev else set()
    std_items = []
    for idx, p in enumerate(lead["pains"], start=1):
        q_html = ""
        p_author = p.get("proofAuthor")
        if p.get("proofQuote") and p_author and p_author not in used_std_authors:
            used_std_authors.add(p_author)
            qs = p["proofQuote"][:145] + ("…" if len(p["proofQuote"]) > 145 else "")
            q_html = f'<blockquote class="std-quote">“{esc(qs)}” — <strong>{esc(p_author)}</strong></blockquote>'
        std_items.append(f"""
        <article class="std-item">
          <div>
            <div class="std-num-line">
              <span class="std-num">{idx:02d}</span>
              <span class="std-badge">{esc(p['badgeRu'] if is_ru else p['badgeEn'])}</span>
            </div>
            <h3 class="std-title">{esc(p['titleRu'] if is_ru else p['titleEn'])}</h3>
            <p class="std-desc">{esc(p['descRu'] if is_ru else p['descEn'])}</p>
          </div>
          {q_html}
        </article>
        """)

    # Band 5: 100% Dynamic Calculator strictly derived from THIS company's verified `services`!
    svc_keys = {s["key"] for s in lead["services"]}
    has_softener = "water_softener" in svc_keys
    has_filtration = "whole_house_filtration" in svc_keys
    has_ro = "reverse_osmosis" in svc_keys
    has_iron = "iron_sulfur" in svc_keys
    has_uv = "uv_sterilization" in svc_keys
    has_salt = "salt_delivery" in svc_keys
    has_testing = "water_testing" in svc_keys
    has_any_photos = any(bool(r.get("photos")) for r in all_revs)

    # Step 01 · System / Service options (ONLY real services offered by this company — zero fabrication!)
    calc_service_opts = []
    for s in lead["services"]:
        sk = s["key"]
        if sk == "water_softener":
            calc_service_opts.append(("water_softener", "Умягчитель воды на весь дом" if is_ru else "Whole-House Water Softener"))
            if has_filtration:
                calc_service_opts.append(("combo_softener_filter", "Умягчитель + угольный фильтр" if is_ru else "Softener + Whole-House Carbon"))
        elif sk == "whole_house_filtration":
            calc_service_opts.append(("whole_house_filtration", "Магистральная фильтрация" if is_ru else "Whole-House Filtration System"))
        elif sk == "reverse_osmosis":
            calc_service_opts.append(("reverse_osmosis", "Обратный осмос под мойку" if is_ru else "Under-Sink Reverse Osmosis"))
        elif sk == "iron_sulfur":
            calc_service_opts.append(("iron_sulfur", "Обезжелезивание / сероводород" if is_ru else "Iron & Sulfur Well Treatment"))
        elif sk == "uv_sterilization":
            calc_service_opts.append(("uv_sterilization", "УФ-обеззараживание воды" if is_ru else "UV Water Disinfection"))
        elif sk == "salt_delivery":
            calc_service_opts.append(("salt_delivery", "Доставка соли / сервис" if is_ru else "Salt Delivery & Routine Service"))
        elif sk == "water_testing":
            calc_service_opts.append(("water_testing", "Анализ и диагностика воды" if is_ru else "In-Home Water Quality Testing"))
        elif sk == "well_pumps":
            calc_service_opts.append(("well_pumps", "Скважинный насос / гидробак" if is_ru else "Well Pump & Pressure Tank"))
        elif sk == "arsenic_pfas":
            calc_service_opts.append(("arsenic_pfas", "Удаление мышьяка / PFAS" if is_ru else "Arsenic, Lead & PFAS Filtration"))
        elif sk == "water_refill_store":
            calc_service_opts.append(("water_refill_store", "Розлив RO / щелочной воды" if is_ru else "Purified & Alkaline Water Refills"))
        elif sk == "water_heater_plumbing":
            calc_service_opts.append(("water_heater_plumbing", "Водонагреватель / ремонт труб" if is_ru else "Water Heater & Line Repair"))

    seen_c = set()
    dedup_opts = []
    for k, lbl in calc_service_opts:
        if k not in seen_c:
            seen_c.add(k)
            dedup_opts.append((k, lbl))
    calc_service_opts = dedup_opts[:4]
    if not calc_service_opts:
        calc_service_opts = [("whole_house_filtration", "Магистральная фильтрация" if is_ru else "Whole-House Filtration System")]

    calc_svc_btns_html = "\n".join(
        f'<button type="button" class="calc-btn {"active" if i == 0 else ""}" data-group="service" data-val="{esc(val)}">{esc(lbl)}</button>'
        for i, (val, lbl) in enumerate(calc_service_opts)
    )

    # Step 02 · Home Size / Demand
    area_opts = [
        ("small", "1–2 санузла (1–2 чел.)" if is_ru else "1–2 Bathrooms (1–2 People)"),
        ("std", "2.5–3 санузла (3–4 чел.)" if is_ru else "2.5–3 Bathrooms (3–4 People)"),
        ("large", "4+ санузла (5+ чел.)" if is_ru else "4+ Bathrooms (5+ People)"),
        ("comm", "Коммерческий объект" if is_ru else "Commercial / High-Flow"),
    ]
    calc_area_btns_html = "\n".join(
        f'<button type="button" class="calc-btn {"active" if val == "std" else ""}" data-group="area" data-val="{esc(val)}">{esc(lbl)}</button>'
        for val, lbl in area_opts
    )

    # Step 03 · Water Source & Chemistry
    if has_iron:
        cond_opts = [
            ("city", "Городская вода (жёсткость / хлор)" if is_ru else "City Water (Hardness & Chlorine)"),
            ("well_std", "Скважина (жёсткость и осадок)" if is_ru else "Private Well (Hardness & Sediment)"),
            ("well_iron", "Скважина (железо / сероводород)" if is_ru else "Well Water (Iron & Sulfur Odor)"),
        ]
    else:
        cond_opts = [
            ("city", "Городская вода (жёсткость / хлор)" if is_ru else "City Water (Hardness & Chlorine)"),
            ("well_std", "Частная скважина (жёсткость)" if is_ru else "Private Well (Hardness / Sediment)"),
            ("well_iron", "Сильная жёсткость / накипь" if is_ru else "Very Hard Water / Heavy Scale"),
        ]
    receipt_note_txt = (
        "Точная письменная смета подтверждается после замера жёсткости, TDS и осмотра точки врезки в доме."
        if is_ru else
        "Final written pricing is confirmed on-site after testing your water hardness, TDS, and plumbing layout."
    )
    calc_cond_btns_html = "\n".join(
        f'<button type="button" class="calc-btn {"active" if val == "city" else ""}" data-group="cond" data-val="{esc(val)}">{esc(lbl)}</button>'
        for val, lbl in cond_opts
    )

    # Dynamic Hero Footer scroll label (NEVER promises Equipment or Photos if not present!)
    foot_parts_en = ["Services"]
    foot_parts_ru = ["Услуги"]
    if has_equipment:
        foot_parts_en.append("Equipment")
        foot_parts_ru.append("техника")
    foot_parts_en.append("Standards")
    foot_parts_ru.append("стандарты")
    if has_any_photos:
        foot_parts_en.append("Project Photos")
        foot_parts_ru.append("фото работ")
    else:
        foot_parts_en.append("Reviews")
        foot_parts_ru.append("отзывы")
    hero_foot_label = (
        f"{', '.join(foot_parts_ru[:-1])} и {foot_parts_ru[-1]} ↓"
        if is_ru else
        f"Scroll for {', '.join(foot_parts_en[:-1])} & {foot_parts_en[-1]} ↓"
    )
    reviews_eyebrow = (
        ("Отзывы и фото работ" if has_any_photos else "Отзывы клиентов")
        if is_ru else
        ("Customer Reviews & Photos" if has_any_photos else "Customer Reviews")
    )
    reviews_heading = (
        ("Реальные выполненные объекты" if has_any_photos else "Что говорят клиенты")
        if is_ru else
        ("Recent Jobs & Client Feedback" if has_any_photos else "What Local Clients Say")
    )

    # GM1 Evidence-Backed Dynamic Data Pack (gracefully omitted when absent)
    gm1 = lead.get("gm1") or {}
    gm1_badges = gm1.get("badges") or []
    gm1_modules = gm1.get("modules") or []
    gm1_topics = gm1.get("topics") or []
    gm1_hours = gm1.get("hours") or {}
    gm1_more_revs = gm1.get("moreReviews") or []
    gm1_payments = (gm1.get("paymentsRu") if is_ru else gm1.get("paymentsEn")) or []
    gm1_profiles = gm1.get("profiles") or []
    gm1_online_est = bool(gm1.get("hasOnlineEstimates"))

    # Hero compact verified badges (max 3 pills, zero bloat)
    hero_badges_html = ""
    if gm1_badges:
        pills = "".join(
            f'<span class="p-trust-pill"><span class="p-trust-dot" aria-hidden="true"></span>{esc(b["ru"] if is_ru else b["en"])}</span>'
            for b in gm1_badges[:3]
        )
        hero_badges_html = f'<div class="p-dossier-badges">{pills}</div>'

    # Dynamic Band 4.5: Operational Highlights (renders ONLY when >= 2 verified GM1 modules exist)
    highlights_section_html = ""
    if len(gm1_modules) >= 2:
        hl_cards = []
        for m in gm1_modules[:3]:
            q_html = ""
            if m.get("quoteText") and m.get("quoteAuthor"):
                q_html = f'<blockquote class="hl-quote">“{esc(m["quoteText"])}” — <strong>{esc(m["quoteAuthor"])}</strong></blockquote>'
            else:
                q_html = "<div></div>"
            hl_cards.append(f"""
            <article class="hl-card">
              <div>
                <span class="hl-tag">{esc(m['tagRu'] if is_ru else m['tagEn'])}</span>
                <h3 class="hl-title">{esc(m['titleRu'] if is_ru else m['titleEn'])}</h3>
              </div>
              <p class="hl-desc">{esc(m['descRu'] if is_ru else m['descEn'])}</p>
              {q_html}
            </article>
            """)
        cols_cls = "cols-3" if len(gm1_modules) >= 3 else "cols-2"
        highlights_section_html = f"""
        <section id="highlights" class="band-highlights">
          <div class="wrap">
            <div class="hl-head">
              <span class="eyebrow-amber">{'Специализация и график' if is_ru else 'Crew Profile & Scheduling'}</span>
              <h2 class="h2-light">{'Как мы работаем с объектами в регионе' if is_ru else f'Built for {loc} Property Owners'}</h2>
            </div>
            <div class="hl-grid {cols_cls}">
              {''.join(hl_cards)}
            </div>
          </div>
        </section>
        """

    # Calculator dynamic accepted payments + online estimates callout
    payments_line_html = ""
    if gm1_payments:
        payments_line_html = f'<div class="receipt-line"><span>{"Способы оплаты" if is_ru else "Payments"}</span><strong>{esc(", ".join(gm1_payments[:3]))}</strong></div>'
    online_est_html = ""
    if gm1_online_est:
        online_est_html = (
            '<div class="receipt-online-badge">'
            '<span class="p-trust-dot" aria-hidden="true"></span>'
            f'<span>{"Доступен предварительный онлайн-расчёт — позвоните или опишите вашу систему воды." if is_ru else "Online & quick remote estimates available — call to share your water setup."}</span>'
            '</div>'
        )

    # Helper to render an Owner Reply cleanly beneath a review (only when present!)
    owner_reply_title = (
        f"Ответ · {lead['ownerName']}" if (is_ru and lead.get("ownerName"))
        else ("Ответ компании" if is_ru
              else (f"Response from {lead['ownerName']}" if lead.get("ownerName") else "Owner response"))
    )

    def render_owner_reply(resp_text: str) -> str:
        if not resp_text:
            return ""
        return (
            '<div class="owner-reply">'
            f'<span class="owner-reply-label">{esc(owner_reply_title)}</span>'
            f'{esc(resp_text)}'
            '</div>'
        )

    # Band 6: Craft Topic Chips bar (renders ONLY when real craft topics exist)
    topic_bar_html = ""
    if gm1_topics:
        t_btns = "".join(
            f'<button type="button" class="topic-pill" data-topic="{esc(t["topic"])}" aria-pressed="false">'
            f'<span>{esc(t["labelRu"] if is_ru else t["labelEn"])}</span>'
            f'<span class="topic-cnt">{int(t["count"])}</span>'
            f'</button>'
            for t in gm1_topics[:6]
        )
        topic_bar_html = f'<div class="topic-bar" role="group" aria-label="{"Часто отмечают в отзывах" if is_ru else "Commonly mentioned in reviews"}">{t_btns}</div>'

    # Band 6: Featured Photo Review Spotlight + Balanced Subgrid Remaining Reviews
    spotlight_html = ""
    if featured_rev:
        has_spot_photos = bool(featured_rev.get("photos"))
        spot_photos_html = ""
        if has_spot_photos:
            p_btns = []
            for p_i, p_url in enumerate(featured_rev["photos"], start=1):
                pt = f"Фото к отзыву {featured_rev['author']} (#{p_i})" if is_ru else f"Customer photo from {featured_rev['author']}'s review (#{p_i})"
                cap = f"{featured_rev['author']} — {featured_rev['text'][:120]}…"
                p_btns.append(f"""
                <button type="button" class="rev-img-btn"
                  data-lightbox-src="{esc(p_url)}"
                  data-lightbox-title="{esc(pt)}"
                  data-lightbox-caption="{esc(cap)}"
                  aria-label="{esc(pt)}">
                  <img src="{esc(p_url)}" alt="{esc(pt)}" loading="lazy" decoding="async">
                </button>
                """)
            single_cls = " single-photo" if len(featured_rev["photos"]) == 1 else ""
            spot_photos_html = f'<div class="spot-photos{single_cls}">{"".join(p_btns)}</div>'
        spotlight_html = f"""
        <article class="rev-spotlight{' has-photos' if has_spot_photos else ''}">
          <div>
            <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
              {render_stars_svg(featured_rev['rating'], 17)}
              <span class="rev-date">{esc(featured_rev['date'])}</span>
            </div>
            <p class="spot-quote">“{esc(featured_rev['text'])}”</p>
            <div class="rev-author">— {esc(featured_rev['author'])}</div>
            {render_owner_reply(featured_rev.get('ownerResponse') or '')}
          </div>
          {spot_photos_html}
        </article>
        """

    raw_other = [
        r for r in all_revs
        if r is not featured_rev and (r is not hero_rev or len(all_revs) <= 4)
    ]
    if len(raw_other) >= 4:
        other_revs = raw_other[:4]
        rev_grid_cls = "rev-grid"
    elif len(raw_other) == 3:
        other_revs = raw_other
        rev_grid_cls = "rev-grid cols-3"
    else:
        other_revs = raw_other
        rev_grid_cls = "rev-grid"

    def build_rev_card(r: Dict[str, Any]) -> str:
        photos_strip = ""
        if r.get("photos"):
            btns = []
            for pi, pu in enumerate(r["photos"], start=1):
                pt = f"Фото к отзыву {r['author']} (#{pi})" if is_ru else f"Customer photo from {r['author']}'s review (#{pi})"
                cap = f"{r['author']} — {r['text'][:120]}…"
                btns.append(f"""
                <button type="button" class="rev-img-btn"
                  data-lightbox-src="{esc(pu)}"
                  data-lightbox-title="{esc(pt)}"
                  data-lightbox-caption="{esc(cap)}"
                  aria-label="{esc(pt)}">
                  <img src="{esc(pu)}" alt="{esc(pt)}" loading="lazy" decoding="async">
                </button>
                """)
            photos_strip = f'<div class="rev-thumb-strip">{"".join(btns)}</div>'
        return f"""
        <article class="rev-card">
          <div class="rev-card-head">
            {render_stars_svg(r['rating'], 14)}
            <span class="rev-date">{esc(r['date'])}</span>
          </div>
          <div class="rev-body-col">
            <p class="rev-text">“{esc(r['text'])}”</p>
            {photos_strip}
            {render_owner_reply(r.get('ownerResponse') or '')}
          </div>
          <div class="rev-card-foot">
            <span class="rev-author">{esc(r['author'])}</span>
          </div>
        </article>
        """

    other_cards = [build_rev_card(r) for r in other_revs]

    # Native <details> Disclosure for Additional Deep Reviews (4-6 more verified 5-star reviews)
    more_reviews_html = ""
    if gm1_more_revs:
        m_cards = [build_rev_card(r) for r in gm1_more_revs[:6]]
        m_cnt = len(m_cards)
        m_cls = "rev-grid cols-3" if m_cnt in (3, 6) else "rev-grid"
        m_lbl = f"Показать ещё {m_cnt} отзывов клиентов" if is_ru else f"Read {m_cnt} more customer reviews"
        more_reviews_html = f"""
        <details class="gm1-disclosure">
          <summary>{esc(m_lbl)}</summary>
          <div class="more-rev-wrap">
            <div class="{m_cls}">{"".join(m_cards)}</div>
          </div>
        </details>
        """

    # Band 7: Dynamic Weekly Hours Disclosure + Verified Social Profiles
    contact_hours_html = ""
    hrs_sum = (gm1_hours.get("summaryRu") if is_ru else gm1_hours.get("summaryEn")) or ""
    hrs_rows = gm1_hours.get("rows") or []
    if hrs_sum:
        rows_markup = ""
        if len(hrs_rows) >= 5:
            h_items = "".join(
                f'<div class="hours-row{" is-closed" if hr.get("isClosed") else ""}">'
                f'<span>{esc(hr["dayRu"] if is_ru else hr["dayEn"])}</span>'
                f'<span>{esc(hr["hoursRu"] if is_ru else hr["hoursEn"])}</span>'
                f'</div>'
                for hr in hrs_rows
            )
            rows_markup = f"""
            <details class="hours-disclosure">
              <summary>{'Расписание на неделю' if is_ru else 'Full 7-day hours'}</summary>
              <div class="hours-table">{h_items}</div>
            </details>
            """
        contact_hours_html = f'<div class="contact-hours-line">🕒 {esc(hrs_sum)}</div>{rows_markup}'

    contact_links_items = []
    if lead.get("mapsUrl"):
        contact_links_items.append(f'<a href="{esc(lead["mapsUrl"])}" target="_blank" rel="noopener noreferrer">{"Построить маршрут ↗" if is_ru else "Get Directions ↗"}</a>')
    for prof in gm1_profiles:
        contact_links_items.append(f'<a href="{esc(prof["url"])}" target="_blank" rel="noopener noreferrer">{esc(prof["network"])} ↗</a>')
    contact_links_html = f'<div class="contact-links-row">{"".join(contact_links_items)}</div>' if contact_links_items else ""

    page_title = f"{lead['name']} — {headline}"
    return f"""<!doctype html>
<html lang="{'ru' if is_ru else 'en'}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(page_title)}</title>
  <meta name="description" content="{esc(subhead)}">
  <meta property="og:title" content="{esc(page_title)}">
  <meta property="og:description" content="{esc(subhead)}">
  <meta property="og:type" content="website">
  <link rel="stylesheet" href="/assets/water.css?v={css_v}">
  <style>
    :root {{
      --accent: {pal['accent']};
      --accent-hover: {pal['hover']};
      --accent-dark: {pal['dark']};
      --accent-cta-text: {pal['ctaText']};
      --accent-glow: {pal['glow']};
      --accent-grid: {pal['grid']};
      --accent-kicker: {pal['kicker']};
    }}
  </style>
</head>
<body data-page-lang="{'ru' if is_ru else 'en'}" data-radar-slug="{esc(lead['slug'])}">
  {ru_bar_html}

  <header class="p-header">
    <div class="wrap p-header-row">
      <a href="#top" class="p-brand">
        <span class="p-mark" aria-hidden="true">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19L8 5h8l4 14"/><path d="M12 5v3m0 4v3m0 4v1"/></svg>
        </span>
        <span class="p-brand-meta">
          <span class="p-brand-name">{esc(lead['name'])}</span>
          <span class="p-brand-loc">{esc(loc)}</span>
        </span>
      </a>

      <nav class="p-nav" aria-label="{'Основная навигация' if is_ru else 'Primary navigation'}">
        {nav_html}
      </nav>

      <div class="p-head-actions">
        <a href="tel:{esc(lead['phoneE164'])}" class="p-call-btn">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M6.62 10.79a15.05 15.05 0 006.59 6.59l2.2-2.2a1 1 0 011.01-.24c1.12.37 2.33.57 3.58.57a1 1 0 011 1V20a1 1 0 01-1 1C10.61 21 3 13.39 3 4a1 1 0 011-1h3.5a1 1 0 011 1c0 1.25.2 2.46.57 3.58a1 1 0 01-.25 1.01l-2.2 2.2z"/></svg>
          <span class="ph-full">{esc(lead['phone'])}</span>
          <span class="ph-short">{'Позвонить' if is_ru else 'Call'}</span>
        </a>
        <button id="menuToggleBtn" type="button" class="p-menu-btn" aria-label="{'Меню' if is_ru else 'Toggle menu'}" aria-expanded="false" aria-controls="mobileDrawer">
          <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg>
        </button>
      </div>
    </div>

    <div id="mobileDrawer" class="p-drawer">
      <div class="p-drawer-grid">{nav_html}</div>
      <a href="tel:{esc(lead['phoneE164'])}" class="p-btn-amber" style="inline-size:100%;">{'Позвонить: ' if is_ru else 'Call '}{esc(lead['phone'])}</a>
    </div>
  </header>

  <main id="top">
    <!-- BAND 1: FULL-VIEWPORT DARK ASPHALT HERO + CONTRASTING WARM-PAPER DOSSIER -->
    <section class="p-hero">
      <div class="p-hero-main">
        <div class="wrap p-hero-grid">
          <div class="p-hero-left">
            <div class="p-kicker-row">
              <span class="p-kicker-bar" aria-hidden="true"></span>
              <span>{esc(loc)}</span>
            </div>

            <h1 class="p-hero-h1">{esc(headline)}</h1>
            <p class="p-hero-sub">{esc(subhead)}</p>

            <div class="p-hero-ctas">
              <a href="tel:{esc(lead['phoneE164'])}" class="p-btn-amber">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M6.62 10.79a15.05 15.05 0 006.59 6.59l2.2-2.2a1 1 0 011.01-.24c1.12.37 2.33.57 3.58.57a1 1 0 011 1V20a1 1 0 01-1 1C10.61 21 3 13.39 3 4a1 1 0 011-1h3.5a1 1 0 011 1c0 1.25.2 2.46.57 3.58a1 1 0 01-.25 1.01l-2.2 2.2z"/></svg>
                <span>{'Позвонить: ' if is_ru else 'Call '}{esc(lead['phone'])}</span>
              </a>
              <a href="#calculator" class="p-btn-ghost">{'Рассчитать бюджет →' if is_ru else 'Ballpark Calculator →'}</a>
            </div>
          </div>

          <aside class="p-dossier" aria-label="{'Репутация и контакты' if is_ru else 'Customer Rating & Info'}">
            <div class="p-dossier-top">
              <div class="p-dossier-score-wrap">
                <span class="p-dossier-score">{lead['rating']:.1f}</span>
                <div>
                  {render_stars_svg(lead['rating'], 17)}
                  <div class="p-dossier-cnt">{lead['reviewCount']} {'отзывов клиентов' if is_ru else 'customer reviews'}</div>
                </div>
              </div>
            </div>

            {hero_badges_html}

            {f'<blockquote class="p-dossier-quote">{esc(hero_quote_text)}</blockquote><div class="p-dossier-author">— {esc(hero_rev["author"])}</div>' if hero_rev else ''}

            <div class="p-dossier-rows">
              {f'<div class="p-dossier-row"><span class="p-dossier-k">{"Бригадир" if is_ru else "Crew Lead"}</span><span class="p-dossier-v">{esc(lead["ownerName"])}</span></div>' if lead.get("ownerName") else ''}
              <div class="p-dossier-row">
                <span class="p-dossier-k">{'Адрес' if is_ru else 'Service Area'}</span>
                <span class="p-dossier-v">{esc(lead['address'])}</span>
              </div>
              {f'<div class="p-dossier-row"><span class="p-dossier-k">{"Отзывы" if is_ru else "Reviews"}</span><span class="p-dossier-v"><a href="{esc(lead["mapsUrl"])}" target="_blank" rel="noopener noreferrer">{"Читать все отзывы ↗" if is_ru else "Read all reviews ↗"}</a></span></div>' if lead.get("mapsUrl") else ''}
            </div>
          </aside>
        </div>
      </div>

      <div class="wrap p-hero-foot">
        <a href="#services">{esc(hero_foot_label)}</a>
      </div>
    </section>

    <!-- BAND 2: WARM STONE · STICKY SPLIT + NUMBERED SERVICES LEDGER -->
    <section id="services" class="band-services">
      <div class="wrap split-ledger">
        <div class="ledger-sticky">
          <span class="eyebrow-dark">{'Услуги' if is_ru else 'Services'}</span>
          <h2 class="h2-dark">{'Какие работы выполняем' if is_ru else 'What We Handle'}</h2>
          <p class="lead-dark">{esc(svc_lead)}</p>
          <a href="tel:{esc(lead['phoneE164'])}" class="btn-ink">{'Обсудить ваш объект →' if is_ru else 'Discuss Your Job →'}</a>
        </div>

        <div class="ledger-list">
          {''.join(svc_rows)}
        </div>
      </div>
    </section>

    <!-- BAND 3: DARK BLUEPRINT EQUIPMENT SPEC SHEET (ZERO PHOTOS) -->
    {eq_section_html}

    <!-- BAND 4: PURE WHITE OPEN EDITORIAL STANDARDS (NO CARD BOXES) -->
    <section id="standards" class="band-standards">
      <div class="wrap">
        <div class="std-header">
          <span class="eyebrow-dark">{'Стандарты работы' if is_ru else 'Work Standards'}</span>
          <h2 class="h2-dark">{'Как организована работа на участке' if is_ru else 'How Every Job Is Handled'}</h2>
        </div>

        <div class="std-matrix">
          {''.join(std_items)}
        </div>
      </div>
    </section>

    <!-- DYNAMIC BAND 4.5: GM1 EVIDENCE-BACKED OPERATIONAL HIGHLIGHTS -->
    {highlights_section_html}

    <!-- BAND 5: FLOATING DARK ESTIMATING CONSOLE + LIVE PAPER RECEIPT -->
    <section id="calculator" class="band-calc">
      <div class="wrap">
        <div class="std-header" style="margin-block-end:24px;">
          <span class="eyebrow-dark">{'Быстрый ориентир бюджета' if is_ru else '10-Second Ballpark Estimator'}</span>
          <h2 class="h2-dark">{'Прикиньте стоимость работ до звонка' if is_ru else 'Estimate Your Project Range'}</h2>
        </div>

        <div id="waterCalc" class="calc-console">
          <div class="calc-left">
            <div class="calc-grp">
              <span class="calc-step-lbl">{'01 · Система / услуга' if is_ru else '01 · System / Service'}</span>
              <div class="calc-opts">
                {calc_svc_btns_html}
              </div>
            </div>

            <div class="calc-grp">
              <span class="calc-step-lbl">{'02 · Размер дома и расход' if is_ru else '02 · Home Size & Usage'}</span>
              <div class="calc-opts">
                {calc_area_btns_html}
              </div>
            </div>

            <div class="calc-grp">
              <span class="calc-step-lbl">{'03 · Источник и состав воды' if is_ru else '03 · Water Source & Chemistry'}</span>
              <div class="calc-opts">
                {calc_cond_btns_html}
              </div>
            </div>
          </div>

          <div class="calc-receipt">
            <div>
              <div class="receipt-kicker">{'Ориентировочный расчёт' if is_ru else 'Estimated System Range'}</div>
              <div id="calcRangeVal" class="receipt-price">$1,950 – $2,950</div>
              <div class="receipt-lines">
                <div class="receipt-line"><span>{'Система' if is_ru else 'System'}</span><strong id="rcptSvc">—</strong></div>
                <div class="receipt-line"><span>{'Размер дома' if is_ru else 'Home Size'}</span><strong id="rcptArea">—</strong></div>
                <div class="receipt-line"><span>{'Вода' if is_ru else 'Water Source'}</span><strong id="rcptCond">—</strong></div>
                {payments_line_html}
              </div>
              {online_est_html}
            </div>
            <div>
              <p class="receipt-note" style="margin-block-end:12px;">{esc(receipt_note_txt)}</p>
              <a href="tel:{esc(lead['phoneE164'])}" class="p-btn-amber" style="inline-size:100%;">{'Уточнить смету: ' if is_ru else 'Confirm Quote: '}{esc(lead['phone'])}</a>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- BAND 6: SOFT STONE REVIEWS · FEATURED PHOTO SPOTLIGHT + BALANCED SUBGRID -->
    <section id="reviews" class="band-reviews">
      <div class="wrap">
        <div class="rev-head-flex">
          <div>
            <span class="eyebrow-dark">{esc(reviews_eyebrow)}</span>
            <h2 class="h2-dark">{esc(reviews_heading)}</h2>
          </div>
          {f'<a href="{esc(lead["mapsUrl"])}" target="_blank" rel="noopener noreferrer" class="btn-ink">{"Все отзывы клиентов ↗" if is_ru else "Read More Reviews ↗"}</a>' if lead.get("mapsUrl") else ''}
        </div>

        {topic_bar_html}

        {spotlight_html}

        {f'<div class="{rev_grid_cls}">{"".join(other_cards)}</div>' if other_cards else ''}

        {more_reviews_html}
      </div>
    </section>

    <!-- BAND 7: BOLD CLOSING CONTACT BANNER -->
    <section id="contact" class="band-contact">
      <div class="wrap">
        <div class="contact-banner">
          <div>
            <span class="eyebrow-amber">{'Диагностика и расчёт' if is_ru else 'Water Test & Quote'}</span>
            <h2 class="h2-light">{'Запланировать анализ воды и расчёт' if is_ru else 'Schedule a Water Test & Quote'}</h2>
            <a href="tel:{esc(lead['phoneE164'])}" class="big-phone-link">{esc(lead['phone'])}</a>
          </div>

          <div class="contact-box">
            <div style="font-size:18px;font-weight:900;color:#ffffff;">{esc(lead['name'])}</div>
            <div>📍 {esc(lead['address'])}</div>
            {contact_hours_html}
            {contact_links_html}
          </div>
        </div>

        <footer class="footer-bottom">
          <span>© {esc(lead['name'])} · {esc(loc)}</span>
          <span>{esc(lead['phone'])}</span>
        </footer>
      </div>
    </section>
  </main>

  <div class="p-mobile-bar">
    <a href="tel:{esc(lead['phoneE164'])}" style="background:var(--accent);color:var(--accent-cta-text);">{'📞 Позвонить' if is_ru else '📞 Call ' + esc(lead['phone'])}</a>
    <a href="#calculator" style="background:#161f30;color:#f8fafc;border:1px solid #334155;">{'Расчёт' if is_ru else 'Estimate'}</a>
  </div>

  <dialog id="photoLightbox" class="lightbox-dialog" closedby="any" aria-labelledby="lightboxTitle">
    <div class="lightbox-head">
      <h1 id="lightboxTitle" class="lightbox-title">{'Фотография из отзыва' if is_ru else 'Customer Photo'}</h1>
      <form method="dialog">
        <button type="submit" class="lightbox-close">{'Закрыть' if is_ru else 'Close'}</button>
      </form>
    </div>
    <div class="lightbox-body">
      <img id="lightboxImg" class="lightbox-img" src="" alt="">
      <p id="lightboxCaption" class="lightbox-caption"></p>
    </div>
  </dialog>

  <script src="/assets/water.js?v={js_v}" defer></script>
</body>
</html>
"""


def render_directory_page(leads: List[Dict[str, Any]]) -> str:
    rows_html = []
    batch1_cnt = sum(1 for l in leads if l.get("batch", 1) == 1)
    batch2_cnt = sum(1 for l in leads if l.get("batch", 1) == 2)
    for l in leads:
        bnum = str(l.get("batch", 1))
        blabel = "Партия 2 (Новые)" if bnum == "2" else "Партия 1"
        rows_html.append(f"""
        <article class="dir-card" data-search="{esc((l['name'] + ' ' + l['city'] + ' ' + l['state'] + ' batch' + bnum).lower())}" data-mgr="batch{bnum}">
          <div class="dir-top">
            <span class="dir-pill">{esc(l['state'])} · {esc(l['timezone'])}</span>
            <span class="dir-mgr">{blabel}</span>
            <span class="dir-rating">★ {l['rating']:.1f} ({l['reviewCount']})</span>
          </div>
          <h2 class="dir-name">{esc(l['name'])}</h2>
          <p class="dir-meta">📍 {esc(l['city'])}, {esc(l['state'])} · 📞 {esc(l['phone'])}</p>
          <p class="dir-svcs">{esc(' • '.join(s['titleEn'] for s in l['services'][:3]))}</p>
          <div class="dir-links">
            <a href="/{esc(l['slug'])}" target="_blank" class="dir-btn primary">EN Витрина ↗</a>
            <a href="/{esc(l['slug'])}/ru" target="_blank" class="dir-btn">RU Проверка ↗</a>
          </div>
        </article>
        """)

    return f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Zonus Water Softening Showcase — {len(leads)} компаний и звонилка Павла</title>
  <style>
    *, *::before, *::after {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif; background: #0c1017; color: #e2e8f0; padding: 24px 16px 48px; }}
    .wrap {{ max-width: 1220px; margin: 0 auto; }}
    h1 {{ margin: 0 0 8px; font-size: clamp(1.5rem, 2.5vw, 2.1rem); color: #fff; }}
    .sub {{ color: #94a3b8; font-size: 14px; margin: 0 0 20px; }}
    .dialers {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; margin-bottom: 22px; }}
    .dialer-link {{ display: flex; align-items: center; justify-content: space-between; padding: 14px 16px; border-radius: 14px; background: #131c2c; border: 1px solid rgba(245, 158, 11, 0.35); color: #fff; text-decoration: none; font-weight: 800; }}
    .dialer-link:hover {{ background: #1a263b; }}
    .dialer-badge {{ font-size: 12px; color: #fcd34d; background: rgba(245, 158, 11, 0.14); padding: 3px 9px; border-radius: 999px; }}
    .controls {{ display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 20px; }}
    .search-in {{ flex: 1 1 260px; padding: 11px 14px; border-radius: 10px; border: 1px solid #334155; background: #111827; color: #fff; font-size: 14px; }}
    .filter-btn {{ padding: 9px 14px; border-radius: 10px; border: 1px solid #334155; background: #111827; color: #cbd5e1; font-weight: 700; font-size: 13px; cursor: pointer; }}
    .filter-btn.active {{ background: #f59e0b; border-color: #f59e0b; color: #0c1017; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 14px; }}
    .dir-card {{ background: #121a29; border: 1px solid #223047; border-radius: 14px; padding: 16px; display: flex; flex-direction: column; justify-content: space-between; gap: 10px; }}
    .dir-top {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 11.5px; }}
    .dir-pill {{ background: #1e293b; color: #cbd5e1; padding: 3px 8px; border-radius: 6px; font-weight: 700; }}
    .dir-mgr {{ background: rgba(16,185,129,0.14); color: #6ee7b7; padding: 3px 8px; border-radius: 6px; font-weight: 700; }}
    .dir-rating {{ margin-left: auto; color: #fcd34d; font-weight: 800; }}
    .dir-name {{ margin: 0; font-size: 16px; color: #fff; line-height: 1.3; }}
    .dir-meta {{ margin: 0; font-size: 12.5px; color: #94a3b8; }}
    .dir-svcs {{ margin: 0; font-size: 12px; color: #cbd5e1; }}
    .dir-links {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; padding-top: 6px; }}
    .dir-btn {{ text-align: center; padding: 8px 10px; border-radius: 9px; text-decoration: none; font-size: 12.5px; font-weight: 700; background: #1e293b; color: #e2e8f0; border: 1px solid #334155; }}
    .dir-btn.primary {{ background: #f59e0b; color: #0c1017; border-color: #f59e0b; }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>Zonus Water Softening &amp; Whole-House Filtration — {len(leads)} Витрин</h1>
    <p class="sub">EN-версии без переключателя языков · RU-версии для проверки · 100% проверены Site1 v5 (без живого сайта) · исходящий Zadarma: +1 585-438-0111</p>

    <div class="dialers">
      <a class="dialer-link" href="/pavel"><span>👨‍💼 Звонилка: Павел (US Time Only)</span><span class="dialer-badge">{len(leads)} лидов →</span></a>
    </div>

    <div class="controls">
      <input id="q" class="search-in" type="search" placeholder="Поиск по названию, городу, штату...">
      <button type="button" class="filter-btn active" data-mgr="all">Все ({len(leads)})</button>
    </div>

    <div id="dirGrid" class="grid">
      {''.join(rows_html)}
    </div>
  </div>
  <script>
    const q = document.getElementById('q');
    const cards = Array.from(document.querySelectorAll('.dir-card'));
    let activeMgr = 'all';
    const apply = () => {{
      const v = (q.value || '').trim().toLowerCase();
      cards.forEach(c => {{
        const okMgr = activeMgr === 'all' || c.dataset.mgr === activeMgr;
        const okQ = !v || (c.dataset.search || '').includes(v);
        c.style.display = (okMgr && okQ) ? '' : 'none';
      }});
    }};
    q.addEventListener('input', apply);
    document.querySelectorAll('.filter-btn').forEach(b => {{
      b.addEventListener('click', () => {{
        activeMgr = b.dataset.mgr;
        document.querySelectorAll('.filter-btn').forEach(x => x.classList.toggle('active', x === b));
        apply();
      }});
    }});
  </script>
</body>
</html>
"""


def main():
    leads = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    OUT_ASSETS.mkdir(parents=True, exist_ok=True)
    OUT_PAGES.mkdir(parents=True, exist_ok=True)

    css_v = hashlib.md5(SHARED_CSS.encode("utf-8")).hexdigest()[:8]
    js_v = hashlib.md5(SHARED_JS.encode("utf-8")).hexdigest()[:8]

    (OUT_ASSETS / "water.css").write_text(SHARED_CSS, encoding="utf-8")
    (OUT_ASSETS / "water.js").write_text(SHARED_JS, encoding="utf-8")

    for lead in leads:
        slug_dir = OUT_PAGES / lead["slug"]
        ru_dir = slug_dir / "ru"
        slug_dir.mkdir(parents=True, exist_ok=True)
        ru_dir.mkdir(parents=True, exist_ok=True)

        (slug_dir / "index.html").write_text(render_contractor_page(lead, css_v, js_v, is_ru=False, total_leads=len(leads)), encoding="utf-8")
        (ru_dir / "index.html").write_text(render_contractor_page(lead, css_v, js_v, is_ru=True, total_leads=len(leads)), encoding="utf-8")

    # Sync /prototype & /prototype/ru to the first photo-backed lead
    mk = next((l for l in leads if l.get("reviewPhotosCount", 0) > 0), leads[0])
    proto_dir = OUT_PAGES / "prototype"
    (proto_dir / "ru").mkdir(parents=True, exist_ok=True)
    (proto_dir / "index.html").write_text(render_contractor_page(mk, css_v, js_v, is_ru=False, total_leads=len(leads)), encoding="utf-8")
    (proto_dir / "ru" / "index.html").write_text(render_contractor_page(mk, css_v, js_v, is_ru=True, total_leads=len(leads)), encoding="utf-8")

    (OUT_PAGES / "index.html").write_text(render_directory_page(leads), encoding="utf-8")
    print(f"SUCCESS: Rendered all {len(leads)} EN + {len(leads)} RU pages + /prototype + directory (css v={css_v}, js v={js_v})")


if __name__ == "__main__":
    main()
