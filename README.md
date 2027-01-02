# CarePulse — IT Support Incident Analytics

**Provisional academic research title:** *An Analysis of IT Support Ticket Reassignments, Reopenings, and Resolution Time*.

The title is provisional and requires faculty confirmation. CarePulse is a reproducible analytical prototype that helps inspect relationships between IT-support incident histories and observed resolution time using the public UCI Incident Management Process Enriched Event Log. It does not generate tickets or predict live incidents.

## Dataset and attribution

The source is the [UCI Incident Management Process Enriched Event Log](https://archive.ics.uci.edu/dataset/498/incident+management+process+enriched+event+log), DOI [10.24432/C57S4H](https://doi.org/10.24432/C57S4H), licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Citation: Amaral, C., Fantinato, M., & Peres, S. (2018). *Incident management process enriched event log* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C57S4H.

The source contains 141,712 event-log rows and 24,918 incident identifiers across 36 fields. The original archive is downloaded to `data/raw/` and preserved unchanged. Raw and prepared data are ignored by Git; the source details and preparation code are versioned. See [`data/raw/DATA_SOURCE.md`](data/raw/DATA_SOURCE.md) for field meanings, licence, retrieval date, and hash.


### Snapshot version note

The Kaggle “Incident Response Log” download is a smaller snapshot than the official UCI #498 archive checked on 25 December 2026. All 119,998 Kaggle event rows matched rows in UCI, while UCI contained 21,714 additional event rows and 4,149 additional incident IDs. The cited paper’s exact source snapshot has not been verified. CarePulse uses the official UCI archive described above; do not substitute the Kaggle snapshot when reproducing its analyses. The preparation command now verifies the ZIP and embedded CSV hashes (or the exact extracted CSV hash) before writing any processed files. The validation report records `source_identity_verified`, `raw_csv_sha256`, and the archive hash when applicable. See the CarePulse Research repository’s [dataset version audit](https://github.com/Lokrajjoshi/CarePulse-Research/blob/main/research/prior-art-method-comparison.md).

## Local setup

Use Python 3.12.10, as pinned in `.python-version`.

```powershell
cd "<CarePulse-project-folder>"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python scripts\download_uci_dataset.py
python -m src.data_preparation
python -m uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000>. On Windows, `START_CAREPULSE.ps1` installs requirements if needed, downloads/prepares the UCI data if missing, and starts the server.

To reproduce the derived files from the source archive:

```powershell
python -m src.data_preparation
```

The command writes `data/processed/incidents.csv`, `data/processed/events.csv`, and `data/processed/validation_report.json`. It prints row counts, missingness, final-state counts, and validation checks. These generated files are local and excluded from Git.

`preview-run.db` may remain as an ignored local legacy artifact from the retired synthetic preview. The active UCI application does not open or depend on it; it reads only the prepared files under `data/processed/`.

The downloader checks the archive SHA-256 against the cited source version recorded in `data/raw/DATA_SOURCE.md`; a changed archive is rejected so the project cannot silently analyse a different file under the same dataset number.

## Application sections

1. **Overview** — incident volume, median resolution duration, reassignment/reopening rates, raw source-flag counts, monthly arrivals, final state, and category comparisons.
2. **Ticket Explorer** — search by incident identifier, filter available source fields, paginate records, and inspect source-row timelines.
3. **Reassignment & Reopening** — count distributions and resolution-time comparisons, described as observed associations.
4. **Resolution Analysis** — resolution-time distributions, duration comparisons, and raw source-provided `made_sla` flag counts. Duration buckets are descriptive ranges, not invented organisational thresholds.
5. **Methodology & Dataset** — citation, licence, validation report, feature rules, limitations, and reproducibility steps.

## Preparation and measurement rules

## Research scope

- Primary outcome: observed resolution time.
- Secondary outcome: observed closure time.
- Main explanatory variables: reassignment and reopening counts.
- Comparison dimensions: priority, anonymised category, and anonymised assignment group.
- Supporting artefact: event-level incident timeline.
- Supporting limitation analysis: raw `made_sla` flag only.

- A source log row is not a unique incident. The preparation step derives one record per `number` while retaining the row-level history separately.
- Final status and final attributes come from the latest observed row ordered by `sys_updated_at`, `sys_mod_count`, then original CSV row position.
- `reassignment_count` and `reopen_count` are the maximum documented cumulative values across an incident’s event rows.
- `made_sla` is retained as the last known source-provided true/false/missing value. Published descriptions conflict, and the original ServiceNow schema is unavailable. CarePulse reports raw flag counts only: the field is not interpreted as SLA compliance, success, or breach and is not independently validated organisational SLA evidence.
- Resolution duration is `resolved_at - opened_at`; closure duration is `closed_at - opened_at`. Missing and negative durations are not imputed.
- Exact equal-valued source rows are retained. UCI notes that rows may be equal because the event log omits some process attributes; equal visible fields do not prove duplicate events.
- No ticket-creation prediction is trained or presented. Final-state and lifecycle attributes are retrospective outcomes and would leak future information into an intake-time model.

## Limitations

The dataset is anonymised historical data from one IT company’s ServiceNow-based incident process. The prepared `opened_at` values range from 29 February 2016 to 16 February 2017. All 24,918 incidents in this extract have a latest observed state marked `Closed`; this is the extract’s recorded end state, not proof every original service case closed, met SLA, or had a positive customer outcome. The dataset contains no customer conversation text, CSAT, DSAT, NPS, revenue, MRR, or intervention outcome. Missing source fields remain unknown. Group and category names are anonymised. Comparisons show associations, not causation, and results should not be generalised to all organisations.

## Tests

```powershell
python -m pytest -q
```

## Research documentation

- [Provenance and authenticity](research/PROVENANCE_AND_AUTHENTICITY.md)
- [Research question mapping](research/RESEARCH_QUESTION_MAPPING.md)
- [Reproducibility checklist](research/REPRODUCIBILITY_CHECKLIST.md)
- [Research evidence index](research/RESEARCH_EVIDENCE_INDEX.md)
- [Viva preparation](research/VIVA_PREPARATION.md)
- [Publication readiness checklist](research/PUBLICATION_READINESS_CHECKLIST.md)

Tests cover raw-to-incident aggregation, source-row preservation, reassignment/reopen logic, timestamp durations, filter behavior, KPI calculations, route rendering, and the absence of synthetic recovery or satisfaction outputs.

Documentation and analysis assets from the earlier CX demo prototype are kept only as a local, Git-ignored archive and are not part of this repository. They are historical material, not current application functionality or research evidence.

## Deployment

The Render build downloads the cited public archive and prepares the derived files before startup. The service is an academic analytics prototype, not an operational incident-management system. It does not connect to ServiceNow or other CRMs, ingest live incidents, or make automated support decisions.

## Export a filtered incident cohort

In Ticket Explorer, choose filters and select **Download matching incidents (CSV)**. The export includes all matching prepared incident rows across pages. The same filters are available at `/api/v1/exports/incidents.csv`, including `start` and `end` in YYYY-MM-DD format.

Missing values are blank. Spreadsheet formula-like text is prefixed with an apostrophe for safer opening in spreadsheet software, so use the prepared files for byte-level source comparisons. The export contains retrospective incident summaries, not raw event rows or intake-time predictions.

## Priority-stratified comparison

The Reassignment & Reopening page includes an exploratory table of closure time by recorded priority and cumulative reassignment band. The API exposes it as `priority_strata` in `/api/v1/analysis/reassignments`. Counts include all incidents in each group and medians use observed closure durations. Priority is the latest recorded value, and the comparisons do not establish causation.

The priority-stratified table also shows Q1 and Q3 closure durations, using linear interpolation. Its interval shows the middle half of observed durations. See the CarePulse Research repository's `priority-strata-spread.md` for independent validation and limits.


## Paired endpoint comparison

The Reassignment & Reopening page and `paired_endpoints` in `/api/v1/analysis/reassignments` compare opening-to-resolution and opening-to-closure medians on the same incidents. The table also reports the median of individual resolution-to-closure intervals, alongside paired sample sizes, unavailable endpoints and reversed chronology. It respects the existing filters. This is a descriptive measure of recorded timestamps, not customer waiting time or an explanation of the closure process. See `research/paired-endpoints.md` in the CarePulse Research repository for source verification and independent reconstruction.


### Closure interval distribution

The paired endpoint analysis reports five nonoverlapping resolution-to-closure bands (0–<24, 24–<119, 119–<121, 121–<168 and 168+ hours), with counts and percentages using paired incidents. The 119–121 hour window is exploratory, based on the earlier observed median near five days, not a confirmed service policy. The API includes `lag_bucket_edges_hours`, `lag_bucket_rule` and per-row `lag_bucket_counts`.


### Opening-quarter coverage

The Reassignment & Reopening page and API expose `closure_lag_quarters`, separating near-five-day and seven-day-plus intervals by incident opening quarter. It lists paired sample size and unavailable or reversed endpoints for each period. This gives time context for the overall interval distribution without inferring a policy change.


### Within-quarter reassignment check

`closure_lag_quarter_reassignment` breaks the recorded closure interval into opening-quarter and cumulative reassignment cells. Counts, paired denominators and unavailable/reversed endpoints show whether differences in the overall quarter table persist within the recorded bands. This remains a descriptive case-mix check.


### Download the quarter comparison

The Reassignment & Reopening page offers **Download this comparison (CSV)**. It exports the same opening-quarter × reassignment cells as the filtered dashboard and `closure_lag_quarter_reassignment` API response, including incident counts, valid paired denominators, unavailable/reversed endpoints, near-five-day and seven-day-plus counts, and percentages calculated over valid pairs (blank when there are none). Date and other active filters carry into the export. The research repository provides an independent check of the unfiltered export against the prepared incident table.


### Prepared file integrity

The preparation report records SHA-256 fingerprints of both derived CSV files. The app checks these fingerprints and the pinned source identity before loading analysis data. If either prepared file changes or the report predates this check, run `python -m src.data_preparation` again. These checks detect accidental changes to local files; the report and files reside together and are not an adversarial security signature.


The loader also reconciles the two prepared tables: row totals must match the report, incident IDs must be unique, event IDs must belong to an incident, and each incident's `event_count` must equal its event rows. This catches inconsistent outputs even when file fingerprints are recalculated.
