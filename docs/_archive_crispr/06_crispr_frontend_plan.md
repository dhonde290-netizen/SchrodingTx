# 06 — Frontend Plan: CRISPR Guide RNA Designer PWA

> **Purpose**: This document is the complete blueprint for building the frontend of the CRISPR Guide RNA Designer platform from scratch. Any developer — even someone new to the project — can read this and build the entire frontend without asking any questions.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Design System](#2-design-system)
3. [PWA Configuration](#3-pwa-configuration)
4. [Responsive Breakpoints](#4-responsive-breakpoints)
5. [Application Routes](#5-application-routes)
6. [Page Specifications](#6-page-specifications)
7. [Component Library](#7-component-library)
8. [API Integration](#8-api-integration)
9. [State Management](#9-state-management)
10. [TypeScript Types](#10-typescript-types)
11. [File Structure](#11-file-structure)
12. [Tailwind Configuration](#12-tailwind-configuration)
13. [Performance Requirements](#13-performance-requirements)
14. [Accessibility Requirements](#14-accessibility-requirements)
15. [Interaction & Animation Details](#15-interaction--animation-details)
16. [PWA Install Flow](#16-pwa-install-flow)
17. [Mobile-Specific Behaviour](#17-mobile-specific-behaviour)
18. [Build & Dev Commands](#18-build--dev-commands)
19. [New Packages to Install](#19-new-packages-to-install)
20. [Implementation Priority Order](#20-implementation-priority-order)

---

## 1. Project Overview

### What We Are Building

A **Progressive Web App (PWA)** for designing CRISPR guide RNAs (gRNAs). Scientists paste a DNA sequence, the system runs it through a 6-node AI pipeline, and returns ranked guide RNA candidates with safety scores, off-target predictions, and repair outcome forecasts.

| Property | Value |
|----------|-------|
| App Name | CRISPR Guide RNA Designer |
| Type | Progressive Web App (PWA) — installable on any device |
| Framework | Next.js 14 (App Router), TypeScript, Tailwind CSS v3 |
| Desktop Shell | Tauri v2 (wraps the Next.js app as a native desktop app) |
| Backend | FastAPI on `http://localhost:8000` — already built |
| Target Users | Biologists, geneticists, CRISPR researchers |
| Target Devices | Mobile (320px+), Tablet (768px+), Laptop (1200px+), 4K Desktop (1536px+) |

### Why PWA?

A PWA can be:
- **Installed** on any device (Android, iOS, Windows, Mac, Linux) from the browser — no app store needed
- **Offline-capable** — the UI shell works even without internet connectivity
- **App-like** — full-screen, no browser chrome, home screen icon
- **Cross-platform** — one codebase, every device, zero native development

This means researchers in labs with limited connectivity can still use the interface, and bioinformatics students can install it like a regular app.

---

## 2. Design System

The design language is **Biotech Dark** — inspired by DNA bioluminescence, scientific visualization tools, and modern SaaS dashboards. It prioritises clarity of data, contrast for readability in lab conditions, and a professional scientific look.

### 2.1 Color Palette

```css
/* === Background Layers === */
--color-bg-deep:      #060B18;  /* Deepest background — page canvas */
--color-bg-surface:   #0D1526;  /* Card/panel backgrounds */
--color-bg-elevated:  #162035;  /* Hover states, selected rows */
--color-bg-overlay:   #1A2745;  /* Dropdowns, popovers */
--color-border:       #1E3058;  /* Dividers, card borders */
--color-border-light: #2A4070;  /* Hover border, focus outline border */

/* === Primary Accent — Bioluminescent Cyan === */
--color-primary:      #00D4FF;  /* CTA buttons, active states, links */
--color-primary-dim:  #0099CC;  /* Hover state of primary */
--color-primary-glow: rgba(0, 212, 255, 0.15); /* Glow for shadows */

/* === Secondary Accent — DNA Green === */
--color-secondary:      #00FF94;  /* Success, safe gRNAs, low off-target */
--color-secondary-dim:  #00CC76;  /* Hover state of secondary */
--color-secondary-glow: rgba(0, 255, 148, 0.12);

/* === Semantic Colors === */
--color-warning:   #FFB800;  /* Medium-risk off-target, caution */
--color-danger:    #FF3B5C;  /* High-risk off-target, errors */
--color-info:      #7B8FFF;  /* Informational highlights */
--color-purple:    #B47FFF;  /* Needs-human status */

/* === Text === */
--color-text-primary:   #F0F4FF;  /* Main body text */
--color-text-secondary: #8B9CC7;  /* Labels, captions, metadata */
--color-text-muted:     #4A5880;  /* Placeholder text, disabled */

/* === Glass Morphism === */
--glass-bg:     rgba(13, 21, 38, 0.85);
--glass-blur:   blur(12px);
--glass-border: 1px solid rgba(30, 48, 88, 0.8);
```

**Why these colors?**
- Cyan (#00D4FF): Feels technical, scientific, modern. Used in microscope imaging software.
- Green (#00FF94): DNA/biology association. Traditional bioinformatics terminal color.
- Deep navy backgrounds: Easy on eyes for long lab sessions. Maximum contrast with bright accents.
- Glassmorphism: Makes panels feel layered and spatial without being heavy.

### 2.2 Typography

```css
--font-ui:   'Inter', system-ui, -apple-system, sans-serif;
--font-mono: 'Fira Code', 'JetBrains Mono', 'Courier New', monospace;
```

**Type Scale**:

| Token | Size | Weight | Use |
|-------|------|--------|-----|
| `text-xs` | 12px | 400 | Badges, timestamps |
| `text-sm` | 13px | 400/500 | Table cells, labels |
| `text-base` | 15px | 400 | Body text |
| `text-lg` | 17px | 600 | Card titles |
| `text-xl` | 20px | 700 | Section subtitles |
| `text-2xl` | 24px | 700 | Section headings |
| `text-4xl` | 36px | 800 | Page headings (mobile hero) |
| `text-6xl` | 60px | 800 | Hero headline (desktop) |

**Special rule**: Any text showing actual DNA sequences (ATCG strings) must always use `--font-mono` and `--color-secondary` (#00FF94) so scientists can instantly recognize it as sequence data.

### 2.3 Spacing Scale (4px base grid)

| Token | Value | Use Case |
|-------|-------|----------|
| `space-1` | 4px | Icon gaps, tiny insets |
| `space-2` | 8px | Badge padding |
| `space-3` | 12px | Form field padding |
| `space-4` | 16px | Card padding (mobile) |
| `space-6` | 24px | Card padding (desktop) |
| `space-8` | 32px | Section internal gaps |
| `space-12` | 48px | Section vertical padding |
| `space-24` | 96px | Hero section padding |

### 2.4 Border Radius

```
sm:   6px   — Form inputs, small badges
md:   12px  — Buttons, small cards
lg:   20px  — Feature cards, panels
xl:   28px  — Large modal cards, hero boxes
full: 9999px — Pills, chips, circular icons
```

### 2.5 Shadows & Glow Effects

```css
/* Cyan glow — primary interactive elements on hover/focus */
.shadow-glow-cyan  { box-shadow: 0 0 0 1px rgba(0,212,255,0.3), 0 0 24px rgba(0,212,255,0.12); }

/* Green glow — success states, safe gRNA rows */
.shadow-glow-green { box-shadow: 0 0 0 1px rgba(0,255,148,0.3), 0 0 24px rgba(0,255,148,0.10); }

/* Red glow — errors, high-risk off-target */
.shadow-glow-red   { box-shadow: 0 0 0 1px rgba(255,59,92,0.3), 0 0 20px rgba(255,59,92,0.12); }

/* Default card shadow */
.shadow-card       { box-shadow: 0 4px 24px rgba(0,0,0,0.4), 0 1px 4px rgba(0,0,0,0.3); }
```

---

## 3. PWA Configuration

A Progressive Web App requires three things: a web manifest, a service worker, and the right HTML meta tags.

### 3.1 Web App Manifest (`src/app/manifest.json`)

```json
{
  "name": "CRISPR Guide RNA Designer",
  "short_name": "CRISPRDesign",
  "description": "AI-powered CRISPR guide RNA design with LangGraph + PyTorch off-target prediction",
  "start_url": "/",
  "scope": "/",
  "display": "standalone",
  "orientation": "any",
  "theme_color": "#060B18",
  "background_color": "#060B18",
  "lang": "en",
  "categories": ["science", "medical", "productivity"],
  "icons": [
    { "src": "/icons/icon-192.png",       "sizes": "192x192", "type": "image/png", "purpose": "maskable any" },
    { "src": "/icons/icon-512.png",       "sizes": "512x512", "type": "image/png", "purpose": "maskable any" },
    { "src": "/icons/apple-touch-icon.png", "sizes": "180x180", "type": "image/png" }
  ],
  "shortcuts": [
    { "name": "Open Designer", "url": "/app", "description": "Go directly to the CRISPR workspace" }
  ]
}
```

### 3.2 Service Worker via next-pwa

Install: `npm install next-pwa`

Update `next.config.mjs`:
```javascript
import withPWA from 'next-pwa';

const pwaConfig = withPWA({
  dest: 'public',
  register: true,
  skipWaiting: true,
  disable: process.env.NODE_ENV === 'development',
  runtimeCaching: [
    {
      urlPattern: /^\/(icons|fonts|_next\/static)/,
      handler: 'CacheFirst',
      options: { cacheName: 'static-assets', expiration: { maxEntries: 100, maxAgeSeconds: 2592000 } }
    },
    {
      urlPattern: /^\/$/,
      handler: 'NetworkFirst',
      options: { cacheName: 'pages', networkTimeoutSeconds: 10 }
    }
  ]
});

export default pwaConfig({ output: 'export', trailingSlash: true });
```

### 3.3 Meta Tags in Root Layout (`src/app/layout.tsx`)

```html
<meta name="application-name" content="CRISPR Guide RNA Designer" />
<meta name="apple-mobile-web-app-capable" content="yes" />
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent" />
<meta name="apple-mobile-web-app-title" content="CRISPRDesign" />
<meta name="mobile-web-app-capable" content="yes" />
<meta name="theme-color" content="#060B18" />
<link rel="apple-touch-icon" href="/icons/apple-touch-icon.png" />
<link rel="manifest" href="/manifest.json" />
```

---

## 4. Responsive Breakpoints

We design **mobile-first**: base styles target 320px, then we enhance for larger screens.

| Name | Width Range | Tailwind | Layout |
|------|------------|---------|--------|
| Mobile S | 320px – 479px | base | 1 column, bottom nav, stacked panels |
| Mobile L | 480px – 767px | `sm:` | 1 column, bottom nav, wider cards |
| Tablet | 768px – 1199px | `md:` | 2-column grid, collapsible side panel |
| Laptop | 1200px – 1535px | `lg:` | Full layout, sidebar visible |
| Desktop | 1536px+ | `xl:` | Max-width 1440px centered, more whitespace |

### Layout Per Breakpoint

**Mobile (< 768px)**:
- Single column, full width
- Fixed bottom navigation bar (4 tabs)
- Input and Results panels stacked vertically
- Tables horizontally scrollable, sticky first column
- Sequence textarea font-size ≥ 16px (prevents iOS zoom)

**Tablet (768px – 1199px)**:
- Two columns: 45% Input / 55% Results
- Top navbar (no bottom nav)
- Feature cards: 2 per row
- Table shows key columns only, expandable rows

**Laptop/Desktop (≥ 1200px)**:
- Two columns: 40% Input / 60% Results
- Full table with all columns visible
- Feature cards: 3 per row
- Sticky left sidebar on Docs page

---

## 5. Application Routes

```
URL         Page                    Description
/           Landing Page            Hero, features, how-it-works, accuracy stats
/app        CRISPR Workspace        Main design tool — input + results
/docs       Documentation Viewer    Renders all 6 MD files from /docs folder
/about      About Page              Project info, links, academic disclaimer
```

All routes use Next.js 14 App Router. The Tauri wrapper loads `/` as the start URL.

---

## 6. Page Specifications

### 6.1 Landing Page (`/`)

The landing page makes a strong first impression, explains what the tool does, and guides users to the workspace.

#### Section A — Hero (100dvh full-screen)

**Visual**: Animated DNA double-helix particle canvas background. Particles are small cyan dots connected by green lines forming a rotating helix. Runs at 60fps via `requestAnimationFrame`. Fallback: CSS radial gradient if canvas fails.

**Content (centered, max-width 900px)**:
```
[badge: "v2 · 94% ROC-AUC · Open Source · PyTorch"]

  AI-Powered CRISPR
  Guide RNA Designer                 ← gradient text: cyan→green

  Design safer guide RNAs in seconds.
  LangGraph pipeline + PyTorch ensemble. 144 variants scored per run.

  [🚀 Launch Designer]   [View on GitHub ↗]

  [● Backend: Online — v3 ensemble loaded, uptime 2m]

  [↓ scroll indicator, fades out on scroll]
```

**Headline styling**:
- Font: Inter 800 weight, 60px desktop / 36px mobile
- Gradient: `background: linear-gradient(135deg, #00D4FF 0%, #00FF94 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent;`

**CTA Buttons**:
- Primary (Launch Designer): filled cyan gradient, 52px height, 24px horizontal padding, 12px radius, text #060B18 bold
- Ghost (GitHub): transparent, 1px solid #00D4FF border, same sizing, text #00D4FF

**Backend Status Badge**:
- Polls `GET /` on mount and every 30 seconds
- Green pulsing dot = online | Red static dot = offline
- Shows `v3_ensemble_loaded`, `v3_member_count`, `uptime_seconds` when online
- Tooltip on hover: full health object

**Scroll indicator**:
- SVG chevron-down, CSS bounce animation (bounceSoft keyframe)
- `opacity: 0` when `window.scrollY > 50` (JavaScript scroll listener)

#### Section B — Feature Cards

6 cards in a 3-column grid (desktop), 2 columns (tablet), 1 column (mobile).

| # | Icon | Title | Description |
|---|------|-------|-------------|
| 1 | 🧬 | AI Sequence Analysis | LangGraph 6-node pipeline: Literature → Nuclease → Design → Safety → Repair → Orchestration |
| 2 | 🎯 | Off-Target Prediction | 94% ROC-AUC v3 ensemble. Multi-scale CNN + BiLSTM + Transformer. 144 variants scored. |
| 3 | ⚡ | Repair Outcome Prediction | CNN-BiGRU predicts NHEJ/HDR/MMEJ probabilities and frameshift risk at the cut site. |
| 4 | 📊 | 6 Safety Scores | MIT specificity, CFD, Doench Rule Set 2, Moreno-Mateos, Off-Off-Target, Lindel. |
| 5 | 🔬 | 3D DNA Viewer | Interactive Three.js double helix. Click guide RNA positions to highlight. Lazy loaded. |
| 6 | 📁 | File Import | Drag-and-drop FASTA, GenBank (.gb), VCF, or plain text. Auto-extracts DNA sequence. |

**Card design**: glassmorphism panel. 48×48 icon in a subtle circle with glow on hover. Title 17px/700. Description 14px/400 muted. On hover: card lifts 4px + cyan glow border + icon scales 1.1.

**Card entrance animation**: staggered `fadeSlideUp` triggered by IntersectionObserver (delays: 0, 80, 160, 240, 320, 400ms).

#### Section C — How It Works

Step-by-step breakdown of the 6 LangGraph pipeline nodes.

**Desktop**: Horizontal timeline, dashed connector line, numbered circle badges.
**Mobile**: Vertical timeline, line on the left, circles, text on the right.

```
① Literature Search
   NCBI fetches the gene sequence. ClinVar and PubMed provide context for the target gene.

② Nuclease Recommender
   AI analyzes GC% and sequence properties to recommend the optimal Cas enzyme (SpCas9, SaCas9, Cas12a).

③ PAM Site Scanning
   Every valid PAM site in your sequence is found using deterministic regex.
   Up to 6 best candidates are selected.

④ Safety Scoring (Parallel + Batched)
   The v3 ensemble scores 144 synthetic variants across all candidates in 3 model calls.
   MIT, CFD, Doench, Lindel calculated in parallel (ThreadPoolExecutor x3).

⑤ Repair Prediction
   CNN-BiGRU predicts NHEJ/HDR/MMEJ from the 60bp cut-site context.
   Frameshift probability calculated for KO objective.

⑥ Orchestration
   Scores checked. MIT < 40 triggers retry (up to 5×). Above threshold: results returned.
   Needs-human state triggers scientist review flow.
```

Each step: numbered cyan badge, white title, muted description.

#### Section D — Accuracy Banner

Full-width band (`background: #0D1526`, 1px cyan top/bottom border).

4 stats displayed side-by-side (2×2 on mobile):

| Stat | Value | Label |
|------|-------|-------|
| ROC-AUC | 94% | Off-Target Prediction Accuracy |
| Accuracy | 90% | On SITE-Seq + Elevation Benchmarks |
| Ensemble | 3 | Trained Model Members |
| Variants | 144 | Scored Per Guide RNA Run |

Numbers animate from 0 to target over 1.5s using `IntersectionObserver`. Numbers: 48px, 700 weight, cyan color. Labels below: 13px muted.

#### Section E — Tech Stack

Subtle pill row: `Next.js · FastAPI · PyTorch · LangGraph · Three.js · Tauri · Tailwind CSS`

Small chips with tech name. Hover turns them cyan. Non-intrusive — glanceable.

#### Section F — Footer

```
[🧬 CRISPRDesign logo]              [GitHub] [Docs] [About]

Built as an academic CRISPR research tool. Not for clinical use.
MIT License · 2025
```

2-column on desktop, stacked on mobile.

---

### 6.2 Main App Page (`/app`)

The core workspace. Two modes: **Standalone** (sync, instant results) and **Full Pipeline** (async with SSE streaming updates).

#### Layout Structure

```
+-------------------------------------------------------+
| NAVBAR (sticky, 64px, glassmorphism)                  |
+---------------------+---------------------------------+
| INPUT PANEL (40%)   | RESULTS PANEL (60%)             |
|                     |                                 |
| [Sequence Input]    | [Summary Bar]                   |
| [Base Composition]  | [Guide RNA Table]               |
| [File Drop Zone]    | [2D / 3D View Toggle]           |
| [Parameters]        | [SequenceMap or GeneViewer]     |
| [Analyze Button]    | [Repair Outcome Card]           |
| [Progress Stepper]  | [Literature Accordion]          |
+---------------------+---------------------------------+
```

**Mobile layout**: Two tabs at top — "Input" and "Results". Auto-switches to Results after analysis.

#### Navbar

Height: 64px. Sticky. Background: `rgba(6,11,24,0.92)` with `backdrop-filter: blur(16px)`.

```
[🧬 CRISPRDesign]   [Standalone | Full Pipeline]   [● Backend]   [Docs]   [☾ theme]
```

- Mode toggle: segmented control. Standalone = quick sync. Full Pipeline = async + SSE.
- Backend dot: green pulsing = online, red = offline, amber pulsing = connecting.

#### Input Panel — Sequence Input

```tsx
// Key attributes
<textarea
  placeholder="Paste DNA sequence (A, T, C, G)..."
  style={{ fontFamily: 'Fira Code', fontSize: '14px', color: '#00FF94' }}
  // Min font-size 16px on mobile (prevents iOS auto-zoom)
/>
```

**Above textarea**: Quick-load pills: `BRCA1` `EGFR` `TP53` — clicking loads sample sequences.

**Below textarea**:
- Character count: `"243 bp"` (muted text, right-aligned)
- GC content: `"GC: 58.4%"` — green if 40–60%, amber if outside range
- Base composition bar: 4 segments proportional to A/T/C/G counts
  - A = `#7B8FFF` (blue), T = `#FFB800` (amber), C = `#00FF94` (green), G = `#00D4FF` (cyan)
- Clear (×) button at top-right corner of textarea

**File Drop Zone** (below base composition bar):
- Dashed cyan border, rounded, 80px height on desktop
- Icon + text: "Drop .fasta .gb .vcf or click to upload"
- On mobile: shows file picker button only (no drag area)
- On drop/select: calls `/api/parse-file`, shows extracted bp count

#### Input Panel — Parameters

| Field | Type | Options | Tooltip |
|-------|------|---------|---------|
| Gene Symbol | text | Optional, e.g. `BRCA1` | "Used to fetch NCBI sequence if provided" |
| Genome Assembly | select | hg38, hg19, mm10 | "Reference genome for variant annotation" |
| Nuclease | select | AI Recommended, SpCas9, SaCas9, Cas12a, eSpCas9 | "AI recommends the best enzyme based on sequence. You can override manually." |
| Repair Objective | radio pills | KO (Knockout), HDR (Precise Edit), Base Edit | "What editing outcome you want" |

All fields have `<label>` with `htmlFor`. Tooltips use `@radix-ui/react-tooltip`.

#### Input Panel — Analyze Button

```
[🚀 Design Guide RNAs]
```
Full-width, 56px tall, cyan gradient, text #060B18 bold. States:
- Default: enabled when sequence ≥ 23bp
- Loading: spinner replaces rocket, disabled, opacity 0.7
- Disabled: when sequence is empty or < 23bp, with tooltip explaining why

#### Input Panel — Progress Stepper (Full Pipeline mode only)

Appears below the Analyze button after `/api/pipeline/start` is called:

```
✓ Literature  ● Nuclease  ○ Design  ○ Safety  ○ Repair  ○ Done
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Status: AI Engine Selection... (Node 2 of 6)           [Cancel]
```

- ✓ Completed step: filled cyan circle with checkmark icon
- ● Current step: pulsing cyan circle with spinner inside
- ○ Pending step: empty dark circle with dim border
- Connector bar fills left-to-right as steps complete (CSS width transition)
- Driven by SSE events — status string maps to step index via `PIPELINE_STEP_MAP`

#### Results Panel — Summary Bar

```
[task-a3f8b2c1]  [✓ Success]  [6 candidates]  [MIT: 97]  [v3 Active ✓]  [↓ Export CSV]
```

- Task ID: monospace small chip, click to copy to clipboard (shows "Copied!" toast)
- Status chip: success (green), processing (amber pulse), error (red), needs_human (purple), no_targets (grey)
- Stat pills: small muted labels
- Export CSV: calls `GET /api/export/{task_id}`, browser download

#### Results Panel — Guide RNA Table

| Column | Display | Mobile? |
|--------|---------|---------|
| ID | monospace small | ✓ sticky |
| Pos | number | hidden |
| Strand | +/rev badge | hidden |
| Sequence | monospace green | ✓ |
| PAM | monospace dim | hidden |
| GC% | number, color-coded | hidden |
| MIT Score | ScoreBar | ✓ |
| CFD Score | ScoreBar | hidden |
| Doench | ScoreBar | hidden |
| Lindel | number | hidden |
| Off-Target Risk | RiskChip | ✓ |
| Actions | icon buttons | ✓ |

**Table interactions**:
- Click column header → sort asc/desc (animated ▲▼ indicator)
- Filter bar above table: `ALL` `LOW` `MEDIUM` `HIGH` risk pills
- Row hover: `--color-bg-elevated` highlight + same position highlighted on SequenceMap
- Row click: expands inline to show top 5 V3 off-target details with probability bars
- Primer button (💉 icon) in Actions column → opens PrimerModal
- Right-click/long-press → copy sequence to clipboard

#### Results Panel — View Toggle (2D / 3D)

```
[📍 Sequence Map]   [🔬 3D Helix]
```

**SequenceMap (2D)**:
- SVG horizontal ruler showing DNA sequence
- gRNA positions as colored blocks (green=LOW, amber=MEDIUM, red=HIGH risk)
- Selected gRNA: brighter block with label popup
- Hover on table row → highlights corresponding block with cyan glow pulse
- Pan (drag) + zoom (mouse wheel) on desktop

**GeneViewer (3D)**:
- Three.js DNA double helix, lazy-loaded with `next/dynamic`
- Slow rotation by default (20s per revolution), click to pause/resume
- gRNA positions: colored rings around the helix at correct positions
- Loading state: shimmer placeholder while Three.js chunk downloads

#### Results Panel — Repair Outcome Card

```
┌──────────────────────────────────┐
│ 🔧 Repair Outcome Prediction      │
│                                   │
│ NHEJ  ████████████░░░░  78%       │
│ HDR   ███░░░░░░░░░░░░░  18%       │
│ MMEJ  █░░░░░░░░░░░░░░░   4%       │
│                                   │
│ Frameshift Risk: 72%  ✓ Good for KO│
│                                   │
│ ⓘ High frameshift probability —   │
│   good KO candidate               │
└──────────────────────────────────┘
```

- NHEJ bar: cyan | HDR bar: green | MMEJ bar: amber
- Bars animate in (width: 0 → value) when data appears
- Error state (no checkpoint): grey card with explanatory message

#### Results Panel — Literature Accordion

Collapsible via `@radix-ui/react-accordion`:
```
▸ Literature Context (2 sources)
  > PubMed ID 3429104: High-efficiency Cas9 target selection in BRCA1 exon regions.
  > ClinVar Reference: Verified non-pathogenic variant window at target coordinates.
```

Links open PubMed in a new tab.

#### Human Review Modal

Triggered when `pipeline_status === 'needs_human'`. Appears automatically.

- Full dark overlay backdrop (`rgba(0,0,0,0.75)`)
- Glassmorphism card (640px wide, centered)
- Title: "Expert Review Required"
- Body: explains that 5 retries failed — scores below safety threshold
- Shows all candidate cards with their scores, radio-button selectable
- "Approve Selected Guide" → calls POST `/api/pipeline/human-review`
- **Cannot be dismissed** without selecting (no backdrop click close, no Escape key)

#### Primer Modal

Opens via Primer button in table row. `@radix-ui/react-dialog`.

```
┌─────────────────────────────────────┐
│ Primer Design — gRNA-1              │
│                                     │
│ Forward Primer:                     │
│ CACCGTTCCGGCGCGCCGAGTCCTT          │
│                                [📋] │
│                                     │
│ Reverse Primer:                     │
│ AAACAAGGACTCGGCGCGCCGGAAC          │
│                                [📋] │
│                                     │
│ PAM: AGG  |  Position: 46  |  Strand: rev │
│ Restriction Enzymes: BbsI, BsmBI   │
│                                     │
│                    [Download .txt]  │
└─────────────────────────────────────┘
```

---

### 6.3 Docs Page (`/docs`)

```
+--------------------+----------------------------+
| LEFT SIDEBAR       | RIGHT CONTENT              |
| (240px, sticky)    | (max-width 800px)          |
|                    |                            |
| • 01 Project       | [Rendered Markdown]        |
| • 02 Architecture  |                            |
| • 03 User Flow     |                            |
| • 04 Accuracy      |                            |
| • 05 Backend Plan  |                            |
| • 06 Frontend Plan |                            |
+--------------------+----------------------------+
```

**Mobile**: Sidebar becomes a `<select>` dropdown at the top of the page.

Markdown rendering: `react-markdown` + `remark-gfm` (tables, strikethrough) + `rehype-highlight` (code blocks). Mermaid diagrams: `mermaid.js` loaded client-side on-demand.

Active sidebar item: `border-left: 2px solid #00D4FF`, `background: #162035`.
URL hash updates as user scrolls. Smooth anchor scrolling.

---

### 6.4 About Page (`/about`)

- Hero text: 1-paragraph description of the project
- Architecture diagram (embedded from `02_system_architecture.md` or screenshot)
- AccuracyBanner component reused (same StatCounters as landing)
- Links: GitHub, documentation
- Tech stack breakdown table
- Academic disclaimer: *"This tool is for research use only. Not for clinical or diagnostic use."*

---

## 7. Component Library

All components live in `src/components/`. All accept a `className?: string` prop.

### 7.1 Atomic UI Components (`src/components/ui/`)

#### `Button.tsx`
```typescript
interface ButtonProps {
  variant: 'primary' | 'secondary' | 'ghost' | 'danger' | 'success'
  size?: 'sm' | 'md' | 'lg'
  loading?: boolean        // shows spinner, blocks clicks
  disabled?: boolean
  leftIcon?: React.ReactNode
  rightIcon?: React.ReactNode
  onClick?: () => void
  type?: 'button' | 'submit'
  children: React.ReactNode
  className?: string
}
// primary: cyan gradient (#00D4FF→#0099CC), text #060B18
// secondary: green (#00FF94), text #060B18
// ghost: transparent, border #00D4FF, text #00D4FF
// danger: red (#FF3B5C), text white
// success: green solid (#00FF94), text #060B18
```

#### `GlassCard.tsx`
```typescript
interface GlassCardProps {
  children: React.ReactNode
  className?: string
  hover?: boolean           // enables lift + glow on hover
  glow?: 'cyan' | 'green' | 'red' | 'none'
  padding?: 'none' | 'sm' | 'md' | 'lg'
  as?: 'div' | 'article' | 'section'
}
```

#### `StatusChip.tsx`
```typescript
interface StatusChipProps {
  status: 'success' | 'processing' | 'error' | 'needs_human' | 'idle' | 'no_targets_found'
  size?: 'sm' | 'md'
}
// success: green bg/text | processing: amber pulsing | error: red
// needs_human: purple | idle: grey | no_targets_found: grey
```

#### `ScoreBar.tsx`
```typescript
interface ScoreBarProps {
  value: number         // 0–100
  label?: string
  showNumber?: boolean  // default true
  compact?: boolean     // smaller height for table cells
}
// Color: #00FF94 if ≥ 80, #FFB800 if ≥ 50, #FF3B5C if < 50
// Bar animates fill on mount
```

#### `RiskChip.tsx`
```typescript
interface RiskChipProps {
  risk: 'HIGH' | 'MEDIUM' | 'LOW' | 'UNKNOWN'
}
// LOW:     bg-[#00FF94]/10 text-[#00FF94] border border-[#00FF94]/20
// MEDIUM:  bg-[#FFB800]/10 text-[#FFB800] border border-[#FFB800]/20
// HIGH:    bg-[#FF3B5C]/10 text-[#FF3B5C] border border-[#FF3B5C]/20
// UNKNOWN: bg-[#8B9CC7]/10 text-[#8B9CC7] border border-[#8B9CC7]/20
```

#### `StatCounter.tsx`
```typescript
interface StatCounterProps {
  target: number
  suffix?: string      // e.g. "%" or "×"
  prefix?: string      // e.g. "<"
  duration?: number    // ms, default 1500
  label: string
  labelPosition?: 'below' | 'right'
}
// Counts from 0 to target when scrolled into view (IntersectionObserver)
// Uses requestAnimationFrame for smooth easing
```

#### `BackendStatusDot.tsx`
```typescript
// No props required — self-managed, polls /api health every 30s
// Renders: green pulsing dot (online) | amber pulsing (connecting) | red (offline)
// showLabel?: boolean — shows "Online" / "Offline" text
// showDetails?: boolean — tooltip with uptime, v3 member count
```

#### `InstallPWABanner.tsx`
```typescript
// No props — manages own PWA install prompt state
// Shown on first visit if PWA not installed and not dismissed in last 7 days
// Slim 48px bar: "🧬 Install CRISPRDesign for offline access  [Install] [×]"
// Install triggers beforeinstallprompt.prompt()
// Dismiss stores timestamp in localStorage
```

### 7.2 Layout Components (`src/components/layout/`)

#### `Navbar.tsx`
- Sticky, 64px, glassmorphism background
- Logo (cyan DNA SVG icon + "CRISPRDesign" text)
- Mode toggle (Standalone / Full Pipeline) — only on `/app` route
- BackendStatusDot
- Nav links: Docs, About
- Theme toggle (moon/sun icon) — though dark is default

#### `MobileNav.tsx`
- Fixed bottom, 64px + safe-area inset
- Only shown when `screen width < 768px` (`md:hidden`)
- 4 tabs: Home 🏠, Designer 🧬, Docs 📖, About ℹ️
- Active tab: cyan icon + label text
- Uses `usePathname()` from Next.js to determine active

#### `Footer.tsx`
- Minimal, shown on `/` and `/about` only
- Logo + copyright + links + academic disclaimer

### 7.3 Landing Components (`src/components/landing/`)

- `HeroSection.tsx` — canvas particle helix + headline + CTAs + status badge
- `FeatureCards.tsx` — 6 glassmorphism cards with staggered entrance
- `HowItWorks.tsx` — 5-step pipeline timeline
- `AccuracyBanner.tsx` — 4 StatCounters
- `TechStack.tsx` — tech pill row

### 7.4 Workspace Components (`src/components/workspace/`)

- `InputPanel.tsx` — left panel container
- `SequenceInput.tsx` — monospace textarea + live GC% + base composition bar
- `ParameterPanel.tsx` — all form fields with labels and tooltips
- `FileDropZone.tsx` — drag-and-drop + file picker
- `ProgressStepper.tsx` — 5-step SSE progress indicator
- `ResultsPanel.tsx` — right panel container
- `GuideTable.tsx` — sortable, filterable, expandable table
- `SequenceMap.tsx` — SVG 2D ruler with gRNA position blocks
- `RepairOutcomeCard.tsx` — animated pathway probability bars
- `LiteratureAccordion.tsx` — collapsible citation list
- `PrimerModal.tsx` — Radix Dialog with primer sequences
- `HumanReviewModal.tsx` — blocking Radix Dialog for expert approval

### 7.5 Viewer Components (`src/components/viewer/`)

- `GeneViewer.tsx` — Three.js double helix, always lazy-loaded

---

## 8. API Integration

All API calls live in `src/lib/api.ts`. Base URL: `http://localhost:8000`.

```typescript
const BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000';
const TIMEOUT  = 30_000; // 30 seconds
```

### 8.1 Function Reference

| Function | Method | Endpoint | Triggered When |
|----------|--------|----------|---------------|
| `checkBackendHealth()` | GET | `/` | On mount, every 30s |
| `analyzeGeneSequence(req)` | POST | `/api/analyze` | Standalone mode submit |
| `startPipelineAsync(req)` | POST | `/api/pipeline/start` | Full pipeline submit |
| `streamPipelineSSE(taskId, cb)` | EventSource | `/api/pipeline/stream/{task_id}` | After async start |
| `getPipelineStatus(taskId)` | GET | `/api/pipeline/status/{task_id}` | SSE fallback / refresh |
| `submitHumanReview(req)` | POST | `/api/pipeline/human-review` | HumanReviewModal submit |
| `exportResults(taskId)` | GET | `/api/export/{task_id}` | Export CSV button |
| `uploadAndParseBioFile(file)` | POST | `/api/parse-file` | FileDropZone upload |

### 8.2 Error Handling Rules

1. All functions wrap `fetch` in `try/catch`
2. Non-2xx responses: throw typed `ApiError` with `status` + `message`
3. Network failures: return `null` and show `react-hot-toast` error notification
4. Timeout: use `AbortController` with `setTimeout(abort, TIMEOUT)`
5. On backend offline: set `backendStatus.online = false`, show red dot

### 8.3 SSE Stream Implementation

```typescript
export function streamPipelineSSE(
  taskId: string,
  onEvent: (event: PipelineSSEEvent) => void,
  onComplete: () => void,
  onError: (err: Event) => void
): () => void {
  const es = new EventSource(`${BASE_URL}/api/pipeline/stream/${taskId}`);
  const TERMINAL = new Set(['success', 'needs_human', 'no_targets_found', 'error']);

  es.onmessage = (e) => {
    const data: PipelineSSEEvent = JSON.parse(e.data);
    onEvent(data);
    if (TERMINAL.has(data.status)) { es.close(); onComplete(); }
  };
  es.onerror = (e) => { es.close(); onError(e); };

  return () => es.close(); // cleanup function for useEffect
}
```

---

## 9. State Management

Pure React state — `useState`, `useReducer`, `useContext`. No external state library needed.

### App-Level State (`/app/page.tsx`)

```typescript
// ── Input ──────────────────────────────────────────────────
const [sequence, setSequence]           = useState<string>(SAMPLE_BRCA1);
const deferredSequence                  = useDeferredValue(sequence); // for analytics
const [geneSymbol, setGeneSymbol]       = useState<string>('');
const [genomeAssembly, setGenomeAssembly] = useState<'hg38'|'hg19'|'mm10'>('hg38');
const [pamType, setPamType]             = useState<string>('20bp-NGG');
const [repairObjective, setRepairObj]   = useState<'KO'|'HDR'|'base_edit'>('KO');
const [mode, setMode]                   = useState<'standalone'|'full_pipeline'>('standalone');

// ── Backend ─────────────────────────────────────────────────
const [backendStatus, setBackendStatus] = useState<BackendStatus>({ online: false });

// ── Analysis ────────────────────────────────────────────────
const [isAnalyzing, setIsAnalyzing]     = useState<boolean>(false);
const [analysisResult, setResult]       = useState<AnalysisResult | null>(null);
const [pipelineTaskId, setTaskId]       = useState<string | null>(null);
const [pipelineStatus, setPipeStatus]   = useState<PipelineStatus>('idle');
const [pipelineStep, setPipelineStep]   = useState<number>(-1);

// ── Results UI ──────────────────────────────────────────────
const [selectedGuideId, setSelectedId] = useState<string | null>(null);
const [activeView, setActiveView]       = useState<'2d'|'3d'>('2d');
const [riskFilter, setRiskFilter]       = useState<'ALL'|'LOW'|'MEDIUM'|'HIGH'>('ALL');
const [sortKey, setSortKey]             = useState<string>('mitScore');
const [sortDir, setSortDir]             = useState<'asc'|'desc'>('desc');

// ── Modals ──────────────────────────────────────────────────
const [primerGuide, setPrimerGuide]         = useState<GuideCandidate | null>(null);
const [showHumanReview, setShowHumanReview] = useState<boolean>(false);
```

### Why No Redux/Zustand?

The app has one main page (`/app`) where all this state lives. Cross-route state sharing is not needed. Prop drilling is at most 2 levels. Adding a library would increase bundle size with zero benefit.

---

## 10. TypeScript Types

All types in `src/lib/types.ts`:

```typescript
export interface GuideCandidate {
  id: string
  position: number
  strand: '+' | 'rev'
  sequence: string
  pam: string
  full_23bp?: string
  gcContent: number
  mitScore: number
  cfdScore: number
  doenchScore: number
  morenoScore: number
  lindelScore: number
  oofScore: number
  v3_aggregate_risk: 'HIGH' | 'MEDIUM' | 'LOW' | 'UNKNOWN'
  v3_max_cleavage_prob: number
  v3_off_target_count: number
  v3_top_off_targets: OffTargetDetail[]
  v3_ensemble_available: boolean
  pol3Warning: boolean
  pam_validated: boolean
  enzymes: string[]
  variants: VariantInfo[]
}

export interface OffTargetDetail {
  candidate_dna: string
  cleavage_probability: number
  cleavage_predicted: boolean
  risk_level: 'HIGH' | 'MEDIUM' | 'LOW'
}

export interface VariantInfo {
  pos: number
  ref: string
  alt: string
  rsid: string
  freq: number
}

export interface AnalysisResult {
  task_id: string
  gene_symbol: string
  sequence: string
  length: number
  gc_content_percent: number
  status: string
  candidates: GuideCandidate[]
  safety_evaluations: SafetyEvaluations
  repair_prediction: RepairPrediction | null
  literature_context: string
  errors: string[]
  processed_at: string
}

export interface SafetyEvaluations {
  total_candidates_scored: number
  highest_mit_score: number
  v3_model_active: boolean
  mcp_server_connected: boolean
  evaluated_at: string
}

export interface RepairPrediction {
  pathway_probabilities?: { NHEJ: number; HDR: number; MMEJ: number }
  frameshift_probability?: number
  deletion_size?: number
  desired_outcome?: string
  recommendation?: string
  error?: string
  checkpoint_expected?: string
}

export interface PipelineSSEEvent {
  task_id: string
  status: string
  retry_count: number
  n_candidates: number
  errors: string[]
}

export type PipelineStatus =
  | 'idle' | 'initializing' | 'literature_search' | 'designing'
  | 'validating' | 'success' | 'needs_human' | 'no_targets_found' | 'error'

export interface BackendStatus {
  online: boolean
  uptime_seconds?: number
  v3_ensemble_loaded?: boolean
  v3_member_count?: number
  v3_quantized?: boolean
  repair_model_loaded?: boolean
}

export interface AnalyzeRequest {
  sequence: string
  gene_symbol?: string
  genome_assembly?: string
  pam_type?: string
}

export interface HumanReviewRequest {
  task_id: string
  approved_grna_id: string
  notes?: string
}

// Maps pipeline status string → step index (0-5) for ProgressStepper
export const PIPELINE_STEP_MAP: Record<string, number> = {
  idle: -1, initializing: 0, literature_search: 0,
  nuclease_recommender: 1, designing: 2, validating: 3, repair_prediction: 4, success: 5,
  needs_human: 5, no_targets_found: 3, error: -1,
}

export const PIPELINE_STEP_LABELS = ['Literature', 'Nuclease', 'Design', 'Safety', 'Repair', 'Done']
```

---

## 11. File Structure

```
src/
├── app/
│   ├── layout.tsx          # Root layout: fonts, meta, PWA tags, Navbar, MobileNav
│   ├── globals.css         # CSS variables, Tailwind base, scroll, focus ring, scrollbar
│   ├── page.tsx            # Landing page
│   ├── manifest.json       # PWA manifest
│   ├── app/
│   │   └── page.tsx        # Main CRISPR workspace
│   ├── docs/
│   │   └── page.tsx        # Docs viewer
│   └── about/
│       └── page.tsx        # About page
│
├── components/
│   ├── ui/                 # Atomic design system
│   │   ├── Button.tsx
│   │   ├── GlassCard.tsx
│   │   ├── StatusChip.tsx
│   │   ├── ScoreBar.tsx
│   │   ├── RiskChip.tsx
│   │   ├── StatCounter.tsx
│   │   ├── BackendStatusDot.tsx
│   │   └── InstallPWABanner.tsx
│   │
│   ├── layout/
│   │   ├── Navbar.tsx
│   │   ├── MobileNav.tsx
│   │   └── Footer.tsx
│   │
│   ├── landing/
│   │   ├── HeroSection.tsx       # Canvas particle helix + headline + CTAs
│   │   ├── FeatureCards.tsx      # 6 glassmorphism cards
│   │   ├── HowItWorks.tsx        # 5-step pipeline timeline
│   │   ├── AccuracyBanner.tsx    # Animated stat counters
│   │   └── TechStack.tsx         # Tech pill row
│   │
│   ├── workspace/
│   │   ├── InputPanel.tsx
│   │   ├── SequenceInput.tsx     # Textarea + GC% + base bar
│   │   ├── ParameterPanel.tsx    # All form fields
│   │   ├── FileDropZone.tsx      # Drag-and-drop upload
│   │   ├── ProgressStepper.tsx   # 5-step SSE stepper
│   │   ├── ResultsPanel.tsx
│   │   ├── GuideTable.tsx        # Sortable, filterable, expandable
│   │   ├── SequenceMap.tsx       # SVG 2D ruler
│   │   ├── RepairOutcomeCard.tsx  # Pathway probability bars
│   │   ├── LiteratureAccordion.tsx
│   │   ├── PrimerModal.tsx
│   │   └── HumanReviewModal.tsx
│   │
│   └── viewer/
│       └── GeneViewer.tsx        # Three.js 3D helix (always lazy-loaded)
│
├── lib/
│   ├── api.ts              # All backend API functions + SSE
│   ├── types.ts            # All TypeScript interfaces
│   └── utils.ts            # cn(), formatScore(), getScoreColor(), getGCColor()
│
└── public/
    ├── icons/
    │   ├── icon-192.png           # PWA icon (dark bg + cyan DNA helix)
    │   ├── icon-512.png           # PWA icon large
    │   └── apple-touch-icon.png   # 180x180 for iOS home screen
    └── sw.js                      # Generated by next-pwa (do not edit)
```

---

## 12. Tailwind Configuration

Complete `tailwind.config.js`:

```javascript
/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ['./src/**/*.{ts,tsx,js,jsx}'],
  theme: {
    extend: {
      colors: {
        'bg-deep':      '#060B18',
        'bg-surface':   '#0D1526',
        'bg-elevated':  '#162035',
        'bg-overlay':   '#1A2745',
        'border-dim':   '#1E3058',
        'border-light': '#2A4070',
        'dna-cyan': {
          DEFAULT: '#00D4FF',
          400: '#00D4FF',
          500: '#00BBDD',
          600: '#0099CC',
        },
        'dna-green': {
          DEFAULT: '#00FF94',
          400: '#00FF94',
          500: '#00DD82',
          600: '#00CC76',
        },
        'risk-low':     '#00FF94',
        'risk-medium':  '#FFB800',
        'risk-high':    '#FF3B5C',
        'risk-unknown': '#8B9CC7',
        'text-primary':   '#F0F4FF',
        'text-secondary': '#8B9CC7',
        'text-muted':     '#4A5880',
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['Fira Code', 'JetBrains Mono', 'Courier New', 'monospace'],
      },
      borderRadius: {
        sm: '6px',
        md: '12px',
        lg: '20px',
        xl: '28px',
      },
      boxShadow: {
        'glow-cyan':  '0 0 0 1px rgba(0,212,255,0.3), 0 0 24px rgba(0,212,255,0.12)',
        'glow-green': '0 0 0 1px rgba(0,255,148,0.3), 0 0 24px rgba(0,255,148,0.10)',
        'glow-red':   '0 0 0 1px rgba(255,59,92,0.3), 0 0 20px rgba(255,59,92,0.12)',
        'card':       '0 4px 24px rgba(0,0,0,0.4), 0 1px 4px rgba(0,0,0,0.3)',
      },
      animation: {
        'fade-slide-up': 'fadeSlideUp 0.4s ease-out both',
        'shimmer':       'shimmer 1.8s linear infinite',
        'pulse-glow':    'pulseGlow 2s ease-in-out infinite',
        'bounce-soft':   'bounceSoft 2s ease-in-out infinite',
        'spin-slow':     'spin 3s linear infinite',
      },
      keyframes: {
        fadeSlideUp: {
          '0%':   { opacity: '0', transform: 'translateY(20px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        shimmer: {
          '0%':   { backgroundPosition: '-200% 0' },
          '100%': { backgroundPosition: '200% 0' },
        },
        pulseGlow: {
          '0%, 100%': { boxShadow: '0 0 8px rgba(0,212,255,0.3)' },
          '50%':      { boxShadow: '0 0 28px rgba(0,212,255,0.7)' },
        },
        bounceSoft: {
          '0%, 100%': { transform: 'translateY(0)' },
          '50%':      { transform: 'translateY(8px)' },
        },
      },
      backgroundImage: {
        'gradient-primary': 'linear-gradient(135deg, #00D4FF 0%, #0099CC 100%)',
        'gradient-hero':    'linear-gradient(135deg, #00D4FF 0%, #00FF94 100%)',
        'shimmer-loading':  'linear-gradient(90deg, transparent 25%, rgba(0,212,255,0.08) 50%, transparent 75%)',
      },
    },
  },
  plugins: [],
};
```

---

## 13. Performance Requirements

Target: **Lighthouse ≥ 90** on all 4 categories (Performance, Accessibility, Best Practices, SEO).

| Metric | Target | How to Achieve |
|--------|--------|----------------|
| LCP (Largest Contentful Paint) | < 2.5s | Preload fonts, no render-blocking resources, `next/font` |
| INP (Interaction to Next Paint) | < 200ms | `useDeferredValue` for analytics, no sync heavy work on main thread |
| CLS (Cumulative Layout Shift) | < 0.1 | Explicit width/height on all images, reserve space for async content |
| First JS bundle | < 150KB gzip | Dynamic imports, lazy 3D viewer, no fat libraries in main chunk |
| TTFB | < 200ms | Static export via `output: 'export'`, no server-side rendering |

### Key Rules

1. **Fonts**: Use `@fontsource/inter` and `@fontsource/fira-code` (self-hosted) with `font-display: swap`
2. **Images**: Always explicit `width` and `height`. `loading="lazy"` for below-fold images. WebP format.
3. **3D Viewer**: Always wrapped in `next/dynamic(..., { ssr: false })` — never in the initial bundle
4. **Long lists**: GuideTable has `max-height + overflow-y: auto` for smooth scrolling on 100+ rows
5. **Icon imports**: Only import individual icons from `lucide-react` (tree-shakeable, not the barrel)
6. **CSS animations**: Use `transform` and `opacity` only — these are GPU-composited and don't cause layout reflow
7. **`prefers-reduced-motion`**: All animation classes wrapped in media query override

---

## 14. Accessibility Requirements

| Requirement | Implementation |
|-------------|----------------|
| Keyboard navigation | All elements reachable with Tab, Enter, Space, Arrow keys |
| Focus ring | `outline: 2px solid #00D4FF; outline-offset: 2px;` on `:focus-visible` |
| Color contrast | Body text ≥ 4.5:1, large text ≥ 3:1 against #060B18 |
| ARIA labels | All icon-only buttons have `aria-label`. Modals have `aria-labelledby`. |
| Live regions | Results announced via `aria-live="polite"` region |
| Semantic HTML | `<main>`, `<nav>`, `<section>`, `<article>`, `<header>`, `<footer>`, `<table>` |
| Reduced motion | All animations disabled via `@media (prefers-reduced-motion: reduce)` |
| Form labels | Every `<input>` has visible `<label>` linked via `htmlFor` |
| Error messages | Validation errors are `role="alert"` for screen reader announcement |

```css
/* globals.css — apply globally */
*:focus-visible {
  outline: 2px solid #00D4FF;
  outline-offset: 2px;
  border-radius: 4px;
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    transition-duration: 0.01ms !important;
  }
}
```

---

## 15. Interaction & Animation Details

Every interaction must feel instant, smooth, and satisfying.

### 15.1 Scrolling

```css
html {
  scroll-behavior: smooth;
  scroll-padding-top: 72px; /* accounts for sticky navbar */
}
* {
  -webkit-overflow-scrolling: touch; /* momentum scrolling on iOS */
}

/* Custom scrollbar for side panels */
.panel-scroll::-webkit-scrollbar { width: 6px; }
.panel-scroll::-webkit-scrollbar-track { background: transparent; }
.panel-scroll::-webkit-scrollbar-thumb { background: #1E3058; border-radius: 3px; }
.panel-scroll::-webkit-scrollbar-thumb:hover { background: #2A4070; }
```

### 15.2 Button Interactions (CSS)

```css
.btn-primary {
  background: linear-gradient(135deg, #00D4FF 0%, #0099CC 100%);
  color: #060B18;
  font-weight: 700;
  transition: transform 150ms ease, filter 150ms ease, box-shadow 150ms ease;
}
.btn-primary:hover:not(:disabled) {
  transform: scale(1.03);
  filter: brightness(1.12);
  box-shadow: 0 0 28px rgba(0,212,255,0.4);
}
.btn-primary:active:not(:disabled) { transform: scale(0.97); filter: brightness(0.95); }
.btn-primary:disabled { opacity: 0.4; cursor: not-allowed; transform: none; }

.btn-ghost {
  background: transparent;
  border: 1px solid #00D4FF;
  color: #00D4FF;
  transition: background 150ms, box-shadow 150ms;
}
.btn-ghost:hover { background: rgba(0,212,255,0.08); box-shadow: 0 0 16px rgba(0,212,255,0.2); }
```

### 15.3 Card Hover (CSS)

```css
.glass-card {
  background: rgba(13, 21, 38, 0.85);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border: 1px solid rgba(30, 48, 88, 0.8);
  transition: transform 200ms ease, box-shadow 200ms ease, border-color 200ms ease;
}
.glass-card[data-hover="true"]:hover {
  transform: translateY(-4px);
  box-shadow: 0 0 32px rgba(0,212,255,0.12), 0 12px 40px rgba(0,0,0,0.5);
  border-color: rgba(0, 212, 255, 0.25);
}
```

### 15.4 Table Row Interactions

```css
.guide-row { transition: background 100ms ease; cursor: pointer; }
.guide-row:hover { background: rgba(22, 32, 53, 0.9); }
.guide-row.selected {
  background: rgba(0, 212, 255, 0.06);
  border-left: 2px solid #00D4FF;
}
.guide-row.expanded { background: rgba(0, 212, 255, 0.04); }
```

### 15.5 Score Color Logic

```typescript
// src/lib/utils.ts
export function getScoreColor(score: number): string {
  if (score >= 80) return '#00FF94'; // green — excellent
  if (score >= 50) return '#FFB800'; // amber — acceptable
  return '#FF3B5C';                   // red — poor
}

export function getGCColor(gcPercent: number): string {
  if (gcPercent >= 40 && gcPercent <= 60) return '#00FF94'; // optimal
  if (gcPercent >= 30 && gcPercent <= 70) return '#FFB800'; // borderline
  return '#FF3B5C';                                          // problematic
}
```

### 15.6 Loading Skeleton

```css
.skeleton {
  background: linear-gradient(90deg, #0D1526 25%, #162035 50%, #0D1526 75%);
  background-size: 400% 100%;
  animation: shimmer 1.8s linear infinite;
  border-radius: 6px;
}
```

### 15.7 IntersectionObserver Entrance Hook

```typescript
// src/lib/utils.ts
export function useInView(threshold = 0.1) {
  const ref = useRef<HTMLElement>(null);
  const [inView, setInView] = useState(false);
  useEffect(() => {
    const observer = new IntersectionObserver(
      ([entry]) => { if (entry.isIntersecting) { setInView(true); observer.disconnect(); } },
      { threshold }
    );
    if (ref.current) observer.observe(ref.current);
    return () => observer.disconnect();
  }, [threshold]);
  return { ref, inView };
}
// Usage: <section ref={ref} className={inView ? 'animate-fade-slide-up' : 'opacity-0'}>
```

### 15.8 Toast Notifications (react-hot-toast)

```typescript
// Styled consistently with design system
const toastStyle = { background: '#0D1526', color: '#F0F4FF', border: '1px solid #1E3058' };

toast.success('Guide RNAs designed!', {
  style: { ...toastStyle, borderColor: '#00FF94' },
  iconTheme: { primary: '#00FF94', secondary: '#060B18' },
});
toast.error('Backend offline.', {
  style: { ...toastStyle, borderColor: '#FF3B5C' },
});
toast.loading('Running pipeline...', { style: toastStyle });
```

---

## 16. PWA Install Flow

```typescript
// src/components/ui/InstallPWABanner.tsx

type BeforeInstallPromptEvent = Event & { prompt(): Promise<void>; userChoice: Promise<{outcome: string}> }
let deferredPrompt: BeforeInstallPromptEvent | null = null;

// In useEffect:
window.addEventListener('beforeinstallprompt', (e) => {
  e.preventDefault();
  deferredPrompt = e as BeforeInstallPromptEvent;
  // Show banner if not dismissed within last 7 days
  const dismissed = localStorage.getItem('pwa-dismissed');
  const sevenDays = 7 * 24 * 60 * 60 * 1000;
  if (!dismissed || Date.now() - Number(dismissed) > sevenDays) {
    setShowBanner(true);
  }
});

const handleInstall = async () => {
  if (!deferredPrompt) return;
  await deferredPrompt.prompt();
  const { outcome } = await deferredPrompt.userChoice;
  if (outcome === 'accepted') toast.success('App installed! Launch from your home screen.');
  deferredPrompt = null;
  setShowBanner(false);
};

const handleDismiss = () => {
  localStorage.setItem('pwa-dismissed', String(Date.now()));
  setShowBanner(false);
};
```

**Banner UI**: Slim 48px bar appearing below the navbar with slide-down animation:
```
[🧬 Install CRISPRDesign for offline access]          [Install]  [×]
```
Background: `#0D1526` with cyan bottom border. Dismiss icon is small and unobtrusive.

---

## 17. Mobile-Specific Behaviour

### Bottom Navigation Bar

Shown only on `< 768px` (`md:hidden`). Fixed bottom, height 64px + safe area:

```tsx
// Padding for iPhone notch/home indicator
style={{ paddingBottom: 'env(safe-area-inset-bottom)' }}
```

4 tabs: Home 🏠, Designer 🧬, Docs 📖, About ℹ️

- Background: `rgba(6, 11, 24, 0.95)` with `backdrop-filter: blur(16px)`
- Active tab: cyan icon + label, no underline, no border indicator
- Uses `usePathname()` from Next.js for active state detection

### Mobile Workspace Tabs

```
[Input]  [Results]
```
At top of `/app` page (mobile only). Implemented with `@radix-ui/react-tabs`.
- Auto-switches to "Results" tab when analysis completes
- "Input" tab: SequenceInput + Parameters + Analyze button
- "Results" tab: Summary bar + Table + View + Repair card

### Mobile Table

```css
.table-wrapper { overflow-x: auto; -webkit-overflow-scrolling: touch; }
.col-id { position: sticky; left: 0; z-index: 10; background: #0D1526; }
```

Columns visible on mobile: ID (sticky), Sequence, MIT, Risk. Rest hidden via `hidden md:table-cell`.

### Touch-Specific Rules

- No `:hover` CSS on touch — they get stuck. Use `:active` for touch feedback.
- Minimum touch target: 44×44px for all tappable elements
- Sequence textarea: `font-size: 16px` minimum (iOS auto-zoom triggers below this)
- Pinch-to-zoom: **keep enabled** (never add `user-scalable=no` — accessibility issue)
- Drag-and-drop area: **hidden on mobile** (use file picker button instead)

---

## 18. Build & Dev Commands

```bash
# Install all dependencies
npm install

# Development server (Next.js)
npm run dev
# Opens http://localhost:3000
# PWA service worker is DISABLED in development (only active in production)

# Production build
npm run build
# Generates static export in /out directory

# Preview production build locally
npx serve out

# Desktop app (Tauri)
npm run tauri dev     # Opens desktop window (requires Rust + cargo installed)
npm run tauri build   # Generates platform installer in src-tauri/target/release/bundle/

# Type check only (no build)
npx tsc --noEmit

# Lint
npm run lint
```

> **Backend setup**: FastAPI must be running on port 8000 for the frontend to function.
> ```bash
> cd backend
> pip install -r requirements.txt
> uvicorn main:app --host 127.0.0.1 --port 8000 --reload
> ```

---

## 19. New Packages to Install

```bash
npm install \
  next-pwa \
  @fontsource/inter \
  @fontsource/fira-code \
  react-hot-toast \
  react-markdown \
  rehype-highlight \
  remark-gfm \
  @radix-ui/react-dialog \
  @radix-ui/react-tabs \
  @radix-ui/react-progress \
  @radix-ui/react-tooltip \
  @radix-ui/react-select \
  @radix-ui/react-radio-group
```

**Existing packages that stay** (do not remove):
`framer-motion`, `lucide-react`, `three`, `@types/three`, `tailwindcss`, `next`, `react`, `react-dom`, `@radix-ui/react-accordion`, `clsx`, `tailwind-merge`, `class-variance-authority`, `@tauri-apps/api`, `@tauri-apps/plugin-shell`

> **Note**: `framer-motion` is available and can be used for complex animations where CSS alone is insufficient (e.g., AnimatePresence for modal enter/exit, staggered card entrance). For simple hover/transition effects, prefer CSS `transition` to keep bundle small.

---

## 20. Implementation Priority Order

Build in this exact order. Each week delivers a working, testable milestone.

### Week 1 — Foundation (Days 1–7)
1. `tailwind.config.js` — full color palette, animations, fonts, shadows
2. `src/app/globals.css` — CSS variables, scroll config, focus ring, scrollbar, reduced-motion
3. Install `@fontsource/inter` + `@fontsource/fira-code` in `layout.tsx`
4. PWA meta tags in `layout.tsx` + `manifest.json`
5. `Navbar.tsx` + `Footer.tsx` + `MobileNav.tsx`
6. Atomic UI: `Button.tsx`, `GlassCard.tsx`, `StatusChip.tsx`, `RiskChip.tsx`, `ScoreBar.tsx`
7. `src/lib/utils.ts` — `cn()`, `getScoreColor()`, `getGCColor()`, `useInView()`

**✅ Deliverable**: Empty pages with correct nav, design tokens applied, on-brand look.

### Week 2 — Landing Page (Days 8–14)
1. `HeroSection.tsx` — canvas particle helix, gradient headline, CTAs, backend status
2. `FeatureCards.tsx` — 6 glassmorphism cards, staggered entrance, hover effects
3. `HowItWorks.tsx` — 5-step timeline (horizontal desktop, vertical mobile)
4. `StatCounter.tsx` + `AccuracyBanner.tsx` — IntersectionObserver count-up
5. `TechStack.tsx` — tech pill row
6. Wire `checkBackendHealth()` every 30s

**✅ Deliverable**: Full landing page, responsive, animated. Run Lighthouse check.

### Week 3 — Input Panel & API Layer (Days 15–21)
1. `src/lib/types.ts` — all TypeScript interfaces
2. `src/lib/api.ts` — all 8 functions, error handling, SSE, AbortController timeout
3. `SequenceInput.tsx` — textarea, live GC%, base composition bar (using `deferredSequence`)
4. `FileDropZone.tsx` — drag-and-drop + file picker + `/api/parse-file` integration
5. `ParameterPanel.tsx` — all form fields, labels, tooltips
6. Wire Analyze button → `analyzeGeneSequence()` in standalone mode

**✅ Deliverable**: Can paste sequence, set params, hit Analyze, see raw result in console.

### Week 4 — Results Panel (Days 22–28)
1. `GuideTable.tsx` — sorting, risk filter, expandable rows, column styling
2. `SequenceMap.tsx` — SVG ruler with color-coded gRNA blocks, hover sync
3. `RepairOutcomeCard.tsx` — animated NHEJ/HDR/MMEJ bars
4. `LiteratureAccordion.tsx` — collapsible Radix accordion
5. Summary bar with stat pills, status chip, Export CSV button
6. Wire Export CSV → `GET /api/export/{task_id}`

**✅ Deliverable**: Full results UI working with real backend. Analyze BRCA1 → see all candidates.

### Week 5 — Advanced Features (Days 29–35)
1. `ProgressStepper.tsx` — SSE event-driven stepper
2. Wire Full Pipeline mode: `/api/pipeline/start` + `streamPipelineSSE()`
3. `GeneViewer.tsx` — Three.js double helix with gRNA ring markers (lazy-loaded)
4. `PrimerModal.tsx` — Radix Dialog, primer sequences, copy buttons, download
5. `HumanReviewModal.tsx` — blocking modal, approve flow, human-review API
6. `BackendStatusDot.tsx` with tooltip
7. `InstallPWABanner.tsx`

**✅ Deliverable**: Both modes work end-to-end. 3D viewer renders. Modals accessible.

### Week 6 — PWA & Secondary Pages (Days 36–42)
1. Design and generate PWA icons: 192×192, 512×512, 180×180 (cyan DNA helix on #060B18)
2. Configure `next-pwa` in `next.config.mjs`
3. Test PWA install on Chrome desktop + Safari iOS
4. Test offline behavior (UI shell loads, API shows friendly offline message)
5. `/docs` page — sidebar + `react-markdown` renderer for 6 MD files
6. `/about` page — description, accuracy stats, links, disclaimer

**✅ Deliverable**: App installs as PWA on phone and laptop. Docs + About pages live.

### Week 7 — Polish & Launch (Days 43–49)
1. Full keyboard navigation audit (tab through every element)
2. ARIA labels audit — every icon button, modal, form
3. Lighthouse audit — fix any issues below 90
4. Cross-browser testing: Chrome, Firefox, Safari, Edge
5. Mobile testing: iOS Safari, Android Chrome (physical devices if possible)
6. `prefers-reduced-motion` test pass
7. Error boundary for GeneViewer + API failures (graceful fallback)
8. Loading skeleton states for all async content (table, repair card, literature)
9. Final animation timing pass — all transitions smooth and consistent

**✅ Deliverable**: Production-ready PWA. Lighthouse ≥ 90. Works on iOS/Android/Desktop.

---

## Summary

This document defines every aspect of the CRISPR Guide RNA Designer PWA rebuild.

| Dimension | Decision |
|-----------|---------|
| **Theme** | Biotech Dark — deep navy, bioluminescent cyan (#00D4FF) primary, DNA green (#00FF94) for sequences |
| **Framework** | Next.js 14 App Router + TypeScript + Tailwind CSS v3 |
| **State** | React built-in only (no Redux/Zustand) |
| **PWA** | next-pwa, manifest.json, service worker, installable on all platforms |
| **Responsive** | Mobile-first, 4 breakpoints, bottom nav on mobile, sticky nav on desktop |
| **API** | 8 typed functions in api.ts, SSE streaming, CSV export |
| **Performance** | <150KB initial JS, lazy 3D viewer, deferred analytics, Lighthouse ≥ 90 |
| **Accessibility** | Keyboard nav, ARIA, 4.5:1 contrast, reduced motion, semantic HTML |
| **Build** | `npm run build` → static export; `npm run tauri build` → desktop installer |

Follow the **Week-by-Week priority order** above to build incrementally, with a working deliverable at the end of each week.
