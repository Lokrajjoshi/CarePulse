"""Reproducible preparation of UCI #498 event rows into incident-level records."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import zipfile
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_ARCHIVE = ROOT / "data" / "raw" / "incident_management_process_enriched_event_log.zip"
RAW_CSV = ROOT / "data" / "raw" / "incident_event_log.csv"
OUTPUT_DIR = ROOT / "data" / "processed"
EXPECTED_ARCHIVE_SHA256 = "6294e29a311647306bfdfc85783f7df66517c197b9cd49aa5ee36ba9c525d1d6"
EXPECTED_CSV_SHA256 = "fd184bbfd62329cfe093e99da2ea7071905f2ead91900b448eb2635870821bef"

SOURCE_COLUMNS = (
    "number", "incident_state", "active", "reassignment_count", "reopen_count",
    "sys_mod_count", "made_sla", "opened_at", "sys_updated_at", "contact_type",
    "category", "subcategory", "impact", "urgency", "priority", "assignment_group",
    "resolved_at", "closed_at",
)
DATE_COLUMNS = ("opened_at", "sys_created_at", "sys_updated_at", "resolved_at", "closed_at")
COUNT_COLUMNS = ("reassignment_count", "reopen_count", "sys_mod_count")
BOOLEAN_COLUMNS = ("active", "made_sla")
EVENT_COLUMNS = (
    "source_row", "incident_id", "event_at", "incident_state", "active",
    "reassignment_count", "reopen_count", "made_sla", "sys_mod_count", "priority",
    "impact", "urgency", "category", "subcategory", "assignment_group", "contact_type",
)


def read_verified_source(path: Path) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Verify the source bytes before parsing; accept the official ZIP or exact CSV."""
    if not path.is_file():
        raise FileNotFoundError(f"UCI source data not found: {path}. Run scripts/download_uci_dataset.py first.")
    source_bytes = path.read_bytes()
    archive_hash = None
    if path.suffix.lower() == ".zip":
        archive_hash = hashlib.sha256(source_bytes).hexdigest()
        if archive_hash != EXPECTED_ARCHIVE_SHA256:
            raise ValueError("UCI archive SHA-256 mismatch: use the pinned official UCI #498 archive.")
        with zipfile.ZipFile(io.BytesIO(source_bytes)) as archive:
            matches = [name for name in archive.namelist() if Path(name).name == "incident_event_log.csv"]
            if len(matches) != 1:
                raise ValueError("Expected exactly one incident_event_log.csv in the UCI archive.")
            csv_bytes = archive.read(matches[0])
    else:
        csv_bytes = source_bytes
    csv_hash = hashlib.sha256(csv_bytes).hexdigest()
    if csv_hash != EXPECTED_CSV_SHA256:
        raise ValueError("UCI CSV SHA-256 mismatch: use the exact official UCI #498 CSV.")
    frame = pd.read_csv(io.BytesIO(csv_bytes), dtype="string", na_values=["?"], keep_default_na=True, low_memory=False)
    return frame, {
        "raw_archive_sha256": archive_hash.upper() if archive_hash else None,
        "raw_csv_sha256": csv_hash.upper(),
        "source_identity_verified": True,
    }


def read_raw_events(path: Path = RAW_ARCHIVE) -> pd.DataFrame:
    """Read only the checksum-verified UCI source."""
    return read_verified_source(path)[0]


def _text(value: Any) -> str | None:
    if pd.isna(value):
        return None
    result = str(value).strip()
    return result or None


def _boolean(value: Any) -> bool | None:
    text = _text(value)
    if text is None:
        return None
    lowered = text.casefold()
    if lowered in {"true", "1", "yes"}:
        return True
    if lowered in {"false", "0", "no"}:
        return False
    return None


def _last_known(values: pd.Series) -> Any:
    known = values.dropna()
    return known.iloc[-1] if not known.empty else pd.NA


def _final_status(state: str | None, active: bool | None) -> str:
    normalized = (state or "").strip().casefold()
    if normalized == "resolved":
        return "Resolved"
    if normalized in {"closed", "cancelled", "canceled"}:
        return "Closed"
    if active is True:
        return "Open / in progress"
    if active is False:
        return "Closed / cancelled"
    return "Unknown"


def prepare_frames(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Validate raw rows and return one incident row, a compact timeline, and an audit report.

    Identical source rows are retained. UCI documents that the event log can contain
    equal-valued rows because not every underlying process attribute is present.
    """
    missing_columns = sorted(set(SOURCE_COLUMNS) - set(raw.columns))
    if missing_columns:
        raise ValueError("UCI event log is missing required columns: " + ", ".join(missing_columns))

    source = raw.copy().replace({"?": pd.NA, "": pd.NA})
    raw_event_count = len(source)
    exact_duplicate_rows = int(source.duplicated().sum())
    source.insert(0, "source_row", range(2, raw_event_count + 2))
    source["incident_id"] = source["number"].map(_text)
    missing_incident_ids = int(source["incident_id"].isna().sum())
    rows = source.loc[source["incident_id"].notna()].copy()

    invalid_dates: dict[str, int] = {}
    for column in DATE_COLUMNS:
        if column not in rows:
            rows[column] = pd.NA
        original = rows[column]
        parsed = pd.to_datetime(original, format="%d/%m/%Y %H:%M", errors="coerce")
        invalid_dates[column] = int((original.notna() & parsed.isna()).sum())
        rows[column] = parsed

    invalid_numeric_values: dict[str, int] = {}
    for column in COUNT_COLUMNS:
        original = rows[column]
        parsed = pd.to_numeric(original, errors="coerce")
        # Counts must fit the nonnegative signed integers used by incident records.
        valid = parsed.ge(0) & parsed.lt(2**63) & parsed.mod(1).eq(0)
        parsed = parsed.where(valid.fillna(False))
        invalid_numeric_values[column] = int((original.notna() & parsed.isna()).sum())
        rows[column] = parsed
    for column in BOOLEAN_COLUMNS:
        rows[column] = rows[column].map(_boolean).astype("object")

    rows = rows.sort_values(
        ["incident_id", "sys_updated_at", "sys_mod_count", "source_row"],
        kind="mergesort", na_position="first",
    )
    event_frame = rows.loc[:, [column for column in EVENT_COLUMNS if column in rows]].copy()
    event_frame = event_frame.rename(columns={"sys_updated_at": "event_at"})
    event_frame["event_at"] = rows["sys_updated_at"]
    event_frame["active"] = rows["active"]
    event_frame["made_sla"] = rows["made_sla"]
    event_frame = event_frame.sort_values(["incident_id", "event_at", "sys_mod_count", "source_row"], kind="mergesort", na_position="first")

    grouped = rows.groupby("incident_id", sort=True, dropna=False)
    latest = grouped.tail(1).set_index("incident_id")
    incident_index = latest.index
    incidents = pd.DataFrame(index=incident_index)
    incidents.index.name = "incident_id"
    for column in ("opened_at", "resolved_at", "closed_at", "sys_updated_at"):
        incidents[column] = grouped[column].last().reindex(incident_index)
    incidents = incidents.rename(columns={"sys_updated_at": "final_updated_at"})

    state = latest["incident_state"].map(_text)
    active = latest["active"].map(_boolean)
    incidents["final_state"] = state
    incidents["active"] = active
    incidents["final_status"] = [_final_status(s, a) for s, a in zip(state, active)]
    incidents["event_count"] = grouped.size().reindex(incident_index).astype("int64")
    incidents["reassignment_count"] = grouped["reassignment_count"].max().reindex(incident_index).astype("Int64")
    incidents["reopen_count"] = grouped["reopen_count"].max().reindex(incident_index).astype("Int64")
    incidents["reopened"] = (incidents["reopen_count"] > 0).where(incidents["reopen_count"].notna(), pd.NA)
    incidents["made_sla_flag"] = grouped["made_sla"].last().reindex(incident_index).map(_boolean)
    sla_value_counts = grouped["made_sla"].nunique(dropna=True)
    incidents["sla_flag_changed_during_lifecycle"] = sla_value_counts.reindex(incident_index).fillna(0).gt(1)
    for column in ("priority", "impact", "urgency", "category", "subcategory", "assignment_group", "contact_type"):
        incidents[column] = latest[column].map(_text)
    incidents["source_row_latest"] = latest["source_row"].astype("int64")

    opened = pd.to_datetime(incidents["opened_at"], errors="coerce")
    resolved = pd.to_datetime(incidents["resolved_at"], errors="coerce")
    closed = pd.to_datetime(incidents["closed_at"], errors="coerce")
    incidents["opened_at"] = opened
    incidents["resolved_at"] = resolved
    incidents["closed_at"] = closed
    incidents["final_updated_at"] = pd.to_datetime(incidents["final_updated_at"], errors="coerce")
    incidents["resolution_minutes"] = (resolved - opened).dt.total_seconds() / 60
    incidents["closure_minutes"] = (closed - opened).dt.total_seconds() / 60
    invalid_duration = (incidents["resolution_minutes"] < 0) | (incidents["closure_minutes"] < 0)
    incidents.loc[invalid_duration & (incidents["resolution_minutes"] < 0), "resolution_minutes"] = pd.NA
    incidents.loc[invalid_duration & (incidents["closure_minutes"] < 0), "closure_minutes"] = pd.NA
    incidents["invalid_duration"] = invalid_duration.fillna(False)
    incidents = incidents.reset_index()
    sla_flag_disagreements = int(incidents["sla_flag_changed_during_lifecycle"].sum())
    if incidents["incident_id"].duplicated().any():
        raise AssertionError("Incident aggregation produced duplicate incident identifiers.")

    status_counts = {str(key): int(value) for key, value in incidents["final_status"].value_counts(dropna=False).items()}
    missing_summary = {
        str(column): int(count)
        for column, count in rows.isna().sum().items()
        if count
    }
    report: dict[str, Any] = {
        "source_dataset": "UCI Incident Management Process Enriched Event Log (#498)",
        "raw_event_count": int(raw_event_count),
        "exact_duplicate_rows": exact_duplicate_rows,
        "duplicate_rows_preserved": exact_duplicate_rows,
        "missing_incident_id_rows_dropped": missing_incident_ids,
        "retained_event_rows": int(len(rows)),
        "unique_incident_count": int(rows["incident_id"].nunique()),
        "derived_incident_records": int(len(incidents)),
        "final_status_counts": status_counts,
        "unknown_status_incidents": int((incidents["final_status"] == "Unknown").sum()),
        "missing_values_by_source_column": missing_summary,
        "invalid_date_values_by_column": invalid_dates,
        "invalid_numeric_values_by_column": invalid_numeric_values,
        "invalid_negative_duration_incidents": int(incidents["invalid_duration"].sum()),
        "incidents_with_changing_sla_flag": int(sla_flag_disagreements),
        "resolution_timestamp_missing_incidents": int(incidents["resolved_at"].isna().sum()),
        "closure_timestamp_missing_incidents": int(incidents["closed_at"].isna().sum()),
        "transformations": [
            "The raw archive is never edited; '?' source markers become missing values in derived data and are reported as unknown.",
            "Rows without an incident number are excluded from derived tables because they cannot be assigned to an incident; raw archive rows remain intact.",
            "Source rows are sorted by sys_updated_at, sys_mod_count, then original CSV row number; the latest row supplies final-state attributes. Invalid numeric values, including negative, fractional and out-of-range counts, are reported and treated as unknown in derived data.",
            "reassignment_count and reopen_count are aggregated as the maximum recorded cumulative value for each incident.",
            "made_sla is retained as the last known source-provided flag; its meaning is not interpreted because published descriptions conflict. Incidents whose flag changes are counted in the validation report.",
            "Resolution and closure durations are timestamp differences from opened_at; negative durations are set unknown and reported.",
            "Exact equal-valued source rows are preserved because UCI documents that such rows may represent events whose unlogged attributes differ.",
            "No prediction is trained or made at ticket creation; final-state and lifecycle fields are retrospective outcomes, not intake-time predictors.",
        ],
    }
    return incidents, event_frame.reset_index(drop=True), report


def prepare_dataset(raw_path: Path = RAW_ARCHIVE, output_dir: Path = OUTPUT_DIR) -> dict[str, Any]:
    raw, identity = read_verified_source(raw_path)
    incidents, events, report = prepare_frames(raw)
    report.update(identity)
    output_dir.mkdir(parents=True, exist_ok=True)
    incidents.to_csv(output_dir / "incidents.csv", index=False, date_format="%Y-%m-%d %H:%M:%S")
    events.to_csv(output_dir / "events.csv", index=False, date_format="%Y-%m-%d %H:%M:%S")
    report["processed_incident_file"] = "incidents.csv"
    report["processed_event_file"] = "events.csv"
    report["processed_sha256"] = {
        name: hashlib.sha256((output_dir / name).read_bytes()).hexdigest()
        for name in ("incidents.csv", "events.csv")
    }
    with (output_dir / "validation_report.json").open("w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, ensure_ascii=False, default=str)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare UCI incident event log #498 for local CarePulse analysis.")
    parser.add_argument("--raw", type=Path, default=RAW_ARCHIVE if RAW_ARCHIVE.exists() or not RAW_CSV.exists() else RAW_CSV)
    parser.add_argument("--output", type=Path, default=OUTPUT_DIR)
    args = parser.parse_args()
    print(json.dumps(prepare_dataset(args.raw, args.output), indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
