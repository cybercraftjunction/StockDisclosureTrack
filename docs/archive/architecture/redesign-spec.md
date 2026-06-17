# Congressional Exposure Inference Engine — Redesign Specification

## Executive Vision

DisclosureTrack becomes a professional-grade congressional intelligence platform where every inferred position traces back to verifiable evidence. The interface shifts from displaying raw disclosure data to surfacing actionable exposure intelligence — who is exposed to what, how confident are we, and why. The design language evokes Bloomberg-grade authority with the transparency mission of a public accountability tool. Every screen reinforces the core loop: Disclosure → Evidence → Inference → Confidence.

---

## Final Information Architecture

```
Navigation Tree
├── / (Homepage — Intelligence Dashboard)
├── /exposure-explorer (NEW — Stock → Politicians)
├── /people (Individuals — Discovery Engine)
│   └── /people/[slug] (Profile — Inference Detail)
│       └── /people/[slug]/positions/[ticker] (Position — Evidence Chain)
├── /analytics (Analytics — Intelligence Dashboard)
├── /methodology (NEW — How Inference Works)
└── /about (FUTURE — Data Sources, Team, API Docs)
```

### Primary Navigation (4 items)

| Label | Route | Icon | Purpose |
|-------|-------|------|---------|
| Dashboard | `/` | Grid | Intelligence overview — what changed, what matters |
| Exposure | `/exposure-explorer` | Network | Stock-first lookup — "Who holds NVDA?" |
| Individuals | `/people` | Users | Politician-first discovery — browse, filter, compare |
| Analytics | `/analytics` | BarChart3 | Aggregate intelligence — sector, lag, confidence distributions |

### Secondary Navigation (in-page)

- **Profile sub-nav**: Overview | Positions | Disclosures | Evidence (tabbed within `/people/[slug]`)
- **Methodology**: Linked from footer and from confidence tooltips across the app

### Removed

- `/trades` as a standalone page — trade data is embedded in profiles and exposure explorer; a full-page trade feed is not a primary user workflow for an inference engine

### Future Navigation

- `/about` — Data sources, methodology summary, API docs, team
- `/alerts` — Position change notifications (requires auth)
- `/watchlist` — User-saved politicians/tickers (requires auth)

---

## Part 2 — Homepage Redesign

### Wireframe: Full Specification

---

### Section 1: Hero / Mission Statement

**Purpose:** Answer "What is this?" for first-time visitors. Establishes product identity and trust.

**Position:** Top of page, full-width, immediately visible without scrolling.

**Contents:**
- Headline: "Congressional Exposure Inference Engine"
- Subheadline: "We analyze public financial disclosures to determine which stocks politicians are likely exposed to. Every position is backed by evidence. Every confidence score is transparent."
- CTA: "See How It Works →" links to `/methodology`
- Secondary CTA: "Explore Exposures →" links to `/exposure-explorer`

**Layout:** Centered text block, max-width 800px, generous vertical padding (py-16). No imagery — text-only for speed and clarity.

**Why this position:** A mission-driven product needs to declare its purpose before showing data. Users who don't understand what they're looking at will bounce.

**User question answered:** "What is this platform and why should I care?"

---

### Section 2: Key Intelligence Metrics (3 cards)

**Purpose:** Provide at-a-glance health metrics of the inference engine and data freshness.

**Position:** Below hero, full-width row of 3 cards.

**Metrics:**

| Card | Value | Explanation | Why it matters |
|------|-------|-------------|----------------|
| Active Exposures | Count of `inferred_positions` where status != `PRESUMED_EXITED` | How many stock exposures the engine is currently tracking | Shows the engine's reach |
| Avg Disclosure Lag | Mean `disclosure_lag_days` across recent trades | How quickly politicians disclose after trading | Core accountability metric |
| Data Confidence | % of positions with confidence >= 60 | How strong our evidence is across all inferences | Trust indicator |

**Layout:** 3-column grid (equal width). Each card: large number (animated counter), label, 1-sentence explanation, trend indicator (↑↓) comparing to 30-day prior.

**Why this position:** These metrics establish credibility and scope before the user dives into specifics.

**User question answered:** "How much data does this platform cover and how reliable is it?"

---

### Section 3: Position Changes (Last 7 Days)

**Purpose:** Surface the most actionable insight — what positions recently changed. This is the "news" of congressional trading.

**Position:** Below metrics, full-width.

**Contents:**
- Section header: "Position Changes" with subtitle "Inferred position shifts in the last 7 days"
- Table columns: Politician | Ticker | Sector | Change Type | Confidence | Evidence Count
- Change types: `New Position`, `Exited`, `Confidence ↑`, `Confidence ↓`, `New Evidence`
- Sorted by recency (most recent change first)
- Max 10 rows with "View All Changes →" link

**Layout:** Full-width data table with row highlighting for new positions (green tint) and exits (red tint).

**Why this position:** This is the most valuable intelligence on the platform. A user checking daily needs to see what's new immediately.

**User question answered:** "What changed recently that I should know about?"

---

### Section 4: High-Confidence Exposures

**Purpose:** Surface the strongest inferences — positions where the engine is most certain.

**Position:** Below Position Changes, left 2/3 width.

**Contents:**
- Section header: "High-Confidence Exposures" with subtitle "Positions with >80% confidence"
- Card grid (2 columns): Each card shows:
  - Politician name + party/state badge
  - Ticker (bold, monospace)
  - Confidence score (large, color-coded)
  - Status badge (VERY_LIKELY_ACTIVE)
  - Last evidence date
  - Sector tag
- Max 6 cards, sorted by confidence descending

**Layout:** 2-column card grid. Each card is clickable → navigates to position detail page.

**Why this position:** High-confidence exposures are the platform's "proof of value" — they demonstrate the engine works and give users trustworthy starting points.

**User question answered:** "What are the strongest inferences on the platform right now?"

---

### Section 5: Transparency Scoreboard

**Purpose:** Accountability — who discloses promptly and who doesn't. Reinforces the platform's public-interest mission.

**Position:** Below High-Confidence Exposures, left 2/3 width.

**Contents:**
- Section header: "Transparency Scoreboard"
- Two mini-tables side by side:
  - **Most Transparent** (top 5 by transparency_score, lowest lag)
  - **Least Transparent** (bottom 5 by transparency_score, highest lag)
- Each row: Rank | Name | Score | Avg Lag | Trade Count
- Names are clickable → profile page

**Layout:** 2-column grid (50/50 split). Compact rows.

**Why this position:** Transparency is a core product value. Placing it on the homepage reinforces the mission without requiring users to dig into analytics.

**User question answered:** "Which politicians are most and least transparent about their trades?"

---

### Section 6: Sector Intelligence

**Purpose:** Macro view of which sectors Congress is most exposed to.

**Position:** Right sidebar (1/3 width), stacked alongside High-Confidence Exposures and Transparency Scoreboard.

**Contents:**
- Section header: "Sector Intelligence"
- Horizontal bar chart showing inferred exposure count by sector (top 10)
- Below chart: "Most Traded This Week" — top 3 sectors with trade count delta (↑32% vs prior week)
- Clicking a bar → filters Exposure Explorer to that sector

**Layout:** Right sidebar, sticky on scroll.

**Why this position:** Provides macro context without dominating the page. Users interested in sector-level patterns can scan this while focusing on position-level intelligence.

**User question answered:** "Which sectors is Congress most active in right now?"

---

### Section 7: Recently Disclosed (Compact)

**Purpose:** Raw feed for power users who want the latest filings. Not the focus, but available.

**Position:** Bottom of page, full-width.

**Contents:**
- Section header: "Recently Disclosed" with trade count badge
- Compact table: Person | Ticker | Type | Amount | Executed | Disclosed | Lag | Filing
- Max 5 rows
- "View Full Trade Feed →" link → navigates to filtered trade view within Exposure Explorer

**Layout:** Full-width compact table. Dimmed slightly (opacity-80) to signal it's supplementary.

**Why this position:** Raw trades are the input to inference, not the output. They belong at the bottom, available but not dominant.

**User question answered:** "What are the latest raw disclosures?"

---

### Widgets REMOVED from Current Overview

| Widget | Why removed |
|--------|-------------|
| "Tracked Individuals: 134" | Not insightful as a standalone number; belongs in metrics context |
| "Top Sector: Technology" | Trivially obvious; replaced by Sector Intelligence chart |
| "Trending Individuals" | "Trending" is undefined; replaced by Position Changes |
| "Largest Disclosed Trades" | Interesting but not dashboard-worthy; accessible via Exposure Explorer |

---

## Part 3 — Individuals Page (Discovery Engine)

### Redesign Goal

Transform from an alphabetical phone book into a discovery engine that helps users find interesting politicians to investigate.

### Filters

| Filter | Type | Options | Default |
|--------|------|---------|---------|
| Chamber | Toggle | All / House / Senate | All |
| Party | Multi-select | Democrat / Republican / Independent | All |
| State | Dropdown | All 50 states + territories | All |
| Min Trades | Number input | 0–500 | 0 |
| Min Confidence | Slider | 0–100 | 0 |
| Sort By | Dropdown | Name / Transparency Score / Avg Lag / Trade Count / Avg Confidence | Transparency Score (desc) |

### Search

- Full-text search across name, state, party
- Debounced (300ms)
- Search bar prominent at top of page

### Default View

- Grid of politician cards (3 columns desktop, 2 tablet, 1 mobile)
- Sorted by transparency score descending (highest first)
- Each card shows:

```
+-------------------------------------------+
|  Nancy Pelosi                      [HOUSE]|
|  Representative - CA - Democrat           |
|                                           |
|  Transparency    Avg Lag    Positions     |
|     100           2d          8           |
|                                           |
|  Top Sectors: Technology, Financials      |
+-------------------------------------------+
```

- Card is clickable -> profile page

### Ranking Logic (what makes a politician interesting)

Interesting = any combination of:
1. High trade count (active trader)
2. High avg confidence (strong inferences)
3. Low transparency score / high lag (accountability target)
4. Recent activity (traded in last 30 days)
5. High-value trades (estimated value > $100K)

A composite "interest score" can be computed as:
```
interest = (trade_count * 0.3) + (avg_confidence * 0.3) + ((100 - transparency_score) * 0.2) + (recency_bonus * 0.2)
```

This is a backend computation; the API should return `interest_score` as a field.

### Additional Views

| View | Description |
|------|-------------|
| Grid (default) | Card layout as described above |
| Table | Compact rows with sortable columns: Name, Chamber, Party, Trade Count, Transparency, Avg Lag, Avg Confidence |

---

## Part 4 — Individual Profile Page

This is the most important page in the platform. It must tell a complete story about one politician's trading activity and inferred exposures.

### Page Layout

```
+-------------------------------------------------------------------+
|  Breadcrumb: Individuals > Nancy Pelosi                           |
+-------------------------------------------------------------------+
|                                                                   |
|  IDENTITY SECTION                                                 |
|                                                                   |
+-------------------------------------------------------------------+
|                                                                   |
|  EXPOSURE SUMMARY (3 KPI cards)                                   |
|                                                                   |
+-------------------------------------------------------------------+
|                                                                   |
|  TABS: Overview | Positions | Disclosures | Evidence              |
|                                                                   |
|  [Tab content below]                                              |
|                                                                   |
+-------------------------------------------------------------------+
```

### Section 1: Identity Section

**Contents:**
- Full name (large, bold)
- Title (Representative / Senator)
- Party badge (color-coded: blue Democrat, red Republican, purple Independent)
- State
- Organization (U.S. House of Representatives / U.S. Senate)
- Bio (if available)

**Layout:** Full-width header block. Name is the largest text on the page.

### Section 2: Exposure Summary (3 KPI Cards)

| Card | Value | Source |
|------|-------|--------|
| Active Exposures | Count of positions where status NOT IN (LIKELY_EXITED, PRESUMED_EXITED) | `inferred_positions` |
| Avg Confidence | Mean confidence_score across all positions | `inferred_positions` |
| Avg Disclosure Lag | avg_disclosure_lag_days | `individuals` table |

**Layout:** 3-column row, identical to homepage KPI cards.

### Section 3: Tabbed Content

#### Tab: Overview

Default tab. Shows:

1. **Sector Breakdown** — Donut chart of positions by sector (Recharts PieChart). Click a slice → filters positions below.
2. **Position Summary Table** — Compact table of all inferred positions:
   - Ticker | Company | Status | Confidence | Last Activity | Buy/Sell Count
   - Sorted by confidence descending
   - Row click → expands to show mini evidence timeline (inline, not navigation)
   - Status badges color-coded: VERY_LIKELY_ACTIVE (green), LIKELY_ACTIVE (blue), UNCERTAIN (amber), LIKELY_EXITED (orange), PRESUMED_EXITED (red)

#### Tab: Positions

Full position explorer. Shows:

1. **Position cards** (not table) — Each position gets a card:
   ```
   +-------------------------------------------------------------+
   |  NVDA - NVIDIA Corporation              VERY_LIKELY_ACTIVE  |
   |  Technology                                                  |
   |                                                             |
   |  Confidence: 85%  [========================____]            |
   |                                                             |
   |  First seen: 2024-01-15    Last activity: 2026-05-20       |
   |  Buys: 5    Sells: 1    Disclosures: 6                     |
   |                                                             |
   |  Evidence (3):                                               |
   |    - BUY_DISCLOSURE (+10) — 2026-05-20                     |
   |    - REPEATED_BUYING (+20) — 5 buys on different dates     |
   |    - RECENT_ACTIVITY (+15) — Trade within 90 days          |
   |                                                             |
   |  [View Full Evidence Chain]                                  |
   +-------------------------------------------------------------+
   ```
2. Card click → navigates to `/people/[slug]/positions/[ticker]` (full evidence chain)

#### Tab: Disclosures

Trade history table (current "Trade History" section, improved):

- Columns: Ticker | Type | Amount Range | Executed | Disclosed | Lag | Filing
- Sorted by disclosure_date descending
- Paginated (25 per page)
- Lag column shows color-coded bar (green/amber/red)

#### Tab: Evidence

**NEW section.** Shows the raw evidence that feeds the inference engine.

- Timeline view of all evidence items
- Each evidence item shows:
  - Type (BUY_DISCLOSURE, SELL_DISCLOSURE, RECENT_ACTIVITY, etc.)
  - Weight (positive/negative contribution to score)
  - Date
  - Source disclosure (linked to trade)
  - Confidence impact (how much this evidence moved the score)

- Visual: Vertical timeline with connected dots, color-coded by evidence type

---

## Part 5 — Evidence Explorer (Position Detail Page)

**Route:** `/people/[slug]/positions/[ticker]`

This is the core differentiator page. It must make the explainability chain obvious and intuitive.

### Page Layout

```
+-------------------------------------------------------------------+
|  Breadcrumb: Individuals > Nancy Pelosi > NVDA                    |
+-------------------------------------------------------------------+
|                                                                   |
|  POSITION HEADER                                                  |
|  NVDA - NVIDIA Corporation                                        |
|  Status: VERY_LIKELY_ACTIVE - Confidence: 85%                     |
|                                                                   |
+-------------------------------------------------------------------+
|                                                                   |
|  CONFIDENCE BREAKDOWN (visual scorecard)                          |
|                                                                   |
+-------------------------------------------------------------------+
|                                                                   |
|  EXPLAINABILITY CHAIN (Position → Evidence → Disclosure)          |
|                                                                   |
+-------------------------------------------------------------------+
|                                                                   |
|  EVIDENCE TIMELINE                                                |
|                                                                   |
+-------------------------------------------------------------------+
|                                                                   |
|  HUMAN EXPLANATION (why active / risk factors)                    |
|                                                                   |
+-------------------------------------------------------------------+
```

### Section 1: Position Header

- Ticker (large, monospace, bold)
- Company name
- Sector badge
- Status badge (color-coded, prominent)
- Confidence score (large number + progress bar)

### Section 2: Confidence Breakdown (Visual Scorecard)

A visual breakdown of how the confidence score was computed:

```
+--------------------------------------------------------------+
|  CONFIDENCE SCORE: 85 / 100                                  |
|                                                              |
|  Recency (40 pts max)        [========================____]  35/40  |
|  Buy Frequency (30 pts max)  [========================____]  25/30  |
|  Sell Activity (-30 max)     [========================____]  -5/0   |
|  Latest Signal (+/-20 pts)   [========================____]  +15/20 |
|  Persistence (15 pts max)    [========================____]  15/15  |
|                                                              |
|  Data Points:                                                |
|    Total trades: 8 - Buys: 6 - Sells: 2                     |
|    First seen: 2024-01-15 - Last: 2026-05-20                |
|    Days since last trade: 23                                 |
|                                                              |
|  Algorithm: v1.0                                             |
|  [Read Methodology]                                          |
+--------------------------------------------------------------+
```

**Layout:** Horizontal bar chart for each component. Color-coded: green for positive contributions, red for negative.

### Section 3: Explainability Chain

This is the most critical section. It shows the full trace from position back to raw filing.

**Layout:** Vertical flow diagram, top to bottom:

```
+--------------+
|  POSITION    |  NVDA — VERY_LIKELY_ACTIVE (85%)
+------+-------+
       |
       v
+--------------+
|  EVIDENCE    |  6 supporting disclosures
|  (summary)   |  3 BUY_DISCLOSURE · 1 SELL_DISCLOSURE · 1 RECENT_ACTIVITY · 1 REPEATED_BUYING
+------+-------+
       |
       v
+--------------+
|  DISCLOSURE  |  Individual trade records (expandable)
|  1           |  BUY · $250K-$500K · 2026-05-20 · Disclosed: 2026-06-08
+------+-------+
       |
       v
+--------------+
|  FILING      |  CapitolTrades PTR Filing
|              |  [View Original Filing]
+--------------+
```

Each node is expandable/collapsible:
- Click POSITION → shows summary
- Click EVIDENCE → shows evidence list
- Click DISCLOSURE → shows trade details
- Click FILING → shows filing metadata + external link

### Section 4: Evidence Timeline

Vertical timeline of all evidence items, sorted by date descending:

```
2026-06-08  ●  BUY_DISCLOSURE (+10)  — Trade: BUY $250K-$500K NVDA
2026-05-20  ●  RECENT_ACTIVITY (+15) — Trade within 90 days
2026-01-14  ●  REPEATED_BUYING (+20) — 5th buy on different date
2025-12-20  ●  BUY_DISCLOSURE (+10)  — Trade: BUY $250K-$500K NVDA
2025-06-20  ●  BUY_DISCLOSURE (+10)  — Trade: BUY $250K-$500K NVDA
2025-01-14  ●  BUY_DISCLOSURE (+10)  — Trade: BUY $250K-$500K NVDA
```

Each timeline node is clickable → expands to show full disclosure details.

### Section 5: Human Explanation

Two columns:

| Why This Position Is Active | Risk Factors |
|-----------------------------|--------------|
| "6 buy disclosures since 2024-01-15, with the most recent on 2026-05-20. Consistent buying pattern across 2+ years suggests sustained exposure." | "2 sell disclosures may indicate partial position reduction. Last sell was on 2025-10-22 for AAPL (different ticker). No recent sells on NVDA." |

This text is generated by the backend (`explanation.why_active` and `explanation.why_not`).

---

## Part 6 — Exposure Explorer (NEW Page)

**Route:** `/exposure-explorer`

### Purpose

Reverse the lookup direction: instead of Politician → Stocks, enable Stock → Politicians.

### User Story

"I want to search for NVDA and see which politicians are likely exposed to it, with confidence scores and evidence."

### Page Layout

```
+-------------------------------------------------------------------+
|  Exposure Explorer                                                |
|  Find which politicians are exposed to specific stocks            |
+-------------------------------------------------------------------+
|                                                                   |
|  SEARCH BAR                                                       |
|  [Enter ticker or company name...                      ] [Search] |
|                                                                   |
+-------------------------------------------------------------------+
|                                                                   |
|  RESULTS (if search performed)                                    |
|                                                                   |
|  NVDA - NVIDIA Corporation - Technology                           |
|                                                                   |
|  Exposed Politicians: 12                                          |
|  Avg Confidence: 72%                                              |
|  Most Active: Nancy Pelosi (95%)                                  |
|                                                                   |
|  +-------------------------------------------------------------+  |
|  |  POLITICIAN        CONFIDENCE   STATUS       LAST ACT       |  |
|  |  Nancy Pelosi       95%         VERY_LIKELY  2026-05-20     |  |
|  |  Adam Schiff        78%         LIKELY_ACTIVE 2026-04-15    |  |
|  |  Brad Knott         65%         UNCERTAIN    2026-03-10     |  |
|  |  ...                                                        |  |
|  +-------------------------------------------------------------+  |
|                                                                   |
|  SECTOR CONCENTRATION                                             |
|  [Horizontal bar chart showing which sectors these politicians    |
|   are also exposed to — cross-sector intelligence]                |
|                                                                   |
+-------------------------------------------------------------------+
```

### Components

1. **Search Bar** — Autocomplete for ticker or company name. Uses existing `/trades?search=` endpoint.
2. **Results Header** — Ticker, company, sector, total exposed count, average confidence, most exposed politician.
3. **Politician Table** — Sorted by confidence descending. Columns: Politician (clickable → profile), Confidence, Status, Last Activity, Buy/Sell Count, Evidence Count.
4. **Sector Concentration Chart** — Bar chart showing what other sectors these politicians trade in. Provides cross-sector intelligence.
5. **Recent Disclosures** — Last 5 disclosures for this ticker across all politicians.

### Backend Requirements

New endpoint needed: `GET /api/v1/exposure/{ticker}`

Response:
```json
{
  "ticker": "NVDA",
  "company_name": "NVIDIA Corporation",
  "sector": "Technology",
  "exposed_politicians": [
    {
      "slug": "nancy-pelosi",
      "full_name": "Nancy Pelosi",
      "confidence": 95,
      "status": "VERY_LIKELY_ACTIVE",
      "last_activity": "2026-05-20",
      "buy_count": 5,
      "sell_count": 1,
      "evidence_count": 6
    }
  ],
  "avg_confidence": 72,
  "total_exposed": 12,
  "sector_cross_exposure": [
    { "sector": "Financials", "count": 8 },
    { "sector": "Health Care", "count": 5 }
  ],
  "recent_disclosures": []
}
```

---

## Part 7 — Analytics Redesign

### Goal

Replace table-heavy, repetitive analytics with a true intelligence dashboard using meaningful visualizations.

### Page Layout

```
+-------------------------------------------------------------------+
|  Analytics                                                        |
|  Intelligence across all congressional disclosures                |
+-------------------------------------------------------------------+
|                                                                   |
|  TOP ROW: 4 KPI cards                                             |
|                                                                   |
+-------------------------------------------------------------------+
|                                                                   |
|  SECTION: Confidence Distribution        |  Disclosure Lag        |
|  [Histogram chart]                       |  [Distribution chart]  |
|                                           |                       |
+-------------------------------------------+-----------------------+
|                                           |                       |
|  SECTION: Sector Intelligence             |  Exposure Focus       |
|  [Horizontal bar chart]                   |  [Treemap or bar]     |
|                                           |                       |
+-------------------------------------------+-----------------------+
|                                           |                       |
|  SECTION: Transparency Leaderboard        |  Most Active Traders  |
|  [Ranked list with bars]                  |  [Ranked list]        |
|                                           |                       |
+-------------------------------------------+-----------------------+
```

### Component Specifications

#### KPI Cards (Top Row)

| Card | Value | Source |
|------|-------|--------|
| Total Inferred Exposures | Count of all `inferred_positions` | DB query |
| Avg Confidence | Mean confidence_score | DB query |
| Avg Disclosure Lag | Mean lag_days | DB query |
| Active Politicians | Count of individuals with >=1 active position | DB query |

#### Confidence Distribution (Histogram)

- **Type:** Bar chart (histogram)
- **X-axis:** Confidence buckets (0-10, 10-20, ..., 90-100)
- **Y-axis:** Count of positions
- **Insight:** Shows whether the engine produces mostly high-confidence or low-confidence inferences. A healthy distribution peaks at 70-90.

#### Disclosure Lag Distribution

- **Type:** Histogram with color-coded bars
- **X-axis:** Lag buckets (0-7d, 7-14d, 14-30d, 30-45d, 45-90d, 90d+)
- **Y-axis:** Count of trades
- **Color:** Green (<30d), Amber (30-45d), Red (>45d)
- **Insight:** Shows how promptly Congress discloses. The STOCK Act requires disclosure within 45 days.

#### Sector Intelligence

- **Type:** Horizontal bar chart
- **Data:** Top 12 sectors by total inferred exposure count
- **Each bar shows:** Sector name, total exposures, buy/sell ratio (stacked bar)
- **Insight:** Which sectors Congress is most exposed to, and whether the exposure is predominantly buying or selling.

#### Exposure Concentration

- **Type:** Treemap or horizontal bar chart
- **Data:** Top 20 tickers by number of exposed politicians
- **Insight:** Which stocks are most commonly held across Congress. High concentration = high congressional interest.

#### Transparency Leaderboard

- **Type:** Ranked list with inline bars
- **Data:** Top 10 most transparent (highest score, lowest lag)
- **Each row:** Rank, Name, Score (bar), Avg Lag, Trade Count
- **Clickable:** Name → profile page

#### Most Active Traders

- **Type:** Ranked list
- **Data:** Top 10 by trade count in last 90 days
- **Each row:** Rank, Name, Trade Count, Avg Confidence, Top Sector

---

## Part 8 — Methodology Page

**Route:** `/methodology`

### Purpose

Explain exactly how the inference engine works. Build trust through transparency.

### Page Layout

```
+-------------------------------------------------------------------+
|  Methodology                                                      |
|  How we infer congressional stock exposures                       |
+-------------------------------------------------------------------+
|                                                                   |
|  SECTION 1: Overview                                              |
|  Plain-language explanation of the approach                       |
|                                                                   |
+-------------------------------------------------------------------+
|                                                                   |
|  SECTION 2: The Inference Pipeline                                |
|  Visual flow diagram: Disclosure → Evidence → Inference → Score   |
|                                                                   |
+-------------------------------------------------------------------+
|                                                                   |
|  SECTION 3: Confidence Score Breakdown                            |
|  Detailed explanation of each scoring component                   |
|                                                                   |
+-------------------------------------------------------------------+
|                                                                   |
|  SECTION 4: Position Status Definitions                           |
|  Table of all 5 statuses with clear definitions                   |
|                                                                   |
+-------------------------------------------------------------------+
|                                                                   |
|  SECTION 5: Evidence Types                                        |
|  Table of all evidence types with weights and explanations        |
|                                                                   |
+-------------------------------------------------------------------+
|                                                                   |
|  SECTION 6: Data Sources                                          |
|  Where disclosures come from, freshness, limitations              |
|                                                                   |
+-------------------------------------------------------------------+
|                                                                   |
|  SECTION 7: Limitations & Disclaimers                             |
|  What the engine cannot do, edge cases, legal disclaimers         |
|                                                                   |
+-------------------------------------------------------------------+
```

### Content Specifications

#### Section 1: Overview

> "DisclosureTrack analyzes public financial disclosure filings from U.S. Congress members and corporate insiders. When a politician trades a stock, they are legally required to disclose it within 45 days. We collect these disclosures, build a history of trading activity for each politician-stock pair, and infer whether the politician is likely still exposed to that stock.
>
> Every inference is backed by evidence. Every confidence score is computed from a transparent formula. You can trace any position back to its source filing."

#### Section 2: Inference Pipeline

Visual flow diagram (CSS-only, no images):

```
+----------------+    +----------------+    +----------------+    +----------------+
|  DISCLOSURE    | -> |   EVIDENCE     | -> |  INFERENCE     | -> |  CONFIDENCE    |
|                |    |                |    |                |    |                |
|  Public        |    |  We extract    |    |  We combine    |    |  We compute    |
|  filings       |    |  signals       |    |  evidence      |    |  a 0-100       |
|  from Congress |    |  from each     |    |  into a        |    |  score with    |
|                |    |  filing        |    |  position      |    |  status        |
+----------------+    +----------------+    +----------------+    +----------------+
```

#### Section 3: Confidence Score Breakdown

Table:

| Component | Max Points | Logic | What It Measures |
|-----------|-----------|-------|------------------|
| Recency | 0-40 | <30d: 40, <90d: 30, <180d: 20, <365d: 10, else: 0 | How recent is the last trade? |
| Buy Frequency | 0-30 | >=5 buys: 30, >=3: 20, >=2: 15, >=1: 10 | How often does this politician buy? |
| Sell Activity | -30-0 | >=3 sells: -30, >=2: -20, >=1: -10 | Has the politician been selling? |
| Latest Signal | +/-20 | Last buy: +20, Last sell: -20 | What was the most recent action? |
| Persistence | 0-15 | Activity span >=2yr: 15, else: 0 | Is this a long-term pattern? |

**Total is clamped to [0, 100].**

#### Section 4: Position Status Definitions

| Status | Score Range | Meaning |
|--------|------------|---------|
| VERY_LIKELY_ACTIVE | >= 80 | Strong evidence of current exposure |
| LIKELY_ACTIVE | 60-79 | Moderate evidence of current exposure |
| UNCERTAIN | 40-59 | Some evidence, but uncertain |
| LIKELY_EXITED | < 40 + >=2 sells + >180d since last trade | Evidence suggests position was exited |
| PRESUMED_EXITED | < 40 (other cases) | Insufficient evidence to infer active exposure |

#### Section 5: Evidence Types

| Evidence Type | Weight | Trigger |
|---------------|--------|---------|
| BUY_DISCLOSURE | +10 | Each buy transaction disclosed |
| SELL_DISCLOSURE | -10 | Each sell or partial sale disclosed |
| EXCHANGE_DISCLOSURE | 0 | Each exchange transaction disclosed |
| RECENT_ACTIVITY | +15 | Any trade within the last 90 days |
| REPEATED_BUYING | +20 | 3+ buy transactions on different dates |
| LONG_TERM_ACTIVITY | +15 | Trading activity spans 2+ years |

#### Section 6: Data Sources

| Source | Status | Records | Freshness |
|--------|--------|---------|-----------|
| CapitolTrades API | Active | 10K+ | Real-time (day of filing) |
| SEC EDGAR Form 4 | Limited | 2 insiders | 1-day delay |
| House Stock Watcher | Defunct | 0 | N/A |
| Senate Stock Watcher | Defunct | 0 | N/A |

#### Section 7: Limitations

> - Disclosure data is self-reported by politicians and may contain errors
> - The 45-day disclosure window means trades are always delayed
> - Inferred positions are estimates, not confirmed holdings
> - The engine cannot detect trades that are never disclosed (illegal but possible)
> - Confidence scores reflect evidence strength, not investment certainty
> - This platform is for informational purposes only and does not constitute investment advice

---

## Part 9 — Design System

### Typography

| Element | Font | Size | Weight | Line Height | Letter Spacing |
|---------|------|------|--------|-------------|----------------|
| Page Title | Inter | 30px / 1.875rem | 700 | 1.2 | -0.025em |
| Section Header | Inter | 20px / 1.25rem | 600 | 1.3 | -0.015em |
| Card Title | Inter | 16px / 1rem | 600 | 1.4 | normal |
| Body | Inter | 14px / 0.875rem | 400 | 1.6 | normal |
| Caption | Inter | 12px / 0.75rem | 400 | 1.5 | normal |
| Label | Inter | 11px / 0.6875rem | 500 | 1.4 | 0.05em (uppercase) |
| Data (mono) | JetBrains Mono | 14px / 0.875rem | 500 | 1.4 | normal |
| Ticker | JetBrains Mono | 16px / 1rem | 700 | 1.2 | 0.025em |
| KPI Value | Inter | 36px / 2.25rem | 700 | 1.1 | -0.025em |

### Spacing Scale

| Token | Value | Usage |
|-------|-------|-------|
| space-1 | 4px | Inline gaps, icon margins |
| space-2 | 8px | Compact list gaps |
| space-3 | 12px | Card internal padding |
| space-4 | 16px | Standard padding |
| space-5 | 20px | Section gaps |
| space-6 | 24px | Card gaps in grid |
| space-8 | 32px | Section separation |
| space-10 | 40px | Major section breaks |
| space-12 | 48px | Page vertical rhythm |
| space-16 | 64px | Hero section padding |

### Color System

#### Primary

| Token | Hex | Usage |
|-------|-----|-------|
| `--dt-bg` | `#0a0e17` | Page background |
| `--dt-panel` | `#111827` | Card/panel background |
| `--dt-panel-hover` | `#1a2332` | Card hover state |
| `--dt-border` | `#1e293b` | Border color |
| `--dt-border-hover` | `#334155` | Border hover |

#### Text

| Token | Hex | Usage |
|-------|-----|-------|
| `--dt-text` | `#f1f5f9` | Primary text |
| `--dt-text-secondary` | `#94a3b8` | Secondary text |
| `--dt-text-muted` | `#64748b` | Muted/caption text |

#### Accent

| Token | Hex | Usage |
|-------|-----|-------|
| `--dt-accent` | `#3b82f6` | Links, interactive elements, primary accent |
| `--dt-accent-hover` | `#60a5fa` | Hover state |

#### Semantic

| Token | Hex | Usage |
|-------|-----|-------|
| `--dt-positive` | `#22c55e` | Buy, gains, active, good |
| `--dt-negative` | `#ef4444` | Sell, losses, exited, warning |
| `--dt-warning` | `#f59e0b` | Uncertain, moderate lag |
| `--dt-info` | `#06b6d4` | Informational, neutral |

#### Confidence Scale

| Range | Color | Label |
|-------|-------|-------|
| 80-100 | `#22c55e` (green) | High Confidence |
| 60-79 | `#3b82f6` (blue) | Moderate Confidence |
| 40-59 | `#f59e0b` (amber) | Low Confidence |
| 20-39 | `#f97316` (orange) | Very Low Confidence |
| 0-19 | `#ef4444` (red) | Minimal Confidence |

### Component Specifications

#### Cards

- **Background:** `--dt-panel`
- **Border:** 1px solid `--dt-border`
- **Border radius:** 12px
- **Padding:** 20px (space-5)
- **Hover:** Border color → `--dt-border-hover`, shadow → `--dt-shadow-panel-hover`
- **Transition:** 150ms ease

#### Data Tables

- **Header:** Uppercase, 11px, `--dt-text-muted`, border-bottom
- **Rows:** 14px, `--dt-text`, hover → `--dt-panel-hover`
- **Stripe:** Alternate rows at 0.03 opacity
- **Sticky header:** Yes, with backdrop blur
- **Overflow:** Horizontal scroll on mobile

#### Badges

- **Base:** 11px, uppercase, 500 weight, rounded-full, padding 4px 10px
- **Variants:**
  - Politician: `bg-blue-500/15 text-blue-400`
  - Insider: `bg-purple-500/15 text-purple-400`
  - BUY: `bg-green-500/15 text-green-400`
  - SELL: `bg-red-500/15 text-red-400`
  - VERY_LIKELY_ACTIVE: `bg-green-500/15 text-green-400`
  - LIKELY_ACTIVE: `bg-blue-500/15 text-blue-400`
  - UNCERTAIN: `bg-amber-500/15 text-amber-400`
  - LIKELY_EXITED: `bg-orange-500/15 text-orange-400`
  - PRESUMED_EXITED: `bg-red-500/15 text-red-400`

#### Confidence Visualization

| Score | Display |
|-------|---------|
| 0% | Empty bar, red label |
| 25% | 1/4 filled bar, orange label |
| 40% | 2/5 filled bar, amber label |
| 60% | 3/5 filled bar, blue label |
| 75% | 3/4 filled bar, blue label |
| 80%+ | Full bar, green label, "High Confidence" |
| 95%+ | Full bar, green label, pulsing glow, "Very High Confidence" |

**Bar design:** 6px height, rounded-full, fill color matches confidence scale colors above.

#### Tooltips

- **Trigger:** Hover or focus
- **Position:** Top (default), flips to bottom if near edge
- **Content:** 12px, `--dt-text`, max-width 280px
- **Background:** `--dt-panel` with 2px border
- **Arrow:** Yes, 6px triangle
- **Delay:** 300ms enter, 100ms leave

#### Lag Bar

- **Width:** Fills available space proportionally
- **Height:** 6px
- **Colors:**
  - 0-14 days: `#22c55e` (green)
  - 15-30 days: `#22c55e` (green, slightly dimmer)
  - 31-45 days: `#f59e0b` (amber)
  - 46-90 days: `#f97316` (orange)
  - 90+ days: `#ef4444` (red)
- **Label:** Day count displayed to the right of the bar

---

## Part 10 — Mobile Experience

### Breakpoints

| Name | Width | Layout |
|------|-------|--------|
| Mobile | < 640px | Single column, stacked |
| Tablet | 640-1024px | 2-column grids |
| Desktop | > 1024px | Full 3-column grids, sidebars |

### Navigation (Mobile)

- Hamburger menu (existing pattern, keep it)
- Full-screen overlay with links
- Search bar moves inside hamburger menu
- Theme toggle stays visible

### Homepage (Mobile)

- Hero section: Reduced padding, smaller text (24px headline)
- KPI cards: Stack vertically (1 column)
- Position Changes: Full-width table with horizontal scroll
- High-Confidence Exposures: Single column cards
- Sector Intelligence: Below main content (not sidebar)
- Transparency Scoreboard: Stack vertically (Most Transparent on top, Least below)
- Recently Disclosed: Full-width, horizontal scroll table

### Profile Page (Mobile)

- Identity section: Stack vertically
- KPI cards: Stack vertically
- Tabs: Horizontal scroll with pill-style selector
- Position cards: Full-width, single column
- Evidence timeline: Full-width, simplified (hide weights by default, show on tap)
- Sector breakdown chart: Full-width

### Evidence Explorer (Mobile)

- Confidence breakdown: Stack bars vertically
- Explainability chain: Vertical layout (already vertical, works well)
- Evidence timeline: Full-width, tap to expand

### Analytics (Mobile)

- KPI cards: 2-column grid (2x2)
- Charts: Full-width, reduced height
- Leaderboards: Full-width, simplified rows

### Exposure Explorer (Mobile)

- Search bar: Full-width
- Results table: Horizontal scroll
- Sector chart: Full-width

---

## Implementation Roadmap

### Phase 1: Foundation (Weeks 1-3)

**Goal:** Fix the most critical issues and establish the new navigation.

| Task | Effort | Impact |
|------|--------|--------|
| Add hero/mission statement to homepage | 1 day | High - first-time visitor clarity |
| Add tooltips to all metrics (confidence, lag, transparency, B/S) | 2 days | High - trust and understanding |
| Standardize all terminology across the app | 1 day | Medium - reduce confusion |
| Add chamber/party filters to Individuals page | 2 days | Medium - discovery |
| Make Individuals page sortable (by transparency, lag, trade count) | 1 day | Medium - discovery |
| Add footer trust section ("How we infer positions") | 0.5 day | Medium - trust |
| Fix Analytics data (investigate why all scores are 100, all lags 0d) | 2 days | High - credibility |
| Add new backend endpoint: `GET /api/v1/exposure/{ticker}` | 2 days | High - enables Exposure Explorer |

### Phase 2: Structural Redesign (Weeks 4-7)

**Goal:** Build the new pages and core differentiator UI.

| Task | Effort | Impact |
|------|--------|--------|
| Build Exposure Explorer page (frontend + backend) | 5 days | High - new capability |
| Build Methodology page | 3 days | High - trust and explainability |
| Redesign homepage with new section ordering | 3 days | High - product story |
| Build Evidence Explorer (position detail page redesign) | 5 days | Critical - core differentiator |
| Add Interest Score to Individuals API | 1 day | Medium - better discovery |
| Redesign Analytics page with new visualizations | 4 days | High - intelligence |
| Add confidence distribution histogram | 1 day | Medium - new insight |
| Add lag distribution chart | 1 day | Medium - new insight |

### Phase 3: Polish & Mobile (Weeks 8-10)

**Goal:** Professional-grade polish and mobile optimization.

| Task | Effort | Impact |
|------|--------|--------|
| Mobile-responsive redesign for all pages | 5 days | High - accessibility |
| Add position change tracking (what shifted in last 7 days) | 3 days | High - actionable intel |
| Add compare mode (2+ politicians side by side) | 3 days | Medium - power users |
| Design system documentation | 2 days | Medium - consistency |
| Loading state improvements | 1 day | Low - polish |
| Animation refinement (page transitions, scroll reveals) | 2 days | Low - polish |
| Accessibility audit (WCAG 2.1 AA) | 2 days | Medium - compliance |

---

## Backend API Changes Required

### New Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/api/v1/exposure/{ticker}` | Stock → Politicians exposure data |
| `GET` | `/api/v1/positions/changes` | Recent position changes (last N days) |
| `GET` | `/api/v1/positions/high-confidence` | Top positions with confidence > 80 |
| `GET` | `/api/v1/analytics/confidence-distribution` | Histogram data for confidence scores |
| `GET` | `/api/v1/analytics/lag-distribution` | Histogram data for lag buckets |

### Modified Endpoints

| Endpoint | Change |
|----------|--------|
| `GET /individuals` | Add `interest_score` field, add `avg_confidence` field |
| `GET /overview` | Replace `trending_individuals` with `position_changes` |
| `GET /politicians/{slug}/positions` | Add `sector` and `company_name` to list response |

---

## Design System Implementation Notes

### Existing Assets to Keep

- Dark theme with CSS custom properties (well-structured)
- Tailwind config with custom tokens (extend, don't replace)
- Framer Motion animations (keep page transitions, stagger effects)
- JetBrains Mono for data/tickers (distinctive, professional)
- Inter for body text (clean, readable)
- LagBar component (works well, extend color thresholds)
- Badge component (good variants, add status badges)
- KpiStat component (works well, reuse everywhere)

### New Components Needed

| Component | Purpose |
|-----------|---------|
| `ConfidenceBar` | Horizontal bar showing confidence score with color coding |
| `ConfidenceBreakdown` | Visual scorecard showing 5 scoring components |
| `EvidenceTimeline` | Vertical timeline of evidence items |
| `ExplainabilityChain` | Flow diagram: Position → Evidence → Disclosure → Filing |
| `PositionCard` | Rich card for inferred position with status, confidence, evidence preview |
| `PoliticianCard` | Card for Individuals grid with key metrics |
| `SectorBarChart` | Horizontal bar chart for sector exposure |
| `FilterBar` | Reusable filter bar with dropdowns, toggles, search |
| `TabGroup` | Styled tab navigation for profile pages |
| `DataTable` | Enhanced table with sorting, sticky headers, row expansion |

### Files to Create

```
frontend/src/
├── app/
│   ├── exposure-explorer/
│   │   └── page.tsx
│   ├── methodology/
│   │   └── page.tsx
│   └── people/[slug]/
│       └── positions/[ticker]/
│           └── page.tsx (exists, needs redesign)
├── components/
│   ├── confidence/
│   │   ├── confidence-bar.tsx
│   │   └── confidence-breakdown.tsx
│   ├── evidence/
│   │   ├── evidence-timeline.tsx
│   │   └── explainability-chain.tsx
│   ├── exposure/
│   │   ├── exposure-search.tsx
│   │   └── exposure-results.tsx
│   ├── positions/
│   │   ├── position-card.tsx
│   │   └── position-summary-table.tsx
│   ├── people/
│   │   ├── politician-card.tsx
│   │   └── people-filters.tsx
│   ├── analytics/
│   │   ├── confidence-distribution.tsx
│   │   ├── lag-distribution.tsx
│   │   ├── sector-intelligence.tsx
│   │   └── transparency-leaderboard.tsx
│   ├── methodology/
│   │   ├── inference-pipeline.tsx
│   │   ├── scoring-breakdown.tsx
│   │   └── status-definitions.tsx
│   └── ui/
│       ├── data-table.tsx
│       ├── filter-bar.tsx
│       ├── tab-group.tsx
│       └── tooltip.tsx
```

### Files to Modify

```
frontend/src/
├── app/
│   ├── page.tsx (homepage redesign)
│   ├── analytics/page.tsx (analytics redesign)
│   ├── people/page.tsx (discovery engine)
│   └── people/[slug]/page.tsx (profile redesign)
├── components/
│   ├── layout/navbar.tsx (update nav items)
│   └── ui/ (extend existing components)
└── lib/
    └── api.ts (add new API functions)
```
