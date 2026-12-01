# CarePulse Research Question Mapping

**Application:** CarePulse — IT Support Incident Analytics  
**Provisional academic research title:** *An Analysis of IT Support Ticket Reassignments, Reopenings, and Resolution Time*

The title is provisional and requires faculty confirmation. This document maps the questions to the current UCI Dataset #498 pipeline and implemented CarePulse functionality. The analysis is descriptive and associative; it does not establish causation or make predictions.

## Dataset and evidence boundary

CarePulse uses the official public UCI Incident Management Process Enriched Event Log, Dataset #498 (DOI `10.24432/C57S4H`, CC BY 4.0): 141,712 event rows, 24,918 incident identifiers, and 36 attributes.

Source evidence is the published event log. Derived analytical evidence is produced by CarePulse through documented event-to-incident aggregation, timestamp calculations, filters, and descriptive summaries. Senior Technician experience at Dell is professional motivation only; no Dell records, outcomes, confidential data, or company-specific findings are used.

## Question 1 — Primary research question

**Research question:** What associations exist between IT-support incident reassignments, reopenings, and observed resolution time in the UCI Incident Management Process Enriched Event Log?

**Research objective:** Describe relationships between recorded reassignment/reopening measures and observed incident resolution duration.

**Variables:** `reassignment_count`, `reopen_count`, `resolution_minutes`, `opened_at`, `resolved_at`, `priority`, anonymised `category`, and anonymised `assignment_group`.

**Operational definitions:** Reassignment and reopening counts are the maximum documented cumulative source counts across an incident’s event rows. An incident is reassigned or reopened when the corresponding known maximum is greater than zero. Resolution time is `resolved_at - opened_at`; missing and negative durations remain unknown and are excluded from duration summaries.

**Unit of analysis:** One derived incident record, supported by its event rows.

**Data preparation:** Validate and deterministically order source rows, group by incident identifier, retain maximum cumulative counts, and calculate valid timestamp differences.

**Analytical method:** Calculate descriptive rates and compare median observed resolution time across reassignment and reopening groups, with sample sizes and unknown values. No causal or predictive model is used.

**CarePulse page/API:** `/reassignments`; `/api/v1/analysis/reassignments`.

**Evidence produced:** Reassignment rate, reopening rate, resolution-time comparisons, sample sizes, and unknown-value counts.

**Limitation:** Staffing, queue, escalation, communication, and incident-complexity context is unavailable; cumulative counts do not expose every underlying action as a uniquely identified event.

**Safe interpretation:** Recorded reassignments and reopenings can be examined alongside observed resolution time to identify descriptive associations in this historical extract.

**Unsafe interpretation to avoid:** Do not say reassignment or reopening caused longer resolution, proves poor performance, or predicts future outcomes.

## Question 2 — Reassignment and observed resolution duration

**Research question:** How does observed resolution duration differ between incidents with and without a recorded reassignment?

**Research objective:** Quantify recorded reassignment patterns and compare observed durations between the two groups.

**Variables:** `reassignment_count`, derived reassigned indicator, `resolution_minutes`, `priority`, `category`, and `assignment_group`.

**Operational definitions:** A reassigned incident has a maximum known reassignment count greater than zero; unknown values are not converted to zero.

**Unit of analysis:** Derived incident with known reassignment and, for duration comparisons, a valid resolution duration.

**Data preparation:** Calculate the maximum source reassignment count per incident and retain valid non-negative durations without imputation.

**Analytical method:** Calculate reassignment rate and compare median duration for reassigned and non-reassigned incidents.

**CarePulse page/API:** `/reassignments`; `/api/v1/analysis/reassignments`.

**Evidence produced:** Reassignment distribution, rate, group medians, and sample sizes.

**Limitation:** The source does not record the reason for each reassignment or the complete ownership path.

**Safe interpretation:** The comparison describes how observed duration differs across recorded reassignment groups.

**Unsafe interpretation to avoid:** Do not call reassignment a proven bottleneck, failure, or cause of delay.

## Question 3 — Reopening and observed resolution duration

**Research question:** How does observed resolution duration differ between incidents with and without a recorded reopening?

**Research objective:** Describe reopening frequency and compare observed duration across reopening groups.

**Variables:** `reopen_count`, derived reopened indicator, `resolution_minutes`, `priority`, `category`, and `assignment_group`.

**Operational definitions:** A reopened incident has a maximum known `reopen_count` greater than zero; missing values remain unknown.

**Unit of analysis:** Derived incident with known reopening and, for duration comparisons, a valid resolution duration.

**Data preparation:** Calculate maximum source reopening count per incident and retain valid durations without imputation.

**Analytical method:** Calculate reopened rate and compare median duration for reopened and non-reopened incidents.

**CarePulse page/API:** `/reassignments`; `/api/v1/analysis/reassignments`.

**Evidence produced:** Reopened rate, group sample sizes, group medians, and unknown counts.

**Limitation:** The data does not explain why an incident was reopened or whether it reflected a customer, agent, system, or process event.

**Safe interpretation:** Reopening frequency and its association with observed duration can be described in the available records.

**Unsafe interpretation to avoid:** Do not claim reopening proves dissatisfaction, agent error, or additional delay.

## Question 4 — Differences across priority

**Research question:** How do observed resolution duration and source-field summaries differ across incident priorities?

**Research objective:** Provide descriptive comparisons across the priority values present in the dataset.

**Variables:** `priority`, `resolution_minutes`, `closure_minutes`, `reassignment_count`, `reopen_count`, and raw `made_sla_flag` counts.

**Operational definitions:** Priority is the final observed priority from the latest ordered event row. `made_sla` is a raw source flag only, not a validated SLA outcome.

**Unit of analysis:** Derived incident grouped by final observed priority.

**Data preparation:** Select latest-row attributes after deterministic ordering and retain durations and cumulative counts under the preparation rules.

**Analytical method:** Group by priority and calculate descriptive median resolution duration, counts, and raw source-flag counts where available.

**CarePulse page/API:** `/sla` (visible purpose: Resolution Analysis); `/api/v1/analysis/sla`.

**Evidence produced:** Priority-group counts, median observed duration, distributions, and limitation-aware raw flag counts.

**Limitation:** Verified organisational SLA rules, target thresholds, and business context behind priority values are unavailable.

**Safe interpretation:** Priority groups show descriptive differences in the observed historical records.

**Unsafe interpretation to avoid:** Do not describe `made_sla` as confirmed SLA success or breach, or claim priority caused a duration difference.

## Question 5 — Differences across anonymised categories

**Research question:** How do observed resolution duration and reassignment summaries differ across anonymised incident categories?

**Research objective:** Identify descriptive differences across the anonymised category values in the incident-level data.

**Variables:** `category`, `resolution_minutes`, `reassignment_count`, and incident count.

**Operational definitions:** Category is the final observed anonymised category from the latest ordered event row; summaries use the application’s documented minimum-group rule.

**Unit of analysis:** Derived incident grouped by anonymised category.

**Data preparation:** Select latest-row category values and link them to incident-level duration and reassignment measures.

**Analytical method:** Calculate category counts, median observed duration, and reassignment-rate summaries for reportable groups.

**CarePulse page/API:** `/sla` (visible purpose: Resolution Analysis); `/api/v1/analysis/sla`; `/api/v1/overview`.

**Evidence produced:** Category comparison rows with counts, median duration, and reassignment summaries.

**Limitation:** Labels are anonymised and may combine operationally different situations; small or missing groups limit interpretation.

**Safe interpretation:** Results show descriptive relationships between anonymised categories and observed measures.

**Unsafe interpretation to avoid:** Do not identify categories as named business problems, proven bottlenecks, or causes of longer duration.

## Question 6 — Differences across anonymised assignment groups

**Research question:** How do observed resolution duration and reassignment summaries differ across anonymised assignment groups?

**Research objective:** Compare observed incident measures across assignment-group values recorded in the source.

**Variables:** `assignment_group`, `resolution_minutes`, `reassignment_count`, and incident count.

**Operational definitions:** Assignment group is the final observed anonymised group from the latest event row.

**Unit of analysis:** Derived incident grouped by anonymised assignment group.

**Data preparation:** Select final assignment group after event ordering and link it to incident-level measures.

**Analytical method:** Calculate group counts, median observed duration, and reassignment-rate summaries for reportable groups.

**CarePulse page/API:** `/sla` (visible purpose: Resolution Analysis); `/api/v1/analysis/sla`.

**Evidence produced:** Assignment-group comparison rows, group sizes, median duration, and reassignment summaries.

**Limitation:** Groups are anonymised; staffing, workload, skill, productivity, and performance are not measured.

**Safe interpretation:** Comparisons support questions about where observed differences are concentrated.

**Unsafe interpretation to avoid:** Do not rank teams, assess employees, or infer staffing adequacy or causal responsibility.

## Question 7 — What the event log can and cannot explain

**Research question:** What process evidence can the event log provide for incident-level analysis, and what important support-operations questions remain unanswered?

**Research objective:** Make the boundary between measured source evidence, derived analysis, professional motivation, and interpretation explicit for research and viva review.

**Variables:** `incident_id`, `source_row`, `event_at`, `incident_state`, `reassignment_count`, `reopen_count`, `priority`, `category`, `assignment_group`, `opened_at`, `resolved_at`, `closed_at`, and raw `made_sla`.

**Operational definitions:** The event log is a historical record of selected process fields. An incident record is derived from rows sharing an identifier, while a timeline preserves the available row-level sequence.

**Unit of analysis:** Event row for process history and derived incident record for summary analysis.

**Data preparation:** Validate the source archive, preserve event rows, derive incident records, retain missingness, and calculate durations without inventing values.

**Analytical method:** Use incident summaries and selected timelines to connect calculations to source records. No customer-emotion, employee-performance, revenue, AI, or causal analysis is performed.

**CarePulse page/API:** `/tickets`, `/tickets/{incident_id}`, `/methodology`, `/api/v1/incidents`, `/api/v1/incidents/{incident_id}`, and `/health`.

**Evidence produced:** Searchable incidents, event timelines, validation counts, field definitions, missingness information, and reproducible metadata.

**Limitation:** The dataset contains no customer messages, sentiment, CSAT, NPS, revenue, verified SLA rules, complete escalation history, queue or staffing data, or intervention outcomes. All incident identifiers in this extract have a latest observed state marked `Closed`; this does not prove SLA success, customer satisfaction, or closure of every original service case.

**Safe interpretation:** The event log supports reproducible inspection of selected process signals and observed durations while missing operational context remains visible.

**Unsafe interpretation to avoid:** Do not present the extract as a complete account of support work, generalise findings to all organisations, or convert professional observations into dataset findings.

## Interpretation and provenance rules

- **Source evidence:** Official UCI public data and documented fields.
- **Derived analytical evidence:** CarePulse-prepared incident records, timelines, duration calculations, filters, and descriptive summaries.
- **Professional motivation:** Practical support experience that motivates the questions, not evidence in the dataset.
- **Interpretation:** Use “association,” “relationship,” or “may indicate”; do not use causal wording.
- **Limitations:** Missing context, anonymised labels, historical scope, and the unresolved meaning of the raw `made_sla` flag remain visible.

The source-provided `made_sla` flag is reported only as a raw true/false/missing value. It is not treated as confirmed SLA success, confirmed SLA breach, or independently validated organisational SLA evidence.
