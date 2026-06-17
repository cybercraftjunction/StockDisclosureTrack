# Congressional Exposure Inference Engine — Final Product Architecture Validation Audit

## Executive Assessment

| Dimension | Score /10 | Notes |
|-----------|-----------|-------|
| Mission Alignment | 8 | Most features reinforce the inference mission; a few drift toward portfolio tracker territory |
| Data Readiness | 6 | Core position/evidence data exists; historical snapshots, exposure aggregation, and transparency metrics need work |
| UX Readiness | 7 | Strong structural redesign; explainability chain needs more prominent placement |
| Engineering Feasibility | 7 | Most MVP features are buildable with existing schema; 5 new endpoints needed, 1 new table |
| Explainability | 8 | Evidence Explorer and Confidence Breakdown are well-designed; chain needs minor backend enrichment |
| Long-Term Scalability | 7 | Architecture is sound; snapshot history is the biggest scalability gap |

**Overall: 7.2 / 10** — Strategically strong redesign with manageable data gaps.

---

## Navigation Validation

### Structure A: Redesign Spec (4 primary)

| Section | Route | Strategic Importance | User Value | Mission Alignment | Data Readiness | Engineering Complexity | Classification |
|---------|-------|---------------------|------------|-------------------|----------------|----------------------|----------------|
| Dashboard | `/` | High | High | High | Ready | Low | **Core** |
| Exposure | `/exposure-explorer` | High | High | High | Needs new endpoint | Medium | **Core** |
| Individuals | `/people` | High | High | High | Ready | Low | **Core** |
| Analytics | `/analytics` | Medium | Medium | Medium | Needs new queries | Medium | **Important** |
| Methodology | `/methodology` | Medium | Medium | High | Content only | Low | **Important** |

### Structure B: Audit Document (6 primary)

| Section | Route | Strategic Importance | User Value | Mission Alignment | Data Readiness | Engineering Complexity | Classification |
|---------|-------|---------------------|------------|-------------------|----------------|----------------------|----------------|
| Overview | `/` | High | High | High | Ready | Low | **Core** |
| Exposures | `/exposures` | High | High | High | Needs new endpoint | Medium | **Core** |
| Individuals | `/people` | High | High | High | Ready | Low | **Core** |
| Disclosures | `/trades` | Medium | Medium | Low | Ready | Low | **Optional** |
| Analytics | `/analytics` | Medium | Medium | Medium | Needs new queries | Medium | **Important** |
| Methodology | `/methodology` | Medium | Medium | High | Content only | Low | **Important** |

### Recommendation: Hybrid (5 primary)

**Best structure:**

```
Primary Navigation (5 items):
├── Overview (Dashboard) — Intelligence summary
├── Exposures (Exposure Explorer) — Stock → Politicians
├── Individuals — Politician discovery
├── Disclosures — Raw trade feed (retained, demoted)
└── Analytics — Aggregate intelligence

Secondary:
└── Methodology — Linked from footer + tooltips
```

**Why keep Disclosures as a primary nav item:**

1. **Power users need it.** Researchers, journalists, and data analysts want to scan raw trades without navigating through individuals.
2. **It's the input to inference.** The platform's story is Disclosure → Evidence → Inference. Showing the raw input reinforces trust.
3. **Low engineering cost.** The page already exists and works well. Removing it saves nothing and loses a power-user workflow.
4. **Demote, don't remove.** Move it to position 4 (after Analytics) to signal it's supplementary, not primary. The nav order communicates priority: Dashboard > Exposures > Individuals > Disclosures > Analytics.

**Why NOT keep it in the redesign spec's 4-item nav:**

The redesign spec argues "a full-page trade feed is not a primary user workflow for an inference engine." This is partially true for casual users, but false for the platform's most valuable users (journalists, researchers, opposition researchers). Removing it forces these users to use the Exposure Explorer or Individual profiles, which are slower workflows for "show me all trades in the last week."

---

## Homepage Validation

### Section 1: Hero Mission Statement

| Criterion | Assessment |
|-----------|------------|
| Data exists? | No data needed — static content |
| Can build today? | Yes |
| Reinforces mission? | Yes — declares the product purpose immediately |
| Communicates unique value? | Yes — "Congressional Exposure Inference Engine" is distinctive |
| More valuable than space? | Yes — first-time visitor orientation is critical |
| **Classification** | **Must Have** |

### Section 2: What Changed This Week

| Criterion | Assessment |
|-----------|------------|
| Data exists? | **Partially.** `inferred_positions` has `recalculated_at` and `updated_at`, but the engine deletes+recreates on every run, so `created_at` resets. No historical snapshot table exists to compute diffs. |
| Can build today? | **No.** Requires a new `position_snapshots` table or change log. Without it, we cannot compute "new positions" or "confidence changes" vs. prior week. |
| Reinforces mission? | Yes — shows the engine is actively working |
| Communicates unique value? | Yes — no other platform shows inferred position changes |
| More valuable than space? | Yes — this is the most actionable intelligence on the platform |
| **Classification** | **Must Have** (but requires Phase 2 backend work) |

**Recommendation:** Build the MVP version using `recalculated_at` as a proxy (positions recalculated in the last 7 days). Add a proper snapshot table in Phase 2 for accurate diffs.

### Section 3: High-Confidence Exposures

| Criterion | Assessment |
|-----------|------------|
| Data exists? | Yes — `inferred_positions.confidence_score` + `status` |
| Can build today? | Yes — simple query: `WHERE confidence_score >= 80 ORDER BY confidence_score DESC` |
| Reinforces mission? | Yes — demonstrates the inference engine's strongest outputs |
| Communicates unique value? | Yes — "these are the positions we're most certain about" |
| More valuable than space? | Yes — provides trustworthy starting points |
| **Classification** | **Must Have** |

### Section 4: Transparency Scoreboard

| Criterion | Assessment |
|-----------|------------|
| Data exists? | **Partially.** `individuals.transparency_score` exists but is denormalized and can be stale (only updated by `rebuild_analytics_metrics` script). All current values show 100 (the script may not have been run with sufficient data). |
| Can build today? | Yes, but values may be inaccurate. The formula (`100 * (1 - min(avg_lag / 45, 1.0))`) is correct; the data pipeline needs to run `refresh_individual_metrics` after each sync. |
| Reinforces mission? | Yes — accountability is a core product value |
| Communicates unique value? | Yes — no other platform scores congressional transparency |
| More valuable than space? | Yes — reinforces the public-interest mission |
| **Classification** | **Must Have** (fix data pipeline first) |

**Fix required:** Call `refresh_individual_metrics` for each individual after every trade sync. Currently it's only called by the manual `rebuild_analytics_metrics` script.

### Section 5: Sector Intelligence

| Criterion | Assessment |
|-----------|------------|
| Data exists? | Yes — join `inferred_positions` → `assets` → `sectors` |
| Can build today? | Yes — aggregation query on existing tables |
| Reinforces mission? | Moderately — sector view is useful but secondary to position-level intelligence |
| Communicates unique value? | Moderately — useful context but not the core story |
| More valuable than space? | Yes, if kept compact (sidebar, not full-width) |
| **Classification** | **Should Have** |

### Section 6: Recently Disclosed

| Criterion | Assessment |
|-----------|------------|
| Data exists? | Yes — `trades` table with full details |
| Can build today? | Yes — already implemented on current overview |
| Reinforces mission? | Moderately — raw trades are the input, not the output |
| Communicates unique value? | Low — other platforms (CapitolTrades) already show this |
| More valuable than space? | Marginal — useful but not differentiated |
| **Classification** | **Should Have** (compact, bottom of page) |

---

## Individuals Experience Validation

### Features Assessment

| Feature | Real Value | Vanity/Misleading | Supports Discovery | Recommendation |
|---------|-----------|-------------------|-------------------|----------------|
| Search | High | — | Yes | Keep |
| Chamber Filter | High | — | Yes | Keep |
| Party Filter | Medium | — | Yes | Keep |
| State Filter | Low | — | Marginal | Keep (low cost) |
| Sort by Transparency | High | — | Yes | Keep |
| Sort by Avg Lag | High | — | Yes | Keep |
| Sort by Trade Count | Medium | — | Yes | Keep |
| Sort by Avg Confidence | Medium | — | Yes | Keep |
| Activity Rankings | Medium | Partially | Yes | Keep, but define "activity" clearly |
| Transparency Rankings | High | — | Yes | Keep |
| Exposure Counts | Low | **Vanity metric** | No | **Remove** — "8 positions" tells you nothing about quality |
| Interest Score (composite) | Medium | Potentially misleading | Marginal | **Defer** — formula is arbitrary; let users sort by real metrics instead |

### Recommendations

1. **Remove Exposure Counts from cards.** "8 positions" is not actionable. Replace with "Top Sector: Technology" or "Avg Confidence: 72%" — metrics that help users decide whether to investigate.
2. **Defer Interest Score.** The proposed formula (`trade_count * 0.3 + avg_confidence * 0.3 + ...`) is arbitrary and hard to explain. Users should sort by actual metrics (transparency, lag, trade count, confidence) rather than a composite score. If a composite is needed later, it should be derived from user behavior, not hardcoded weights.
3. **Keep all sorting options.** They're low-cost and high-value for different user types.
4. **Default sort: Transparency Score descending.** This reinforces the accountability mission and gives users the most interesting politicians first.

---

## Profile Page Validation

### Section Assessment

| Section | User Value | Data Available | Mission Alignment | Engineering Effort | Maintainability | Classification |
|---------|-----------|---------------|-------------------|-------------------|-----------------|----------------|
| Identity | High | Yes | High | Low | High | **Required** |
| Exposure Summary (3 KPIs) | High | Yes | High | Low | High | **Required** |
| Sector Breakdown (donut) | Medium | Yes (join) | Medium | Low | High | **Recommended** |
| Likely Active Exposures (table) | High | Yes | High | Low | High | **Required** |
| Evidence Explorer (cards) | High | Partially (needs disclosure join) | **Very High** | Medium | High | **Required** |
| Disclosure Timeline | High | Yes | Medium | Low | High | **Required** |
| Transparency Metrics | Medium | Yes | Medium | Low | High | **Recommended** |
| Intelligence Brief | Medium | **Partially** (explanation exists, but not formatted as a "brief") | Medium | Medium | Low | **Optional** |

### Key Findings

1. **Evidence Explorer needs backend enrichment.** The `get_positions_with_evidence` endpoint returns `disclosure_id` but NOT the actual Trade/Filing objects. To show the full explainability chain (Position → Evidence → Disclosure → Filing), the endpoint needs to join `PositionEvidence.disclosure` → `Trade` → `Filing`.

2. **Intelligence Brief is over-engineered.** The backend already returns `explanation.why_active` and `explanation.why_not` as plain strings. Formatting these as a "brief" is a frontend-only task — no new backend work needed. But the content is already present in the Evidence Explorer, so a separate "brief" section may be redundant.

3. **Transparency Metrics on the profile page are redundant with the homepage scoreboard.** Keep them (they're low-cost), but don't give them a full section — a small inline metric in the KPI row is sufficient.

---

## Exposure Explorer Validation

| Criterion | Assessment |
|-----------|------------|
| Highest-value new feature? | **Yes.** "Who holds NVDA?" is the second-most-common query after "What does Pelosi hold?" |
| Current data supports it? | **Partially.** `GET /trades?ticker=NVDA` returns raw trades. A new endpoint is needed to aggregate `inferred_positions` by ticker across all politicians. |
| Easy to understand? | Yes — stock → politicians is intuitive |
| Reinforces inference model? | Yes — shows that the engine can be queried from either direction |
| Likely to become primary nav? | **Yes** — it will be one of the top 2-3 pages by traffic |
| **Classification** | **MVP** — new endpoint needed, but straightforward |

**Backend requirement:** `GET /api/v1/exposure/{ticker}` that queries `InferredPosition` filtered by ticker, joined with `Individual` for name/party/state, sorted by confidence descending.

**Estimated effort:** 1 day backend, 2 days frontend = 3 days total.

---

## Analytics Validation

| Module | Purpose | User Value | Data Available | Engineering Effort | Strategic Importance | Visualization | Classification |
|--------|---------|-----------|---------------|-------------------|---------------------|---------------|----------------|
| Confidence Distribution | Show engine output quality | Medium | Yes | Low | Medium | Histogram | **Useful** |
| Disclosure Lag Distribution | Show congressional accountability | High | Yes | Low | High | Histogram with color | **Essential** |
| Sector Concentration | Show which sectors Congress trades | Medium | Yes | Low | Medium | Horizontal bar chart | **Useful** |
| Exposure Concentration | Show which stocks are most held | High | Needs new query | Medium | High | Treemap or bar chart | **Essential** |
| Most Active Traders | Show who trades most | Medium | Yes | Low | Low | Ranked list | **Nice-to-Have** |
| Most Persistent Exposures | Show longest-held positions | Medium | Yes (compute from `first_seen` span) | Low | Medium | Ranked list | **Useful** |
| Transparency Rankings | Show who discloses promptly | High | Yes (fix pipeline) | Low | High | Ranked list with bars | **Essential** |
| Transparency Laggards | Show who discloses slowly | High | Yes (fix pipeline) | Low | High | Ranked list with bars | **Essential** |

### Recommendations

1. **Merge Most Active Traders into the Individuals page** (as a sort option) rather than giving it a full analytics module. It's not analytics — it's a filtered view of individuals.
2. **Merge Most Persistent Exposures into the Exposure Explorer** (as a "longest-held" sort option). Same reasoning.
3. **Keep Confidence Distribution** — it's the only way to evaluate engine output quality at scale.
4. **Keep Exposure Concentration** — "which stocks does Congress hold most?" is a high-value question.

---

## Explainability Validation

### Current State

The redesign proposes explainability on:
- Profile page: Evidence Explorer tab + Evidence Timeline
- Position detail page: Confidence Breakdown + Explainability Chain + Evidence Timeline + Human Explanation

### Assessment

| Criterion | Assessment |
|-----------|------------|
| Visible enough? | **Partially.** Explainability is buried in the "Positions" tab and the position detail page. It should be visible on the homepage (High-Confidence Exposures should show evidence count). |
| Which pages should feature it? | Homepage (evidence count on exposure cards), Profile (Evidence tab), Position Detail (full chain) |
| Which pages underutilize it? | Analytics (no explainability metrics), Individuals (no evidence summary on cards) |
| Could it be the primary differentiator? | **Yes.** No other congressional trading platform offers position → evidence → disclosure → filing traceability. |

### Recommendations

1. **Add evidence count to High-Confidence Exposure cards on homepage.** "6 supporting disclosures" is a quick trust signal.
2. **Add a mini confidence breakdown to Position Summary Table rows.** Not the full 5-component breakdown — just the score + status badge.
3. **Make the Explainability Chain the first thing users see on the Position Detail page.** It should be above the fold, not below the Confidence Breakdown.
4. **Add an "Explainability Score" to the Analytics page.** What percentage of positions have full evidence chains? This measures engine quality.

---

## Data Dependency Audit

| Feature | Data Exists | Missing Data | Complexity | Risk | Recommendation |
|---------|------------|-------------|-----------|------|----------------|
| Sector Analytics | Yes (`sectors`, `sector_mappings`, `assets`) | Nothing missing | Low | Low | Build now |
| Sector Breakdown (per-politician) | Yes (join `inferred_positions` → `assets` → `sectors`) | Nothing missing | Low | Low | Build now |
| Exposure Explorer | Partially (`inferred_positions` exists, no ticker aggregation endpoint) | New endpoint: `GET /api/v1/exposure/{ticker}` | Medium | Low | Build now |
| Confidence Distribution | Yes (`inferred_positions.confidence_score`) | New aggregation query | Low | Low | Build now |
| Transparency Metrics | Partially (`transparency_score` exists but stale) | Fix `refresh_individual_metrics` to run after each sync | Low | Medium | Fix pipeline first |
| Most Persistent Exposures | Yes (`inferred_positions.first_seen` + `last_seen`) | Compute span in query | Low | Low | Build now |
| Intelligence Briefs | Partially (`explanation` exists as plain strings) | Format as structured brief | Low | Low | Build now |
| Disclosure Timeline | Yes (`trades` table) | Nothing missing | Low | Low | Build now |
| Activity Rankings | Yes (`trades` count per individual) | Nothing missing | Low | Low | Build now |
| What Changed This Week | **No** | **New table: `position_snapshots` or change log** | **High** | **High** | **Defer to Phase 2** |

### Critical Gap: Position History

The biggest data gap is the lack of position history. The inference engine deletes and recreates all positions on every run, overwriting previous values. This means:

- We cannot compute "what positions are new this week"
- We cannot compute "confidence increased for X"
- We cannot show position change over time

**Solutions (in order of complexity):**

1. **Simplest (MVP):** Use `recalculated_at` as a proxy. Positions recalculated in the last 7 days are "recently updated." Not accurate for diffs, but better than nothing.
2. **Better (Phase 2):** Add a `position_snapshots` table that stores `(politician_id, ticker, confidence_score, status, snapshot_date)` on each inference run. This enables diff computation.
3. **Best (Phase 3):** Add a `position_changelog` table that stores `(politician_id, ticker, field, old_value, new_value, changed_at)` on each inference run. This enables precise change tracking.

---

## MVP vs Future Roadmap

### MVP (Weeks 1-3)

Features buildable immediately with existing data:

| Feature | Pages | Backend | Frontend |
|---------|-------|---------|----------|
| Hero Mission Statement | Homepage | None | 0.5 day |
| High-Confidence Exposures | Homepage | New query (1 day) | 1 day |
| Transparency Scoreboard | Homepage | Fix pipeline (1 day) | 0.5 day |
| Recently Disclosed | Homepage | None (exists) | 0.5 day |
| Sector Intelligence | Homepage | None (exists) | 1 day |
| Individuals filters/sorting | Individuals | None (exists) | 1 day |
| Profile KPI cards | Profile | None (exists) | 0.5 day |
| Position Summary Table | Profile | None (exists) | 1 day |
| Disclosure Timeline | Profile | None (exists) | 0.5 day |
| Confidence Distribution | Analytics | New query (0.5 day) | 1 day |
| Lag Distribution | Analytics | None (exists) | 1 day |
| Sector Intelligence | Analytics | None (exists) | 0.5 day |
| Transparency Leaderboard | Analytics | Fix pipeline (done above) | 0.5 day |
| Methodology Page | Methodology | None (static content) | 1 day |
| Exposure Explorer | Exposure Explorer | New endpoint (1 day) | 2 days |
| Update navigation | Navbar | None | 0.5 day |
| Add tooltips | Global | None | 1 day |
| **Total** | | **~4 days** | **~13 days** |

**MVP Total: ~3 weeks (1 frontend dev)**

### Phase 2 (Weeks 4-7)

Requires enrichment or new backend work:

| Feature | Effort | Dependency |
|---------|--------|-----------|
| Position Snapshots table | 3 days | New migration + inference engine modification |
| What Changed This Week | 2 days | Position Snapshots |
| Explainability Chain (full: Position → Evidence → Disclosure → Filing) | 3 days | Backend: join PositionEvidence → Trade → Filing |
| Position Detail page redesign | 3 days | Explainability Chain endpoint |
| Compare Mode (2+ politicians) | 2 days | Frontend only |
| Exposure Concentration chart | 1 day | New aggregation query |
| Most Persistent Exposures | 1 day | Compute span in query |
| Interest Score (if desired) | 1 day | Composite metric |

### Phase 3 (Weeks 8-10)

Requires advanced analytics or external data:

| Feature | Effort | Dependency |
|---------|--------|-----------|
| Intelligence Briefs (auto-generated summaries) | 3 days | LLM integration or template engine |
| Position change alerts | 5 days | Auth system + email/push infrastructure |
| Watchlist feature | 5 days | Auth system + user preferences table |
| Mobile-responsive redesign | 5 days | CSS + component refactoring |
| Accessibility audit (WCAG 2.1 AA) | 2 days | Testing tools |
| API documentation | 2 days | OpenAPI spec |

### Remove

| Feature | Why Remove |
|---------|-----------|
| Portfolio tracker features (performance tracking, win rate) | Conflicts with inference engine mission |
| Net worth estimation | Not the platform's purpose |
| Stock picker / recommendation features | Not the platform's purpose |
| "Tracked Individuals: 134" as standalone KPI | Vanity metric, not insightful |
| "Top Sector: Technology" as standalone card | Trivially obvious |
| "Trending Individuals" with undefined trending | Misleading without definition |

---

## Product Strategy Assessment

### What is the platform's strongest differentiator?

**Explainability.** No other congressional trading platform can trace a position back to its source evidence and filing. CapitolTrades shows raw trades. Quiver Quantitative shows aggregate data. Dataroma shows hedge fund holdings. None of them say "we inferred this position, here's why, and here's the proof."

### What should be the primary object in the product?

**Exposure.** Not Politician, not Stock, not Disclosure, not Evidence.

An **Exposure** is the intersection of a Politician and a Stock, with a Confidence score and Evidence chain. It is the atomic unit of intelligence on the platform. Every page should ultimately surface exposures:

- Homepage: High-Confidence Exposures
- Exposure Explorer: Stock → Exposures
- Individuals: Politician → Exposures
- Profile: Politician's Exposures
- Position Detail: Single Exposure with full chain

The Exposure is what the engine produces. It is the output, not the input.

### What should users remember after leaving the platform?

> "I can look up any politician and see exactly which stocks they're likely exposed to, with evidence."

Not: "I can see congressional trades."
Not: "I can compare politicians."
Not: "I can see sector breakdowns."

The memory is: **evidence-backed exposure inference**.

### What is the single highest-value feature to build next?

**The Explainability Chain on the Position Detail page** (Position → Evidence → Disclosure → Filing).

This is the feature that proves the platform works. Without it, the confidence score is just a number. With it, the score is a verifiable claim. Every other feature supports this one.

### What is the biggest product risk?

**Stale or inaccurate data.** The transparency scores are currently all 100. The position inference engine overwrites everything on each run, losing history. If users see "Transparency: 100" for every politician, they'll distrust the entire platform.

**Mitigation:** Fix the data pipeline immediately (call `refresh_individual_metrics` after each sync). Add position snapshots for history. Never show a metric you can't explain.

---

## Top 10 Strategic Risks

| # | Risk | Severity | Likelihood | Impact | Mitigation |
|---|------|----------|-----------|--------|-----------|
| 1 | Transparency scores are stale/all-100 | Critical | **Already happening** | Destroys trust | Fix pipeline: call `refresh_individual_metrics` after each sync |
| 2 | No position history — can't show changes | High | **Already happening** | "What Changed" feature impossible | Add `position_snapshots` table in Phase 2 |
| 3 | Explainability chain broken (evidence → disclosure not joined) | High | **Already happening** | Core differentiator doesn't work | Add `joinedload` to evidence query |
| 4 | Users don't understand what "confidence" means | High | Probable | Trust erosion | Methodology page + tooltips (MVP) |
| 5 | Exposure Explorer becomes primary nav but data is thin | Medium | Possible | User disappointment | Launch with raw trades + positions, enhance over time |
| 6 | Mobile experience is poor | Medium | Probable | Excludes 40%+ of users | Phase 3 mobile redesign |
| 7 | "Position Changes" feature requires new infrastructure | Medium | Certain | Delays most actionable feature | MVP proxy (recalculated_at), proper solution in Phase 2 |
| 8 | Intelligence Briefs require LLM integration | Low | Possible | Scope creep | Defer to Phase 3, use template-based briefs initially |
| 9 | Users compare to Bloomberg/Koyfin and find us lacking | Low | Probable | Perception problem | Position as "inference engine" not "dashboard" — different category |
| 10 | Data source (CapitolTrades) changes API or goes down | Low | Possible | Platform goes stale | Add SEC EDGAR as secondary source, monitor freshness |

---

## Recommended MVP

### Pages

1. **Homepage** — Hero + High-Confidence Exposures + Transparency Scoreboard + Sector Intelligence + Recently Disclosed
2. **Exposure Explorer** — Search by ticker, see exposed politicians with confidence scores
3. **Individuals** — Filterable, sortable grid of politician cards
4. **Profile** — Identity + KPIs + Position Summary Table + Disclosure Timeline + Evidence tab
5. **Position Detail** — Confidence Breakdown + Explainability Chain + Evidence Timeline + Human Explanation
6. **Analytics** — Confidence Distribution + Lag Distribution + Sector Intelligence + Transparency Leaderboard
7. **Methodology** — Static content explaining the inference engine

### Widgets

- ConfidenceBar (color-coded progress bar)
- ConfidenceBreakdown (5-component visual scorecard)
- EvidenceTimeline (vertical timeline)
- ExplainabilityChain (flow diagram: Position → Evidence → Disclosure → Filing)
- PositionCard (status + confidence + evidence preview)
- PoliticianCard (name + party + transparency + lag + top sector)
- LagBar (color-coded disclosure lag)
- FilterBar (reusable filter component)
- DataTable (sortable, sticky headers)

### Workflows

1. **First visit:** See hero → understand mission → click "Explore Exposures" or "See How It Works"
2. **Stock lookup:** Search "NVDA" → see all exposed politicians → click politician → see evidence chain
3. **Politician investigation:** Browse Individuals → filter by chamber → click politician → review positions → click position → trace evidence to filing
4. **Accountability check:** See Transparency Scoreboard → click laggard → review disclosure timeline

---

## Recommended Phase 2

1. Position Snapshots table + "What Changed This Week" feature
2. Full Explainability Chain backend (join evidence → disclosure → filing)
3. Compare Mode (side-by-side politician comparison)
4. Exposure Concentration chart (most-held stocks across Congress)
5. Most Persistent Exposures (longest-held positions)
6. Fix data pipeline (auto-refresh transparency scores after sync)

---

## Recommended Phase 3

1. Intelligence Briefs (auto-generated summaries, template-based initially)
2. Position Change Alerts (email/push notifications)
3. Watchlist feature (user-saved politicians/tickers)
4. Mobile-responsive redesign
5. Accessibility audit (WCAG 2.1 AA)
6. API documentation + developer portal
7. SEC EDGAR integration expansion (more insiders)

---

## Final Product Architecture

```
Navigation Tree
├── / (Overview — Intelligence Dashboard)
│   ├── Hero Mission Statement
│   ├── High-Confidence Exposures
│   ├── Transparency Scoreboard
│   ├── Sector Intelligence (sidebar)
│   └── Recently Disclosed (compact)
│
├── /exposures (Exposure Explorer — Stock → Politicians)
│   ├── Search Bar
│   ├── Results Header
│   ├── Politician Table
│   ├── Sector Cross-Exposure
│   └── Recent Disclosures for Ticker
│
├── /people (Individuals — Discovery Engine)
│   ├── Filters (Chamber, Party, State, Sort)
│   ├── Politician Cards Grid
│   └── Table View Toggle
│
├── /people/[slug] (Profile — Inference Detail)
│   ├── Identity Section
│   ├── KPI Cards (Active Exposures, Avg Confidence, Avg Lag)
│   └── Tabs
│       ├── Overview (Sector Breakdown + Position Summary Table)
│       ├── Positions (Position Cards with Evidence Preview)
│       ├── Disclosures (Trade History Table)
│       └── Evidence (Evidence Timeline)
│
├── /people/[slug]/positions/[ticker] (Position Detail — Evidence Chain)
│   ├── Position Header
│   ├── Confidence Breakdown
│   ├── Explainability Chain (Position → Evidence → Disclosure → Filing)
│   ├── Evidence Timeline
│   └── Human Explanation
│
├── /disclosures (Trade Feed — Raw Disclosures)
│   ├── Filters
│   └── Trade Table
│
├── /analytics (Analytics — Intelligence Dashboard)
│   ├── KPI Cards
│   ├── Confidence Distribution
│   ├── Disclosure Lag Distribution
│   ├── Sector Intelligence
│   ├── Exposure Concentration
│   ├── Transparency Leaderboard
│   └── Transparency Laggards
│
└── /methodology (How Inference Works)
    ├── Overview
    ├── Inference Pipeline
    ├── Confidence Score Breakdown
    ├── Position Status Definitions
    ├── Evidence Types
    ├── Data Sources
    └── Limitations & Disclaimers
```

### Backend Endpoints Required

| Method | Path | Purpose | Phase |
|--------|------|---------|-------|
| `GET` | `/api/v1/exposure/{ticker}` | Stock → Politicians aggregation | MVP |
| `GET` | `/api/v1/positions/changes` | Position diffs over time | Phase 2 |
| `GET` | `/api/v1/positions/high-confidence` | Top positions by confidence | MVP |
| `GET` | `/api/v1/analytics/confidence-distribution` | Histogram data | MVP |
| `GET` | `/api/v1/analytics/lag-distribution` | Histogram data | MVP |
| `GET` | `/api/v1/analytics/exposure-concentration` | Most-held stocks | Phase 2 |
| `POST` | `/api/v1/politicians/{slug}/positions/{ticker}/chain` | Full explainability chain | Phase 2 |

### Database Changes Required

| Change | Phase | Purpose |
|--------|-------|---------|
| Add `position_snapshots` table | Phase 2 | Track position history for change detection |
| Add `refresh_individual_metrics` to sync pipeline | MVP | Fix stale transparency scores |
| Add `joinedload(PositionEvidence.disclosure)` to evidence query | MVP | Enable explainability chain |
