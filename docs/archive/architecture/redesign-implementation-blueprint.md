# Congressional Exposure Inference Engine — Redesign Implementation Blueprint

## Executive Summary

This blueprint converts the approved product architecture into a detailed engineering implementation plan. It covers 14 parts: MVP scope, page specifications, backend/database/frontend blueprints, legacy removal, and a 3-phase engineering roadmap.

**Navigation (frozen):** Overview | Exposures | Individuals | Disclosures | Analytics | Methodology

**Core pipeline:** Disclosures → Evidence → Inference → Confidence

**Core differentiator:** Position → Evidence → Disclosure → Official Filing

**MVP timeline:** ~3 weeks (1 frontend dev + 4 days backend)

**Total roadmap:** ~10 weeks across 3 phases

---

# Part 1 — MVP Scope

## Page: Overview (`/`)

**Purpose:** Intelligence dashboard — what changed, what matters, what's strongest.

**Target User:** Daily returnee checking for new intelligence.

**Core User Questions:**
- What positions are strongest right now?
- Which politicians are most/least transparent?
- What sectors is Congress most active in?
- What trades were just disclosed?

**Required Widgets:**
1. Hero Mission Statement (static)
2. High-Confidence Exposures (top 6 positions with confidence >= 80)
3. Transparency Scoreboard (top 5 most / bottom 5 least transparent)
4. Sector Intelligence (horizontal bar chart, top 10 sectors)
5. Recently Disclosed (compact table, 5 rows)

**Required Data Sources:**
- `inferred_positions` (confidence_score, status, ticker, politician_id)
- `individuals` (transparency_score, avg_disclosure_lag_days)
- `trades` (recent disclosures)
- `sectors` + `assets` (sector aggregation)

**Dependencies:** Fix transparency score pipeline (call `refresh_individual_metrics` after sync).

---

## Page: Exposures (`/exposures`)

**Purpose:** Stock-first lookup — "Who holds NVDA?"

**Target User:** Researcher investigating a specific stock's congressional exposure.

**Core User Questions:**
- Which politicians are exposed to this stock?
- How confident are we in each exposure?
- What's the evidence behind each position?

**Required Widgets:**
1. Search Bar (ticker or company name autocomplete)
2. Results Header (ticker, company, sector, count, avg confidence)
3. Exposure Table (politician, confidence, status, last activity, buy/sell count)
4. Sector Cross-Exposure chart

**Required Data Sources:**
- `inferred_positions` (filtered by ticker)
- `individuals` (name, party, state)
- `assets` + `sectors` (company/sector info)

**Dependencies:** New backend endpoint `GET /api/v1/exposure/{ticker}`.

---

## Page: Individuals (`/people`)

**Purpose:** Discovery engine — find interesting politicians to investigate.

**Target User:** User browsing for politicians worth investigating.

**Core User Questions:**
- Who trades the most?
- Who is least transparent?
- Which politicians have the strongest inferred exposures?

**Required Widgets:**
1. Search Bar (name, state, party)
2. Filter Bar (Chamber, Party, State, Sort By)
3. Politician Card Grid (3 columns desktop, 2 tablet, 1 mobile)
4. Table View Toggle

**Required Data Sources:**
- `individuals` (with trade_count, transparency_score, avg_disclosure_lag_days)
- `inferred_positions` (for avg_confidence computation)

**Dependencies:** Add `avg_confidence` and `trade_count` to individuals API response.

---

## Page: Individual Profile (`/people/[slug]`)

**Purpose:** Deep-dive into one politician's trading activity and inferred exposures.

**Target User:** User who found an interesting politician and wants full details.

**Core User Questions:**
- What is this politician exposed to?
- How confident are those exposures?
- What evidence supports each position?
- How transparent is this politician?

**Required Widgets:**
1. Identity Section (name, title, party, state)
2. KPI Cards (Active Exposures, Avg Confidence, Avg Lag)
3. Tabbed Content (Overview, Positions, Disclosures, Evidence)
4. Sector Breakdown (donut chart)
5. Position Summary Table
6. Position Cards with Evidence Preview
7. Disclosure Timeline
8. Evidence Timeline

**Required Data Sources:**
- `individuals` (identity, transparency_score, avg_disclosure_lag_days)
- `inferred_positions` (positions with confidence, status)
- `position_evidence` (evidence items)
- `trades` (disclosure history)

**Dependencies:** Enrich `get_positions_with_evidence` to join `PositionEvidence.disclosure` → `Trade` → `Filing`.

---

## Page: Disclosures (`/trades`)

**Purpose:** Raw trade feed for power users (researchers, journalists).

**Target User:** Power user scanning raw disclosures.

**Core User Questions:**
- What trades happened recently?
- Who traded a specific stock?
- How long was the disclosure lag?

**Required Widgets:**
1. Filter Bar (search, type, person, sector)
2. Trade Table (person, ticker, type, amount, dates, lag, filing)
3. Pagination

**Required Data Sources:**
- `trades` + `individuals` + `assets` + `sectors` (existing endpoint)

**Dependencies:** None — existing `GET /trades` endpoint works.

---

## Page: Analytics (`/analytics`)

**Purpose:** Aggregate intelligence — distributions, concentrations, rankings.

**Target User:** Analyst evaluating the engine's output quality and congressional patterns.

**Core User Questions:**
- How strong are our inferences overall?
- How quickly does Congress disclose?
- Which sectors are most concentrated?
- Which stocks are most held?

**Required Widgets:**
1. KPI Cards (Total Exposures, Avg Confidence, Avg Lag, Active Politicians)
2. Confidence Distribution (histogram)
3. Disclosure Lag Distribution (histogram)
4. Sector Concentration (horizontal bar)
5. Exposure Concentration (most-held tickers)
6. Transparency Leaderboard

**Required Data Sources:**
- `inferred_positions` (confidence_score, status, ticker)
- `trades` (disclosure_lag_days)
- `individuals` (transparency_score)

**Dependencies:** 4 new histogram queries (CASE+count+group_by pattern).

---

## Page: Methodology (`/methodology`)

**Purpose:** Explain how inference works. Build trust through transparency.

**Target User:** First-time visitor or skeptical user.

**Core User Questions:**
- How does this platform work?
- What does "confidence" mean?
- Where does the data come from?
- What are the limitations?

**Required Widgets:**
1. Overview text
2. Inference Pipeline diagram (CSS flow)
3. Confidence Score Breakdown table
4. Position Status Definitions table
5. Evidence Types table
6. Data Sources table
7. Limitations & Disclaimers

**Required Data Sources:** None — static content.

**Dependencies:** None.

---

# Part 2 — Detailed Page Specifications

## Reusable Page Template

Every page follows this structure:

```
┌─────────────────────────────────────────────────┐
│  Breadcrumb (if nested)                          │
├─────────────────────────────────────────────────┤
│  PageHeader (title + description + meta)         │
├─────────────────────────────────────────────────┤
│  KPI Row (if applicable, 3-4 cards)             │
├─────────────────────────────────────────────────┤
│  Filter Bar (if applicable)                      │
├─────────────────────────────────────────────────┤
│  Main Content (grid, table, cards, or tabs)      │
├─────────────────────────────────────────────────┤
│  Footer                                         │
└─────────────────────────────────────────────────┘
```

## Loading States

Every page has a co-located `loading.tsx` that renders skeleton placeholders matching the layout above. Use existing `Skeleton` components.

| Page | Skeleton Pattern |
|------|-----------------|
| Overview | PageHeaderSkeleton + KpiRowSkeleton + CardSkeleton x3 |
| Exposures | PageHeaderSkeleton + FilterBarSkeleton + TableSkeleton |
| Individuals | PageHeaderSkeleton + FilterBarSkeleton + PeopleGridSkeleton |
| Profile | PageHeaderSkeleton + KpiRowSkeleton + TabsSkeleton + TableSkeleton |
| Disclosures | PageHeaderSkeleton + FilterBarSkeleton + TradeTableSkeleton |
| Analytics | PageHeaderSkeleton + KpiRowSkeleton + ChartSkeleton x4 |
| Methodology | PageHeaderSkeleton + ContentSkeleton |

## Empty States

| Page | Empty State | Message |
|------|-------------|---------|
| Overview | No data | "No disclosure data available yet. Data is synced from CapitolTrades." |
| Exposures | No search | "Enter a ticker to see which politicians are exposed to it." |
| Exposures | No results | "No inferred positions found for this ticker." |
| Individuals | No results | "No individuals match your filters." |
| Profile | No positions | "No inferred positions for this individual yet." |
| Disclosures | No results | "No trades match your filters." |
| Analytics | No data | "Analytics require at least 10 trades to generate meaningful insights." |
| Methodology | N/A | Always shows content (static page). |

## Error States

| Page | Error | Message |
|------|-------|---------|
| All | API down | "Unable to load data. The backend may be restarting. Try again in a moment." |
| All | Network error | "Connection lost. Check your network and try again." |
| Profile | Individual not found | "Individual not found. They may not have any disclosed trades." |
| Exposures | Ticker not found | "No data found for this ticker. It may not have any congressional disclosures." |

## Mobile Behavior

- Navigation: Hamburger menu with full-screen overlay
- KPI cards: Stack vertically (1 column)
- Tables: Horizontal scroll with sticky first column
- Cards: Single column
- Tabs: Horizontal scroll with pill-style selector
- Charts: Full-width, reduced height (300px max)

## Desktop Behavior

- Navigation: Horizontal links with animated active indicator
- KPI cards: 4-column grid
- Tables: Full-width with sticky headers
- Cards: 3-column grid (Individuals), 2-column grid (Exposures)
- Tabs: Full-width tab bar
- Charts: Full-width or 2-column grid

---

# Part 3 — Overview Page

## Section 1: Hero Mission Statement

**Data Source:** None (static content).

**API Endpoint:** None.

**Refresh Cadence:** Never (static).

**Sorting Logic:** N/A.

**Empty-State Behavior:** Always visible (no data dependency).

**Component:** Full-width text block with headline, subheadline, 2 CTAs.

```
Content:
  Headline: "Congressional Exposure Inference Engine"
  Subheadline: "We analyze public financial disclosures to determine which stocks
                politicians are likely exposed to. Every position is backed by
                evidence. Every confidence score is transparent."
  CTA 1: "See How It Works →" → /methodology
  CTA 2: "Explore Exposures →" → /exposures
```

---

## Section 2: High-Confidence Exposures

**Data Source:** `inferred_positions` WHERE `confidence_score` >= 80, joined with `individuals` and `assets`.

**API Endpoint:** `GET /api/v1/positions/high-confidence` (new).

**Request:**
```
GET /api/v1/positions/high-confidence?limit=6
```

**Response Schema:**
```json
{
  "positions": [
    {
      "ticker": "NVDA",
      "company_name": "NVIDIA Corporation",
      "sector": "Technology",
      "politician_slug": "nancy-pelosi",
      "politician_name": "Nancy Pelosi",
      "party": "Democrat",
      "state": "CA",
      "status": "VERY_LIKELY_ACTIVE",
      "confidence": 95,
      "last_activity": "2026-05-20",
      "evidence_count": 6
    }
  ]
}
```

**Refresh Cadence:** On page load (server-side render).

**Sorting Logic:** `confidence_score DESC`.

**Empty-State Behavior:** Show "No high-confidence positions found. The engine needs more disclosure data to build strong inferences."

---

## Section 3: Transparency Scoreboard

**Data Source:** `individuals` table, ordered by `transparency_score` DESC (top 5) and ASC (bottom 5).

**API Endpoint:** `GET /api/v1/transparency/rankings` (new).

**Request:**
```
GET /api/v1/transparency/rankings?limit=5
```

**Response Schema:**
```json
{
  "most_transparent": [
    {
      "slug": "nancy-pelosi",
      "full_name": "Nancy Pelosi",
      "transparency_score": 100,
      "avg_lag_days": 2.0,
      "trade_count": 10
    }
  ],
  "least_transparent": [
    {
      "slug": "john-doe",
      "full_name": "John Doe",
      "transparency_score": 15.5,
      "avg_lag_days": 38.0,
      "trade_count": 3
    }
  ]
}
```

**Refresh Cadence:** On page load.

**Sorting Logic:** Most transparent: `transparency_score DESC`. Least transparent: `transparency_score ASC` (filtered by `avg_disclosure_lag_days IS NOT NULL`).

**Empty-State Behavior:** Show "Transparency scores are computed from disclosure lag. Scores update after each data sync."

---

## Section 4: Sector Intelligence

**Data Source:** `inferred_positions` joined with `assets` and `sectors`, grouped by sector.

**API Endpoint:** `GET /api/v1/analytics/sector-concentration` (new).

**Request:**
```
GET /api/v1/analytics/sector-concentration?limit=10
```

**Response Schema:**
```json
{
  "sectors": [
    {
      "sector": "Technology",
      "position_count": 45,
      "politician_count": 12,
      "avg_confidence": 72.5,
      "buy_count": 30,
      "sell_count": 15
    }
  ]
}
```

**Refresh Cadence:** On page load.

**Sorting Logic:** `position_count DESC`.

**Empty-State Behavior:** Show "Sector data becomes available after position inference runs."

---

## Section 5: Recently Disclosed

**Data Source:** `trades` table, most recent by `disclosure_date`.

**API Endpoint:** `GET /api/v1/trades?sort_by=disclosure_date&sort_order=desc&page_size=5` (existing).

**Refresh Cadence:** On page load.

**Sorting Logic:** `disclosure_date DESC`.

**Empty-State Behavior:** Show "No recent disclosures. Data is synced from CapitolTrades."

---

# Part 4 — Exposures Page

## Search

**Component:** Autocomplete search bar.

**Behavior:**
- Debounced (300ms)
- Queries `GET /api/v1/trades?search={query}` for autocomplete suggestions
- Displays ticker + company name in dropdown
- On select: navigates to `/exposures?ticker={ticker}`
- On Enter: navigates to `/exposures?ticker={query}`

## Filters

| Filter | Type | Options | Default |
|--------|------|---------|---------|
| Status | Multi-select | VERY_LIKELY_ACTIVE, LIKELY_ACTIVE, UNCERTAIN, LIKELY_EXITED, PRESUMED_EXITED | All active |
| Min Confidence | Slider | 0-100 | 0 |
| Sort By | Dropdown | Confidence (desc), Last Activity (desc), Name (asc) | Confidence (desc) |

## Exposure Table

**Columns:**

| Column | Data | Sortable | Width |
|--------|------|----------|-------|
| Politician | `full_name` (linked to profile) | Yes | 25% |
| Confidence | `confidence_score` (with ConfidenceBar) | Yes | 20% |
| Status | `status` (with ConfidenceBadge) | No | 15% |
| Last Activity | `last_activity` (formatted date) | Yes | 15% |
| Buys | `buy_count` | No | 10% |
| Sells | `sell_count` | No | 10% |
| Evidence | `evidence_count` | No | 5% |

**Row Click:** Navigates to `/people/{slug}`.

## Politician Drilldown

When a user clicks a politician in the exposure table, they navigate to the full profile page. The profile page should highlight the selected ticker in its position list.

## Query Pattern

```sql
SELECT
  i.slug, i.full_name, i.party, i.state,
  ip.ticker, ip.company_name, ip.status, ip.confidence_score,
  ip.last_activity, ip.buy_count, ip.sell_count,
  (SELECT COUNT(*) FROM position_evidence pe WHERE pe.politician_id = ip.politician_id AND pe.ticker = ip.ticker) as evidence_count
FROM inferred_positions ip
JOIN individuals i ON ip.politician_id = i.id
WHERE ip.ticker = :ticker
  AND ip.status IN (:active_statuses)
  AND ip.confidence_score >= :min_confidence
ORDER BY ip.confidence_score DESC
```

## Database Requirements

- Index on `inferred_positions(ticker)` — already exists (composite with `politician_id`)
- No new tables needed

---

# Part 5 — Individuals Page

## Search

**Component:** Full-text search bar.

**Behavior:**
- Debounced (300ms)
- Searches across `full_name`, `party`, `state`
- Clears on empty input

## Filters

| Filter | Type | Options | Default |
|--------|------|---------|---------|
| Chamber | Toggle | All / House / Senate | All |
| Party | Multi-select | Democrat / Republican / Independent | All |
| State | Dropdown | All 50 states + territories | All |
| Sort By | Dropdown | Transparency Score, Avg Lag, Trade Count, Avg Confidence | Transparency Score (desc) |

## Rankings

### Most Active (Sort: Trade Count DESC)

**Formula:** `COUNT(trades.id)` per individual.

**Data Requirement:** `trade_count` field on individual (already available via query).

### Most Transparent (Sort: Transparency Score DESC)

**Formula:** `transparency_score` from `individuals` table.

**Data Requirement:** `transparency_score` field (exists, needs pipeline fix).

### Most Exposures (Sort: Active Position Count DESC)

**Formula:** `COUNT(inferred_positions.id)` WHERE `status NOT IN ('LIKELY_EXITED', 'PRESUMED_EXITED')`.

**Data Requirement:** New aggregation on `inferred_positions`.

### Recent Activity (Sort: Max `disclosure_date` DESC)

**Formula:** `MAX(trades.disclosure_date)` per individual.

**Data Requirement:** Existing query pattern from `trending_individuals`.

## Performance Considerations

- `individuals` table has ~134 rows — no pagination needed for MVP
- Add database indexes on `transparency_score`, `avg_disclosure_lag_days` for sorting
- Cache `trade_count` and `avg_confidence` as denormalized fields on `individuals` table (refresh after sync)

## Card Component

```
┌─────────────────────────────────────┐
│  Nancy Pelosi                [HOUSE]│
│  Representative · CA · Democrat     │
│                                     │
│  Transparency    Avg Lag   Positions│
│     100           2d         8      │
│                                     │
│  Top Sectors: Technology, Financials│
└─────────────────────────────────────┘
```

**Fields:**
- `full_name` (linked to profile)
- `person_type` badge (HOUSE/SENATE)
- `title`, `state`, `party`
- `transparency_score` (with color coding)
- `avg_disclosure_lag_days` (with LagBar)
- Active position count
- Top 2 sectors (computed from `inferred_positions` → `assets` → `sectors`)

---

# Part 6 — Individual Profile Page

## Section 1: Identity Section

**Data Source:** `individuals` table.

**API Endpoint:** `GET /api/v1/individuals/{slug}` (existing).

**Component:** Full-width header with name, title, party badge, state, organization.

**Loading State:** Skeleton with avatar placeholder + text lines.

**Empty State:** "Individual not found." (404 page).

---

## Section 2: Exposure Summary (KPI Cards)

**Data Source:** `inferred_positions` (aggregated) + `individuals` (avg_disclosure_lag_days).

**API Endpoint:** `GET /api/v1/politicians/{slug}/positions` (existing) + `GET /api/v1/individuals/{slug}` (existing).

**Component:** 3-column KPI row.

| Card | Value | Computation |
|------|-------|-------------|
| Active Exposures | Count | `COUNT(*) WHERE status NOT IN ('LIKELY_EXITED', 'PRESUMED_EXITED')` |
| Avg Confidence | Mean | `AVG(confidence_score)` across all positions |
| Avg Disclosure Lag | Days | `avg_disclosure_lag_days` from `individuals` table |

**Loading State:** KpiRowSkeleton (3 card placeholders).

**Empty State:** "No positions inferred yet. This individual has no disclosed trades in the dataset."

---

## Section 3: Sector Breakdown

**Data Source:** `inferred_positions` → `assets` → `sectors` (joined).

**API Endpoint:** New sub-response on `GET /api/v1/politicians/{slug}/positions` (add `sector` field).

**Component:** Recharts PieChart (donut) showing positions by sector.

**Interactions:** Click a slice → filter position table to that sector.

**Loading State:** ChartSkeleton (circular placeholder).

**Empty State:** Hidden (no chart if no positions).

---

## Section 4: Position Summary Table

**Data Source:** `inferred_positions` (sorted by `confidence_score DESC`).

**API Endpoint:** `GET /api/v1/politicians/{slug}/positions` (existing).

**Component:** DataTable with columns:

| Column | Data | Sortable |
|--------|------|----------|
| Ticker | `ticker` (monospace, linked) | Yes |
| Company | `company_name` | No |
| Status | `status` (ConfidenceBadge) | No |
| Confidence | `confidence_score` (ConfidenceBar) | Yes |
| Last Activity | `last_activity` | Yes |
| Buys | `buy_count` | No |
| Sells | `sell_count` | No |

**Row Click:** Expand inline to show mini evidence timeline (3 most recent evidence items).

**Loading State:** TradeTableSkeleton.

**Empty State:** "No inferred positions. This individual has no disclosed trades."

---

## Section 5: Position Cards (Positions Tab)

**Data Source:** Same as Section 4.

**Component:** PositionCard for each position.

**PositionCard Layout:**
```
┌─────────────────────────────────────────────────────┐
│  NVDA · NVIDIA Corporation        VERY_LIKELY_ACTIVE│
│  Technology                                          │
│                                                      │
│  Confidence: 85%  [========================____]     │
│                                                      │
│  First seen: 2024-01-15    Last activity: 2026-05-20│
│  Buys: 5    Sells: 1    Disclosures: 6              │
│                                                      │
│  Evidence (3):                                       │
│    • BUY_DISCLOSURE (+10) — 2026-05-20              │
│    • REPEATED_BUYING (+20) — 5 buys on diff dates   │
│    • RECENT_ACTIVITY (+15) — Trade within 90 days    │
│                                                      │
│  [View Full Evidence Chain →]                        │
└─────────────────────────────────────────────────────┘
```

**Interactions:** Card click → navigate to `/people/{slug}/positions/{ticker}`.

---

## Section 6: Disclosure Timeline (Disclosures Tab)

**Data Source:** `trades` table (filtered by individual).

**API Endpoint:** `GET /api/v1/individuals/{slug}/trades?page=1&page_size=25` (existing).

**Component:** TradeTable (existing component, reused).

**Loading State:** TradeTableSkeleton.

**Empty State:** "No disclosures found for this individual."

---

## Section 7: Evidence Timeline (Evidence Tab)

**Data Source:** `position_evidence` table (filtered by politician_id).

**API Endpoint:** `GET /api/v1/politicians/{slug}/positions` (existing, evidence included in response).

**Component:** Vertical timeline with connected dots, color-coded by evidence type.

**Timeline Item Layout:**
```
2026-06-08  ●  BUY_DISCLOSURE (+10)  — Trade: BUY $250K-$500K NVDA
2026-05-20  ●  RECENT_ACTIVITY (+15) — Trade within 90 days
2026-01-14  ●  REPEATED_BUYING (+20) — 5th buy on different date
```

**Interactions:** Click timeline node → expand to show full disclosure details.

**Loading State:** ContentSkeleton (vertical lines).

**Empty State:** "No evidence recorded. Position inference has not been run for this individual."

---

# Part 7 — Explainability System

## Explainability Chain Component

**Purpose:** Visual flow showing Position → Evidence → Disclosure → Filing.

**Component:** `ExplainabilityChain`

**Layout:** Vertical flow diagram with expandable nodes.

```
+--------------+
|  POSITION    |  NVDA — VERY_LIKELY_ACTIVE (85%)
+------+-------+
       |
       v
+--------------+
|  EVIDENCE    |  6 supporting disclosures
|  (summary)   |  3 BUY · 1 SELL · 1 RECENT · 1 REPEATED
+------+-------+
       |
       v
+--------------+
|  DISCLOSURE  |  Individual trade records (expandable)
|  1           |  BUY · $250K-$500K · 2026-05-20
+------+-------+
       |
       v
+--------------+
|  FILING      |  CapitolTrades PTR Filing
|              |  [View Original Filing]
+--------------+
```

**Interactions:**
- Each node is clickable → expands/collapses
- POSITION node: shows summary (ticker, status, confidence)
- EVIDENCE node: shows evidence list with types, weights, dates
- DISCLOSURE node: shows trade details (amount, dates, type)
- FILING node: shows filing metadata + external link

**Mobile Behavior:** Same vertical layout, full-width nodes.

## Evidence Explorer

**Purpose:** Detailed view of all evidence supporting a position.

**Component:** `EvidenceExplorer`

**Data Source:** `position_evidence` table (with `disclosure_id` → `trades` → `filings` join).

**API Endpoint:** Enriched version of `GET /api/v1/politicians/{slug}/positions/{ticker}`.

**Response Schema (enriched):**
```json
{
  "ticker": "NVDA",
  "company_name": "NVIDIA Corporation",
  "status": "VERY_LIKELY_ACTIVE",
  "confidence": 85,
  "evidence": [
    {
      "evidence_type": "BUY_DISCLOSURE",
      "evidence_weight": 10,
      "evidence_date": "2026-05-20",
      "disclosure": {
        "trade_id": 1234,
        "transaction_type": "buy",
        "amount_min": 250000,
        "amount_max": 500000,
        "transaction_date": "2026-05-20",
        "disclosure_date": "2026-06-08",
        "disclosure_lag_days": 19,
        "source_url": "https://disclosures-clerk.house.gov/..."
      },
      "filing": {
        "filing_id": 5678,
        "source": "capitol_trades",
        "source_url": "https://www.capitoltrades.com/...",
        "filed_at": "2026-06-08"
      }
    }
  ],
  "explanation": {
    "why_active": [
      "6 buy disclosures since 2024-01-15",
      "Most recent buy on 2026-05-20 (19 days ago)",
      "Consistent buying pattern across 2+ years"
    ],
    "why_not": [
      "2 sell disclosures may indicate partial position reduction"
    ]
  }
}
```

## Disclosure Viewer

**Purpose:** Show the raw disclosure linked to an evidence item.

**Component:** Inline expandable section within evidence timeline.

**Fields:** Trade type, amount range, transaction date, disclosure date, lag, source URL.

## Filing Links

**Purpose:** Link to the original filing source.

**Component:** External link button.

**Behavior:** Opens in new tab. Links to `source_url` from `trades` table or `filing.source_url` from `filings` table.

---

# Part 8 — Analytics Page

## Module 1: Confidence Distribution

**Purpose:** Show engine output quality — are inferences mostly high or low confidence?

**Visualization Type:** Histogram (bar chart).

**Data Source:** `inferred_positions.confidence_score` bucketed into ranges.

**Query Logic:**
```sql
SELECT
  CASE
    WHEN confidence_score < 20 THEN '0-19'
    WHEN confidence_score < 40 THEN '20-39'
    WHEN confidence_score < 60 THEN '40-59'
    WHEN confidence_score < 80 THEN '60-79'
    ELSE '80-100'
  END as bucket,
  COUNT(*) as count
FROM inferred_positions
GROUP BY bucket
ORDER BY MIN(confidence_score)
```

**Performance:** Full table scan on ~500-2000 rows (acceptable). Add index on `confidence_score` if needed.

**Visualization:** Recharts BarChart with 5 bars, color-coded by confidence scale (red → green).

---

## Module 2: Disclosure Lag Distribution

**Purpose:** Show how promptly Congress discloses trades.

**Visualization Type:** Histogram with color-coded bars.

**Data Source:** `trades.disclosure_lag_days` bucketed into ranges.

**Query Logic:**
```sql
SELECT
  CASE
    WHEN disclosure_lag_days < 15 THEN '0-14 days'
    WHEN disclosure_lag_days < 30 THEN '15-29 days'
    WHEN disclosure_lag_days < 45 THEN '30-44 days'
    WHEN disclosure_lag_days < 90 THEN '45-89 days'
    ELSE '90+ days'
  END as bucket,
  COUNT(*) as count
FROM trades
WHERE disclosure_lag_days IS NOT NULL
GROUP BY bucket
ORDER BY MIN(disclosure_lag_days)
```

**Performance:** Full table scan on ~8000 rows (acceptable).

**Visualization:** Recharts BarChart with 5 bars. Colors: green (0-14), green-dim (15-29), amber (30-44), orange (45-89), red (90+).

---

## Module 3: Sector Concentration

**Purpose:** Show which sectors have the most inferred congressional exposure.

**Visualization Type:** Horizontal bar chart.

**Data Source:** `inferred_positions` → `assets` → `sectors` (joined).

**Query Logic:**
```sql
SELECT
  s.name as sector,
  COUNT(ip.id) as position_count,
  COUNT(DISTINCT ip.politician_id) as politician_count,
  AVG(ip.confidence_score) as avg_confidence
FROM inferred_positions ip
JOIN assets a ON ip.ticker = a.ticker
JOIN sectors s ON a.sector_id = s.id
GROUP BY s.name
ORDER BY position_count DESC
LIMIT 12
```

**Performance:** Join on indexed columns. Acceptable for ~2000 positions.

**Visualization:** Recharts horizontal BarChart with 12 bars. Bar length = position count. Color = avg confidence.

---

## Module 4: Exposure Concentration

**Purpose:** Show which stocks are most commonly held across Congress.

**Visualization Type:** Horizontal bar chart or treemap.

**Data Source:** `inferred_positions` grouped by `ticker`.

**Query Logic:**
```sql
SELECT
  ip.ticker,
  ip.company_name,
  COUNT(DISTINCT ip.politician_id) as holder_count,
  AVG(ip.confidence_score) as avg_confidence
FROM inferred_positions ip
WHERE ip.status IN ('VERY_LIKELY_ACTIVE', 'LIKELY_ACTIVE')
GROUP BY ip.ticker, ip.company_name
ORDER BY holder_count DESC
LIMIT 20
```

**Performance:** Group by on indexed column. Acceptable.

**Visualization:** Recharts horizontal BarChart with 20 bars. Bar length = holder count.

---

## Module 5: Most Active Politicians

**Purpose:** Show who trades most frequently.

**Visualization Type:** Ranked list.

**Data Source:** `trades` grouped by `individual_id`, counted.

**Query Logic:**
```sql
SELECT
  i.slug, i.full_name, i.party, i.state,
  COUNT(t.id) as trade_count,
  AVG(i.transparency_score) as avg_transparency
FROM trades t
JOIN individuals i ON t.individual_id = i.id
WHERE t.disclosure_date >= CURRENT_DATE - INTERVAL '90 days'
GROUP BY i.id
ORDER BY trade_count DESC
LIMIT 10
```

**Performance:** Existing pattern from `trending_individuals`. Acceptable.

**Visualization:** Numbered list with inline bar (trade count) and transparency score.

---

## Module 6: Transparency Rankings

**Purpose:** Show who discloses promptly and who doesn't.

**Visualization Type:** Two ranked lists (most transparent + least transparent).

**Data Source:** `individuals` table, ordered by `transparency_score`.

**Query Logic:** Same as Transparency Scoreboard on Overview page, limit 10.

**Visualization:** Two side-by-side ranked lists with inline bars.

---

# Part 9 — Methodology Page

## Content Structure

### Section 1: Overview

> "DisclosureTrack analyzes public financial disclosure filings from U.S. Congress members and corporate insiders. When a politician trades a stock, they are legally required to disclose it within 45 days. We collect these disclosures, build a history of trading activity for each politician-stock pair, and infer whether the politician is likely still exposed to that stock.
>
> Every inference is backed by evidence. Every confidence score is computed from a transparent formula. You can trace any position back to its source filing."

### Section 2: Inference Pipeline

CSS-only flow diagram (no images):

```
DISCLOSURE → EVIDENCE → INFERENCE → CONFIDENCE
```

Each node: 4-card horizontal flow with arrows. Each card has title + 1-sentence description.

### Section 3: Confidence Score Breakdown

Table with 5 rows:

| Component | Max Points | Logic | What It Measures |
|-----------|-----------|-------|------------------|
| Recency | 0-40 | <30d: 40, <90d: 30, <180d: 20, <365d: 10, else: 0 | How recent is the last trade? |
| Buy Frequency | 0-30 | >=5 buys: 30, >=3: 20, >=2: 15, >=1: 10 | How often does this politician buy? |
| Sell Activity | -30-0 | >=3 sells: -30, >=2: -20, >=1: -10 | Has the politician been selling? |
| Latest Signal | +/-20 | Last buy: +20, Last sell: -20 | What was the most recent action? |
| Persistence | 0-15 | Activity span >=2yr: 15, else: 0 | Is this a long-term pattern? |

### Section 4: Position Status Definitions

| Status | Score Range | Meaning |
|--------|------------|---------|
| VERY_LIKELY_ACTIVE | >= 80 | Strong evidence of current exposure |
| LIKELY_ACTIVE | 60-79 | Moderate evidence of current exposure |
| UNCERTAIN | 40-59 | Some evidence, but uncertain |
| LIKELY_EXITED | < 40 + >=2 sells + >180d | Evidence suggests position was exited |
| PRESUMED_EXITED | < 40 (other) | Insufficient evidence to infer active exposure |

### Section 5: Evidence Types

| Evidence Type | Weight | Trigger |
|---------------|--------|---------|
| BUY_DISCLOSURE | +10 | Each buy transaction disclosed |
| SELL_DISCLOSURE | -10 | Each sell or partial sale disclosed |
| EXCHANGE_DISCLOSURE | 0 | Each exchange transaction disclosed |
| RECENT_ACTIVITY | +15 | Any trade within the last 90 days |
| REPEATED_BUYING | +20 | 3+ buy transactions on different dates |
| LONG_TERM_ACTIVITY | +15 | Trading activity spans 2+ years |

### Section 6: Data Sources

| Source | Status | Records | Freshness |
|--------|--------|---------|-----------|
| CapitolTrades API | Active | 10K+ | Real-time |
| SEC EDGAR Form 4 | Limited | 2 insiders | 1-day delay |
| House Stock Watcher | Defunct | 0 | N/A |
| Senate Stock Watcher | Defunct | 0 | N/A |

### Section 7: Limitations

- Disclosure data is self-reported and may contain errors
- The 45-day disclosure window means trades are always delayed
- Inferred positions are estimates, not confirmed holdings
- The engine cannot detect undisclosed trades
- Confidence scores reflect evidence strength, not investment certainty
- This platform is for informational purposes only

---

# Part 10 — Backend Blueprint

## New Endpoint 1: High-Confidence Positions

```
GET /api/v1/positions/high-confidence
```

**Query Parameters:**
- `limit` (int, default 6, max 20)

**Response:**
```json
{
  "positions": [
    {
      "ticker": "string",
      "company_name": "string",
      "sector": "string",
      "politician_slug": "string",
      "politician_name": "string",
      "party": "string",
      "state": "string",
      "status": "string",
      "confidence": 95,
      "last_activity": "2026-05-20",
      "evidence_count": 6
    }
  ]
}
```

**Index Requirements:** Composite index on `(confidence_score, status)` — already covered by existing indexes.

**Caching Strategy:** No caching (computed on page load, lightweight query).

---

## New Endpoint 2: Exposure by Ticker

```
GET /api/v1/exposure/{ticker}
```

**Response:**
```json
{
  "ticker": "NVDA",
  "company_name": "NVIDIA Corporation",
  "sector": "Technology",
  "exposed_politicians": [
    {
      "slug": "string",
      "full_name": "string",
      "party": "string",
      "state": "string",
      "confidence": 95,
      "status": "VERY_LIKELY_ACTIVE",
      "last_activity": "2026-05-20",
      "buy_count": 5,
      "sell_count": 1,
      "evidence_count": 6
    }
  ],
  "avg_confidence": 72.5,
  "total_exposed": 12
}
```

**Index Requirements:** Existing composite index on `(politician_id, ticker)` covers this.

**Caching Strategy:** No caching.

---

## New Endpoint 3: Transparency Rankings

```
GET /api/v1/transparency/rankings
```

**Query Parameters:**
- `limit` (int, default 5, max 20)

**Response:**
```json
{
  "most_transparent": [
    {
      "slug": "string",
      "full_name": "string",
      "transparency_score": 100.0,
      "avg_lag_days": 2.0,
      "trade_count": 10
    }
  ],
  "least_transparent": [
    {
      "slug": "string",
      "full_name": "string",
      "transparency_score": 15.5,
      "avg_lag_days": 38.0,
      "trade_count": 3
    }
  ]
}
```

**Index Requirements:** Index on `transparency_score` (descending) and `avg_disclosure_lag_days` (IS NOT NULL filter).

**Caching Strategy:** No caching.

---

## New Endpoint 4: Confidence Distribution

```
GET /api/v1/analytics/confidence-distribution
```

**Response:**
```json
{
  "buckets": [
    { "range": "0-19", "count": 5, "label": "Minimal" },
    { "range": "20-39", "count": 12, "label": "Very Low" },
    { "range": "40-59", "count": 25, "label": "Low" },
    { "range": "60-79", "count": 45, "label": "Moderate" },
    { "range": "80-100", "count": 30, "label": "High" }
  ],
  "total_positions": 117,
  "avg_confidence": 62.3
}
```

**Index Requirements:** Index on `confidence_score`.

**Caching Strategy:** No caching.

---

## New Endpoint 5: Lag Distribution

```
GET /api/v1/analytics/lag-distribution
```

**Response:**
```json
{
  "buckets": [
    { "range": "0-14 days", "count": 1200, "label": "Excellent" },
    { "range": "15-29 days", "count": 800, "label": "Good" },
    { "range": "30-44 days", "count": 400, "label": "Acceptable" },
    { "range": "45-89 days", "count": 200, "label": "Late" },
    { "range": "90+ days", "count": 50, "label": "Very Late" }
  ],
  "total_trades": 2650,
  "avg_lag_days": 18.5
}
```

**Index Requirements:** Index on `disclosure_lag_days` (with IS NOT NULL filter).

**Caching Strategy:** No caching.

---

## New Endpoint 6: Sector Concentration

```
GET /api/v1/analytics/sector-concentration
```

**Query Parameters:**
- `limit` (int, default 12)

**Response:**
```json
{
  "sectors": [
    {
      "sector": "Technology",
      "position_count": 45,
      "politician_count": 12,
      "avg_confidence": 72.5,
      "buy_count": 30,
      "sell_count": 15
    }
  ]
}
```

**Index Requirements:** Join on `assets.ticker` and `sectors.id` — existing indexes sufficient.

**Caching Strategy:** No caching.

---

## New Endpoint 7: Exposure Concentration

```
GET /api/v1/analytics/exposure-concentration
```

**Query Parameters:**
- `limit` (int, default 20)

**Response:**
```json
{
  "tickers": [
    {
      "ticker": "NVDA",
      "company_name": "NVIDIA Corporation",
      "holder_count": 12,
      "avg_confidence": 72.5
    }
  ]
}
```

**Index Requirements:** Group by on `ticker` — existing composite index covers.

**Caching Strategy:** No caching.

---

# Part 11 — Database Blueprint

## Existing Tables (No Changes)

| Table | Status | Notes |
|-------|--------|-------|
| `trades` | Keep | Core data, no schema changes needed |
| `position_evidence` | Keep | Evidence records, add index |
| `inferred_positions` | Keep | Core inference output, add index |
| `individuals` | Modify | Add `active_position_count`, `avg_confidence` denormalized fields |
| `assets` | Keep | No changes |
| `sectors` | Keep | No changes |
| `sector_mappings` | Keep | No changes |
| `filings` | Keep | No changes |
| `price_history` | Keep | No changes |
| `trade_performance` | Keep | No changes |

## New Table: `position_snapshots`

**Purpose:** Track position history for "what changed" feature (Phase 2).

**Schema:**
```sql
CREATE TABLE position_snapshots (
    id SERIAL PRIMARY KEY,
    politician_id INTEGER NOT NULL REFERENCES individuals(id),
    ticker VARCHAR(16) NOT NULL,
    confidence_score INTEGER NOT NULL,
    status VARCHAR(32) NOT NULL,
    snapshot_date DATE NOT NULL,
    created_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(politician_id, ticker, snapshot_date)
);

CREATE INDEX idx_position_snapshots_date ON position_snapshots(snapshot_date);
CREATE INDEX idx_position_snapshots_politician ON position_snapshots(politician_id, ticker);
```

**Migration:** Add via `python -m scripts.migrate_add_columns` or new migration script.

## New Indexes

| Table | Index | Columns | Purpose |
|-------|-------|---------|---------|
| `individuals` | `idx_individuals_transparency` | `transparency_score DESC` | Transparency ranking sort |
| `individuals` | `idx_individuals_lag` | `avg_disclosure_lag_days` | Lag ranking sort |
| `inferred_positions` | `idx_positions_confidence` | `confidence_score` | Confidence histogram |
| `trades` | `idx_trades_lag` | `disclosure_lag_days` WHERE IS NOT NULL | Lag histogram |

## Denormalized Fields (on `individuals` table)

| Field | Type | Purpose | Refresh Trigger |
|-------|------|---------|-----------------|
| `active_position_count` | INTEGER | Count of active positions | After position inference |
| `avg_confidence` | NUMERIC(5,2) | Mean confidence across positions | After position inference |

**Refresh Logic:** Add to `position_inference_engine.py` `_save_inferred_position` method, after saving position.

---

# Part 12 — Frontend Blueprint

## Component 1: ConfidenceBadge

**Props:**
```typescript
interface ConfidenceBadgeProps {
  confidence: number;      // 0-100
  status: string;          // Position status enum
  size?: 'sm' | 'md';     // Default 'md'
}
```

**States:** None (pure display).

**Accessibility:** `role="status"`, `aria-label="Confidence: 85%, Status: Very Likely Active"`.

**Responsive:** Same on all breakpoints.

---

## Component 2: ConfidenceBar

**Props:**
```typescript
interface ConfidenceBarProps {
  confidence: number;      // 0-100
  showLabel?: boolean;     // Default true
  size?: 'sm' | 'md';     // Default 'md'
}
```

**States:** None (pure display).

**Accessibility:** `role="progressbar"`, `aria-valuenow={confidence}`, `aria-valuemin={0}`, `aria-valuemax={100}`.

**Responsive:** Full-width on all breakpoints. Height: 4px (sm), 6px (md).

---

## Component 3: PositionCard

**Props:**
```typescript
interface PositionCardProps {
  ticker: string;
  company_name: string;
  sector: string;
  status: string;
  confidence: number;
  first_seen: string;
  last_activity: string;
  buy_count: number;
  sell_count: number;
  evidence_count: number;
  evidence_preview: EvidenceItem[];  // Top 3 evidence items
  onClick?: () => void;
}
```

**States:** Hover (border glow), Expanded (inline evidence detail).

**Accessibility:** `role="article"`, `aria-label="Position: NVDA, Confidence: 85%"`, keyboard navigable.

**Responsive:** Full-width on mobile, card grid on desktop.

---

## Component 4: PoliticianCard

**Props:**
```typescript
interface PoliticianCardProps {
  slug: string;
  full_name: string;
  person_type: string;
  party: string;
  state: string;
  transparency_score: number;
  avg_disclosure_lag_days: number;
  active_position_count: number;
  top_sectors: string[];      // Top 2 sectors
  onClick?: () => void;
}
```

**States:** Hover (border glow).

**Accessibility:** `role="article"`, `aria-label="Politician: Nancy Pelosi, Transparency: 100"`, keyboard navigable.

**Responsive:** Full-width on mobile, 3-column grid on desktop.

---

## Component 5: EvidenceTimeline

**Props:**
```typescript
interface EvidenceTimelineProps {
  evidence: EvidenceItem[];
  showWeights?: boolean;    // Default true
  maxItems?: number;        // Default unlimited
}

interface EvidenceItem {
  evidence_type: string;
  evidence_weight: number;
  evidence_date: string;
  disclosure?: TradeSummary;
  filing?: FilingSummary;
}
```

**States:** Expanded/Collapsed per item.

**Accessibility:** `role="list"`, each item `role="listitem"`, `aria-label` with evidence type and date.

**Responsive:** Full-width on all breakpoints. Compact mode on mobile (hide weights by default).

---

## Component 6: ExplainabilityChain

**Props:**
```typescript
interface ExplainabilityChainProps {
  position: PositionSummary;
  evidence: EvidenceItem[];
  disclosure?: TradeSummary;
  filing?: FilingSummary;
}
```

**States:** Each node expandable/collapsible.

**Accessibility:** `role="navigation"`, `aria-label="Explainability chain"`, each node `role="button"`, keyboard navigable.

**Responsive:** Same vertical layout on all breakpoints.

---

## Component 7: TransparencyScore

**Props:**
```typescript
interface TransparencyScoreProps {
  score: number;            // 0-100
  avg_lag_days: number;
  showDetails?: boolean;    // Default false
}
```

**States:** None (pure display).

**Accessibility:** `aria-label="Transparency score: 100, Average lag: 2 days"`.

**Responsive:** Same on all breakpoints.

---

## Component 8: SectorBadge

**Props:**
```typescript
interface SectorBadgeProps {
  sector: string;
  color?: string;           // Optional override
}
```

**States:** None (pure display).

**Accessibility:** `aria-label="Sector: Technology"`.

**Responsive:** Same on all breakpoints.

---

## Component 9: DisclosureCard

**Props:**
```typescript
interface DisclosureCardProps {
  trade: TradeSummary;
  showPerson?: boolean;     // Default true
  showFilingLink?: boolean; // Default true
}
```

**States:** None (pure display).

**Accessibility:** `role="article"`, `aria-label="Trade: BUY NVDA, $250K-$500K"`.

**Responsive:** Full-width on all breakpoints.

---

# Part 13 — Remove Legacy Features

## Dead Code (Safe to Delete Immediately)

| File | Reason |
|------|--------|
| `frontend/src/components/charts/allocation-chart.tsx` | Never imported anywhere |
| `frontend/src/components/portfolio/sector-drawer.tsx` | Never imported anywhere |

## Unused Interface Field

| File | Field | Action |
|------|-------|--------|
| `frontend/src/lib/api.ts` line 131 | `performance_leaderboard` | Remove from `AnalyticsOverview` interface |

## Legacy Component Replacement

| Component | Current Usage | Replacement | Action |
|-----------|--------------|-------------|--------|
| `PortfolioSection` | Rendered in `people/[slug]/page.tsx` | Position Summary Table + Position Cards | Replace in Phase 1 |

**Migration Plan for PortfolioSection:**
1. Build new `PositionSummaryTable` component
2. Build new `PositionCard` component
3. Update `people/[slug]/page.tsx` to use new components
4. Delete `portfolio/portfolio-section.tsx`
5. Keep `portfolio/position-detail.tsx` (used by position detail page)

---

# Part 14 — Engineering Roadmap

## Phase 1: Foundation (Weeks 1-3)

| Task | Effort | Risk | User Impact | Files |
|------|--------|------|-------------|-------|
| Fix transparency pipeline (auto-refresh after sync) | Small | Low | High | `analytics_service.py`, `sync_service.py` |
| Add new backend endpoints (7 endpoints) | Medium | Low | High | `app/api/v1/` (new files) |
| Add database indexes (4 indexes) | Small | Low | Medium | Migration script |
| Add denormalized fields to individuals | Small | Low | Medium | Migration script, `position_inference_engine.py` |
| Hero Mission Statement | Small | Low | High | `app/page.tsx` |
| High-Confidence Exposures widget | Small | Low | High | `app/page.tsx`, new component |
| Transparency Scoreboard widget | Small | Low | High | `app/page.tsx`, new component |
| Sector Intelligence widget | Small | Low | Medium | `app/page.tsx`, new component |
| Recently Disclosed widget (compact) | Small | Low | Low | `app/page.tsx` |
| Update navbar (6 items) | Small | Low | Medium | `components/layout/navbar.tsx` |
| Individuals filters/sorting | Medium | Low | High | `app/people/page.tsx`, new filter component |
| Profile KPI cards | Small | Low | High | `app/people/[slug]/page.tsx` |
| Position Summary Table | Medium | Low | High | New component |
| Position Cards | Medium | Low | High | New component |
| Exposure Explorer page | Medium | Low | High | `app/exposures/page.tsx`, new components |
| Add tooltips to all metrics | Medium | Low | Medium | Global tooltip component |
| Methodology page | Medium | Low | High | `app/methodology/page.tsx` |
| Delete dead code (allocation-chart, sector-drawer) | Small | Low | Low | Delete 2 files |

**Phase 1 Total: ~3 weeks**

## Phase 2: Structural Improvements (Weeks 4-7)

| Task | Effort | Risk | User Impact | Files |
|------|--------|------|-------------|-------|
| Position Snapshots table | Medium | Medium | High | Migration, `position_inference_engine.py` |
| "What Changed This Week" widget | Medium | Medium | High | `app/page.tsx`, new component |
| Explainability Chain backend (join evidence → disclosure → filing) | Medium | Medium | High | `position_inference_engine.py` |
| Position Detail page redesign | Large | Low | High | `app/people/[slug]/positions/[ticker]/page.tsx` |
| Evidence Explorer component | Medium | Low | High | New component |
| Explainability Chain component | Medium | Low | High | New component |
| Compare Mode (2+ politicians) | Medium | Low | Medium | New page or modal |
| Exposure Concentration chart | Small | Low | Medium | `app/analytics/page.tsx` |
| Most Persistent Exposures | Small | Low | Medium | New component |
| Replace PortfolioSection with new components | Medium | Low | High | `app/people/[slug]/page.tsx` |

**Phase 2 Total: ~4 weeks**

## Phase 3: Polish & Advanced Features (Weeks 8-10)

| Task | Effort | Risk | User Impact | Files |
|------|--------|------|-------------|-------|
| Mobile-responsive redesign | Large | Medium | High | All page files, global CSS |
| Intelligence Briefs (template-based) | Medium | Medium | Medium | New component, backend templates |
| Position Change Alerts | Large | High | Medium | Auth system, email infrastructure |
| Watchlist feature | Large | High | Medium | Auth system, user preferences |
| Accessibility audit (WCAG 2.1 AA) | Medium | Low | Medium | All components |
| API documentation (OpenAPI) | Small | Low | Low | FastAPI auto-docs |
| Animation refinement | Small | Low | Low | Framer Motion variants |

**Phase 3 Total: ~3 weeks**

---

## Migration Plan

### Database Migrations

1. **Phase 1:** Add indexes + denormalized fields (non-breaking)
2. **Phase 2:** Add `position_snapshots` table (non-breaking, new table only)
3. **Phase 2:** Modify `position_inference_engine.py` to write snapshots (breaking change — requires rebuild)

### Frontend Migrations

1. **Phase 1:** Add new pages alongside existing (no removals)
2. **Phase 1:** Update navbar (breaking — changes navigation)
3. **Phase 2:** Replace PortfolioSection (breaking — changes profile page)
4. **Phase 2:** Delete dead code files (non-breaking)

### Backend Migrations

1. **Phase 1:** Add new endpoints (non-breaking — additive)
2. **Phase 1:** Fix transparency pipeline (non-breaking — data fix)
3. **Phase 2:** Add snapshot writing to inference engine (non-breaking — additive)
4. **Phase 2:** Enrich position detail endpoint (breaking — changes response shape)

---

## Component Library Summary

| Component | Phase | New/Modified | Files |
|-----------|-------|-------------|-------|
| ConfidenceBadge | 1 | New | `components/confidence/confidence-badge.tsx` |
| ConfidenceBar | 1 | New | `components/confidence/confidence-bar.tsx` |
| PositionCard | 1 | New | `components/positions/position-card.tsx` |
| PoliticianCard | 1 | New | `components/people/politician-card.tsx` |
| EvidenceTimeline | 2 | New | `components/evidence/evidence-timeline.tsx` |
| ExplainabilityChain | 2 | New | `components/evidence/explainability-chain.tsx` |
| TransparencyScore | 1 | New | `components/confidence/transparency-score.tsx` |
| SectorBadge | 1 | New | `components/ui/sector-badge.tsx` |
| DisclosureCard | 1 | New | `components/trades/disclosure-card.tsx` |
| FilterBar | 1 | New | `components/ui/filter-bar.tsx` |
| DataTable | 1 | New | `components/ui/data-table.tsx` |
| TabGroup | 1 | New | `components/ui/tab-group.tsx` |
| Tooltip | 1 | New | `components/ui/tooltip.tsx` |
