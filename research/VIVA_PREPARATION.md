# CarePulse Viva Preparation

**Application:** CarePulse — IT Support Incident Analytics
**Provisional research title:** *An Analysis of IT Support Ticket Reassignments, Reopenings, and Resolution Time*

## Core questions and honest answers

### What is CarePulse?
CarePulse is a reproducible FastAPI analytical prototype for inspecting historical IT-support incident processes using the public UCI Dataset #498.

### What is the research problem?
The project examines associations between recorded ticket reassignments, reopenings, and observed resolution time.

### What dataset was used?
The official UCI Incident Management Process Enriched Event Log, Dataset #498: 141,712 event rows, 24,918 incident identifiers, and 36 attributes. Its DOI is `10.24432/C57S4H` and its licence is CC BY 4.0.

### What is the unit of analysis?
Event rows are the source history unit. Incident-level analysis uses one derived record per valid incident identifier.

### How are incident records derived?
Rows are ordered by update timestamp, modification count, and original row order. The latest row supplies final attributes, maximum cumulative reassignment and reopen counts are retained, and valid timestamp differences are calculated.

### What algorithms are used?
The project uses deterministic grouping, sorting, aggregation, filtering, rates, counts, medians, and timestamp arithmetic. It does not use machine learning or prediction.

### What are the main metrics?
Reassignment rate, reopening rate, median observed resolution time, observed closure time, group comparisons, event counts, and raw `made_sla` flag counts.

### Is `made_sla` proof of SLA success?
No. It is a limitation-aware raw source flag. Published descriptions conflict, so CarePulse does not interpret it as confirmed SLA success, confirmed SLA breach, or independently validated organisational SLA evidence.

### Does the project prove causation?
No. It reports descriptive associations in historical anonymised records. A difference does not prove that reassignment, reopening, priority, category, or assignment group caused a duration difference.

### Why are all incidents shown as Closed?
All incident identifiers in this extract have a latest observed state marked `Closed`. That is a property of this historical extract and does not prove SLA success, customer satisfaction, or closure of every original service case.

### What technology was used?
Python 3.12.10, pandas for preparation and analytics, FastAPI for routes and APIs, Jinja templates and CSS for the interface, pytest for tests, and Render for deployment configuration.

### How was quality checked?
The source archive hash is validated, required fields and missingness are checked, event rows are preserved, derived counts are validated, analytics have unit tests, and application routes/APIs have tests.

### What is original project work?
The UCI records are public source evidence. The CarePulse preparation pipeline, event-to-incident aggregation, descriptive analytics, interface, filters, search, timelines, tests, documentation, and deployment configuration are the student’s original implementation around that source.

### Was Dell data used?
No. Senior Technician experience at Dell is professional motivation only. No Dell records, outcomes, confidential information, or private operational data are used.

### What are the main limitations?
The dataset is historical, anonymised, and from one organisation’s process. It lacks customer messages, sentiment, CSAT, NPS, revenue, staffing, workload, complete escalation history, verified SLA rules, and intervention outcomes.

### Who benefits from the analysis?
Researchers gain a reproducible public-data workflow. Support and management stakeholders can use the comparisons to ask where process differences deserve investigation. The application does not measure employee performance or make operational decisions.

## Viva discipline

Use “observed,” “descriptive,” “association,” “relationship,” and “may indicate.” Avoid “caused,” “proved,” “predicted,” “optimised,” “SLA success,” and “customer satisfaction improvement.”
