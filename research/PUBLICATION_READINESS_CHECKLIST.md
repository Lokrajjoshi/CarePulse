# Publication Readiness Checklist

This checklist supports preparation of the CarePulse MCA report and research artefacts. It does not claim faculty approval or publication acceptance.

## Research report

- [ ] Use the provisional title: *An Analysis of IT Support Ticket Reassignments, Reopenings, and Resolution Time*.
- [ ] Separate the software name, CarePulse — IT Support Incident Analytics, from the academic title.
- [ ] State the research questions, objectives, variables, operational definitions, and unit of analysis.
- [ ] Explain event-level history and incident-level aggregation.
- [ ] Describe deterministic preparation, duration calculations, filters, and descriptive methods.
- [ ] Use association/relationship wording rather than causal wording.

## Dataset, citation, and licence

- [ ] Cite the official UCI Dataset #498 source URL.
- [ ] Cite DOI `10.24432/C57S4H`.
- [ ] State CC BY 4.0 attribution.
- [ ] Record 36 attributes, 141,712 event rows, and 24,918 incident identifiers.
- [ ] Record the verified raw archive SHA-256: `6294E29A311647306BFDFC85783F7DF66517C197B9CD49AA5EE36BA9C525D1D6`.
- [ ] Make clear that the source data is public UCI data and was not collected by the student.

## Reproducibility

- [ ] State Python 3.12.10 and the pinned requirements.
- [ ] Include download and preparation commands.
- [ ] Include the test command and its actual result.
- [ ] Explain generated files and Git exclusions.
- [ ] Include route/API verification and `/health` readiness checks.
- [ ] Preserve raw-source validation and event-to-incident rules.

## Ethics and limitations

- [ ] State that no Dell records or confidential data were used.
- [ ] State that no customer messages, sentiment, CSAT, NPS, revenue, employee scoring, or intervention outcomes are available.
- [ ] Treat `made_sla` as a raw source-provided flag only.
- [ ] Explain that `Closed` is a recorded final state in this extract, not proof of SLA success or customer satisfaction.
- [ ] State that comparisons are descriptive/associative and do not prove causation.
- [ ] Avoid generalising results to all organisations.

## Authorship and originality

- [ ] Distinguish public UCI source evidence from the original CarePulse implementation.
- [ ] Describe the student’s preparation, aggregation, analytics, interface, tests, documentation, and deployment configuration as the project contribution.
- [ ] Do not claim ownership of the underlying UCI organisational records.
- [ ] Obtain faculty confirmation for the final title, objectives, and research questions.

## Presentation artefacts

- [ ] Capture Overview with source counts and limitation wording.
- [ ] Capture Ticket Explorer search and an event-level timeline using a genuine prepared incident ID.
- [ ] Capture Reassignment & Reopening analysis.
- [ ] Capture Resolution Analysis with raw `made_sla` limitation wording.
- [ ] Capture Methodology & Dataset with DOI, counts, preparation rules, and limitations.
- [ ] Keep screenshots free of secrets, credentials, generated-data paths, and unrelated browser tabs.

## Final review

- [ ] Run the complete test suite.
- [ ] Run `git diff --check`.
- [ ] Inspect `git status --short` and the exact diff.
- [ ] Confirm no application, analytics, dataset, route, API, or deployment changes were introduced accidentally.
- [ ] Confirm repository and deployment commits are identified accurately.
- [ ] Personally review final academic wording before submission.
