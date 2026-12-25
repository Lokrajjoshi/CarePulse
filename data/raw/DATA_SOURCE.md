# Data source record

## Dataset

- **Title:** Incident management process enriched event log
- **Repository:** UCI Machine Learning Repository, dataset 498
- **Source record:** <https://archive.ics.uci.edu/dataset/498/incident+management+process+enriched+event+log>
- **DOI:** <https://doi.org/10.24432/C57S4H>
- **License:** Creative Commons Attribution 4.0 International (CC BY 4.0)
- **Downloaded/accessed:** 2026-11-30
- **Original source archive:** `incident_management_process_enriched_event_log.zip`
- **Archive SHA-256:** `6294E29A311647306BFDFC85783F7DF66517C197B9CD49AA5EE36BA9C525D1D6`

- **CSV SHA-256:** `FD184BBFD62329CFE093E99DA2EA7071905F2EAD91900B448EB2635870821BEF`

## Citation

Amaral, C., Fantinato, M., & Peres, S. (2018). *Incident management process enriched event log* [Dataset]. UCI Machine Learning Repository. <https://doi.org/10.24432/C57S4H>.

The dataset record describes an anonymised event log extracted from the audit system of a ServiceNow instance used by an IT company. The published file contains 141,712 event rows and 24,918 incident identifiers, with 36 attributes. In the local source data, `opened_at` ranges from 29 February 2016 to 16 February 2017. The source also notes that some rows may have equal visible values because not every underlying process attribute is included, and that missing values represent unknown information.

## Source fields and documented meaning

The original CSV is preserved inside the downloaded ZIP. The pipeline uses these source names; it does not rename the dataset as CarePulse data.

| Field | Meaning documented by UCI or the dataset authors |
|---|---|
| `number` | Incident identifier |
| `incident_state` | Incident lifecycle state |
| `active` | Whether the incident record is active or closed/cancelled |
| `reassignment_count` | Number of group or support-analyst changes |
| `reopen_count` | Number of times the caller rejected a resolution |
| `sys_mod_count` | Number of incident updates up to that row |
| `made_sla` | Source-provided boolean flag. Published descriptions conflict about its meaning. CarePulse preserves and reports the last known true/false/missing value without interpreting it as compliance, success, or breach. It is not independently validated organisational SLA evidence. |
| `caller_id` | Anonymised affected-user identifier |
| `opened_by` | Anonymised reporter identifier |
| `opened_at` | Incident opening timestamp |
| `sys_created_by` | Anonymised record-creator identifier |
| `sys_created_at` | System record-creation timestamp |
| `sys_updated_by` | Anonymised user who generated the update row |
| `sys_updated_at` | Timestamp of the event-log update row |
| `contact_type` | Reporting channel |
| `location` | Anonymised location identifier |
| `category` | First-level affected-service category |
| `subcategory` | Second-level affected-service category |
| `u_symptom` | Anonymised symptom identifier |
| `cmdb_ci` | Configuration-item identifier |
| `impact` | Incident impact level |
| `urgency` | Incident urgency level |
| `priority` | System-calculated priority |
| `assignment_group` | Anonymised support-group identifier |
| `assigned_to` | Anonymised assignee identifier |
| `knowledge` | Whether a knowledge-base document was used |
| `u_priority_confirmation` | Whether priority was confirmed |
| `notify` | Notification setting |
| `problem_id` | Related problem identifier |
| `rfc` | Related request-for-change identifier |
| `vendor` | Vendor identifier |
| `caused_by` | Related change identifier |
| `closed_code` | Closure/resolution code (the CSV column spelling; UCI’s variable list spells it `close_code`) |
| `resolved_by` | Anonymised resolver identifier |
| `resolved_at` | Resolution timestamp |
| `closed_at` | Closure timestamp |

## Integrity and use

The raw archive is a source artifact and must not be edited. `scripts/download_uci_dataset.py` downloads it; `src/data_preparation.py` verifies the pinned archive and CSV hashes before reading and writing derived files under `data/processed/`. An exact extracted CSV is also accepted; a different snapshot or modified source is rejected before output files are written. The validation report records the verified CSV hash and archive hash where available. Raw and derived data are excluded from Git; the source citation and reproducible preparation code are versioned. The dataset is historical and anonymised. It is not live telemetry, customer feedback, university data, or a representative sample of all IT organisations.

## Supporting field-semantics reference

Swain, A. K., & Garza, V. R. (2023). Key factors in achieving service level agreements (SLA) for information technology (IT) incident resolution. *Information Systems Frontiers, 25*(2), 819–834. <https://doi.org/10.1007/s10796-022-10266-5>. Its description of `made_sla` differs from the UCI dataset record’s variable list. Because the original ServiceNow schema is not supplied to resolve this discrepancy, CarePulse reports only the raw source flag distribution and does not interpret it as SLA compliance evidence.
