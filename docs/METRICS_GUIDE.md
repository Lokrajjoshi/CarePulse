# Metric definitions

All values are computed from the selected records in the UCI #498 historical incident log. Missing values remain unknown and are excluded from the denominator where the measure requires an observed value.

| Measure | Definition | Source or rule |
|---|---|---|
| Event rows | Number of source event-log rows associated with selected incident IDs. | `events.csv`; equal-valued rows are retained. |
| Unique incidents | Number of distinct source `number` identifiers. | One derived row per incident. |
| Final state | State from the latest ordered source row. | `incident_state`, with `active` used only to label an otherwise unrecognised state. |
| Reassigned at least once | Incidents with a known cumulative reassignment count above zero divided by incidents with a known count. | Maximum `reassignment_count` observed per incident. |
| Reopened at least once | Incidents with a known cumulative reopen count above zero divided by incidents with a known count. | Maximum `reopen_count` observed per incident. |
| Median resolution time | Median of known non-negative `resolved_at − opened_at` durations. | Reported in hours. |
| Closure time | `closed_at − opened_at`, separate from resolution time. | Reported in the incident detail. |
| Source-provided `made_sla` flag counts | Counts of final known raw true, false, and missing values. No percentage or compliance outcome is calculated. | Last known event-row value. Published descriptions conflict; the field is not independently validated organisational SLA evidence and is not interpreted as compliance, success, or breach. |
| Monthly arrivals | Number of incident records grouped by the source `opened_at` month. | Historical counts; the source period is unevenly represented. |
| Category resolution comparison | Median resolution and reassignment rate for categories with at least 50 selected incidents. | Display threshold is a transparency rule to limit very small category groups. |

These are descriptive summaries. They do not establish that reassignments or reopenings cause longer resolution. `Closed` describes a recorded lifecycle state and does not indicate customer satisfaction or SLA success. See [DATA_SOURCE.md](../data/raw/DATA_SOURCE.md) for attribution and field provenance.
