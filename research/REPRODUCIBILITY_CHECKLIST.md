\# CarePulse Reproducibility Checklist



\## Project



CarePulse is an explainable IT-support incident analytics prototype for MCA research.



Research title:



> An Analysis of IT Support Ticket Reassignments, Reopenings, and Resolution Time



\## Dataset



\- Source: UCI Machine Learning Repository

\- Dataset: Incident Management Process Enriched Event Log

\- Dataset number: 498

\- DOI: 10.24432/C57S4H

\- Licence: CC BY 4.0

\- Event rows: 141,712

\- Incident identifiers: 24,918

\- Attributes: 36

\- SHA-256 archive hash:

&#x20; `6294E29A311647306BFDFC85783F7DF66517C197B9CD49AA5EE36BA9C525D1D6`



The dataset is genuine public UCI data. It is not AI-generated, synthetic, simulated, fabricated, or collected from Dell.



\## Preparation



From the project root:



```text

python scripts/download\_uci\_dataset.py

python -m src.data\_preparation

