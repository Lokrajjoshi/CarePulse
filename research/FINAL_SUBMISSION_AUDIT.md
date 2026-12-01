# CarePulse Final MCA Submission Audit

**Application:** CarePulse — IT Support Incident Analytics
**Provisional research title:** *An Analysis of IT Support Ticket Reassignments, Reopenings, and Resolution Time*
**Audited repository commit:** `90e8fd4`

This audit records the current submission-readiness state. The academic title remains provisional and requires faculty confirmation.

## Project identity and provenance

CarePulse is a reproducible analytical prototype built around the official public UCI Incident Management Process Enriched Event Log, Dataset #498.

- DOI: `10.24432/C57S4H`
- Licence: CC BY 4.0
- Attributes: 36
- Source event rows: 141,712
- Incident identifiers/derived incident records: 24,918
- Raw archive SHA-256: `6294E29A311647306BFDFC85783F7DF66517C197B9CD49AA5EE36BA9C525D1D6`
- Source: <https://archive.ics.uci.edu/dataset/498/incident+management+process+enriched+event+log>

The UCI records are public source evidence. The CarePulse preparation pipeline, event-to-incident aggregation, descriptive analytics, interface, filters, search, timelines, tests, documentation, and deployment configuration are the student’s original implementation around that source. No Dell records, confidential data, or private company outcomes are used.

## Technology stack

- Python 3.12.10
- pandas for preparation and tabular descriptive analysis
- FastAPI and Uvicorn for the web application and read-only APIs
- Jinja templates and CSS for the interface
- pytest for automated tests
- Render configuration for reproducible build-time data preparation and service startup

## Processing workflow

1. Download the official UCI archive with `scripts/download_uci_dataset.py`.
2. Validate the expected archive member and SHA-256 hash.
3. Read source event rows without rewriting the raw archive.
4. Preserve event history and source-row order information.
5. Order rows by `sys_updated_at`, `sys_mod_count`, and original source-row position.
6. Derive one incident-level record per valid incident identifier.
7. Use the latest observed row for final state and selected final attributes.
8. Retain maximum documented cumulative reassignment and reopening counts.
9. Calculate observed resolution and closure durations from timestamps.
10. Preserve missing and invalid values as unknown rather than inventing replacements.
11. Write generated files under `data/processed/`.

## Analytical methods and metrics

CarePulse uses deterministic grouping, sorting, filtering, counts, rates, medians, distributions, group comparisons, and timestamp arithmetic. It does not use AI, machine learning, prediction, sentiment analysis, or causal modelling.

Primary outcome: observed resolution time, `resolved_at - opened_at`. Secondary outcome: observed closure time, `closed_at - opened_at`.

Main explanatory measures are maximum recorded `reassignment_count` and `reopen_count` per incident. Comparison dimensions are priority, anonymised category, and anonymised assignment group.

The source-provided `made_sla` field is retained only as a raw last-known true/false/missing flag. It is not treated as confirmed SLA success, confirmed SLA breach, or independently validated organisational SLA evidence.

## Validation evidence

- Raw archive hash verification is implemented and documented.
- Required source fields, missingness, invalid identifiers, and invalid durations are checked.
- Event rows are preserved for incident timelines.
- Expected source counts are 141,712 event rows and 24,918 incident identifiers.
- Data-preparation tests cover aggregation, source-row preservation, statuses, counts, missing identifiers, and durations.
- Analytics tests cover rates, comparisons, filters, unknown values, and raw source flags.
- Application tests cover page rendering, navigation, incident search, timelines, APIs, health fallback, and unsupported-output safeguards.
- The validated suite result is 20 passed with non-functional warnings.

## Application routes and APIs

Pages: `/`, `/overview`, `/tickets`, `/tickets/{incident_id}`, `/reassignments`, `/sla`, and `/methodology`.

Read-only APIs: `/health`, `/api/v1/overview`, `/api/v1/incidents`, `/api/v1/incidents/{incident_id}`, `/api/v1/analysis/reassignments`, and `/api/v1/analysis/sla`.

The `/sla` path is retained for backward compatibility while its visible purpose is Resolution Analysis.

## Deployment details

The existing `render.yaml` uses:

```text
Build: pip install -r requirements.txt && python scripts/download_uci_dataset.py && python -m src.data_preparation
Start: uvicorn app.main:app --host 0.0.0.0 --port $PORT
Health: /health
```

The deployment prepares the official UCI source at build time. Raw archives and generated processed files are not committed to Git. This is an academic analytical prototype, not a live incident-management, CRM, or production decision system.

## Limitations and interpretation boundaries

- The data is historical and anonymised from one organisation’s process.
- Event rows are selected process snapshots, not complete conversations or full case histories.
- Category and assignment-group values are anonymised.
- The dataset contains no customer messages, sentiment, CSAT, NPS, revenue, staffing, workload, complete escalation history, or intervention outcomes.
- All incident identifiers in this extract have a latest observed state marked `Closed`; this does not prove that every original service case closed, met an SLA, or had a positive customer outcome.
- Comparisons are descriptive and associative. They do not prove causation or generalise to all organisations.
- Professional experience at Dell motivates the research questions only; it is not evidence in the dataset.

## Final MCA submission checklist

- [ ] Faculty confirms the provisional research title and research questions.
- [ ] Report separates the CarePulse software name from the academic title.
- [ ] UCI Dataset #498, DOI, CC BY 4.0, counts, and SHA-256 are cited.
- [ ] Event-level and incident-level units are explained.
- [ ] Preparation rules, operational definitions, and metrics are documented.
- [ ] Results are written as descriptive associations, not causal findings.
- [ ] `made_sla` is described as a raw limitation-aware source flag.
- [ ] No Dell, confidential, AI-generated, synthetic, sentiment, revenue, or unsupported SLA evidence is claimed.
- [ ] Test results and actual environment details are recorded honestly.
- [ ] Screenshots show the five research pages and meaningful evidence states.
- [ ] Raw data, generated files, caches, databases, virtual environments, and credentials are excluded from Git.
- [ ] Repository commit and deployment state are recorded accurately.

## Final viva checklist

- [ ] Explain why event rows are not the same as unique incidents.
- [ ] Explain how one incident-level record is derived.
- [ ] Define reassignment, reopening, resolution time, and closure time.
- [ ] Explain why medians and descriptive comparisons are used.
- [ ] Explain what the `made_sla` flag does and does not mean.
- [ ] Explain why the analysis cannot prove causation.
- [ ] State the exact dataset, DOI, licence, counts, and hash.
- [ ] Explain the technology stack and test strategy.
- [ ] Distinguish UCI source evidence from original CarePulse implementation.
- [ ] State clearly that no Dell data or confidential information was used.
- [ ] Describe what the dataset cannot show about customers, employees, staffing, or verified SLA outcomes.
