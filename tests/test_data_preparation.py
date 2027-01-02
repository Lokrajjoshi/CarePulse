import pandas as pd
import pytest

from src.data_preparation import SOURCE_COLUMNS, prepare_frames


def event(incident, state, updated, mod, **changes):
    row = {column: "?" for column in SOURCE_COLUMNS}
    row.update({
        "number": incident,
        "incident_state": state,
        "active": "false" if state == "Closed" else "true",
        "reassignment_count": "0",
        "reopen_count": "0",
        "sys_mod_count": str(mod),
        "made_sla": "true",
        "opened_at": "01/01/2020 08:00",
        "sys_updated_at": updated,
        "contact_type": "Phone",
        "category": "Category A",
        "subcategory": "Subcategory A",
        "impact": "2 - Medium",
        "urgency": "2 - Medium",
        "priority": "3 - Moderate",
        "assignment_group": "Group A",
    })
    row.update(changes)
    return row


@pytest.fixture
def raw_events():
    return pd.DataFrame([
        event("INC-A", "Active", "01/01/2020 08:00", 0),
        event("INC-A", "Resolved", "01/01/2020 10:00", 1,
              reassignment_count="1", resolved_at="01/01/2020 10:00"),
        event("INC-A", "Closed", "01/01/2020 12:00", 2,
              reassignment_count="2", reopen_count="1", made_sla="false",
              resolved_at="01/01/2020 10:00", closed_at="01/01/2020 12:00"),
        event("INC-B", "Resolved", "02/01/2020 13:00", 0,
              opened_at="02/01/2020 10:00", resolved_at="02/01/2020 13:00"),
    ])


def test_aggregation_creates_exactly_one_incident_row_and_preserves_event_rows(raw_events):
    incidents, events, report = prepare_frames(raw_events)
    assert len(incidents) == 2
    assert incidents["incident_id"].is_unique
    assert len(events) == report["raw_event_count"] == 4
    assert incidents.set_index("incident_id").loc["INC-A", "event_count"] == 3
    assert report["unique_incident_count"] == report["derived_incident_records"] == 2


def test_reassignment_reopen_and_raw_source_flag_are_aggregated(raw_events):
    incidents, _, _ = prepare_frames(raw_events)
    case = incidents.set_index("incident_id").loc["INC-A"]
    assert case["reassignment_count"] == 2
    assert case["reopen_count"] == 1
    assert bool(case["reopened"]) is True
    assert bool(case["made_sla_flag"]) is False
    assert bool(case["sla_flag_changed_during_lifecycle"]) is True


def test_resolution_and_closure_durations_are_distinct_and_in_minutes(raw_events):
    incidents, _, _ = prepare_frames(raw_events)
    cases = incidents.set_index("incident_id")
    assert cases.loc["INC-A", "resolution_minutes"] == 120
    assert cases.loc["INC-A", "closure_minutes"] == 240
    assert cases.loc["INC-B", "resolution_minutes"] == 180
    assert pd.isna(cases.loc["INC-B", "closure_minutes"])


def test_status_comes_from_latest_observed_event(raw_events):
    incidents, _, report = prepare_frames(raw_events)
    states = incidents.set_index("incident_id")["final_status"]
    assert states["INC-A"] == "Closed"
    assert states["INC-B"] == "Resolved"
    assert report["final_status_counts"] == {"Closed": 1, "Resolved": 1}


def test_identical_source_rows_are_counted_and_retained(raw_events):
    duplicate = raw_events.iloc[[3]]
    source = pd.concat([raw_events, duplicate], ignore_index=True)
    incidents, events, report = prepare_frames(source)
    assert report["exact_duplicate_rows"] == 1
    assert report["duplicate_rows_preserved"] == 1
    assert len(events) == 5
    assert incidents.set_index("incident_id").loc["INC-B", "event_count"] == 2


def test_rows_without_incident_id_are_reported_and_excluded(raw_events):
    missing_id = raw_events.iloc[[0]].copy()
    missing_id.loc[:, "number"] = pd.NA
    source = pd.concat([raw_events, missing_id], ignore_index=True)
    incidents, events, report = prepare_frames(source)
    assert len(incidents) == 2
    assert len(events) == 4
    assert report["missing_incident_id_rows_dropped"] == 1
    assert report["raw_event_count"] == 5


def test_missing_required_source_field_fails_clearly(raw_events):
    with pytest.raises(ValueError, match="missing required columns"):
        prepare_frames(raw_events.drop(columns=["number"]))

def test_tied_updates_use_modification_count_then_csv_row_for_final_event():
    raw = pd.DataFrame([
        event("INC-TIE-MOD", "Active", "01/01/2020 08:00", 0),
        event("INC-TIE-MOD", "Resolved", "01/01/2020 10:00", 1, made_sla="true", assignment_group="Group B"),
        event("INC-TIE-MOD", "Closed", "01/01/2020 10:00", 2, made_sla="false", assignment_group="Group C"),
        event("INC-TIE-ROW", "Active", "01/01/2020 08:00", 0),
        event("INC-TIE-ROW", "Resolved", "01/01/2020 10:00", 1, made_sla="true", assignment_group="Group B"),
        event("INC-TIE-ROW", "Closed", "01/01/2020 10:00", 1, made_sla="false", assignment_group="Group C"),
    ])
    incidents, _, _ = prepare_frames(raw)
    cases = incidents.set_index("incident_id")

    for incident in ("INC-TIE-MOD", "INC-TIE-ROW"):
        assert cases.loc[incident, "final_status"] == "Closed"
        assert bool(cases.loc[incident, "made_sla_flag"]) is False
        assert cases.loc[incident, "assignment_group"] == "Group C"

    assert cases.loc["INC-TIE-MOD", "source_row_latest"] == 4
    assert cases.loc["INC-TIE-ROW", "source_row_latest"] == 7

def test_invalid_numeric_ordering_values_are_reported(raw_events):
    raw_events.loc[1, "sys_mod_count"] = "not-a-number"
    _, _, report = prepare_frames(raw_events)
    assert report["invalid_numeric_values_by_column"] == {
        "reassignment_count": 0,
        "reopen_count": 0,
        "sys_mod_count": 1,
    }



@pytest.mark.parametrize("value", ["-1", "1.5", "inf", "9223372036854775808"])
def test_invalid_count_values_are_reported_and_excluded(raw_events, value):
    raw_events.loc[1, "reassignment_count"] = value
    incidents, events, report = prepare_frames(raw_events)
    assert report["invalid_numeric_values_by_column"]["reassignment_count"] == 1
    assert pd.isna(events.loc[events["source_row"] == 3, "reassignment_count"].iloc[0])
    assert incidents["reassignment_count"].dropna().ge(0).all()


def test_incident_with_only_invalid_reassignment_counts_stays_unknown(raw_events):
    source = raw_events.copy()
    source.loc[source["number"] == "INC-A", "reassignment_count"] = "1.5"

    incidents, events, report = prepare_frames(source)

    case = incidents.set_index("incident_id").loc["INC-A"]
    assert pd.isna(case["reassignment_count"])
    assert events.loc[events["incident_id"] == "INC-A", "reassignment_count"].isna().all()
    assert report["invalid_numeric_values_by_column"]["reassignment_count"] == 3


def test_incident_with_missing_reassignment_counts_stays_unknown(raw_events):
    source = raw_events.copy()
    source.loc[source["number"] == "INC-A", "reassignment_count"] = pd.NA

    incidents, events, report = prepare_frames(source)

    case = incidents.set_index("incident_id").loc["INC-A"]
    assert pd.isna(case["reassignment_count"])
    assert events.loc[events["incident_id"] == "INC-A", "reassignment_count"].isna().all()
    assert report["invalid_numeric_values_by_column"]["reassignment_count"] == 0

    
def test_source_identity_accepts_pinned_csv_and_zip(raw_events, tmp_path, monkeypatch):
    import hashlib
    import zipfile
    from src import data_preparation as prep

    csv_bytes = raw_events.to_csv(index=False).encode()
    csv_path = tmp_path / "incident_event_log.csv"
    csv_path.write_bytes(csv_bytes)
    csv_hash = hashlib.sha256(csv_bytes).hexdigest()
    monkeypatch.setattr(prep, "EXPECTED_CSV_SHA256", csv_hash)
    zip_path = tmp_path / "official.zip"
    with zipfile.ZipFile(zip_path, "w") as archive:
        archive.writestr("incident_event_log.csv", csv_bytes)
    monkeypatch.setattr(prep, "EXPECTED_ARCHIVE_SHA256", hashlib.sha256(zip_path.read_bytes()).hexdigest())
    for path in (csv_path, zip_path):
        report = prep.prepare_dataset(path, tmp_path / path.suffix[1:])
        assert report["raw_csv_sha256"] == csv_hash.upper()
        assert report["source_identity_verified"] is True
        assert report["derived_incident_records"] == 2
        assert set(report["processed_sha256"]) == {"incidents.csv", "events.csv"}
        assert bool(report["raw_archive_sha256"]) == (path == zip_path)


def test_source_identity_rejects_alternative_snapshot_before_writing(raw_events, tmp_path):
    import zipfile
    from src import data_preparation as prep

    csv_path = tmp_path / "incident_event_log.csv"
    raw_events.to_csv(csv_path, index=False)
    zip_path = tmp_path / "other.zip"
    with zipfile.ZipFile(zip_path, "w") as archive:
        archive.write(csv_path, "incident_event_log.csv")
    output = tmp_path / "processed"
    for path in (csv_path, zip_path):
        with pytest.raises(ValueError, match="SHA-256 mismatch"):
            prep.prepare_dataset(path, output)
        assert not output.exists()


def test_prepared_files_are_verified_before_loading(raw_events, tmp_path, monkeypatch):
    import hashlib
    from src import data_preparation as prep
    from src.research_analytics import DatasetUnavailable, load_dataset, _load_cached

    source = tmp_path / "incident_event_log.csv"
    payload = raw_events.to_csv(index=False).encode()
    source.write_bytes(payload)
    monkeypatch.setattr(prep, "EXPECTED_CSV_SHA256", hashlib.sha256(payload).hexdigest())
    output = tmp_path / "processed"
    report = prep.prepare_dataset(source, output)
    _load_cached.cache_clear()
    assert load_dataset(output).report["processed_sha256"] == report["processed_sha256"]
    for name in ("incidents.csv", "events.csv"):
        target = output / name
        original = target.read_bytes()
        target.write_bytes(original + b"\\n")
        _load_cached.cache_clear()
        with pytest.raises(DatasetUnavailable, match="differs"):
            load_dataset(output)
        target.write_bytes(original)
    _load_cached.cache_clear()


def test_self_consistent_hashes_still_require_matching_incident_event_counts(raw_events, tmp_path, monkeypatch):
    import hashlib
    import json
    from src import data_preparation as prep
    from src.research_analytics import DatasetUnavailable, load_dataset, _load_cached

    source = tmp_path / "incident_event_log.csv"
    payload = raw_events.to_csv(index=False).encode()
    source.write_bytes(payload)
    monkeypatch.setattr(prep, "EXPECTED_CSV_SHA256", hashlib.sha256(payload).hexdigest())
    output = tmp_path / "processed"
    prep.prepare_dataset(source, output)
    incident_path = output / "incidents.csv"
    import pandas as pd
    frame = pd.read_csv(incident_path)
    frame.loc[0, "event_count"] += 1
    frame.to_csv(incident_path, index=False)
    report_path = output / "validation_report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    report["processed_sha256"]["incidents.csv"] = hashlib.sha256(incident_path.read_bytes()).hexdigest()
    report_path.write_text(json.dumps(report), encoding="utf-8")
    _load_cached.cache_clear()
    with pytest.raises(DatasetUnavailable, match="per-incident event counts"):
        load_dataset(output)
    _load_cached.cache_clear()
