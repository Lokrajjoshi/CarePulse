# CarePulse Research Evidence Index

**Application:** CarePulse — IT Support Incident Analytics
**Provisional research title:** *An Analysis of IT Support Ticket Reassignments, Reopenings, and Resolution Time*

## Evidence boundary

CarePulse uses the official public UCI Incident Management Process Enriched Event Log, Dataset #498, DOI `10.24432/C57S4H`, licensed CC BY 4.0. The source contains 141,712 event rows, 24,918 incident identifiers, and 36 attributes. The raw archive SHA-256 is `6294E29A311647306BFDFC85783F7DF66517C197B9CD49AA5EE36BA9C525D1D6`.

Source evidence is the UCI event log. Derived evidence is produced by the original CarePulse preparation, aggregation, analytics, interface, tests, and documentation. Dell experience is professional motivation only; no Dell records or confidential data are used.

## Research-question index

| Research question | Source fields | Derived variables/metrics | Page/API | Evidence and limitation |
|---|---|---|---|---|
| What associations exist between reassignments, reopenings, and observed resolution time? | `reassignment_count`, `reopen_count`, `opened_at`, `resolved_at` | Reassigned/reopened indicators, resolution minutes, rates, medians | `/reassignments`; `/api/v1/analysis/reassignments` | Descriptive group comparisons; no causation or complete workload context. |
| How does duration differ by recorded reassignment? | `reassignment_count`, timestamps | Maximum reassignment count, reassigned indicator, median resolution time | `/reassignments`; `/api/v1/analysis/reassignments` | Shows an association in the extract; does not prove reassignment caused delay. |
| How does duration differ by recorded reopening? | `reopen_count`, timestamps | Maximum reopen count, reopened indicator, median resolution time | `/reassignments`; `/api/v1/analysis/reassignments` | Does not explain why an incident reopened or measure dissatisfaction. |
| How do measures differ across priority? | `priority`, timestamps, reassignment/reopen counts | Priority-group counts, median resolution duration, raw `made_sla` counts | `/sla`; `/api/v1/analysis/sla` | Priority is descriptive; `made_sla` is not validated SLA success or breach. |
| How do measures differ across anonymised categories? | `category`, timestamps, reassignment count | Category counts, median duration, reassignment summaries | `/sla`; `/api/v1/analysis/sla` | Labels are anonymised and do not prove business causes. |
| How do measures differ across anonymised assignment groups? | `assignment_group`, timestamps, reassignment count | Group counts, median duration, reassignment summaries | `/sla`; `/api/v1/analysis/sla` | Does not measure staffing, workload, skill, or employee performance. |
| What can the event log explain? | `incident_id`, `source_row`, `event_at`, state, timestamps, counts | Incident records, event timelines, validation report | `/tickets`; `/tickets/{incident_id}`; `/methodology`; `/api/v1/incidents/{incident_id}` | Selected process history is visible; conversations, escalation context, and customer outcomes are absent. |

## Event-level and incident-level analysis

An event row is one source-log record associated with an incident identifier. CarePulse preserves these rows for timelines. Incident-level aggregation derives one record per valid incident identifier: latest-row attributes describe the final observed state, maximum cumulative reassignment/reopen counts are retained, and timestamp differences provide observed resolution and closure durations.

## Core definitions and limits

- Resolution duration is `resolved_at - opened_at`.
- Closure duration is `closed_at - opened_at` and is reported separately.
- Missing and negative durations are not imputed.
- Reassignment and reopening measures are source-derived process measures.
- `made_sla` is retained as a raw last-known true/false/missing source flag only.
- All incidents in this extract have a latest observed state marked `Closed`; this does not prove SLA success, customer satisfaction, or closure of every original service case.
- Results are descriptive and associative, not causal or generalisable to all organisations.
