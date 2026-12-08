#!/usr/bin/env python3
"""
Generates standalone bilingual (EN/RU) Zadarma Cold-Calling Dialers for:
  - Umar    (50 leads: 34 new + 16 retry, Tashkent UTC+5, ET->CT->MT->PT) -> site_data/dialers/umar.html
  - Daria   (50 leads, ET->CT->MT->PT) -> site_data/dialers/daria.html
  - Ruslan  (50 leads, ET->CT->MT->PT) -> site_data/dialers/ruslan.html
  - Index              -> site_data/dialers/index.html

Features:
- Outgoing Zadarma number prominently displayed & copyable: +1 (585) 438-0111
- 1-click Copy Number for Zadarma (Async Clipboard API + command/commandfor + fallback)
- Live US local time & calling-window indicator per lead
- Full Asphalt Sealcoating & Paving scripts adapted from the Zonus Playbook PDF
- Prominent RED TABOO alert: NEVER say "Who I'm talking with?" / "Who am I talking to?"
- 7 Outcome buttons wired to POST /api/calls -> Telegram Bot notifications
- Full EN / RU language switcher
- Native <dialog closedby="any"> Call History modal with Safari fallback
"""

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIALER_LEADS_PATH = ROOT / "site_data" / "dialer_leads.json"
OUT_DIR = ROOT / "site_data" / "dialers"

OUTGOING_PHONE_PRETTY = "+1 (585) 438-0111"
OUTGOING_PHONE_RAW = "+15854380111"

MANAGERS = [
    {
        "id": "pavel",
        "nameEn": "Pavel",
        "nameRu": "Павел",
        "icon": "👨‍💼",
        "usTimeOnly": True,
    },
]


def esc(v: str) -> str:
    return html.escape(v or "", quote=True)


def render_dialer_html(mgr: dict, leads: list) -> str:
    leads_json = json.dumps(leads, ensure_ascii=False).replace("</", "<\\/")
    mgr_json = json.dumps(mgr, ensure_ascii=False)

    return f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Zonus Water Dialer — {esc(mgr['nameRu'])} ({len(leads)} Water Softening Leads)</title>
  <style>
    *, *::before, *::after {{ box-sizing: border-box; }}
    html {{ overflow-x: clip; -webkit-text-size-adjust: 100%; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif;
      background: #090d16;
      color: #e2e8f0;
      line-height: 1.5;
      overflow-x: clip;
      padding-bottom: 40px;
    }}
    a {{ color: inherit; text-decoration: none; }}
    button {{ font-family: inherit; }}
    h1, h2, h3 {{ margin: 0; text-wrap: balance; }}
    p {{ text-wrap: pretty; }}

    .topbar {{
      position: sticky;
      top: 0;
      z-index: 40;
      background: rgba(12, 18, 30, 0.95);
      backdrop-filter: blur(12px);
      border-bottom: 1px solid #1e293b;
    }}
    .wrap {{
      width: 100%;
      max-width: 1180px;
      margin: 0 auto;
      padding: 0 14px;
    }}
    .topbar-row {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      flex-wrap: wrap;
      padding: 10px 0;
    }}
    .mgr-pill {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
      background: #0f172a;
      border: 1px solid rgba(245, 158, 11, 0.4);
      padding: 6px 12px;
      border-radius: 10px;
      font-size: 13px;
      font-weight: 800;
      color: #fff;
    }}
    .dot-live {{
      width: 8px; height: 8px; border-radius: 999px; background: #22c55e;
      box-shadow: 0 0 8px rgba(34, 197, 94, 0.8);
    }}
    .outbound-pill {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
      background: rgba(16, 185, 129, 0.12);
      border: 1px solid rgba(16, 185, 129, 0.38);
      padding: 5px 10px;
      border-radius: 10px;
      font-size: 12px;
      color: #a7f3d0;
    }}
    .outbound-num {{
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-weight: 800;
      color: #ffffff;
      font-size: 13px;
    }}
    .company-pill {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      background: rgba(59, 130, 246, 0.14);
      border: 1px solid rgba(96, 165, 250, 0.42);
      padding: 5px 10px;
      border-radius: 10px;
      font-size: 12px;
      color: #bfdbfe;
      flex-wrap: wrap;
    }}
    .company-pill-name {{
      color: #ffffff;
      font-weight: 900;
      font-size: 13px;
      letter-spacing: 0.02em;
    }}
    .company-pill-spell {{
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 11px;
      color: #93c5fd;
    }}
    .tz-nav-strip {{
      margin-top: 10px;
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
      gap: 8px;
    }}
    .tz-chip {{
      display: flex;
      flex-direction: column;
      gap: 3px;
      text-align: left;
      background: #111827;
      border: 1px solid #1f2937;
      border-radius: 12px;
      padding: 9px 11px;
      color: #e2e8f0;
      cursor: pointer;
      transition: border-color 0.15s, background 0.15s;
    }}
    .tz-chip:hover {{
      border-color: rgba(245, 158, 11, 0.55);
      background: #151f33;
    }}
    .tz-chip.active {{
      border-color: #f59e0b;
      background: rgba(245, 158, 11, 0.1);
      box-shadow: 0 0 0 1px rgba(245, 158, 11, 0.35);
    }}
    .tz-chip-top {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 6px;
      font-size: 12.5px;
      font-weight: 800;
      color: #fff;
    }}
    .tz-chip-cnt {{
      font-size: 11px;
      font-weight: 800;
      padding: 2px 7px;
      border-radius: 999px;
      background: rgba(245, 158, 11, 0.18);
      color: #fcd34d;
    }}
    .tz-chip-times {{
      font-size: 11px;
      color: #94a3b8;
      display: flex;
      justify-content: space-between;
      gap: 6px;
      flex-wrap: wrap;
    }}
    .tz-chip-win {{
      font-size: 11px;
      color: #7dd3fc;
      font-weight: 700;
    }}
    .badge-new {{
      background: rgba(16, 185, 129, 0.16);
      border-color: rgba(16, 185, 129, 0.45);
      color: #6ee7b7;
    }}
    .badge-retry {{
      background: rgba(245, 158, 11, 0.16);
      border-color: rgba(245, 158, 11, 0.45);
      color: #fcd34d;
    }}
    .badge-niche-water {{
      background: rgba(14, 165, 233, 0.16);
      border-color: rgba(56, 189, 248, 0.45);
      color: #7dd3fc;
    }}
    .badge-niche-asphalt {{
      background: rgba(249, 115, 22, 0.18);
      border-color: rgba(251, 146, 60, 0.5);
      color: #fdba74;
    }}
    .badge-niche-well {{
      background: rgba(16, 185, 129, 0.16);
      border-color: rgba(52, 211, 153, 0.45);
      color: #6ee7b7;
    }}
    .mini-copy-btn {{
      background: #065f46;
      border: 1px solid #10b981;
      color: #ecfdf5;
      border-radius: 7px;
      padding: 3px 8px;
      font-size: 11px;
      font-weight: 700;
      cursor: pointer;
      min-inline-size: 24px;
      min-block-size: 24px;
    }}
    .mini-copy-btn:hover {{ background: #047857; }}
    .topbar-right {{
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }}
    .lang-toggle {{
      display: inline-flex;
      background: #0f172a;
      border: 1px solid #334155;
      border-radius: 9px;
      padding: 2px;
    }}
    .lang-btn {{
      border: 0;
      background: transparent;
      color: #94a3b8;
      font-weight: 800;
      font-size: 12px;
      padding: 5px 10px;
      border-radius: 7px;
      cursor: pointer;
    }}
    .lang-btn.active {{
      background: #f59e0b;
      color: #090d16;
    }}
    .btn-ghost {{
      background: #1e293b;
      border: 1px solid #334155;
      color: #e2e8f0;
      font-size: 12px;
      font-weight: 700;
      padding: 7px 11px;
      border-radius: 9px;
      cursor: pointer;
    }}
    .btn-ghost:hover {{ background: #334155; }}

    /* Progress bar strip */
    .progress-strip {{
      margin-top: 14px;
      background: #111827;
      border: 1px solid #1f2937;
      border-radius: 14px;
      padding: 12px 14px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
    }}
    .prog-left {{
      display: flex;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
      font-size: 12.5px;
    }}
    .prog-track {{
      width: 140px;
      height: 8px;
      background: #090d16;
      border-radius: 999px;
      border: 1px solid #1f2937;
      overflow: hidden;
    }}
    .prog-fill {{
      height: 100%;
      background: linear-gradient(90deg, #f59e0b, #22c55e);
      transition: width 0.25s;
    }}
    .lead-select {{
      background: #090d16;
      border: 1px solid #334155;
      color: #f8fafc;
      border-radius: 8px;
      padding: 5px 9px;
      font-size: 12px;
      max-width: 240px;
    }}
    .stats-pills {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      font-size: 11.5px;
      font-weight: 700;
    }}
    .sp {{ padding: 4px 8px; border-radius: 7px; border: 1px solid #263348; background: #0b111e; }}
    .sp-green {{ color: #6ee7b7; border-color: rgba(16,185,129,0.4); }}
    .sp-blue {{ color: #7dd3fc; border-color: rgba(56,189,248,0.4); }}
    .sp-amber {{ color: #fcd34d; border-color: rgba(245,158,11,0.4); }}

    /* STRICT TABOO ALERT BANNER */
    .taboo-banner {{
      margin-top: 12px;
      background: linear-gradient(90deg, rgba(153, 27, 27, 0.34), rgba(127, 29, 29, 0.18));
      border: 1px solid rgba(248, 113, 113, 0.55);
      border-radius: 14px;
      padding: 11px 14px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 8px 16px;
      font-size: 12.5px;
    }}
    .taboo-main {{
      color: #fecaca;
      font-weight: 800;
    }}
    .taboo-main code {{
      background: rgba(239, 68, 68, 0.25);
      color: #ffffff;
      padding: 2px 6px;
      border-radius: 5px;
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    }}
    .taboo-alt {{
      color: #cbd5e1;
      font-size: 12px;
    }}

    /* MAIN 2-COLUMN WORKSPACE */
    .grid-main {{
      margin-top: 14px;
      display: grid;
      grid-template-columns: minmax(0, 1fr);
      gap: 14px;
      align-items: start;
    }}
    @media (min-width: 980px) {{
      .grid-main {{ grid-template-columns: minmax(0, 1.18fr) minmax(0, 0.82fr); }}
    }}
    .col {{ display: flex; flex-direction: column; gap: 14px; min-width: 0; }}

    .panel {{
      background: #111827;
      border: 1px solid #1f2937;
      border-radius: 16px;
      padding: 16px;
      min-width: 0;
    }}
    .card-badges {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 7px;
      margin-bottom: 10px;
    }}
    .badge {{
      display: inline-flex;
      align-items: center;
      gap: 5px;
      font-size: 11.5px;
      font-weight: 700;
      padding: 4px 9px;
      border-radius: 7px;
      background: #1e293b;
      color: #cbd5e1;
      border: 1px solid #334155;
    }}
    .badge-tz {{ background: rgba(56,189,248,0.14); color: #7dd3fc; border-color: rgba(56,189,248,0.35); }}
    .badge-rating {{ background: rgba(245,158,11,0.14); color: #fcd34d; border-color: rgba(245,158,11,0.35); }}
    .badge-owner {{ background: rgba(16,185,129,0.14); color: #6ee7b7; border-color: rgba(16,185,129,0.35); }}
    .badge-web {{ background: rgba(251,113,133,0.14); color: #fda4af; border-color: rgba(251,113,133,0.35); }}

    .company-name {{
      font-size: clamp(1.2rem, 2vw, 1.55rem);
      font-weight: 900;
      color: #ffffff;
      line-height: 1.2;
      margin-bottom: 6px;
      overflow-wrap: anywhere;
    }}
    .company-meta {{
      font-size: 12.5px;
      color: #94a3b8;
      display: flex;
      flex-direction: column;
      gap: 4px;
      margin-bottom: 12px;
    }}
    .tz-box {{
      background: #0b111e;
      border: 1px solid #263348;
      border-radius: 12px;
      padding: 11px 12px;
      display: flex;
      flex-direction: column;
      gap: 9px;
      font-size: 12px;
      margin-bottom: 12px;
    }}
    .tz-head {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 6px 12px;
      padding-bottom: 8px;
      border-bottom: 1px solid #1e293b;
    }}
    .tz-windows-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 8px;
    }}
    @media (max-width: 520px) {{
      .tz-windows-grid {{ grid-template-columns: minmax(0, 1fr); }}
    }}
    .tz-win-card {{
      background: #111827;
      border: 1px solid #1f2937;
      border-radius: 9px;
      padding: 8px 10px;
      min-width: 0;
    }}
    .tz-win-card.primary {{
      background: rgba(245, 158, 11, 0.08);
      border-color: rgba(245, 158, 11, 0.36);
    }}
    .tz-win-label {{
      font-size: 11px;
      font-weight: 700;
      color: #94a3b8;
      margin-bottom: 3px;
    }}
    .tz-win-card.primary .tz-win-label {{ color: #fcd34d; }}
    .tz-win-main {{
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 13px;
      font-weight: 900;
      color: #ffffff;
    }}
    .tz-win-alt {{
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 11px;
      color: #cbd5e1;
      margin-top: 2px;
    }}

    /* PRIMARY ZADARMA COPY BUTTON */
    .copy-wrap {{
      position: relative;
      display: flex;
      flex-direction: column;
      gap: 6px;
    }}
    .btn-zadarma-copy {{
      width: 100%;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      flex-wrap: wrap;
      background: linear-gradient(135deg, #22c55e, #10b981);
      color: #052e16;
      border: 0;
      border-radius: 13px;
      padding: 14px 16px;
      font-size: 15px;
      font-weight: 900;
      cursor: pointer;
      box-shadow: 0 10px 24px rgba(16, 185, 129, 0.28);
      transition: transform 0.12s, filter 0.12s;
    }}
    .btn-zadarma-copy:hover {{ filter: brightness(1.06); transform: translateY(-1px); }}
    .btn-zadarma-copy:active {{ transform: scale(0.99); }}
    .btn-zadarma-num {{
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 15px;
      font-weight: 900;
      background: rgba(5, 46, 22, 0.16);
      padding: 4px 10px;
      border-radius: 8px;
    }}
    .copy-status-bubble {{
      font-size: 12px;
      font-weight: 700;
      color: #6ee7b7;
      min-height: 18px;
      opacity: 0;
      transition: opacity 0.15s;
    }}
    .copy-status-bubble.visible {{ opacity: 1; }}

    .quick-links-row {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 8px;
    }}
    .qlink {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 7px 11px;
      border-radius: 9px;
      font-size: 12px;
      font-weight: 700;
      background: #172033;
      border: 1px solid #2b3a54;
      color: #e2e8f0;
      cursor: pointer;
    }}
    .qlink:hover {{ background: #22304a; }}
    .qlink-accent {{
      background: rgba(245, 158, 11, 0.15);
      border-color: rgba(245, 158, 11, 0.42);
      color: #fcd34d;
    }}

    .lead-intel {{
      margin-top: 12px;
      padding-top: 12px;
      border-top: 1px solid #1e293b;
      font-size: 12px;
      color: #cbd5e1;
      display: flex;
      flex-direction: column;
      gap: 6px;
    }}
    .quote-chip {{
      background: #0b111e;
      border-left: 3px solid #f59e0b;
      padding: 8px 10px;
      border-radius: 0 8px 8px 0;
      font-style: italic;
      color: #cbd5e1;
      font-size: 12px;
    }}

    /* SCRIPT TABS */
    .tabs {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 6px;
      background: #0b111e;
      padding: 4px;
      border-radius: 11px;
      border: 1px solid #1e293b;
      margin-bottom: 12px;
    }}
    @media (max-width: 560px) {{ .tabs {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
    .tab-btn {{
      border: 0;
      background: transparent;
      color: #94a3b8;
      font-size: 12px;
      font-weight: 800;
      padding: 8px 6px;
      border-radius: 8px;
      cursor: pointer;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }}
    .tab-btn.active {{
      background: #f59e0b;
      color: #090d16;
    }}
    .script-block {{
      background: #0b111e;
      border: 1px solid #1e293b;
      border-radius: 12px;
      padding: 12px;
      margin-bottom: 10px;
    }}
    .script-block:last-child {{ margin-bottom: 0; }}
    .script-block-head {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 7px;
      font-size: 11.5px;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: #fcd34d;
    }}
    .script-en {{
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 13px;
      color: #f8fafc;
      white-space: pre-line;
      line-height: 1.55;
    }}
    .script-ru {{
      margin-top: 8px;
      padding-top: 8px;
      border-top: 1px dashed #263348;
      font-size: 12.5px;
      color: #94a3b8;
      white-space: pre-line;
    }}
    .openers-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 10px;
      margin-bottom: 10px;
    }}
    @media (max-width: 640px) {{ .openers-grid {{ grid-template-columns: minmax(0, 1fr); }} }}
    .opener-card {{
      background: #0b111e;
      border: 1px solid #1e293b;
      border-radius: 12px;
      padding: 12px;
      min-width: 0;
    }}
    .opener-card.recommended {{
      border-color: rgba(16, 185, 129, 0.55);
      background: rgba(16, 185, 129, 0.06);
    }}
    .pause-pill {{
      display: inline-block;
      margin: 7px 0;
      padding: 2px 8px;
      border-radius: 6px;
      background: rgba(245, 158, 11, 0.16);
      border: 1px dashed rgba(245, 158, 11, 0.55);
      color: #fcd34d;
      font-size: 11px;
      font-weight: 800;
    }}
    .goal-pill {{
      background: rgba(16, 185, 129, 0.1);
      border: 1px solid rgba(16, 185, 129, 0.35);
      border-radius: 10px;
      padding: 9px 12px;
      margin-bottom: 10px;
      font-size: 12px;
      color: #a7f3d0;
    }}
    .sub-split-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 8px;
      margin-top: 6px;
    }}
    @media (max-width: 560px) {{ .sub-split-grid {{ grid-template-columns: minmax(0, 1fr); }} }}
    .sub-split-card {{
      background: #090e1a;
      border: 1px solid #263348;
      border-radius: 9px;
      padding: 9px 10px;
    }}
    /* VISUAL CALL #1 FLOWCHART */
    .flow-step {{
      background: #0b111e;
      border: 1px solid #24334a;
      border-radius: 13px;
      padding: 12px;
      min-width: 0;
    }}
    .flow-step.step-1 {{ border-color: rgba(16, 185, 129, 0.52); background: rgba(16, 185, 129, 0.05); }}
    .flow-step.step-2 {{ border-color: rgba(245, 158, 11, 0.45); background: rgba(245, 158, 11, 0.04); }}
    .flow-step.step-3 {{ border-color: rgba(56, 189, 248, 0.48); background: rgba(56, 189, 248, 0.05); }}
    .flow-step-head {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      flex-wrap: wrap;
      margin-bottom: 8px;
    }}
    .flow-step-title {{
      display: inline-flex;
      align-items: center;
      gap: 7px;
      font-size: 11.5px;
      font-weight: 900;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: #f8fafc;
    }}
    .flow-badge {{
      width: 20px;
      height: 20px;
      border-radius: 999px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      font-size: 11px;
      font-weight: 900;
      color: #090d16;
      background: #10b981;
      flex-shrink: 0;
    }}
    .step-2 .flow-badge {{ background: #f59e0b; }}
    .step-3 .flow-badge {{ background: #38bdf8; }}
    .flow-connector {{
      display: flex;
      justify-content: center;
      margin: 7px 0;
    }}
    .flow-connector-pill {{
      font-size: 11px;
      font-weight: 800;
      color: #94a3b8;
      background: #0f172a;
      border: 1px solid #263348;
      border-radius: 999px;
      padding: 2px 11px;
    }}
    .branch-grid {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 8px;
    }}
    @media (max-width: 680px) {{ .branch-grid {{ grid-template-columns: minmax(0, 1fr); }} }}
    .branch-box {{
      background: #0b111e;
      border: 1px solid #1f2d42;
      border-radius: 10px;
      padding: 9px 10px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      gap: 7px;
      font-size: 12px;
      min-width: 0;
    }}
    .branch-box.b-green {{ border-top: 3px solid #10b981; }}
    .branch-box.b-amber {{ border-top: 3px solid #f59e0b; }}
    .branch-box.b-blue  {{ border-top: 3px solid #38bdf8; }}
    .branch-dest-tag {{
      font-size: 11px;
      font-weight: 800;
      text-align: center;
      padding: 4px 7px;
      border-radius: 7px;
      background: rgba(16, 185, 129, 0.14);
      color: #6ee7b7;
    }}
    .b-blue .branch-dest-tag {{ background: rgba(56, 189, 248, 0.14); color: #7dd3fc; }}
    .branch-obj-btn {{
      width: 100%;
      border: 1px solid rgba(245, 158, 11, 0.5);
      background: rgba(245, 158, 11, 0.16);
      color: #fcd34d;
      border-radius: 7px;
      padding: 5px 8px;
      font-size: 11px;
      font-weight: 800;
      cursor: pointer;
    }}
    .branch-obj-btn:hover {{ background: rgba(245, 158, 11, 0.28); }}
    .closing-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 9px;
    }}
    @media (max-width: 640px) {{ .closing-grid {{ grid-template-columns: minmax(0, 1fr); }} }}
    .closing-card {{
      background: #0b111e;
      border: 1px solid #1f2d42;
      border-radius: 11px;
      padding: 10px 11px;
      min-width: 0;
    }}
    .closing-card.c-same {{ border-left: 3px solid #10b981; }}
    .closing-card.c-other {{ border-left: 3px solid #38bdf8; }}
    .self-intro-strip {{
      margin-top: 9px;
      padding: 8px 10px;
      border-radius: 9px;
      background: rgba(15, 23, 42, 0.85);
      border: 1px dashed rgba(16, 185, 129, 0.35);
      font-size: 11.5px;
      color: #cbd5e1;
    }}
    .secrets-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 7px;
      margin-bottom: 10px;
    }}
    @media (max-width: 520px) {{ .secrets-grid {{ grid-template-columns: minmax(0, 1fr); }} }}
    .secret-item {{
      background: rgba(245, 158, 11, 0.08);
      border: 1px solid rgba(245, 158, 11, 0.25);
      border-radius: 9px;
      padding: 8px 10px;
      font-size: 11.5px;
      color: #fde68a;
    }}

    /* OUTCOME BUTTONS (7 REQUIRED STATUSES -> TELEGRAM) */
    .outcome-title {{
      font-size: 12px;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: #94a3b8;
      margin-bottom: 10px;
    }}
    .outcomes-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 8px;
    }}
    @media (max-width: 440px) {{ .outcomes-grid {{ grid-template-columns: minmax(0, 1fr); }} }}
    .outcome-btn {{
      display: flex;
      align-items: center;
      gap: 9px;
      padding: 11px 12px;
      border-radius: 12px;
      background: #0b111e;
      border: 1px solid #263348;
      color: #e2e8f0;
      text-align: left;
      cursor: pointer;
      transition: border-color 0.15s, background 0.15s, transform 0.1s;
    }}
    .outcome-btn:hover {{ border-color: #475569; background: #131d31; }}
    .outcome-btn.selected {{ border-width: 2px; transform: scale(1.01); }}
    .outcome-btn[data-status="AGREED_SMS"].selected      {{ background: rgba(16,185,129,0.22); border-color: #10b981; color: #fff; }}
    .outcome-btn[data-status="REQUESTED_EMAIL"].selected {{ background: rgba(56,189,248,0.22); border-color: #38bdf8; color: #fff; }}
    .outcome-btn[data-status="CALLBACK"].selected        {{ background: rgba(245,158,11,0.22); border-color: #f59e0b; color: #fff; }}
    .outcome-btn[data-status="GATEKEEPER"].selected      {{ background: rgba(168,85,247,0.22); border-color: #a855f7; color: #fff; }}
    .outcome-btn[data-status="VOICEMAIL"].selected       {{ background: rgba(251,146,60,0.22); border-color: #fb923c; color: #fff; }}
    .outcome-btn[data-status="NO_ANSWER"].selected       {{ background: rgba(100,116,139,0.28); border-color: #94a3b8; color: #fff; }}
    .outcome-btn[data-status="DECLINED"].selected        {{ background: rgba(239,68,68,0.22); border-color: #ef4444; color: #fff; }}
    .outcome-btn.span-full {{ grid-column: 1 / -1; }}
    .ob-emoji {{ font-size: 18px; flex-shrink: 0; }}
    .ob-label {{ font-size: 12.5px; font-weight: 800; line-height: 1.25; }}
    .ob-sub {{ font-size: 11px; color: #94a3b8; }}

    .note-input {{
      width: 100%;
      margin-top: 10px;
      background: #0b111e;
      border: 1px solid #334155;
      color: #ffffff;
      border-radius: 11px;
      padding: 11px 12px;
      font-size: 13px;
    }}
    .note-input:focus {{ outline: none; border-color: #f59e0b; }}

    .btn-save {{
      width: 100%;
      margin-top: 10px;
      padding: 13px 16px;
      border-radius: 12px;
      border: 0;
      font-size: 14px;
      font-weight: 900;
      cursor: pointer;
      background: #f59e0b;
      color: #090d16;
      transition: filter 0.15s;
    }}
    .btn-save:hover:not(:disabled) {{ filter: brightness(1.08); }}
    .btn-save:disabled {{ background: #1e293b; color: #64748b; cursor: not-allowed; }}

    .nav-row {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-top: 10px;
      font-size: 12.5px;
      color: #94a3b8;
    }}
    .nav-btn {{
      background: #172033;
      border: 1px solid #2b3a54;
      color: #e2e8f0;
      border-radius: 9px;
      padding: 7px 12px;
      font-size: 12px;
      font-weight: 700;
      cursor: pointer;
    }}
    .nav-btn:disabled {{ opacity: 0.35; cursor: not-allowed; }}

    .tg-status-msg {{
      margin-top: 8px;
      font-size: 12px;
      font-weight: 700;
      min-height: 18px;
      color: #6ee7b7;
    }}

    /* Objections accordion */
    .obj-btn {{
      width: 100%;
      text-align: left;
      padding: 10px 12px;
      border-radius: 10px;
      border: 1px solid #263348;
      background: #0b111e;
      color: #f8fafc;
      font-size: 12.5px;
      font-weight: 800;
      cursor: pointer;
      margin-bottom: 6px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
    }}
    .obj-btn.open {{ border-color: #f59e0b; color: #fcd34d; }}
    .obj-body {{
      background: #0d1526;
      border: 1px solid #263348;
      border-radius: 10px;
      padding: 11px 12px;
      margin: -2px 0 10px;
      font-size: 12.5px;
    }}

    /* Native <dialog> History Modal */
    dialog.hist-dialog {{
      padding: 0;
      border: 1px solid #334155;
      border-radius: 16px;
      background: #111827;
      color: #f8fafc;
      width: min(94vw, 600px);
      max-height: 86vh;
      overflow: auto;
    }}
    dialog.hist-dialog:modal {{ overscroll-behavior: contain; }}
    dialog.hist-dialog::backdrop {{
      background: rgba(2, 6, 23, 0.8);
      backdrop-filter: blur(4px);
      overflow: hidden;
      overscroll-behavior: contain;
    }}
    .hist-head {{
      display: flex; align-items: center; justify-content: space-between;
      padding: 14px 16px; border-bottom: 1px solid #1e293b;
    }}
    .hist-list {{ padding: 14px 16px; display: flex; flex-direction: column; gap: 8px; }}
    .hist-item {{
      background: #0b111e; border: 1px solid #1f2937; border-radius: 10px;
      padding: 10px 12px; display: flex; justify-content: space-between; gap: 10px; font-size: 12px;
      cursor: pointer;
    }}
    .hist-item:hover {{ border-color: #475569; }}

    /* Hidden span used as commandfor clipboard source */
    .sr-copy-src {{
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      clip-path: inset(50%);
      white-space: nowrap;
    }}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="wrap topbar-row">
      <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
        <div class="mgr-pill">
          <span class="dot-live"></span>
          <span id="mgrDisplayName">{mgr['icon']} {esc(mgr['nameRu'])}</span>
          <span style="color:#fcd34d;font-size:11.5px;">({len(leads)})</span>
        </div>

        <div class="outbound-pill">
          <span id="lblOutbound">Исходящий Zadarma:</span>
          <span id="outboundPhoneValue" class="outbound-num">{OUTGOING_PHONE_PRETTY}</span>
          <button type="button" class="mini-copy-btn" command="--copy" commandfor="outboundPhoneRaw" aria-label="Copy outgoing phone number">Copy</button>
          <span class="copy-status-bubble" role="status" style="min-height:auto;"></span>
          <span id="outboundPhoneRaw" class="sr-copy-src">{OUTGOING_PHONE_RAW}</span>
        </div>

        <div class="company-pill" title="Если клиент спросит, из какой вы компании">
          <span id="lblOurCompany">🏢 Наша компания:</span>
          <strong class="company-pill-name">Zonus</strong>
          <span class="company-pill-spell">(zonus.co · Z-O-N-U-S)</span>
        </div>
      </div>

      <div class="topbar-right">
        <a href="/assets/Call1_Script_Playbook_Zonus.pdf" target="_blank" rel="noopener noreferrer" class="btn-ghost" style="border-color:rgba(16,185,129,0.45);color:#6ee7b7;">📄 <span id="lblPdfGuide">PDF-гайд</span></a>
        <button id="openHistoryBtn" type="button" class="btn-ghost">📜 <span id="lblHistoryBtn">Журнал</span> (<span id="histCount">0</span>)</button>
        <div class="lang-toggle" role="group" aria-label="Language switch">
          <button type="button" class="lang-btn active" data-lang="RU">RU</button>
          <button type="button" class="lang-btn" data-lang="EN">EN</button>
        </div>
      </div>
    </div>
  </header>

  <main class="wrap">
    <!-- PROGRESS & LIVE COUNTERS -->
    <div class="progress-strip">
      <div class="prog-left">
        <strong id="progressText">Лид 1 из {len(leads)}</strong>
        <div class="prog-track"><div id="progressBar" class="prog-fill" style="width:2%"></div></div>
        <select id="leadQuickSelect" class="lead-select" aria-label="Jump to lead"></select>
      </div>
      <div class="stats-pills">
        <span class="sp sp-green">🟢 SMS: <b id="stSms">0</b></span>
        <span class="sp sp-blue">📧 Email: <b id="stEmail">0</b></span>
        <span class="sp sp-amber">📞 Callback: <b id="stCb">0</b></span>
        <span class="sp">📋 Sec: <b id="stGk">0</b></span>
        <span class="sp">🎙️ VM: <b id="stVm">0</b></span>
        <span class="sp">📵 NoAns: <b id="stNa">0</b></span>
        <span class="sp">❌ Dec: <b id="stDec">0</b></span>
      </div>
    </div>

    <!-- TIMEZONE DISTRIBUTION BAR (ET -> CT -> MT -> PT) -->
    <div id="tzNavStrip" class="tz-nav-strip" aria-label="US Timezones"></div>

    <!-- STRICT TABOO REMINDER (EXPLICITLY REQUESTED BY USER) -->
    <div class="taboo-banner" role="note">
      <div class="taboo-main" id="tabooMainText">
        🚫 ЗАПРЕЩЕНО говорить: <code>Google</code> / <code>SMS</code> / <code>WhatsApp</code> / <code>free / no cost</code> / <code>all over the world</code> / <code>LLC / Inc.</code> / <code>Who I’m talking with?</code>
      </div>
      <div class="taboo-alt" id="tabooAltText">
        ✅ Говорим: <strong>text</strong> (не SMS/WhatsApp), <strong>website mockup</strong> (не project/demo), <strong>across the US</strong> · На «Is this a solicitation / offering services?» НИКОГДА не отвечать «Yes»!
      </div>
    </div>

    <div class="grid-main">
      <!-- LEFT COLUMN: CLIENT CONTACTS + SCRIPTS -->
      <div class="col">
        <section class="panel">
          <div class="card-badges">
            <span id="bTz" class="badge badge-tz">ET</span>
            <span id="bState" class="badge">FL</span>
            <span id="bRating" class="badge badge-rating">★ 5.0 (20)</span>
            <span id="bOwner" class="badge badge-owner" style="display:none;">👤 Owner</span>
            <span id="bNiche" class="badge" style="display:none;">💧 Water</span>
            <span id="bLeadType" class="badge" style="display:none;">🆕 Новый</span>
            <span id="bWeb" class="badge badge-web">Broken site</span>
          </div>

          <h1 id="cName" class="company-name">Company Name</h1>
          <div id="cSpokenHint" style="display:none;font-size:12px;color:#6ee7b7;font-weight:700;margin:-2px 0 8px;"></div>
          <div class="company-meta">
            <div>📍 <span id="cAddr">Address</span></div>
            <div>🛠 <span id="cServices">Services</span></div>
          </div>

          <div id="tzBox" class="tz-box">
            <div class="tz-head">
              <div><strong id="tzStatus">🟢 Хорошее окно для звонка</strong></div>
              <div>
                <span id="lblLocalTime">🇺🇸 Сейчас в США:</span>
                <strong id="cLocalTime" style="color:#fcd34d;">--:--</strong>
              </div>
            </div>
            <div class="tz-windows-grid" style="grid-template-columns:1fr;">
              <div class="tz-win-card primary">
                <div id="lblUsWin" class="tz-win-label">🇺🇸 Рекомендованное окно — время США (ET)</div>
                <div id="usWinMorning" class="tz-win-main">9:00 AM – 11:30 AM</div>
                <div id="usWinEvening" class="tz-win-alt">или 4:30 PM – 6:30 PM</div>
              </div>
            </div>
          </div>

          <!-- PRIMARY ACTION: 1-CLICK COPY NUMBER FOR ZADARMA -->
          <div class="copy-wrap">
            <span id="clientPhoneRaw" class="sr-copy-src">+10000000000</span>
            <button id="btnCopyZadarma" type="button" class="btn-zadarma-copy" command="--copy" commandfor="clientPhoneRaw">
              <span id="lblCopyZadarma">📋 Скопировать номер для Zadarma</span>
              <span id="cPhonePretty" class="btn-zadarma-num">+1 (000) 000-0000</span>
            </button>
            <span class="copy-status-bubble" role="status"></span>
          </div>

          <div class="quick-links-row">
            <a id="linkZonusEn" href="#" target="_blank" rel="noopener noreferrer" class="qlink qlink-accent">🌐 <span id="lblOpenEn">Витрина EN (zonus.co)</span> ↗</a>
            <a id="linkZonusRu" href="#" target="_blank" rel="noopener noreferrer" class="qlink">🇷🇺 <span id="lblOpenRu">Версия RU</span> ↗</a>
            <a id="linkMaps" href="#" target="_blank" rel="noopener noreferrer" class="qlink">📍 Google Maps ↗</a>
            <span id="zonusLinkSrc" class="sr-copy-src"></span>
            <button type="button" class="qlink" command="--copy" commandfor="zonusLinkSrc">🔗 <span id="lblCopyLink">Копировать ссылку</span></button>
            <span class="copy-status-bubble" role="status" style="align-self:center;"></span>
          </div>

          <div id="leadIntel" class="lead-intel">
            <div class="quote-chip" id="cTopQuote"></div>
          </div>
        </section>

        <!-- SCRIPTS PANEL -->
        <section class="panel">
          <div class="tabs" role="tablist">
            <button type="button" class="tab-btn active" data-tab="CALL1" id="tabCall1">⚡ Call #1</button>
            <button type="button" class="tab-btn" data-tab="SMS" id="tabSms">💬 SMS / Email</button>
            <button type="button" class="tab-btn" data-tab="CALL2" id="tabCall2">🎯 Call #2 ($2.5k)</button>
            <button type="button" class="tab-btn" data-tab="OBJ" id="tabObj">🛡️ Objections (8)</button>
          </div>
          <div id="tabBody"></div>
        </section>
      </div>

      <!-- RIGHT COLUMN: 7 OUTCOME BUTTONS -> TELEGRAM + NAVIGATION -->
      <div class="col">
        <section class="panel" style="position:sticky;top:76px;">
          <div class="outcome-title" id="lblOutcomeHead">Зафиксировать итог звонка (уходит в Telegram)</div>

          <div class="outcomes-grid" id="outcomesGrid">
            <button type="button" class="outcome-btn" data-status="AGREED_SMS">
              <span class="ob-emoji">🟢</span>
              <div>
                <div class="ob-label" data-ru="Согласились на SMS" data-en="Agreed to SMS">Согласились на SMS</div>
                <div class="ob-sub" data-ru="Дали сотовый, ждём 9:30" data-en="Cell confirmed, 9:30 callback">Дали сотовый, ждём 9:30</div>
              </div>
            </button>

            <button type="button" class="outcome-btn" data-status="REQUESTED_EMAIL">
              <span class="ob-emoji">📧</span>
              <div>
                <div class="ob-label" data-ru="Попросили на Email" data-en="Requested Email">Попросили на Email</div>
                <div class="ob-sub" data-ru="Записать почту в заметку" data-en="Write email in note below">Записать почту в заметку</div>
              </div>
            </button>

            <button type="button" class="outcome-btn" data-status="CALLBACK">
              <span class="ob-emoji">📞</span>
              <div>
                <div class="ob-label" data-ru="Попросили перезвонить" data-en="Callback Requested">Попросили перезвонить</div>
                <div class="ob-sub" data-ru="На объекте / за рулём" data-en="On job site / driving">На объекте / за рулём</div>
              </div>
            </button>

            <button type="button" class="outcome-btn" data-status="GATEKEEPER">
              <span class="ob-emoji">📋</span>
              <div>
                <div class="ob-label" data-ru="Секретарь (не дал контакт)" data-en="Gatekeeper (No Contact)">Секретарь (не дал контакт)</div>
                <div class="ob-sub" data-ru="Ответил офис / не соединил" data-en="Front desk blocked direct cell">Ответил офис / не соединил</div>
              </div>
            </button>

            <button type="button" class="outcome-btn" data-status="VOICEMAIL">
              <span class="ob-emoji">🎙️</span>
              <div>
                <div class="ob-label" data-ru="Автоответчик" data-en="Voicemail">Автоответчик</div>
                <div class="ob-sub" data-ru="Оставили 15-сек сообщение" data-en="Left 15-sec voicemail">Оставили 15-сек сообщение</div>
              </div>
            </button>

            <button type="button" class="outcome-btn" data-status="NO_ANSWER">
              <span class="ob-emoji">📵</span>
              <div>
                <div class="ob-label" data-ru="Не дозвонился" data-en="No Answer">Не дозвонился</div>
                <div class="ob-sub" data-ru="Гудки / занято / сброс" data-en="No pickup / busy line">Гудки / занято / сброс</div>
              </div>
            </button>

            <button type="button" class="outcome-btn span-full" data-status="DECLINED">
              <span class="ob-emoji">❌</span>
              <div>
                <div class="ob-label" data-ru="Отказ" data-en="Declined">Отказ</div>
                <div class="ob-sub" data-ru="Не интересно / неактуально / неверный номер" data-en="Not interested / closed / wrong number">Не интересно / неактуально / неверный номер</div>
              </div>
            </button>
          </div>

          <input id="noteInput" class="note-input" type="text" placeholder="Заметка: прямой сотовый, email, имя владельца, время перезвона...">

          <button id="btnSaveOutcome" type="button" class="btn-save" disabled>
            💾 Сохранить итог в Telegram и далее →
          </button>

          <div id="tgStatusMsg" class="tg-status-msg" role="status"></div>

          <div class="nav-row">
            <button id="btnPrev" type="button" class="nav-btn">← Назад</button>
            <span id="navCounter">1 / {len(leads)}</span>
            <button id="btnNext" type="button" class="nav-btn">Пропустить →</button>
          </div>
        </section>
      </div>
    </div>
  </main>

  <!-- Native <dialog closedby="any"> History Modal -->
  <dialog id="historyDialog" class="hist-dialog" closedby="any" aria-labelledby="histDialogTitle">
    <div class="hist-head">
      <h1 id="histDialogTitle" style="font-size:15px;font-weight:800;">📜 Журнал звонков</h1>
      <form method="dialog">
        <button type="submit" class="btn-ghost">✕</button>
      </form>
    </div>
    <div id="histList" class="hist-list"></div>
  </dialog>

  <script>
    const MANAGER = {mgr_json};
    const LEADS = {leads_json};
    const OUTGOING_PRETTY = "{OUTGOING_PHONE_PRETTY}";
    const OUTGOING_RAW = "{OUTGOING_PHONE_RAW}";
    const STORAGE_KEY = "zonus_water_dialer_" + MANAGER.id + "_v1";

    let lang = "RU";
    let currentIdx = 0;
    let activeTab = "CALL1";
    let openObjIdx = 0;
    let selectedStatus = null;
    let loggedCalls = {{}};

    // Modern Web Guidance: Unified Copy Button (Invoker Commands + Fallback + Async Clipboard + legacyCopy)
    const copyTimers = new WeakMap();
    let lastAnnouncement = "";

    function legacyCopy(text) {{
      const previousFocus = document.activeElement;
      const field = Object.assign(document.createElement("textarea"), {{ value: text }});
      field.setAttribute("readonly", "");
      field.style.cssText = "position:fixed;inset-block-start:0;opacity:0";
      document.body.append(field);
      field.select();
      try {{
        return document.execCommand("copy");
      }} finally {{
        field.remove();
        previousFocus && previousFocus.focus && previousFocus.focus({{ preventScroll: true }});
      }}
    }}

    function reportCopy(button, ok) {{
      const tip = button.nextElementSibling && button.nextElementSibling.getAttribute("role") === "status"
        ? button.nextElementSibling
        : null;
      clearTimeout(copyTimers.get(button));
      button.removeAttribute("data-copied");
      button.removeAttribute("data-failed");
      let msg = ok
        ? (lang === "EN" ? "✓ Copied!" : "✓ Скопировано!")
        : (lang === "EN" ? "Copy failed" : "Ошибка копирования");
      if (msg === lastAnnouncement) msg += "\\u00A0";
      lastAnnouncement = msg;
      button.setAttribute(ok ? "data-copied" : "data-failed", "");
      if (tip) {{
        tip.textContent = "";
        tip.classList.add("visible");
        requestAnimationFrame(() => (tip.textContent = msg));
      }}
      copyTimers.set(button, setTimeout(() => {{
        button.removeAttribute("data-copied");
        button.removeAttribute("data-failed");
        if (tip) {{
          tip.classList.remove("visible");
          tip.textContent = "";
        }}
      }}, 2200));
    }}

    async function doCopy(button, target) {{
      const text = target.matches("input, textarea") ? target.value : (target.textContent || "").trim();
      if (!text) return;
      try {{
        await navigator.clipboard.writeText(text);
        reportCopy(button, true);
      }} catch {{
        if (legacyCopy(text)) reportCopy(button, true);
        else reportCopy(button, false);
      }}
    }}

    document.addEventListener("command", (event) => {{
      if (event.command && event.command.startsWith("--copy")) {{
        doCopy(event.source, event.target);
      }}
    }}, true);

    if (!("CommandEvent" in window)) {{
      document.addEventListener("click", (event) => {{
        if (event.defaultPrevented) return;
        const btn = event.target.closest('button[command^="--copy"]');
        if (!btn) return;
        const target = document.getElementById(btn.getAttribute("commandfor"));
        if (target) doCopy(btn, target);
      }});
    }}

    function loadLocalLogs() {{
      try {{
        const raw = localStorage.getItem(STORAGE_KEY);
        if (raw) loggedCalls = JSON.parse(raw);
      }} catch {{}}
    }}

    function saveLocalLogs() {{
      try {{ localStorage.setItem(STORAGE_KEY, JSON.stringify(loggedCalls)); }} catch {{}}
    }}

    async function syncServerLogs() {{
      try {{
        const res = await fetch("/api/calls?manager=" + encodeURIComponent(MANAGER.id));
        if (res.ok) {{
          const data = await res.json();
          const serverCalls = (data && data.calls) ? data.calls : {{}};

          // 1. Find any local outcomes missing on server (e.g. after a server redeploy) or newer locally
          const leadByPhone = {{}};
          for (const l of LEADS) leadByPhone[l.phoneE164] = l;
          const toPush = {{}};
          let pushCount = 0;
          for (const [phoneKey, localRec] of Object.entries(loggedCalls || {{}})) {{
            if (!localRec || !localRec.status) continue;
            const srvRec = serverCalls[phoneKey];
            const localTs = localRec.updatedAt || "";
            const srvTs = (srvRec && srvRec.updatedAt) ? srvRec.updatedAt : "";
            if (!srvRec || (localTs && localTs > srvTs)) {{
              const ld = leadByPhone[phoneKey] || {{}};
              toPush[phoneKey] = {{
                manager: MANAGER.id,
                phone: localRec.phone || ld.phone || phoneKey,
                phoneE164: phoneKey,
                company: localRec.company || ld.company || "",
                owner: localRec.owner || ld.owner || "",
                city: localRec.city || ld.city || "",
                state: localRec.state || ld.state || "",
                slug: localRec.slug || ld.slug || "",
                status: localRec.status,
                note: localRec.note || "",
                updatedAt: localTs || new Date().toISOString()
              }};
              pushCount++;
            }}
          }}

          // 2. Silently push missing local logs to server (no duplicate Telegram spam)
          if (pushCount > 0) {{
            try {{
              const syncRes = await fetch("/api/calls/sync", {{
                method: "POST",
                headers: {{ "Content-Type": "application/json" }},
                body: JSON.stringify({{ manager: MANAGER.id, calls: toPush }})
              }});
              if (syncRes.ok) {{
                const syncData = await syncRes.json();
                if (syncData && syncData.calls) {{
                  Object.assign(serverCalls, syncData.calls);
                }}
              }}
            }} catch {{}}
          }}

          // 3. Merge server + local (keeping whichever timestamp is newer)
          const merged = Object.assign({{}}, serverCalls);
          for (const [phoneKey, localRec] of Object.entries(loggedCalls || {{}})) {{
            const srvRec = merged[phoneKey];
            if (!srvRec || ((localRec.updatedAt || "") >= (srvRec.updatedAt || ""))) {{
              merged[phoneKey] = Object.assign({{}}, srvRec || {{}}, localRec);
            }}
          }}
          loggedCalls = merged;
          saveLocalLogs();
        }}
      }} catch {{}}
      const firstUncalled = LEADS.findIndex((l) => !loggedCalls[l.phoneE164]);
      if (firstUncalled !== -1) currentIdx = firstUncalled;
      renderAll();
    }}

    window.addEventListener("online", () => {{ syncServerLogs(); }});

    function getTzOffsetMinutes(date, timeZone) {{
      const parts = new Intl.DateTimeFormat("en-US", {{
        timeZone,
        year: "numeric",
        month: "2-digit",
        day: "2-digit",
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
        hourCycle: "h23",
      }}).formatToParts(date);
      const map = {{}};
      for (const p of parts) map[p.type] = Number(p.value);
      const asUtc = Date.UTC(map.year, map.month - 1, map.day, map.hour, map.minute, map.second);
      return Math.round((asUtc - date.getTime()) / 60000);
    }}

    function fmt24(totalMinutes) {{
      const m = ((totalMinutes % 1440) + 1440) % 1440;
      const hh = String(Math.floor(m / 60)).padStart(2, "0");
      const mm = String(m % 60).padStart(2, "0");
      return `${{hh}}:${{mm}}`;
    }}

    function fmt12(totalMinutes) {{
      const m = ((totalMinutes % 1440) + 1440) % 1440;
      const h24 = Math.floor(m / 60);
      const mm = String(m % 60).padStart(2, "0");
      const suffix = h24 >= 12 ? "PM" : "AM";
      const h12 = (h24 % 12) || 12;
      return `${{h12}}:${{mm}} ${{suffix}}`;
    }}

    function resolveManagerTz() {{
      if (MANAGER.tzIana && MANAGER.tzIana !== "auto") return MANAGER.tzIana;
      try {{
        return Intl.DateTimeFormat().resolvedOptions().timeZone || "America/New_York";
      }} catch {{
        return "America/New_York";
      }}
    }}

    function getCallingWindow(leadIana) {{
      try {{
        const now = new Date();
        const timeStr = new Intl.DateTimeFormat("en-US", {{
          timeZone: leadIana, hour: "numeric", minute: "2-digit", hour12: true
        }}).format(now);
        const hr = Number(new Intl.DateTimeFormat("en-US", {{
          timeZone: leadIana, hour: "numeric", hourCycle: "h23"
        }}).format(now));
        const min = Number(new Intl.DateTimeFormat("en-US", {{
          timeZone: leadIana, minute: "numeric"
        }}).format(now));
        const dec = hr + min / 60;
        let state = "red";
        if ((dec >= 8.5 && dec <= 12) || (dec >= 16 && dec <= 19)) state = "green";
        else if (dec > 12 && dec < 16) state = "yellow";
        return {{ timeStr, state }};
      }} catch {{
        return {{ timeStr: "--:--", state: "yellow" }};
      }}
    }}

    function buildScripts(lead) {{
      const caller = MANAGER.nameEn;
      const ownerName = lead.owner || "[Name]";
      const ownerOrYouGuys = lead.owner || "you guys";
      const biz = lead.spokenName || lead.company;
      const ownerOrComp = lead.owner || biz;
      const city = lead.city || lead.state;
      const url = lead.zonusUrl;
      const shortDomain = "zonus.co/" + lead.slug;
      const isAsphalt = lead.niche === "asphalt";
      const isWell = lead.niche === "well";

      return {{
        // MODULE 1 · CALL #1 (UNIVERSAL SCRIPT FROM PLAYBOOK PDF)
        openerALine1: `“Hey ${{ownerName}}?”`,
        openerABody: `“It’s ${{caller}}. I put together a quick website mockup for ${{biz}} — mind if I text it over to this number?”`,
        openerAFull: `“Hey ${{ownerName}}?”\n[пауза до 'Yeah']\n“It’s ${{caller}}. I put together a quick website mockup for ${{biz}} — mind if I text it over to this number?”`,

        openerBLine1: `“Hey, is this ${{biz}}?”`,
        openerBBody: `“Hi, it’s ${{caller}}. I put together a quick website mockup for ${{biz}} — mind if I text it over to this number?”`,
        openerBFull: `“Hey, is this ${{biz}}?”\n[пауза до 'Yeah']\n“Hi, it’s ${{caller}}. I put together a quick website mockup for ${{biz}} — mind if I text it over to this number?”`,

        selfIntroScript: `“Hi ${{lead.owner || 'Mike'}}, it’s ${{caller}}. I put together a quick website mockup for ${{biz}} — mind if I text it over to this number?”`,

        waryScript: `“I build custom websites for contractors across the US — already put together a quick mockup for ${{biz}}, just wanted to text it over so you can see it.”`,

        // STEP 3: CLOSING PHRASES (EXACTLY FROM USER SCREENSHOT)
        closeSameMain: `“Got it, sending that right now — it’ll come from this same number.\nTake a look whenever you have a minute, and I'll give you a quick ring tomorrow to see what you think. Works for you?”`,
        closeOtherMain: `“Got it, sending it over to [that number / your email] right now — it'll come from ${{caller}}.\nTake a look whenever you get a chance, and I'll give you a quick ring tomorrow to get your thoughts. Works for you?”`,
        closeSignoff: lead.owner
          ? `“Appreciate it, ${{lead.owner}}. Have a great rest of your day.”`
          : `“Appreciate it. Have a great rest of your day.”`,
        closeSameFull: `“Got it, sending that right now — it’ll come from this same number.\nTake a look whenever you have a minute, and I'll give you a quick ring tomorrow to see what you think. Works for you?”\n[пауза до "Yeah" / "Sure"]\n${{lead.owner ? `“Appreciate it, ${{lead.owner}}. Have a great rest of your day.”` : `“Appreciate it. Have a great rest of your day.”`}}`,
        closeOtherFull: `“Got it, sending it over to [that number / your email] right now — it'll come from ${{caller}}.\nTake a look whenever you get a chance, and I'll give you a quick ring tomorrow to get your thoughts. Works for you?”\n[пауза до "Yeah" / "Sure"]\n${{lead.owner ? `“Appreciate it, ${{lead.owner}}. Have a great rest of your day.”` : `“Appreciate it. Have a great rest of your day.”`}}`,

        sms1: `Hey ${{lead.owner || 'there'}}, ${{caller}} here! Here's the sample page I put together for ${{biz}}:`,
        sms2: url,
        sms3: `Take a quick look whenever you have a minute — no pressure. If you'd like to add any photos of your crew or equipment, just reply right to this number (${{OUTGOING_PRETTY}}).`,

        emailSubject: `Sample page for ${{biz}}`,
        emailBody:
`Hi ${{lead.owner || biz + ' Team'}},

Thanks for taking my call today! Here is the sample page I put together for ${{biz}} based on your Google listing in ${{city}}:

${{url}}

Checking it out doesn't cost anything — take a quick look whenever you have a moment, no pressure. If you'd like to tweak anything or add photos of your rigs and finished work, just reply here or text me at ${{OUTGOING_PRETTY}}.

Best regards,
${{caller}} | Zonus
${{OUTGOING_PRETTY}}`,

        call2En: isWell
          ? `1) [VERIFICATION]:
“Morning ${{ownerOrComp}}, ${{caller}} checking back. Did you get a chance to open that sample page link? Did we get all your water well drilling, pump service, and phone number right, or is there anything we should tweak?”

2) [RIGS & PUMP TRUCK PHOTOS HOOK]:
“By the way, you can just text over photos of your drilling rigs, pump service trucks, pressure tank installs, or wellhead work directly to ${{OUTGOING_PRETTY}}. We’ll plug them right onto your site so homeowners and farm owners see your real crew and rigs.”

3) [TURNKEY $2,500 OFFER]:
“If you like it and want it live, it’s just a flat one-time fee of $2,500 with no monthly contracts — we connect your official dot-com domain, set up Google indexing, and fast mobile hosting. In well drilling and submersible pump replacement, one single job brings in $3,500 to $18,000+, so it pays for itself on the first call. Want us to get that set up for you?”

4) [50/50 SPLIT DOWNSELL]:
“Understood. If $2,500 all at once is tight, we can split it: $1,250 today to launch under your official domain within 24 hours, and the second $1,250 in 30 days. Fair enough?”`
          : isAsphalt
          ? `1) [VERIFICATION]:
“Morning ${{ownerOrComp}}, ${{caller}} checking back. Did you get a chance to open that sample page link? Did we get all your asphalt & sealcoating services and phone number right, or is there anything we should tweak?”

2) [EQUIPMENT & CREW PHOTOS HOOK]:
“By the way, you can just text over photos of your sealcoat trucks, crack-fillers, pavers, rollers, or finished driveways directly to ${{OUTGOING_PRETTY}}. We’ll plug them right onto your site so homeowners and commercial property managers see your real rigs and crew.”

3) [TURNKEY $2,500 OFFER]:
“If you like it and want it live, it’s just a flat one-time fee of $2,500 with no monthly contracts — we connect your official dot-com domain, set up Google indexing, and fast mobile hosting. In asphalt paving and commercial sealcoating, one single driveway or parking lot job brings in $3,500 to $15,000+, so it pays for itself on the first call. Want us to get that set up for you?”

4) [50/50 SPLIT DOWNSELL]:
“Understood. If $2,500 all at once is tight, we can split it: $1,250 today to launch under your official domain within 24 hours, and the second $1,250 in 30 days. Fair enough?”`
          : `1) [VERIFICATION]:
“Morning ${{ownerOrComp}}, ${{caller}} checking back. Did you get a chance to open that sample page link? Did we get all your water softening, filtration, and RO services and phone number right, or is there anything we should tweak?”

2) [INSTALLATIONS & EQUIPMENT PHOTOS HOOK]:
“By the way, you can just text over photos of your clean softener installs, whole-house carbon tanks, RO setups, or service vans directly to ${{OUTGOING_PRETTY}}. We’ll plug them right onto your site so homeowners see your real installations.”

3) [TURNKEY $2,500 OFFER]:
“If you like it and want it live, it’s just a flat one-time fee of $2,500 with no monthly contracts — we connect your official dot-com domain, set up Google indexing, and fast mobile hosting. In whole-house water softening and filtration, one single installation brings in $2,500 to $6,500+, so it pays for itself on the first call. Want us to get that set up for you?”

4) [50/50 SPLIT DOWNSELL]:
“Understood. If $2,500 all at once is tight, we can split it: $1,250 today to launch under your official domain within 24 hours, and the second $1,250 in 30 days. Fair enough?”`,

        call2Ru:
`1) Проверка: спросить, открыл ли ссылку на образец страницы, всё ли точно по услугам и телефону.
2) Крючок фото: предложить скинуть фото их техники и готовых объектов прямо на ${{OUTGOING_PRETTY}}.
3) Оффер $2,500 разово без ежемесячных контрактов (домен, Google, хостинг).
4) Даунселл 50/50: $1,250 сейчас + $1,250 через 30 дней.`,

        // 7 CALL #1 OBJECTIONS (VERBATIM FROM PLAYBOOK PDF, PAGES 1–2)
        objections: [
          {{
            qRu: "1. «Мне не интересно / Всё есть» — “I’m all set / Not interested / I don’t need it”",
            qEn: "1. “I’m all set / Not interested / I don’t need it”",
            en: `“Totally fair — it’s already made for ${{biz}} anyway. Mind if I just text it over so you have it?”`,
            noteRu: "Максимум 1 мягкий возврат без спора и без слов про деньги/бесплатность. Если снова «нет» — сразу вежливо прощаемся!"
          }},
          {{
            qRu: "2. «Вам нужен расчёт/замер?» — “Do you need an estimate / a quote?”",
            qEn: "2. “Do you need an estimate / a quote?”",
            en: `“No, not a quote — I actually put together a quick website mockup for ${{biz}} and just wanted to text it over. Is this a cell?”`,
            noteRu: "Честная разрядка — произносим ТОЛЬКО если клиент сам спросил про замер/заказ."
          }},
          {{
            qRu: "3. «Вы продаёте / предлагаете услуги?» — “Are you trying to sell me / offering services?”",
            qEn: "3. “Are you trying to sell me / offering services?”",
            en: `“No, I’m not calling to sell you anything. I already put together a quick website mockup for ${{biz}} and just wanted to send it over for you to see. Should I email it, or is this number good for texts?”`,
            noteRu: "НИКОГДА не отвечать «Yes» на «Are you offering services?»! Мягко возвращаем к выбору канала: Email или text."
          }},
          {{
            qRu: "4. Нет на месте / Занят / Офисный номер (Секретарь или владелец)",
            qEn: "4. Not available / Busy / Office line (Gatekeeper or Owner)",
            isSplit: true,
            leftTitleRu: "Если секретарь (Gatekeeper)",
            leftTitleEn: "If Gatekeeper / Receptionist",
            leftEn: `“Got it, thanks for letting me know. What’s a good email to send it to so ${{ownerOrYouGuys}} can take a look?”`,
            rightTitleRu: "Если владелец (Owner)",
            rightTitleEn: "If Owner",
            rightEn: `“Got it, no problem. Should I email it over instead, or is texting easier for you?”`,
            noteRu: "Секретарю — спокойно забираем email; занятому владельцу — предлагаем выбор между email и SMS."
          }},
          {{
            qRu: "5. «Продиктуйте сайт / Что за ссылка?» — “What’s the website / link?”",
            qEn: "5. “What’s the website / link?”",
            en: `“It’s ${{shortDomain}} — spelled Z-O-N-U-S dot C-O (Zebra, Ocean, November, Uniform, Sierra). I’m calling right from this number (${{OUTGOING_PRETTY}}), so if it’s easier, I can just text it over to you. Is this a good number for texts?”`,
            noteRu: "Диктуем домен zonus.co по буквам (при необходимости) и предлагаем сразу скинуть ссылку по SMS с этого номера."
          }},
          {{
            qRu: "6. «Из какого вы города? / Вы местные?» — “What city are you in? / Are you local?”",
            qEn: "6. “What city are you in? / Are you local?”",
            en: `“I found your number on your public business listing. To be upfront, I’m not local to ${{city}} — I work remotely with contractors across the US. I already put together a quick website mockup for ${{biz}} — should I email it over, or is this number good for texts?”`,
            noteRu: "НИКОГДА не говорить «all over the world»! Только «remotely with contractors across the US»."
          }},
          {{
            qRu: "7. «В чём подвох?» / «Сколько это стоит?» — “What’s the catch? / How much is it?”",
            qEn: "7. “What’s the catch? / How much is it?”",
            en: `“No catch at all — it’s just way easier for me to show you an actual sample than to pitch you over the phone. Checking it out doesn’t cost you anything. If you like it and want it live, it’s just a flat one-time fee of $2,500 with no monthly contracts. Should I email the link over, or is this number good for texts?”`,
            noteRu: "Просмотр бесплатный; если понравится и захочет запустить — разово $2,500 без ежемесячных контрактов."
          }},
          {{
            qRu: "8. «Нам хватает работы / Только сарафанное радио» — “We’re busy / Word of mouth only”",
            qEn: "8. “We’re busy / Word of mouth only”",
            en: `“Fair enough, word of mouth is always the best kind of business. I had a quick idea for a simple one-page site so people searching your name after a referral have somewhere solid to land. Mind if I send over a quick visual for you to glance at?”`,
            noteRu: "Поддерживаем сарафан и объясняем: когда ищут по рекомендации в Google, им нужна аккуратная страница."
          }},
          {{
            qRu: "9. «Нужно посоветоваться с партнёром» — “I need to talk to my partner”",
            qEn: "9. “I need to talk to my partner”",
            en: `“Of course — what’s the best email to send it to? Or if you’re on a cell and texting is easier, let me know.”\n\n➜ [ПОСЛЕ ТОГО КАК ПРОДИКТУЕТ КОНТАКТ / AFTER GETTING CONTACT]:\n“Got it, sending it over now. I’ll give you guys a couple of days to look it over with your partner and check back in later this week to see what you think.”`,
            noteRu: "Спокойно берём email или сотовый и даём пару дней посмотреть вместе с партнёром."
          }},
          {{
            qRu: "10. «Из какой вы компании?» — “What company are you with?”",
            qEn: "10. “What company are you with?”",
            en: `“I’m with Zonus — spelled Z-O-N-U-S, zonus.co. We build custom websites for ${{isAsphalt ? "asphalt paving and sealcoating contractors" : "water treatment and filtration companies"}} across the US. I already put together a sample page for ${{biz}} — should I email the link over, or is this number good for texts?”`,
            noteRu: "Уверенно называем нашу компанию: Zonus (zonus.co, по буквам Z-O-N-U-S) и мягко возвращаемся к отправке ссылки."
          }},
        ]
      }};
    }}

    function updateStatsUI() {{
      const c = {{ AGREED_SMS: 0, REQUESTED_EMAIL: 0, CALLBACK: 0, GATEKEEPER: 0, VOICEMAIL: 0, NO_ANSWER: 0, DECLINED: 0 }};
      let total = 0;
      for (const l of LEADS) {{
        const rec = loggedCalls[l.phoneE164];
        if (rec && c[rec.status] !== undefined) {{
          c[rec.status]++;
          total++;
        }}
      }}
      document.getElementById("stSms").textContent = c.AGREED_SMS;
      document.getElementById("stEmail").textContent = c.REQUESTED_EMAIL;
      document.getElementById("stCb").textContent = c.CALLBACK;
      document.getElementById("stGk").textContent = c.GATEKEEPER;
      document.getElementById("stVm").textContent = c.VOICEMAIL;
      document.getElementById("stNa").textContent = c.NO_ANSWER;
      document.getElementById("stDec").textContent = c.DECLINED;
      document.getElementById("histCount").textContent = total;
      const pct = Math.max(2, Math.round((total / LEADS.length) * 100));
      document.getElementById("progressBar").style.width = pct + "%";
    }}

    const TZ_META = {{
      ET: {{ iana: "America/New_York", nameRu: "Восточное (ET)", nameEn: "Eastern (ET)" }},
      CT: {{ iana: "America/Chicago", nameRu: "Центральное (CT)", nameEn: "Central (CT)" }},
      MT: {{ iana: "America/Denver", nameRu: "Горное (MT)", nameEn: "Mountain (MT)" }},
      PT: {{ iana: "America/Los_Angeles", nameRu: "Тихоокеанское (PT)", nameEn: "Pacific (PT)" }},
      AKT: {{ iana: "America/Anchorage", nameRu: "Аляска (AKT)", nameEn: "Alaska (AKT)" }},
    }};

    function renderTzNavStrip() {{
      const strip = document.getElementById("tzNavStrip");
      if (!strip) return;
      const isEn = lang === "EN";
      const curTz = LEADS[currentIdx] ? LEADS[currentIdx].timezone : "ET";
      const groups = [];
      for (const tz of ["ET", "CT", "MT", "PT", "AKT"]) {{
        const idxs = [];
        LEADS.forEach((l, i) => {{ if (l.timezone === tz) idxs.push(i); }});
        if (idxs.length > 0) groups.push({{ tz, idxs }});
      }}
      strip.innerHTML = groups.map((g) => {{
        const meta = TZ_META[g.tz] || {{ iana: "America/New_York", nameRu: g.tz, nameEn: g.tz }};
        const cw = getCallingWindow(meta.iana);
        const dot = cw.state === "green" ? "🟢" : (cw.state === "yellow" ? "🟡" : "🔴");
        const doneCnt = g.idxs.filter((i) => Boolean(loggedCalls[LEADS[i].phoneE164])).length;
        const firstIdx = g.idxs[0];
        const lastIdx = g.idxs[g.idxs.length - 1];
        const rangeLbl = firstIdx === lastIdx ? `#${{firstIdx + 1}}` : `#${{firstIdx + 1}}–${{lastIdx + 1}}`;
        return `
          <button type="button" class="tz-chip ${{g.tz === curTz ? "active" : ""}}" data-tz-jump="${{g.tz}}">
            <div class="tz-chip-top">
              <span>${{dot}} ${{isEn ? meta.nameEn : meta.nameRu}}</span>
              <span class="tz-chip-cnt">${{doneCnt}}/${{g.idxs.length}} · ${{rangeLbl}}</span>
            </div>
            <div class="tz-chip-times">
              <span>🇺🇸 ${{cw.timeStr}}</span>
              <span class="tz-chip-win">9:00–11:30 AM</span>
            </div>
          </button>
        `;
      }}).join("");

      strip.querySelectorAll("[data-tz-jump]").forEach((btn) => {{
        btn.addEventListener("click", () => {{
          const tz = btn.dataset.tzJump;
          const firstUncalled = LEADS.findIndex((l) => l.timezone === tz && !loggedCalls[l.phoneE164]);
          const firstAny = LEADS.findIndex((l) => l.timezone === tz);
          const target = firstUncalled >= 0 ? firstUncalled : firstAny;
          if (target >= 0) {{
            currentIdx = target;
            renderAll();
          }}
        }});
      }});
    }}

    function renderQuickSelect() {{
      const sel = document.getElementById("leadQuickSelect");
      const isEn = lang === "EN";
      const icons = {{
        AGREED_SMS: "🟢", REQUESTED_EMAIL: "📧", CALLBACK: "📞",
        GATEKEEPER: "📋", VOICEMAIL: "🎙️", NO_ANSWER: "📵", DECLINED: "❌"
      }};
      const groups = {{ ET: [], CT: [], MT: [], PT: [], OTHER: [] }};
      LEADS.forEach((l, idx) => {{
        const key = groups[l.timezone] ? l.timezone : "OTHER";
        groups[key].push({{ l, idx }});
      }});
      const htmlParts = [];
      for (const tz of ["ET", "CT", "MT", "PT", "OTHER"]) {{
        const arr = groups[tz];
        if (!arr.length) continue;
        const meta = TZ_META[tz];
        const grpLabel = meta
          ? `${{isEn ? meta.nameEn : meta.nameRu}} — ${{arr.length}}`
          : `${{tz}} — ${{arr.length}}`;
        const opts = arr.map(({{ l, idx }}) => {{
          const rec = loggedCalls[l.phoneE164];
          const mark = rec ? (icons[rec.status] || "•") + " " : (l.leadType === "retry" ? "🔁 " : "🆕 ");
          const nicheIcon = l.niche === "asphalt" ? "🛣️ " : (l.niche === "well" ? "🛠️ " : "💧 ");
          return `<option value="${{idx}}" ${{idx === currentIdx ? "selected" : ""}}>${{mark}}${{nicheIcon}}#${{idx + 1}} ${{l.company}} (${{l.state}} · ${{l.timezone}})</option>`;
        }}).join("");
        htmlParts.push(`<optgroup label="${{grpLabel}}">${{opts}}</optgroup>`);
      }}
      sel.innerHTML = htmlParts.join("");
    }}

    function renderTabBody(lead) {{
      const sc = buildScripts(lead);
      const body = document.getElementById("tabBody");
      const copyLbl = lang === "EN" ? "Copy" : "Копировать";

      if (activeTab === "CALL1") {{
        const hasOwner = Boolean(lead.owner);
        const openerBadge = hasOwner
          ? (lang === "EN" ? `Opener · Owner (${{lead.owner}})` : `Начало разговора · Имя (${{lead.owner}})`)
          : (lang === "EN" ? `Opener · Company (${{lead.spokenName || lead.company}})` : `Начало разговора · Компания`);
        const openerLine1 = hasOwner ? sc.openerALine1 : sc.openerBLine1;
        const openerBody = hasOwner ? sc.openerABody : sc.openerBBody;
        const openerFull = hasOwner ? sc.openerAFull : sc.openerBFull;

        body.innerHTML = `
          <!-- STEP 1: OPENER -->
          <div class="flow-step step-1 opener-card">
            <div class="flow-step-head">
              <div class="flow-step-title">
                <span class="flow-badge">1</span>
                <span>${{openerBadge}}</span>
              </div>
              <div style="display:flex;align-items:center;gap:6px;">
                <button type="button" class="mini-copy-btn" command="--copy" commandfor="scOpenerMain">${{copyLbl}}</button>
                <span class="copy-status-bubble" role="status" style="min-height:auto;"></span>
              </div>
            </div>
            <div class="script-en" style="font-weight:800;font-size:14.5px;">${{openerLine1}}</div>
            <div class="pause-pill">⏸ ${{lang === "EN" ? "pause until 'Yeah'" : "пауза до 'Yeah'"}}</div>
            <div class="script-en" style="font-size:13px;">${{openerBody}}</div>
            <span id="scOpenerMain" class="sr-copy-src">${{openerFull}}</span>

            <div class="self-intro-strip">
              <strong style="color:#6ee7b7;">⚡ ${{lang === "EN" ? "If they already gave their name/company:" : "Если сам представился в приветствии:"}}</strong>
              ${{lang === "EN" ? "skip line 1 →" : "пропусти 1-й вопрос →"}}
              <span style="font-family:ui-monospace,SFMono-Regular,Menlo,monospace;color:#f8fafc;">${{sc.selfIntroScript}}</span>
            </div>
          </div>

          <div class="flow-connector">
            <span class="flow-connector-pill">▼ ${{lang === "EN" ? "How did they respond? (3 branches)" : "Как ответил собеседник? (3 ветки)"}} ▼</span>
          </div>

          <!-- STEP 2: REACTION BRANCHES -->
          <div class="flow-step step-2">
            <div class="flow-step-head">
              <div class="flow-step-title">
                <span class="flow-badge">2</span>
                <span>${{lang === "EN" ? "Branch by Response" : "Развилка по реакции"}}</span>
              </div>
              <span style="font-size:11px;color:#94a3b8;">${{lang === "EN" ? "Every path leads to SMS or Email" : "Любой путь ведёт к SMS или Email"}}</span>
            </div>

            <div class="branch-grid">
              <div class="branch-box b-green">
                <div>
                  <div style="font-size:11px;font-weight:800;color:#6ee7b7;margin-bottom:4px;">🟢 ${{lang === "EN" ? "Branch A · Said Yes" : "Ветка А · Согласен"}}</div>
                  <div style="color:#cbd5e1;font-size:11.5px;">${{lang === "EN" ? "Confirmed this same number (“Yeah, sure / Go ahead”)." : "Подтвердил этот номер («Yeah, sure» / «Go ahead»)."}}</div>
                </div>
                <div class="branch-dest-tag">⬇ ${{lang === "EN" ? "Go to Step 3A" : "К Шагу 3А"}}</div>
              </div>

              <div class="branch-box b-amber">
                <div>
                  <div style="font-size:11px;font-weight:800;color:#fcd34d;margin-bottom:4px;">🟡 ${{lang === "EN" ? "Branch B · Wary / Question" : "Ветка Б · Вопрос / Возражение"}}</div>
                  <div style="font-size:11px;color:#94a3b8;margin-bottom:3px;">“Wait, who are you with?” / “What’s this for?”</div>
                  <div class="script-en" style="font-size:11.5px;">${{sc.waryScript}}</div>
                </div>
                <button type="button" class="branch-obj-btn" id="jumpToObjBtn">🛡️ ${{lang === "EN" ? "Open 7 Objections →" : "Открыть 7 возражений →"}}</button>
              </div>

              <div class="branch-box b-blue">
                <div>
                  <div style="font-size:11px;font-weight:800;color:#7dd3fc;margin-bottom:4px;">🔵 ${{lang === "EN" ? "Branch C · Other # / Email" : "Ветка В · Другой № / Email"}}</div>
                  <div style="color:#cbd5e1;font-size:11.5px;">${{lang === "EN" ? "Gave a different cell number or email (or gatekeeper gave email)." : "Продиктовал другой сотовый или email (либо секретарь дал почту)."}}</div>
                </div>
                <div class="branch-dest-tag">⬇ ${{lang === "EN" ? "Go to Step 3B" : "К Шагу 3Б"}}</div>
              </div>
            </div>
          </div>

          <div class="flow-connector">
            <span class="flow-connector-pill">▼ ${{lang === "EN" ? "Permission granted → Final Closing" : "Согласие получено → Финальное закрытие"}} ▼</span>
          </div>

          <!-- STEP 3: FINAL CLOSINGS -->
          <div class="flow-step step-3">
            <div class="flow-step-head">
              <div class="flow-step-title">
                <span class="flow-badge">3</span>
                <span>${{lang === "EN" ? "Final Call #1 Closing" : "Финальное закрытие звонка"}}</span>
              </div>
              <span style="font-size:11px;color:#94a3b8;">${{lang === "EN" ? "Lock tomorrow's ring & hang up" : "Фиксируем звонок завтра и завершаем"}}</span>
            </div>

            <div class="closing-grid">
              <div class="closing-card c-same">
                <div class="script-block-head" style="color:#6ee7b7;">
                  <span>3А · ${{lang === "EN" ? "Same Number" : "На этот же номер"}}</span>
                  <button type="button" class="mini-copy-btn" command="--copy" commandfor="scCloseSame">${{copyLbl}}</button>
                  <span class="copy-status-bubble" role="status" style="min-height:auto;"></span>
                </div>
                <div class="script-en" style="font-size:12.5px;">${{sc.closeSameMain}}</div>
                <div class="pause-pill">⏸ ${{lang === "EN" ? 'pause until "Yeah" / "Sure"' : 'пауза до "Yeah" / "Sure"'}}</div>
                <div class="script-en" style="font-weight:800;color:#6ee7b7;font-size:12.5px;">${{sc.closeSignoff}}</div>
                <span id="scCloseSame" class="sr-copy-src">${{sc.closeSameFull}}</span>
              </div>

              <div class="closing-card c-other">
                <div class="script-block-head" style="color:#7dd3fc;">
                  <span>3Б · ${{lang === "EN" ? "Other Number / Email" : "Другой номер или почта"}}</span>
                  <button type="button" class="mini-copy-btn" command="--copy" commandfor="scCloseOther">${{copyLbl}}</button>
                  <span class="copy-status-bubble" role="status" style="min-height:auto;"></span>
                </div>
                <div class="script-en" style="font-size:12.5px;">${{sc.closeOtherMain}}</div>
                <div class="pause-pill">⏸ ${{lang === "EN" ? 'pause until "Yeah" / "Sure"' : 'пауза до "Yeah" / "Sure"'}}</div>
                <div class="script-en" style="font-weight:800;color:#7dd3fc;font-size:12.5px;">${{sc.closeSignoff}}</div>
                <span id="scCloseOther" class="sr-copy-src">${{sc.closeOtherFull}}</span>
              </div>
            </div>
          </div>
        `;
        const jumpBtn = document.getElementById("jumpToObjBtn");
        if (jumpBtn) {{
          jumpBtn.addEventListener("click", () => {{
            activeTab = "OBJ";
            document.querySelectorAll(".tab-btn").forEach((x) => x.classList.toggle("active", x.dataset.tab === "OBJ"));
            renderTabBody(lead);
          }});
        }}
      }} else if (activeTab === "SMS") {{
        body.innerHTML = `
          <div class="script-block">
            <div class="script-block-head">
              <span>SMS Step 1: Intro</span>
              <button type="button" class="mini-copy-btn" command="--copy" commandfor="smsStep1">${{copyLbl}}</button>
              <span class="copy-status-bubble" role="status" style="min-height:auto;"></span>
            </div>
            <div id="smsStep1" class="script-en">${{sc.sms1}}</div>
          </div>

          <div class="script-block" style="border-color:rgba(16,185,129,0.45);">
            <div class="script-block-head" style="color:#6ee7b7;">
              <span>SMS Step 2: ${{lang === "EN" ? "Bare Link (Triggers Rich Preview)" : "Чистая ссылка (генерирует превью-карточку)"}}</span>
              <button type="button" class="mini-copy-btn" command="--copy" commandfor="smsStep2">${{copyLbl}}</button>
              <span class="copy-status-bubble" role="status" style="min-height:auto;"></span>
            </div>
            <div id="smsStep2" class="script-en" style="color:#6ee7b7;font-weight:800;">${{sc.sms2}}</div>
          </div>

          <div class="script-block">
            <div class="script-block-head">
              <span>SMS Step 3: ${{lang === "EN" ? "Photos & 9:30 AM Callback Note" : "Фото техники и созвон в 9:30"}}</span>
              <button type="button" class="mini-copy-btn" command="--copy" commandfor="smsStep3">${{copyLbl}}</button>
              <span class="copy-status-bubble" role="status" style="min-height:auto;"></span>
            </div>
            <div id="smsStep3" class="script-en">${{sc.sms3}}</div>
          </div>

          <div class="script-block">
            <div class="script-block-head">
              <span>📧 ${{lang === "EN" ? "Email Template (If Requested Email)" : "Шаблон Email (если попросили на почту)"}}</span>
              <button type="button" class="mini-copy-btn" command="--copy" commandfor="emailBodySrc">${{copyLbl}}</button>
              <span class="copy-status-bubble" role="status" style="min-height:auto;"></span>
            </div>
            <div style="font-size:11.5px;color:#fcd34d;margin-bottom:6px;">Subject: ${{sc.emailSubject}}</div>
            <div id="emailBodySrc" class="script-en">${{sc.emailBody}}</div>
          </div>
        `;
      }} else if (activeTab === "CALL2") {{
        body.innerHTML = `
          <div class="script-block">
            <div class="script-block-head">
              <span>🎯 ${{lang === "EN" ? "Call #2: 45-Second Closing ($2,500 / $1,250 Split)" : "Звонок №2: Дожим на $2,500, сбор фото и сплит 50/50"}}</span>
              <button type="button" class="mini-copy-btn" command="--copy" commandfor="call2Src">${{copyLbl}}</button>
              <span class="copy-status-bubble" role="status" style="min-height:auto;"></span>
            </div>
            <div id="call2Src" class="script-en">${{sc.call2En}}</div>
            ${{lang === "RU" ? `<div class="script-ru">${{sc.call2Ru}}</div>` : ""}}
          </div>
        `;
      }} else {{
        body.innerHTML = sc.objections.map((o, i) => `
          <button type="button" class="obj-btn ${{openObjIdx === i ? 'open' : ''}}" data-obj="${{i}}">
            <span>${{lang === "EN" ? o.qEn : o.qRu}}</span>
            <span>${{openObjIdx === i ? '−' : '+'}}</span>
          </button>
          ${{openObjIdx === i ? `
            <div class="obj-body">
              ${{o.isSplit ? `
                <div class="sub-split-grid">
                  <div class="sub-split-card">
                    <div style="font-size:11px;font-weight:800;color:#fcd34d;margin-bottom:5px;">${{lang === "EN" ? o.leftTitleEn : o.leftTitleRu}}</div>
                    <div class="script-en">${{o.leftEn}}</div>
                  </div>
                  <div class="sub-split-card">
                    <div style="font-size:11px;font-weight:800;color:#6ee7b7;margin-bottom:5px;">${{lang === "EN" ? o.rightTitleEn : o.rightTitleRu}}</div>
                    <div class="script-en">${{o.rightEn}}</div>
                  </div>
                </div>
              ` : `<div class="script-en">${{o.en}}</div>`}}
              ${{lang === "RU" && o.noteRu ? `<div class="script-ru">${{o.noteRu}}</div>` : ""}}
            </div>
          ` : ""}}
        `).join("");
        body.querySelectorAll(".obj-btn").forEach((b) => {{
          b.addEventListener("click", () => {{
            const i = Number(b.dataset.obj);
            openObjIdx = openObjIdx === i ? -1 : i;
            renderTabBody(lead);
          }});
        }});
      }}
    }}

    function renderLanguageChrome() {{
      const isEn = lang === "EN";
      document.documentElement.lang = isEn ? "en" : "ru";
      document.getElementById("mgrDisplayName").textContent = (MANAGER.icon || "👤") + " " + (isEn ? MANAGER.nameEn : MANAGER.nameRu);
      document.getElementById("lblOutbound").textContent = isEn ? "Our Zadarma Number:" : "Исходящий Zadarma:";
      document.getElementById("lblOurCompany").textContent = isEn ? "🏢 Our Company:" : "🏢 Наша компания:";
      document.getElementById("lblPdfGuide").textContent = isEn ? "PDF Guide" : "PDF-гайд";
      document.getElementById("lblHistoryBtn").textContent = isEn ? "Log" : "Журнал";
      document.getElementById("lblLocalTime").textContent = isEn ? "🇺🇸 Current US Time:" : "🇺🇸 Сейчас в США:";
      document.getElementById("lblCopyZadarma").textContent = isEn ? "📋 Copy Number for Zadarma" : "📋 Скопировать номер для Zadarma";
      document.getElementById("lblOpenEn").textContent = isEn ? "Live Site EN (zonus.co)" : "Витрина EN (zonus.co)";
      document.getElementById("lblOpenRu").textContent = isEn ? "RU Version" : "Версия RU";
      document.getElementById("lblCopyLink").textContent = isEn ? "Copy Link" : "Копировать ссылку";
      document.getElementById("lblOutcomeHead").textContent = isEn
        ? "Record Call Outcome (Sends to Telegram Bot)"
        : "Зафиксировать итог звонка (уходит в Telegram)";
      document.getElementById("noteInput").placeholder = isEn
        ? "Note: direct cell, email, owner name, callback time..."
        : "Заметка: прямой сотовый, email, имя владельца, время перезвона...";
      document.getElementById("btnPrev").textContent = isEn ? "← Prev" : "← Назад";
      document.getElementById("btnNext").textContent = isEn ? "Skip →" : "Пропустить →";
      document.getElementById("histDialogTitle").textContent = isEn ? "📜 Call Log" : "📜 Журнал звонков";
      document.getElementById("tabooMainText").innerHTML = isEn
        ? '🚫 NEVER say: <code>Google</code> / <code>SMS</code> / <code>WhatsApp</code> / <code>free / no cost</code> / <code>all over the world</code> / <code>LLC / Inc.</code> / <code>Who I’m talking with?</code>'
        : '🚫 ЗАПРЕЩЕНО говорить: <code>Google</code> / <code>SMS</code> / <code>WhatsApp</code> / <code>free / no cost</code> / <code>all over the world</code> / <code>LLC / Inc.</code> / <code>Who I’m talking with?</code>';
      document.getElementById("tabooAltText").textContent = isEn
        ? '✅ Say instead: “text” (not SMS/WhatsApp), “website mockup” (not project/demo), “across the US” · Never answer “Yes” to “offering services / solicitation?”'
        : '✅ Говорим: «text» (не SMS/WhatsApp), «website mockup» (не project/demo), «across the US» · На «offering services / solicitation?» НИКОГДА не отвечать «Yes»!';

      document.querySelectorAll(".outcome-btn .ob-label, .outcome-btn .ob-sub").forEach((el) => {{
        el.textContent = isEn ? el.dataset.en : el.dataset.ru;
      }});
      document.querySelectorAll(".lang-btn").forEach((b) => {{
        b.classList.toggle("active", b.dataset.lang === lang);
      }});
      updateSaveBtnLabel();
    }}

    function updateSaveBtnLabel(saving = false) {{
      const btn = document.getElementById("btnSaveOutcome");
      if (saving) {{
        btn.textContent = lang === "EN" ? "⏳ Sending to Telegram..." : "⏳ Отправка в Telegram...";
      }} else {{
        btn.textContent = lang === "EN" ? "💾 Save Outcome to Telegram & Next →" : "💾 Сохранить итог в Telegram и далее →";
      }}
    }}

    function renderAll() {{
      const lead = LEADS[currentIdx];
      if (!lead) return;
      const isEn = lang === "EN";

      renderLanguageChrome();
      updateStatsUI();
      renderTzNavStrip();
      renderQuickSelect();

      document.getElementById("progressText").textContent = isEn
        ? `Lead #${{currentIdx + 1}} of ${{LEADS.length}}`
        : `Лид ${{currentIdx + 1}} из ${{LEADS.length}}`;
      document.getElementById("navCounter").textContent = `${{currentIdx + 1}} / ${{LEADS.length}}`;
      document.getElementById("btnPrev").disabled = currentIdx === 0;
      document.getElementById("btnNext").disabled = currentIdx === LEADS.length - 1;

      document.getElementById("bTz").textContent = `${{lead.timezone}} · ${{lead.tzOffset}}`;
      document.getElementById("bState").textContent = `${{lead.city}}, ${{lead.state}}`;
      document.getElementById("bRating").textContent = `★ ${{lead.rating.toFixed(1)}} (${{lead.reviewCount}})`;
      document.getElementById("bWeb").textContent = isEn ? lead.websiteIssueEn : lead.websiteIssueRu;

      const ownerEl = document.getElementById("bOwner");
      if (lead.owner) {{
        ownerEl.style.display = "inline-flex";
        ownerEl.textContent = "👤 " + lead.owner;
      }} else {{
        ownerEl.style.display = "none";
      }}

      const nicheEl = document.getElementById("bNiche");
      if (nicheEl) {{
        nicheEl.style.display = "inline-flex";
        if (lead.niche === "asphalt") {{
          nicheEl.className = "badge badge-niche-asphalt";
          nicheEl.textContent = isEn ? "🛣️ Asphalt & Sealcoating" : "🛣️ Асфальт и силкоатинг";
        }} else if (lead.niche === "well") {{
          nicheEl.className = "badge badge-niche-well";
          nicheEl.textContent = isEn ? "🛠️ Well Drilling & Pumps" : "🛠️ Бурение и насосы";
        }} else {{
          nicheEl.className = "badge badge-niche-water";
          nicheEl.textContent = isEn ? "💧 Water Softening" : "💧 Очистка воды";
        }}
      }}

      const ltEl = document.getElementById("bLeadType");
      if (ltEl && lead.leadType) {{
        ltEl.style.display = "inline-flex";
        if (lead.leadType === "retry") {{
          ltEl.className = "badge badge-retry";
          let prevLbl = isEn ? "Voicemail" : "Автоответчик";
          if (lead.prevStatus === "NO_ANSWER") prevLbl = isEn ? "No Answer" : "Не дозвонились";
          else if (lead.prevStatus === "CALLBACK") prevLbl = isEn ? "Callback" : "Перезвонить";
          const noteSuffix = lead.prevNote ? ` (${{lead.prevNote}})` : "";
          ltEl.textContent = (isEn ? "🔁 Retry · " : "🔁 Повтор · ") + prevLbl + noteSuffix;
        }} else {{
          ltEl.className = "badge badge-new";
          ltEl.textContent = isEn ? "🆕 Fresh Lead" : "🆕 Новый контакт";
        }}
      }} else if (ltEl) {{
        ltEl.style.display = "none";
      }}

      document.getElementById("cName").textContent = lead.company;
      const spokenEl = document.getElementById("cSpokenHint");
      if (lead.spokenName && lead.spokenName !== lead.company) {{
        spokenEl.style.display = "block";
        spokenEl.textContent = (isEn ? "🗣 Say on call: " : "🗣 В скрипте произносим: ") + lead.spokenName;
      }} else {{
        spokenEl.style.display = "none";
      }}
      document.getElementById("cAddr").textContent = lead.address;
      document.getElementById("cServices").textContent = (isEn ? lead.servicesEn : lead.servicesRu).join(" • ");

      const cw = getCallingWindow(lead.tzIana);
      document.getElementById("cLocalTime").textContent = cw.timeStr + " (" + lead.timezone + ")";
      document.getElementById("lblUsWin").textContent = isEn
        ? `🇺🇸 Recommended Calling Window — US Local (${{lead.timezone}})`
        : `🇺🇸 Рекомендованное окно — время США (${{lead.timezone}})`;
      document.getElementById("usWinMorning").textContent = "9:00 AM – 11:30 AM";
      document.getElementById("usWinEvening").textContent = (isEn ? "or " : "или ") + "4:30 PM – 6:30 PM";
      const tzStatus = document.getElementById("tzStatus");
      if (cw.state === "green") {{
        tzStatus.textContent = isEn ? "🟢 Prime Calling Window" : "🟢 Отличное время для звонка";
        tzStatus.style.color = "#6ee7b7";
      }} else if (cw.state === "yellow") {{
        tzStatus.textContent = isEn ? "🟡 Midday (Likely on Job Site)" : "🟡 День (возможно на объекте)";
        tzStatus.style.color = "#fcd34d";
      }} else {{
        tzStatus.textContent = isEn ? "🔴 Off-Hours (Check US Time)" : "🔴 Нерабочие часы в США";
        tzStatus.style.color = "#fda4af";
      }}

      document.getElementById("clientPhoneRaw").textContent = lead.phoneE164;
      document.getElementById("cPhonePretty").textContent = lead.phone;
      document.getElementById("zonusLinkSrc").textContent = lead.zonusUrl;
      document.getElementById("linkZonusEn").href = lead.zonusUrl;
      document.getElementById("linkZonusRu").href = lead.zonusRuUrl;
      document.getElementById("linkMaps").href = lead.mapsUrl || "#";

      const quoteEl = document.getElementById("cTopQuote");
      if (lead.topReviewText) {{
        quoteEl.style.display = "block";
        quoteEl.textContent = `“${{lead.topReviewText}}” — ${{lead.topReviewAuthor}}`;
      }} else {{
        quoteEl.style.display = "none";
      }}

      // Restore existing outcome if already logged
      const existing = loggedCalls[lead.phoneE164];
      selectedStatus = existing ? existing.status : null;
      document.getElementById("noteInput").value = existing ? (existing.note || "") : "";
      document.querySelectorAll(".outcome-btn").forEach((b) => {{
        b.classList.toggle("selected", b.dataset.status === selectedStatus);
      }});
      document.getElementById("btnSaveOutcome").disabled = !selectedStatus;

      renderTabBody(lead);
    }}

    // Event bindings
    document.querySelectorAll(".lang-btn").forEach((b) => {{
      b.addEventListener("click", () => {{
        lang = b.dataset.lang;
        renderAll();
      }});
    }});

    document.querySelectorAll(".tab-btn").forEach((b) => {{
      b.addEventListener("click", () => {{
        activeTab = b.dataset.tab;
        document.querySelectorAll(".tab-btn").forEach((x) => x.classList.toggle("active", x === b));
        renderTabBody(LEADS[currentIdx]);
      }});
    }});

    document.getElementById("leadQuickSelect").addEventListener("change", (e) => {{
      currentIdx = Number(e.target.value) || 0;
      document.getElementById("tgStatusMsg").textContent = "";
      renderAll();
    }});

    document.getElementById("btnPrev").addEventListener("click", () => {{
      if (currentIdx > 0) {{ currentIdx--; document.getElementById("tgStatusMsg").textContent = ""; renderAll(); }}
    }});
    document.getElementById("btnNext").addEventListener("click", () => {{
      if (currentIdx < LEADS.length - 1) {{ currentIdx++; document.getElementById("tgStatusMsg").textContent = ""; renderAll(); }}
    }});

    document.querySelectorAll(".outcome-btn").forEach((b) => {{
      b.addEventListener("click", () => {{
        selectedStatus = b.dataset.status;
        document.querySelectorAll(".outcome-btn").forEach((x) => x.classList.toggle("selected", x === b));
        document.getElementById("btnSaveOutcome").disabled = false;
      }});
    }});

    document.getElementById("btnSaveOutcome").addEventListener("click", async () => {{
      if (!selectedStatus) return;
      const lead = LEADS[currentIdx];
      const note = document.getElementById("noteInput").value.trim();
      const saveBtn = document.getElementById("btnSaveOutcome");
      const statusMsg = document.getElementById("tgStatusMsg");

      saveBtn.disabled = true;
      updateSaveBtnLabel(true);

      loggedCalls[lead.phoneE164] = {{
        status: selectedStatus,
        note,
        slug: lead.slug,
        company: lead.company,
        manager: MANAGER.id,
        updatedAt: new Date().toISOString()
      }};
      saveLocalLogs();
      updateStatsUI();
      renderQuickSelect();

      try {{
        const res = await fetch("/api/calls", {{
          method: "POST",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify({{
            manager: MANAGER.id,
            managerName: MANAGER.nameRu,
            phone: lead.phone,
            phoneE164: lead.phoneE164,
            company: lead.company,
            owner: lead.owner,
            city: lead.city,
            state: lead.state,
            timezone: lead.timezone,
            slug: lead.slug,
            zonusUrl: lead.zonusUrl,
            status: selectedStatus,
            note,
            outgoingNumber: OUTGOING_PRETTY
          }})
        }});
        const data = await res.json();
        if (data && data.ok) {{
          statusMsg.style.color = "#6ee7b7";
          statusMsg.textContent = lang === "EN"
            ? "✓ Saved & sent to Telegram bot!"
            : "✓ Сохранено и отправлено в Telegram-бот!";
        }} else {{
          statusMsg.style.color = "#fcd34d";
          statusMsg.textContent = lang === "EN"
            ? "Saved locally (Telegram retry pending)"
            : "Сохранено локально (ошибка сети Telegram)";
        }}
      }} catch {{
        statusMsg.style.color = "#fcd34d";
        statusMsg.textContent = lang === "EN"
          ? "Saved locally (offline)"
          : "Сохранено локально (нет связи с сервером)";
      }} finally {{
        updateSaveBtnLabel(false);
        saveBtn.disabled = false;
        if (currentIdx < LEADS.length - 1) {{
          setTimeout(() => {{
            currentIdx++;
            renderAll();
          }}, 550);
        }}
      }}
    }});

    // Native <dialog> Call History + Safari fallback
    const histDialog = document.getElementById("historyDialog");
    document.getElementById("openHistoryBtn").addEventListener("click", () => {{
      const list = document.getElementById("histList");
      const items = LEADS.map((l, idx) => ({{ l, idx, rec: loggedCalls[l.phoneE164] }})).filter((x) => x.rec);
      if (items.length === 0) {{
        list.innerHTML = `<div style="color:#94a3b8;text-align:center;padding:24px;">${{lang === "EN" ? "No logged calls yet." : "Пока нет зафиксированных звонков."}}</div>`;
      }} else {{
        list.innerHTML = items.map(({{ l, idx, rec }}) => `
          <div class="hist-item" data-jump="${{idx}}">
            <div>
              <div style="font-weight:800;color:#fff;">#${{idx + 1}} ${{l.company}}</div>
              <div style="color:#94a3b8;">${{l.phone}} · ${{l.city}}, ${{l.state}}</div>
              ${{rec.note ? `<div style="color:#fcd34d;margin-top:3px;">📝 ${{rec.note}}</div>` : ""}}
            </div>
            <div style="font-weight:800;color:#6ee7b7;white-space:nowrap;">${{rec.status}}</div>
          </div>
        `).join("");
        list.querySelectorAll(".hist-item").forEach((el) => {{
          el.addEventListener("click", () => {{
            currentIdx = Number(el.dataset.jump);
            histDialog.close();
            renderAll();
          }});
        }});
      }}
      histDialog.showModal();
    }});

    if (!("closedBy" in HTMLDialogElement.prototype)) {{
      const outside = (e) => {{
        const r = histDialog.getBoundingClientRect();
        return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
      }};
      let pressedOutside = false;
      histDialog.addEventListener("pointerdown", (e) => {{ pressedOutside = outside(e); }});
      histDialog.addEventListener("pointerup", (e) => {{ if (pressedOutside && outside(e)) histDialog.close(); }});
    }}

    // Periodic clock refresh
    setInterval(() => {{
      const lead = LEADS[currentIdx];
      if (lead) {{
        const cw = getCallingWindow(lead.tzIana);
        document.getElementById("cLocalTime").textContent = cw.timeStr + " (" + lead.timezone + ")";
        renderTzNavStrip();
      }}
    }}, 30000);

    loadLocalLogs();
    renderAll();
    syncServerLogs();
  </script>
</body>
</html>
"""


def render_dialer_index(data: dict) -> str:
    cards = []
    total_cnt = 0
    for mgr in MANAGERS:
        cnt = len(data.get(mgr["id"], []))
        total_cnt += cnt
        cards.append(f"""
        <a class="mcard" href="/{mgr['id']}">
          <div class="mtop">
            <span class="mname">{mgr['icon']} {esc(mgr['nameRu'])} / {esc(mgr['nameEn'])}</span>
            <span class="mcnt">{cnt} контактов</span>
          </div>
          <div class="murl">https://zonus.co/{mgr['id']}</div>
        </a>
        """)
    return f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Zonus Water Softening Dialer — Павел</title>
  <style>
    *, *::before, *::after {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif; background: #090d16; color: #e2e8f0; min-height: 100vh; display: flex; align-items: center; justify-content: center; padding: 24px 16px; }}
    .box {{ width: 100%; max-width: 620px; background: #111827; border: 1px solid #1f2937; border-radius: 20px; padding: 24px; }}
    h1 {{ margin: 0 0 6px; font-size: 22px; color: #fff; }}
    p {{ margin: 0 0 18px; font-size: 13.5px; color: #94a3b8; }}
    .list {{ display: flex; flex-direction: column; gap: 12px; }}
    .mcard {{ display: block; padding: 16px; border-radius: 14px; background: #0b111e; border: 1px solid rgba(245,158,11,0.35); color: #fff; text-decoration: none; }}
    .mcard:hover {{ background: #142038; }}
    .mtop {{ display: flex; align-items: center; justify-content: space-between; gap: 10px; }}
    .mname {{ font-size: 16px; font-weight: 800; }}
    .mcnt {{ font-size: 12px; font-weight: 800; color: #fcd34d; background: rgba(245,158,11,0.15); padding: 3px 9px; border-radius: 999px; }}
    .murl {{ margin-top: 6px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px; color: #6ee7b7; }}
  </style>
</head>
<body>
  <div class="box">
    <h1>Zonus Water Softening — Звонилка Павла ({total_cnt} контактов)</h1>
    <p>Исходящий номер Zadarma: <strong style="color:#fff;">{OUTGOING_PHONE_PRETTY}</strong> · Только американское время (US Time Only) · Итоги звонков уходят в Telegram-бот.</p>
    <div class="list">{''.join(cards)}</div>
  </div>
</body>
</html>
"""


def main():
    data = json.loads(DIALER_LEADS_PATH.read_text(encoding="utf-8"))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for mgr in MANAGERS:
        leads = data.get(mgr["id"], [])
        out_file = OUT_DIR / f"{mgr['id']}.html"
        out_file.write_text(render_dialer_html(mgr, leads), encoding="utf-8")
    (OUT_DIR / "index.html").write_text(render_dialer_index(data), encoding="utf-8")
    print(f"SUCCESS: Rendered bilingual US-time-only dialer for Pavel ({len(data.get('pavel', []))} leads) in {OUT_DIR}")


if __name__ == "__main__":
    main()
