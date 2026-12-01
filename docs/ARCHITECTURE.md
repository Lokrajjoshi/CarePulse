# CarePulse — IT Support Incident Analytics

**Provisional academic research title:** *An Analysis of IT Support Ticket Reassignments, Reopenings, and Resolution Time*. This title requires faculty confirmation.

CarePulse is a local academic analysis of the UCI Incident Management Process Enriched Event Log (#498). The current application is a five-section FastAPI and Jinja interface. It uses pandas for reproducible event-to-incident derivation and descriptive analysis; it does not require an operational database, CRM, customer-data connection, or model service.

```mermaid
flowchart LR
  UCI[Original UCI ZIP] --> P[Validation and preparation]
  P --> E[Derived event rows]
  P --> I[One row per incident]
  E --> T[Incident source timeline]
  I --> A[Descriptive analytics and filters]
  T --> X[Ticket Explorer]
  A --> V[Overview, reassignment, SLA views]
  M[Source metadata and validation report] --> D[Methodology and Dataset]
```

## Data flow

1. `scripts/download_uci_dataset.py` retrieves the published ZIP and validates the expected CSV member.
2. `src/data_preparation.py` reads the archive without rewriting it; validates required columns; preserves source row order; parses dates, booleans, and cumulative counts; and records missingness and invalid values.
3. The pipeline writes `incidents.csv`, `events.csv`, and `validation_report.json` under `data/processed/`. These generated files are excluded from Git.
4. `src/research_analytics.py` loads the prepared files, applies shared filters, calculates observed rates and duration summaries, and returns values to the pages and read-only API.
5. `app/main.py` serves the five research pages, source-grounded incident APIs, and `/health`. If preparation has not run, the app shows setup instructions and does not synthesize replacement records.

## Incident derivation

Each `number` becomes one incident record. Event rows are ordered by `sys_updated_at`, `sys_mod_count`, then original source row. Latest-row attributes describe the final observed state; cumulative reassignment and reopen counts use their maximum observed values; the source-provided `made_sla` flag uses its last known raw value. Published field descriptions conflict, so the application does not interpret this flag as compliance, success, or breach and does not treat it as independently validated organisational SLA evidence. Resolution and closure duration are separate timestamp differences. Equal-valued event rows remain in the derived event history.

## Research and deployment boundaries

The source is historical, anonymised data from one IT organisation’s ServiceNow-based incident process. Its locally observed `opened_at` range is 29 February 2016–16 February 2017. Lifecycle outcomes are retrospective and are not presented as intake-time predictions. Comparisons are descriptive associations, not causal effects. There are no customer satisfaction, sentiment, revenue, intervention, or live-telemetry fields in the current application.

The Render build prepares the public source at deploy time. A deployed instance is still a research prototype, not a live incident-management service. It has no organisation identity boundary, private production dataset, operational CRM integration, or reliability controls for business-critical use.
