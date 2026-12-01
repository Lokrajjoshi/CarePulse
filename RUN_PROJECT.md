# Run CarePulse — IT Support Incident Analytics locally

The provisional academic research title is *An Analysis of IT Support Ticket Reassignments, Reopenings, and Resolution Time* and is not presented as faculty-approved.

Open PowerShell in the project folder and run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python scripts\download_uci_dataset.py
python -m src.data_preparation
python -m uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000>. Stop the server with `Ctrl+C`.

For later starts, use `START_CAREPULSE.ps1`. It checks the local UCI archive and prepared incident file, then launches the app. To rebuild the derived files, run `python -m src.data_preparation`; this does not overwrite the raw archive. `python -m pytest -q` runs the automated suite.

The project analyses the historical public UCI #498 event log. It does not generate synthetic tickets. See the README and `data/raw/DATA_SOURCE.md` for the source citation, licence, pipeline, and limitations.
