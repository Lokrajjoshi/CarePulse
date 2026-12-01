# MCA Research Improvement Guide

**For faculty review only**  
**Provisional research title:** *An Analysis of IT Support Ticket Reassignments, Reopenings, and Resolution Time*  
**Software/application:** CarePulse — IT Support Incident Analytics

> Markdown fallback: Word generation was unavailable because `python-docx` was not installed and the environment could not reach PyPI. This guide uses only verified repository facts and contains no invented findings.

## 1. Academic positioning

CarePulse is a reproducible descriptive analytical prototype using the official public UCI Incident Management Process Enriched Event Log, Dataset #498. The research title is separate from the software name and remains provisional until faculty confirmation.

The project does not use AI, machine learning, prediction, sentiment, CSAT, NPS, revenue, employee scoring, synthetic records, or Dell data. Dell experience is professional motivation only; no Dell records or confidential information are used.

## 2. Suggested report chapters

1. Abstract  
2. Introduction  
3. Problem statement  
4. Motivation and professional context  
5. Research gap  
6. Objectives  
7. Research questions  
8. Literature review  
9. Dataset and provenance  
10. Methodology  
11. Data preparation  
12. Event-to-incident aggregation  
13. Variables and metrics  
14. Results and discussion  
15. Stakeholder interpretation  
16. Limitations  
17. Ethical considerations  
18. Conclusion  
19. Future work  
20. References  
21. Appendices and screenshots

## 3. Verified dataset facts

| Item | Verified value |
|---|---|
| Dataset | UCI Incident Management Process Enriched Event Log, Dataset #498 |
| DOI | `10.24432/C57S4H` |
| Licence | CC BY 4.0 |
| Attributes | 36 |
| Source event rows | 141,712 |
| Incident identifiers | 24,918 |
| Raw archive SHA-256 | `6294E29A311647306BFDFC85783F7DF66517C197B9CD49AA5EE36BA9C525D1D6` |

Source: <https://archive.ics.uci.edu/dataset/498/incident+management+process+enriched+event+log>

## 4. Abstract and introduction guidance

Explain that incident event logs contain multiple records for the same incident. The study examines associations between recorded reassignments, reopenings, and observed resolution time after event-to-incident preparation.

Use only verified results. Any unverified result must appear as:

`[Insert verified result from CarePulse analysis]`

Do not claim causation, verified SLA success, customer satisfaction, prediction, or business savings.

## 5. Problem, motivation, gap, objectives, and questions

### Problem statement

How can a reproducible analytical workflow examine associations between recorded IT-support ticket reassignments, reopenings, and observed resolution time using the UCI event log?

### Motivation

Professional experience as a Senior Technician at Dell motivates questions about handoffs, ownership, repeated troubleshooting, and reopening. It is not evidence in the dataset.

### Research gap

Use faculty-approved literature to explain the value of connecting event history, incident-level aggregation, transparent definitions, observed durations, group comparisons, and explicit limitations in a reproducible public-data workflow. Do not claim that CarePulse is unique or superior without evidence.

### Objectives

- Preserve event-level history.
- Derive one incident record per valid identifier.
- Calculate observed resolution and closure durations.
- Measure recorded reassignment and reopening patterns.
- Compare duration by reassignment, reopening, priority, anonymised category, and anonymised assignment group.
- Provide transparent provenance, limitations, and reproducibility.

### Research questions

Primary: What associations exist between IT-support incident reassignments, reopenings, and observed resolution time in the UCI Incident Management Process Enriched Event Log?

Supporting questions address reassignment duration, reopening duration, priority, anonymised category, anonymised assignment group, and what the event log can and cannot explain.

## 6. Literature review structure

Use verified academic sources under these themes: IT incident management; process and event-log analysis; reassignment and ownership changes; reopening and repeated handling; resolution and closure duration; descriptive operational analytics; data limitations and reproducibility.

For each source record author/year, topic, method, contribution, and limitation. Add no unverified literature findings.

## 7. Methodology and preparation

The pipeline downloads and validates the official archive, preserves source rows, validates fields and missingness, orders rows by `sys_updated_at`, `sys_mod_count`, and original source-row position, derives one incident record per valid identifier, selects latest-row attributes, retains maximum cumulative reassignment and reopening counts, and calculates timestamp durations.

Event rows are the source history unit. Incident-level records are the unit for rates, medians, distributions, and group comparisons. Missing and negative duration values are not imputed.

## 8. Variables and metric definitions

| Measure | Definition |
|---|---|
| Event row | One source row associated with an incident identifier |
| Incident record | One derived record per valid incident identifier |
| Reassigned | Known cumulative reassignment count greater than zero |
| Reopened | Known cumulative reopen count greater than zero |
| Resolution time | `resolved_at - opened_at` |
| Closure time | `closed_at - opened_at`, reported separately |
| `made_sla` | Last-known raw true/false/missing value only |

Use counts, rates, medians, distributions, and descriptive group comparisons only.

## 9. Results-table plan

### Dataset validation table

- Research question: What data was used and validated?
- Variables/unit: event rows, incidents, attributes, missingness; archive and event rows.
- Metric: counts and validation checks.
- Page/API: `/methodology`, `/health`, `/api/v1/overview`.
- Limitation: Counts describe this UCI extract and preparation.

### Reassignment and reopening table

- Research question: What associations exist with observed resolution time?
- Variables/unit: reassignment count, reopen count, resolution minutes; derived incident.
- Metric: rates and median observed resolution time.
- Page/API: `/reassignments`, `/api/v1/analysis/reassignments`.
- Limitation: Association does not establish causation.

### Priority table

- Research question: How do measures differ across priority?
- Variables/unit: priority and resolution minutes; incident grouped by priority.
- Metric: group count and median observed resolution duration.
- Page/API: `/sla`, `/api/v1/analysis/sla`.
- Limitation: Priority does not prove cause or SLA success.

### Category table

- Research question: How do measures differ across anonymised categories?
- Variables/unit: category, resolution minutes, reassignment count; incident grouped by category.
- Metric: count, median duration, reassignment summary.
- Page/API: `/sla`, `/api/v1/analysis/sla`, `/api/v1/overview`.
- Limitation: Labels are anonymised and do not prove business causes.

### Assignment-group table

- Research question: How do measures differ across anonymised assignment groups?
- Variables/unit: assignment group, resolution minutes, reassignment count; incident grouped by group.
- Metric: count, median duration, reassignment summary.
- Page/API: `/sla`, `/api/v1/analysis/sla`.
- Limitation: Staffing, workload, skill, and employee performance are not measured.

### Incident timeline table

- Research question: What event history supports an incident record?
- Variables/unit: incident ID, source row, event time, state, counts; event row.
- Metric: event count and lifecycle sequence.
- Page/API: `/tickets/{incident_id}`, `/api/v1/incidents/{incident_id}`.
- Limitation: Selected fields are not complete communication or operational context.

Insert `[Insert verified result from CarePulse analysis]` wherever a numerical result has not been directly retrieved.

## 10. Stakeholders, limitations, and ethics

- **Customer:** Recorded process history is visible; messages, sentiment, CSAT, NPS, and waiting experience are not.
- **Agent:** Reassignment and reopening may indicate process complexity or repeated work; they are not employee measures.
- **Manager:** Group comparisons support investigation questions; they are not proven bottlenecks or causes.
- **Researcher:** The contribution connects public event history, incident aggregation, transparent measures, and limitations.

The data is historical and anonymised from one organisation. It lacks customer communication, satisfaction, revenue, staffing, workload, escalation context, verified SLA rules, and intervention outcomes. `made_sla` is not confirmed SLA success or breach. A latest state of `Closed` does not prove SLA success or customer satisfaction.

## 11. Reproducibility and application evidence

The repository documents UCI download and preparation commands, SHA-256 verification, Python 3.12.10, tests, Git exclusions, Render build/start commands, and `/health` readiness.

Principal pages are `/`, `/tickets`, `/reassignments`, `/sla`, and `/methodology`. Read-only APIs are `/health`, `/api/v1/overview`, `/api/v1/incidents`, `/api/v1/incidents/{incident_id}`, `/api/v1/analysis/reassignments`, and `/api/v1/analysis/sla`.

## 12. Final review questions

- Is the academic title separated from the CarePulse software name?
- Are all numerical findings verified from CarePulse output?
- Are event rows and incident records distinguished?
- Are descriptive methods separated from causal inference?
- Is `made_sla` treated only as a raw source flag?
- Are Dell and confidential-data claims excluded?
- Are UCI source, DOI, licence, counts, and hash cited?
- Are screenshots, tests, and limitations reproducible?
