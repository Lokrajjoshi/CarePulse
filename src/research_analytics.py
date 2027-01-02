"""Dataset-grounded descriptive analytics for the UCI #498 incident log."""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"


class DatasetUnavailable(FileNotFoundError):
    """Raised when the reproducible UCI preparation step has not been run."""


@dataclass(frozen=True)
class ResearchDataset:
    incidents: pd.DataFrame
    events: pd.DataFrame
    report: dict[str, Any]


@lru_cache(maxsize=2)
def _load_cached(incident_path: str, incident_mtime: int, event_path: str, event_mtime: int, report_path: str, report_mtime: int) -> ResearchDataset:
    report = json.loads(Path(report_path).read_text(encoding="utf-8"))
    from src.data_preparation import EXPECTED_CSV_SHA256
    fingerprints = report.get("processed_sha256")
    if (report.get("source_identity_verified") is not True
            or report.get("raw_csv_sha256", "").lower() != EXPECTED_CSV_SHA256
            or not isinstance(fingerprints, dict)):
        raise DatasetUnavailable("Prepared dataset lacks verified provenance. Run python -m src.data_preparation again.")
    for name, path in (("incidents.csv", incident_path), ("events.csv", event_path)):
        expected = fingerprints.get(name)
        if not isinstance(expected, str) or len(expected) != 64:
            raise DatasetUnavailable("Prepared dataset fingerprint missing. Run python -m src.data_preparation again.")
        observed = hashlib.sha256(Path(path).read_bytes()).hexdigest()
        if observed != expected:
            raise DatasetUnavailable(f"Prepared {name} differs from the validation report. Run python -m src.data_preparation again.")
    incidents = pd.read_csv(incident_path, parse_dates=["opened_at", "resolved_at", "closed_at", "final_updated_at"])
    events = pd.read_csv(event_path, parse_dates=["event_at"])
    if (len(incidents) != report.get("derived_incident_records")
            or len(incidents) != report.get("unique_incident_count")
            or len(events) != report.get("retained_event_rows")):
        raise DatasetUnavailable("Prepared row counts differ from the validation report. Run python -m src.data_preparation again.")
    ids = incidents["incident_id"]
    event_ids = events["incident_id"]
    if (ids.isna().any() or ids.duplicated().any()
            or event_ids.isna().any() or not event_ids.isin(ids).all()):
        raise DatasetUnavailable("Prepared incident and event IDs do not reconcile. Run python -m src.data_preparation again.")
    event_totals = event_ids.value_counts()
    expected = ids.map(event_totals)
    counts = pd.to_numeric(incidents["event_count"], errors="coerce")
    if (expected.isna().any() or counts.isna().any()
            or not counts.eq(expected).all()):
        raise DatasetUnavailable("Prepared per-incident event counts differ. Run python -m src.data_preparation again.")
    return ResearchDataset(incidents=incidents, events=events, report=report)


def load_dataset(processed_dir: Path = PROCESSED) -> ResearchDataset:
    incident_path = processed_dir / "incidents.csv"
    event_path = processed_dir / "events.csv"
    report_path = processed_dir / "validation_report.json"
    missing = [path.name for path in (incident_path, event_path, report_path) if not path.is_file()]
    if missing:
        raise DatasetUnavailable(
            "The prepared UCI data is missing (" + ", ".join(missing)
            + "). Run `python scripts/download_uci_dataset.py` and `python -m src.data_preparation`."
        )
    return _load_cached(
        str(incident_path), incident_path.stat().st_mtime_ns,
        str(event_path), event_path.stat().st_mtime_ns,
        str(report_path), report_path.stat().st_mtime_ns,
    )


def _rate(values: pd.Series, condition: pd.Series) -> dict[str, Any]:
    observed = values.notna()
    denominator = int(observed.sum())
    numerator = int((condition & observed).sum())
    return {"value": round(100 * numerator / denominator, 1) if denominator else None, "numerator": numerator, "denominator": denominator}


def _median(values: pd.Series) -> float | None:
    result = pd.to_numeric(values, errors="coerce").dropna()
    return round(float(result.median()), 1) if not result.empty else None


def _source_flag_counts(values: pd.Series) -> dict[str, int]:
    """Count only actual boolean source values without assigning compliance meaning."""
    def raw_boolean(value: Any) -> bool | object:
        if value is True or value is False:
            return value
        if type(value).__name__ == "bool":
            return bool(value)
        return pd.NA

    normalized = values.map(raw_boolean)
    return {
        "true": int(normalized.eq(True).fillna(False).sum()),
        "false": int(normalized.eq(False).fillna(False).sum()),
        "unknown": int(normalized.isna().sum()),
    }


def _duration_comparison(frame: pd.DataFrame, flag: str) -> dict[str, float | None]:
    return {
        "yes": _median(frame.loc[frame[flag] == True, "resolution_minutes"]),
        "no": _median(frame.loc[frame[flag] == False, "resolution_minutes"]),
    }


def _duration_sample_sizes(frame: pd.DataFrame, flag: str) -> dict[str, int]:
    durations = pd.to_numeric(frame["resolution_minutes"], errors="coerce")
    return {
        "yes": int(durations.loc[frame[flag] == True].notna().sum()),
        "no": int(durations.loc[frame[flag] == False].notna().sum()),
    }


def _group_resolution(frame: pd.DataFrame, column: str, minimum: int = 50) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for value, group in frame.groupby(column, dropna=False):
        durations = pd.to_numeric(group["resolution_minutes"], errors="coerce")
        if len(group) < minimum:
            continue
        rows.append({
            "label": str(value) if pd.notna(value) else "Unknown",
            "incidents": int(len(group)),
            "duration_observations": int(durations.notna().sum()),
            "median_resolution_hours": round(float(durations.median()) / 60, 1) if durations.notna().any() else None,
        })
    return sorted(rows, key=lambda row: (row["median_resolution_hours"] is None, -(row["median_resolution_hours"] or 0)))[:10]


def _opened_date_bounds(params: dict[str, Any]) -> dict[str, date]:
    """Parse calendar dates in the same YYYY-MM-DD format as the browser inputs."""
    bounds = {}
    for key in ("start", "end"):
        value = str(params.get(key, "") or "").strip()
        if value:
            parsed = date.fromisoformat(value)
            if parsed.isoformat() != value:
                raise ValueError("Dates must use YYYY-MM-DD.")
            bounds[key] = parsed
    if "start" in bounds and "end" in bounds and bounds["start"] > bounds["end"]:
        raise ValueError("Start must be on or before end.")
    return bounds


def invalid_opened_date_filter(params: dict[str, Any]) -> bool:
    """Return whether a supplied calendar date or range is invalid."""
    try:
        _opened_date_bounds(params)
    except ValueError:
        return True
    return False


def filter_incidents(frame: pd.DataFrame, params: dict[str, Any]) -> pd.DataFrame:
    filtered = frame
    for query_key, column in (("status", "final_status"), ("category", "category"), ("priority", "priority"), ("assignment_group", "assignment_group")):
        value = str(params.get(query_key, "") or "").strip()
        if value:
            filtered = filtered.loc[filtered[column].fillna("Unknown").astype(str) == value]
    search = str(params.get("q", "") or "").strip().casefold()
    if search:
        filtered = filtered.loc[filtered["incident_id"].astype(str).str.casefold().str.contains(search, regex=False)]
    try:
        bounds = _opened_date_bounds(params)
    except ValueError:
        return filtered.iloc[0:0].copy()
    if bounds:
        # Keep date comparisons valid even when every timestamp is NaT.
        opened = pd.to_datetime(filtered["opened_at"], errors="coerce").dt.date.astype(object)
        if "start" in bounds:
            filtered = filtered.loc[opened >= bounds["start"]]
            opened = opened.loc[filtered.index]
        if "end" in bounds:
            filtered = filtered.loc[opened <= bounds["end"]]
    return filtered.copy()


def filter_options(frame: pd.DataFrame) -> dict[str, list[str]]:
    columns = {"status": "final_status", "category": "category", "priority": "priority", "assignment_group": "assignment_group"}
    options: dict[str, list[str]] = {}
    for key, column in columns.items():
        values = sorted(frame[column].dropna().astype(str).unique().tolist())
        if frame[column].isna().any() and "Unknown" not in values:
            values.append("Unknown")
        options[key] = values
    return options


def overview_metrics(frame: pd.DataFrame, report: dict[str, Any]) -> dict[str, Any]:
    total = len(frame)
    final_status = frame["final_status"].fillna("Unknown")
    reassignment_rate = _rate(frame["reassignment_count"], frame["reassignment_count"] > 0)
    reopen_rate = _rate(frame["reopen_count"], frame["reopen_count"] > 0)
    made_sla_flag_counts = _source_flag_counts(frame["made_sla_flag"])
    final_closed = int((final_status == "Closed").sum())

    opened = pd.to_datetime(frame["opened_at"], errors="coerce")
    trend_source = pd.DataFrame({"month": opened.dt.to_period("M")}).dropna()
    trend_counts = trend_source["month"].value_counts().sort_index()
    max_trend = int(trend_counts.max()) if not trend_counts.empty else 1
    trend = [{"label": str(key), "value": int(value), "width": round(100 * int(value) / max_trend, 2)} for key, value in trend_counts.items()]
    top_three_total = int(trend_counts.nlargest(3).sum()) if not trend_counts.empty else 0

    status_counts = final_status.value_counts(dropna=False).sort_values(ascending=False)
    status_max = int(status_counts.max()) if not status_counts.empty else 1
    statuses = [{"label": str(key), "value": int(value), "width": round(100 * int(value) / status_max)} for key, value in status_counts.items()]

    category_rows = []
    known_categories = frame[frame["category"].notna()]
    for category, group in known_categories.groupby("category"):
        if len(group) < 50:
            continue
        duration = pd.to_numeric(group["resolution_minutes"], errors="coerce")
        counts = pd.to_numeric(group["reassignment_count"], errors="coerce")
        category_rows.append({
            "category": str(category),
            "incidents": int(len(group)),
            "median_resolution_hours": round(float(duration.median()) / 60, 1) if duration.notna().any() else None,
            "reassignment_rate": round(float((counts > 0).sum() / counts.notna().sum() * 100), 1) if counts.notna().any() else None,
        })
    categories = sorted(category_rows, key=lambda item: (item["median_resolution_hours"] is None, -(item["median_resolution_hours"] or 0)))[:8]
    return {
        "duration_definition": "resolved_at - opened_at",
        "incident_count": total,
        "event_count": (
            int(pd.to_numeric(frame["event_count"], errors="coerce").fillna(0).sum())
            if "event_count" in frame
            else int(report.get("raw_event_count", 0))
        ),
        "median_resolution_hours": round((_median(frame["resolution_minutes"]) or 0) / 60, 1) if frame["resolution_minutes"].notna().any() else None,
        "reassignment_rate": reassignment_rate,
        "reopened_rate": reopen_rate,
        "final_closed_rate": {"value": round(final_closed / total * 100, 1) if total else None, "numerator": final_closed, "denominator": total},
        "made_sla_flag_counts": made_sla_flag_counts,
        "trend": trend,
        "top_three_month_share": round(100 * top_three_total / int(trend_counts.sum()), 1) if not trend_counts.empty else None,
        "status_distribution": statuses,
        "category_delays": categories,
        "final_status_counts": {str(key): int(value) for key, value in status_counts.items()},
        "unknown_status_count": int((final_status == "Unknown").sum()),
        "all_final_states_closed": bool(total and final_closed == total),
    }


def priority_reassignment_strata(frame: pd.DataFrame) -> list[dict[str, Any]]:
    """Describe closure duration within priority and recorded reassignment bands."""
    counts = pd.to_numeric(frame["reassignment_count"], errors="coerce")
    durations = pd.to_numeric(frame["closure_minutes"], errors="coerce")
    durations = durations.where((durations >= 0) & (durations < float("inf")))

    def band(value: Any) -> str:
        if pd.isna(value) or not math.isfinite(value) or value < 0 or value % 1 != 0:
            return "Unknown"
        return "0" if value == 0 else "1" if value == 1 else "2+"

    grouped = pd.DataFrame({
        "priority": frame["priority"].fillna("Unknown").astype(str),
        "band": counts.map(band),
        "duration": durations,
    })
    rows = []
    for (priority, label), group in grouped.groupby(["priority", "band"], sort=True):
        observed = group["duration"].dropna()
        rows.append({
            "priority": priority,
            "reassignment_band": label,
            "incidents": int(len(group)),
            "duration_observations": int(len(observed)),
            "q1_closure_minutes": float(observed.quantile(0.25, interpolation="linear")) if len(observed) else None,
            "median_closure_minutes": float(observed.median()) if len(observed) else None,
            "q3_closure_minutes": float(observed.quantile(0.75, interpolation="linear")) if len(observed) else None,
        })
    order = {"0": 0, "1": 1, "2+": 2, "Unknown": 3}
    return sorted(rows, key=lambda row: (row["priority"], order[row["reassignment_band"]]))


def paired_endpoint_comparison(frame: pd.DataFrame) -> list[dict[str, Any]]:
    """Compare both durations on the same incidents; exclude reversed endpoints."""
    resolved = pd.to_numeric(frame["resolution_minutes"], errors="coerce")
    closed = pd.to_numeric(frame["closure_minutes"], errors="coerce")
    available = resolved.ge(0) & resolved.lt(float("inf")) & closed.ge(0) & closed.lt(float("inf"))
    available = available.fillna(False)
    reversed_order = (available & closed.lt(resolved)).fillna(False)
    paired = available & ~reversed_order

    def band(values: pd.Series, reopening: bool = False) -> pd.Series:
        numeric = pd.to_numeric(values, errors="coerce")
        valid = (numeric.ge(0) & numeric.lt(float("inf")) & numeric.mod(1).eq(0)).fillna(False)
        labels = pd.Series("Unknown", index=values.index)
        labels.loc[valid & numeric.eq(0)] = "0"
        labels.loc[valid & numeric.gt(0)] = "1+" if reopening else "2+"
        if not reopening:
            labels.loc[valid & numeric.eq(1)] = "1"
        return labels

    def describe(grouping: str, group: str, mask: pd.Series) -> dict[str, Any]:
        valid = mask & paired
        n = int(valid.sum())
        lag = (closed.loc[valid] - resolved.loc[valid])
        edges = (24 * 60, 119 * 60, 121 * 60, 168 * 60)
        buckets = [
            int(lag.lt(edges[0]).sum()),
            int((lag.ge(edges[0]) & lag.lt(edges[1])).sum()),
            int((lag.ge(edges[1]) & lag.lt(edges[2])).sum()),
            int((lag.ge(edges[2]) & lag.lt(edges[3])).sum()),
            int(lag.ge(edges[3]).sum()),
        ]
        return {
            "grouping": grouping, "group": group, "incidents": int(mask.sum()),
            "unavailable_endpoints": int((mask & ~available).sum()),
            "reversed_endpoints": int((mask & reversed_order).sum()),
            "paired_observations": n,
            "median_resolution_minutes": float(resolved.loc[valid].median()) if n else None,
            "median_closure_minutes": float(closed.loc[valid].median()) if n else None,
            "median_resolution_to_closure_minutes": float(lag.median()) if n else None,
            "lag_bucket_counts": buckets,
        }

    if frame.empty:
        return []
    rows = [describe("Overall", "All incidents", pd.Series(True, index=frame.index))]
    for grouping, labels, order in (
        ("Reassignments", band(frame["reassignment_count"]), ("0", "1", "2+", "Unknown")),
        ("Reopenings", band(frame["reopen_count"], reopening=True), ("0", "1+", "Unknown")),
    ):
        for label in order:
            mask = labels.eq(label)
            if mask.any():
                rows.append(describe(grouping, label, mask))
    return rows


def closure_lag_by_opening_quarter(frame: pd.DataFrame) -> list[dict[str, Any]]:
    """Describe paired closure intervals within incident opening quarters."""
    opened = pd.to_datetime(frame["opened_at"], errors="coerce")
    resolved = pd.to_numeric(frame["resolution_minutes"], errors="coerce")
    closed = pd.to_numeric(frame["closure_minutes"], errors="coerce")
    available = (resolved.ge(0) & resolved.lt(float("inf"))
                 & closed.ge(0) & closed.lt(float("inf"))).fillna(False)
    reversed_order = (available & closed.lt(resolved)).fillna(False)
    quarter = opened.dt.to_period("Q").astype(str).where(opened.notna(), "Unknown")
    rows = []
    for label in sorted(quarter.unique()):
        selected = quarter.eq(label)
        paired = selected & available & ~reversed_order
        lag = closed.loc[paired] - resolved.loc[paired]
        rows.append({
            "opening_quarter": label, "incidents": int(selected.sum()),
            "paired_observations": int(paired.sum()),
            "unavailable_endpoints": int((selected & ~available).sum()),
            "reversed_endpoints": int((selected & reversed_order).sum()),
            "near_five_days": int(((lag >= 119 * 60) & (lag < 121 * 60)).sum()),
            "at_least_seven_days": int((lag >= 168 * 60).sum()),
        })
    return rows


def quarter_reassignment_lag(frame: pd.DataFrame) -> list[dict[str, Any]]:
    """Compare closure lag within each opening quarter and reassignment band."""
    opened = pd.to_datetime(frame["opened_at"], errors="coerce")
    quarter = opened.dt.to_period("Q").astype(str).where(opened.notna(), "Unknown")
    counts = pd.to_numeric(frame["reassignment_count"], errors="coerce")
    band = pd.Series("Unknown", index=frame.index)
    valid_count = counts.ge(0) & counts.lt(float("inf")) & counts.mod(1).eq(0)
    band.loc[valid_count & counts.eq(0)] = "0"
    band.loc[valid_count & counts.eq(1)] = "1"
    band.loc[valid_count & counts.ge(2)] = "2+"
    resolved = pd.to_numeric(frame["resolution_minutes"], errors="coerce")
    closed = pd.to_numeric(frame["closure_minutes"], errors="coerce")
    available = (resolved.ge(0) & resolved.lt(float("inf"))
                 & closed.ge(0) & closed.lt(float("inf"))).fillna(False)
    reversed_order = (available & closed.lt(resolved)).fillna(False)
    rows = []
    for q in sorted(quarter.unique()):
        for b in ("0", "1", "2+", "Unknown"):
            selected = quarter.eq(q) & band.eq(b)
            if not selected.any():
                continue
            paired = selected & available & ~reversed_order
            lag = closed.loc[paired] - resolved.loc[paired]
            rows.append({
                "opening_quarter": q, "reassignment_band": b,
                "incidents": int(selected.sum()), "paired_observations": int(paired.sum()),
                "unavailable_endpoints": int((selected & ~available).sum()),
                "reversed_endpoints": int((selected & reversed_order).sum()),
                "near_five_days": int(((lag >= 119 * 60) & (lag < 121 * 60)).sum()),
                "at_least_seven_days": int((lag >= 168 * 60).sum()),
            })
    return rows


def reassignment_analysis(frame: pd.DataFrame) -> dict[str, Any]:
    known_reassignments = pd.to_numeric(frame["reassignment_count"], errors="coerce").dropna()
    buckets = [
        ("0", lambda s: s == 0),
        ("1", lambda s: s == 1),
        ("2–3", lambda s: s.between(2, 3)),
        ("4+", lambda s: s >= 4),
    ]
    distribution = [{"label": label, "count": int(fn(known_reassignments).sum())} for label, fn in buckets]
    reassignment_values = pd.to_numeric(frame["reassignment_count"], errors="coerce")
    reopen_values = pd.to_numeric(frame["reopen_count"], errors="coerce")
    reassigned = (reassignment_values > 0).where(reassignment_values.notna(), pd.NA)
    reopened = (reopen_values > 0).where(reopen_values.notna(), pd.NA)
    prepared = frame.assign(reassigned=reassigned, _reopened_for_analysis=reopened)
    return {
        "duration_definition": "resolved_at - opened_at",
        "closure_lag_quarters": closure_lag_by_opening_quarter(frame),
        "closure_lag_quarter_reassignment": quarter_reassignment_lag(frame),
        "paired_endpoints": {
            "lag_definition": "closed_at - resolved_at",
            "lag_bucket_edges_hours": [0, 24, 119, 121, 168],
            "lag_bucket_rule": "lower inclusive, upper exclusive; final band unbounded",
            "rows": paired_endpoint_comparison(frame),
        },
        "priority_strata": {
            "duration_definition": "closed_at - opened_at",
            "rows": priority_reassignment_strata(frame),
        },
        "distribution": distribution,
        "reassigned_rate": _rate(pd.to_numeric(frame["reassignment_count"], errors="coerce"), reassigned),
        "reopened_rate": _rate(pd.to_numeric(frame["reopen_count"], errors="coerce"), reopened),
        "resolution_by_reassignment": _duration_comparison(prepared, "reassigned"),
        "resolution_by_reopen": _duration_comparison(prepared.rename(columns={"_reopened_for_analysis": "reopened_group"}), "reopened_group"),
        "resolution_by_reassignment_samples": _duration_sample_sizes(prepared, "reassigned"),
        "resolution_by_reopen_samples": _duration_sample_sizes(prepared.rename(columns={"_reopened_for_analysis": "reopened_group"}), "reopened_group"),
        "known_reassignment_records": int(known_reassignments.shape[0]),
        "unknown_reassignment_records": int(frame["reassignment_count"].isna().sum()),
        "known_reopen_records": int(frame["reopen_count"].notna().sum()),
    }


def sla_analysis(frame: pd.DataFrame) -> dict[str, Any]:
    durations = pd.to_numeric(frame["resolution_minutes"], errors="coerce") / 60
    buckets = [("Under 4 hours", 0, 4), ("4 to under 24 hours", 4, 24), ("24 to under 72 hours", 24, 72), ("72 hours or more", 72, float("inf"))]
    distribution = []
    for label, low, high in buckets:
        mask = (durations >= low) & (durations < high)
        distribution.append({"label": label, "count": int(mask.sum())})

    groups = []
    grouped = frame.groupby("priority", dropna=False)
    for priority, group in grouped:
        flag_counts = _source_flag_counts(group["made_sla_flag"])
        groups.append({
            "priority": str(priority) if pd.notna(priority) else "Unknown",
            "incidents": int(len(group)),
            "median_resolution_hours": round((_median(group["resolution_minutes"]) or 0) / 60, 1) if group["resolution_minutes"].notna().any() else None,
            "made_sla_flag_true": flag_counts["true"],
            "made_sla_flag_false": flag_counts["false"],
            "made_sla_flag_unknown": flag_counts["unknown"],
        })
    groups.sort(key=lambda row: row["priority"])
    return {
        "duration_definition": "resolved_at - opened_at",
        "resolution_distribution": distribution,
        "median_resolution_hours": round(float(durations.median()), 1) if durations.notna().any() else None,
        "duration_observation_count": int(durations.notna().sum()),
        "duration_unavailable_count": int(durations.isna().sum()),
        "made_sla_flag_counts": _source_flag_counts(frame["made_sla_flag"]),
        "sla_flag_disagreements": int(frame["sla_flag_changed_during_lifecycle"].fillna(False).sum()),
        "by_priority": groups,
        "by_category": _group_resolution(frame, "category"),
        "by_assignment_group": _group_resolution(frame, "assignment_group"),
        "thresholds_hours": [4, 24, 72],
    }


def _optional_int(value: Any) -> int | None:
    return int(value) if pd.notna(value) else None


def incident_timeline(events: pd.DataFrame, incident_id: str) -> list[dict[str, Any]]:
    selected = events.loc[events["incident_id"].astype(str) == str(incident_id)].copy()
    selected = selected.sort_values(["event_at", "sys_mod_count", "source_row"], na_position="first")
    return [
        {
            "source_row": _optional_int(row.source_row),
            "at": row.event_at if pd.notna(row.event_at) else None,
            "state": row.incident_state if pd.notna(row.incident_state) else "Unknown",
            "assignment_group": row.assignment_group if pd.notna(row.assignment_group) else "Unknown",
            "reassignments": _optional_int(row.reassignment_count),
            "reopens": _optional_int(row.reopen_count),
            "made_sla_flag": row.made_sla if pd.notna(row.made_sla) else None,
        }
        for row in selected.itertuples(index=False)
    ]


def json_records(frame: pd.DataFrame) -> list[dict[str, Any]]:
    safe = frame.astype(object).where(pd.notna(frame), None)
    return safe.to_dict(orient="records")


def incident_export_csv(frame: pd.DataFrame) -> str:
    """Export prepared incident rows, escaping spreadsheet formula-like text."""
    def safe_cell(value: Any) -> Any:
        if isinstance(value, str) and (
            value.startswith(("\t", "\r", "\n")) or value.lstrip().startswith(("=", "+", "-", "@"))
        ):
            return "'" + value
        return value

    exported = frame.copy()
    for column in exported.columns:
        if pd.api.types.is_object_dtype(exported[column]) or pd.api.types.is_string_dtype(exported[column]):
            exported[column] = exported[column].map(safe_cell)
    return exported.to_csv(index=False)
