import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app import main
from src.research_analytics import ResearchDataset, filter_incidents, invalid_opened_date_filter


@pytest.fixture
def sample_dataset():
    incidents = pd.DataFrame([{
        "incident_id": "INC-TEST-1",
        "opened_at": pd.Timestamp("2020-01-01 08:00"),
        "resolved_at": pd.Timestamp("2020-01-01 10:00"),
        "closed_at": pd.Timestamp("2020-01-01 11:00"),
        "final_updated_at": pd.Timestamp("2020-01-01 11:00"),
        "final_state": "Closed",
        "final_status": "Closed",
        "active": False,
        "event_count": 2,
        "reassignment_count": 1,
        "reopen_count": 0,
        "reopened": False,
        "resolution_minutes": 120.0,
        "closure_minutes": 180.0,
        "made_sla_flag": True,
        "priority": "3 - Moderate",
        "impact": "2 - Medium",
        "urgency": "2 - Medium",
        "category": "Category 1",
        "subcategory": "Subcategory 1",
        "assignment_group": "Group 2",
        "contact_type": "Phone",
        "source_row_latest": 3,
        "sla_flag_changed_during_lifecycle": False,
        "invalid_duration": False,
    }])
    events = pd.DataFrame([
        {"source_row": 2, "incident_id": "INC-TEST-1", "event_at": pd.Timestamp("2020-01-01 08:00"), "incident_state": "Active", "active": True, "reassignment_count": 0, "reopen_count": 0, "made_sla": True, "sys_mod_count": 0, "priority": "3 - Moderate", "impact": "2 - Medium", "urgency": "2 - Medium", "category": "Category 1", "subcategory": "Subcategory 1", "assignment_group": "Group 1", "contact_type": "Phone"},
        {"source_row": 3, "incident_id": "INC-TEST-1", "event_at": pd.Timestamp("2020-01-01 11:00"), "incident_state": "Closed", "active": False, "reassignment_count": 1, "reopen_count": 0, "made_sla": True, "sys_mod_count": 2, "priority": "3 - Moderate", "impact": "2 - Medium", "urgency": "2 - Medium", "category": "Category 1", "subcategory": "Subcategory 1", "assignment_group": "Group 2", "contact_type": "Phone"},
    ])
    report = {
        "source_dataset": "UCI Incident Management Process Enriched Event Log (#498)",
        "raw_event_count": 2,
        "unique_incident_count": 1,
        "derived_incident_records": 1,
        "exact_duplicate_rows": 0,
        "duplicate_rows_preserved": 0,
        "missing_incident_id_rows_dropped": 0,
        "retained_event_rows": 2,
        "final_status_counts": {"Closed": 1},
        "unknown_status_incidents": 0,
        "missing_values_by_source_column": {},
        "invalid_date_values_by_column": {},
        "invalid_negative_duration_incidents": 0,
        "incidents_with_changing_sla_flag": 0,
        "resolution_timestamp_missing_incidents": 0,
        "closure_timestamp_missing_incidents": 0,
    }
    return ResearchDataset(incidents=incidents, events=events, report=report)


@pytest.fixture
def client(monkeypatch, sample_dataset):
    monkeypatch.setattr(main, "_load_or_none", lambda: sample_dataset)
    with TestClient(main.app) as test_client:
        yield test_client


def test_all_five_pages_render_and_navigation_is_limited_to_five_sections(client):
    for path in ("/", "/tickets", "/reassignments", "/sla", "/methodology"):
        response = client.get(path)
        assert response.status_code == 200
    overview = client.get("/").text
    assert "Understand how incidents move, reopen, and reach resolution" in overview
    assert "UCI #498" in overview
    assert "Historical incident records" in overview
    assert overview.count("aria-current=\"page\"") == 1
    assert "CRM side panel" not in overview
    assert "Revenue preserved" not in overview


def test_ticket_search_and_real_source_timeline(client):
    response = client.get("/tickets/INC-TEST-1")
    assert response.status_code == 200
    assert "INC-TEST-1" in response.text
    assert "Incident timeline" in response.text
    assert "Source CSV row 2" in response.text
    assert "Source CSV row 3" in response.text
    assert "No incidents match your search" not in response.text
    assert "Back to results" in response.text
    assert "source made_sla flag" in response.text
    assert "SLA met" not in response.text
    reassignment_page = client.get("/reassignments").text
    assert "resolved_at - opened_at" in reassignment_page
    assert "resolved_at − opened_at" in client.get("/sla").text
    assert "1 usable, 0 unavailable" in client.get("/sla").text
    api_result = client.get("/api/v1/incidents/INC-TEST-1").json()
    assert api_result["incident"]["made_sla_flag"] is True
    assert "sla_met" not in api_result["incident"]
    assert api_result["timeline"][0]["made_sla_flag"] is True
    search = client.get("/tickets", params={"q": "INC-TEST-1"})
    assert '/tickets/INC-TEST-1?q=INC-TEST-1' in search.text
    assert client.get("/tickets/INC-MISSING").status_code == 404


def test_api_only_exposes_dataset_supported_measures(client):
    result = client.get("/api/v1/overview").json()
    assert result["metrics"]["incident_count"] == 1
    assert result["metrics"]["event_count"] == 2
    keys = set(result["metrics"])
    assert not keys.intersection({"csat", "dsat", "nps", "recovery_rate", "revenue", "mrr"})
    assert result["metrics"]["made_sla_flag_counts"] == {"true": 1, "false": 0, "unknown": 0}
    assert "sla_breach_rate" not in result["metrics"]
    assert "sla_met" not in result["metrics"]
    assert "Source-provided made_sla flag" in client.get("/").text
    assert "not independently validated organisational SLA evidence" in client.get("/sla").text
    assert "not independently validated organisational SLA evidence" in client.get("/methodology").text
    assert client.get("/api/v1/incidents/INC-TEST-1").status_code == 200
    assert client.get("/api/v1/incidents/INC-MISSING").status_code == 404
    assert client.get("/api/metrics/overview").status_code == 404


def test_navigation_and_filter_controls_are_plain_language_and_explicit(client):
    overview = client.get("/").text
    assert "Understand how incidents move, reopen, and reach resolution" in overview
    assert "UCI #498" in overview
    assert 'data-filter-form' in overview
    assert "Apply filters" in overview
    assert "Reset filters" in overview
    assert 'data-filter-status' in overview
    assert "Technical documentation" in overview
    assert "API reference" not in overview


def test_filter_query_parameters_remain_reproducible(client):
    response = client.get("/tickets", params={"q": "INC-TEST-1", "page": 1})
    assert response.status_code == 200
    assert "INC-TEST-1" in response.text
    assert "/tickets/INC-TEST-1?q=INC-TEST-1" in response.text



def test_opened_date_filters_are_inclusive_and_reproducible(client, sample_dataset):
    later = sample_dataset.incidents.copy()
    later.loc[:, "incident_id"] = "INC-TEST-2"
    later.loc[:, "opened_at"] = pd.Timestamp("2020-01-02 08:00")
    frame = pd.concat([sample_dataset.incidents, later], ignore_index=True)

    first_day = filter_incidents(frame, {"start": "2020-01-01", "end": "2020-01-01"})
    second_day = filter_incidents(frame, {"start": "2020-01-02", "end": "2020-01-02"})
    whole_range = filter_incidents(frame, {"start": "2020-01-01", "end": "2020-01-02"})

    assert first_day["incident_id"].tolist() == ["INC-TEST-1"]
    assert second_day["incident_id"].tolist() == ["INC-TEST-2"]
    assert set(whole_range["incident_id"]) == {"INC-TEST-1", "INC-TEST-2"}
    assert filter_incidents(frame, {"start": "not-a-date"}).empty
    assert filter_incidents(frame, {"end": "not-a-date"}).empty
    assert filter_incidents(frame, {"start": "2020-01-03", "end": "2020-01-01"}).empty
    assert invalid_opened_date_filter({"start": "2020-01-03", "end": "2020-01-01"})
    invalid_filter_page = client.get("/", params={"start": "not-a-date"}).text
    assert "on or before" in invalid_filter_page
    assert "No incidents match these filters" in invalid_filter_page

def test_methodology_explains_stakeholder_perspectives_without_unsupported_claims(client):
    text = client.get("/methodology").text
    normalized = text.lower()
    for phrase in (
        "Customer perspective",
        "Agent perspective",
        "Manager perspective",
        "Research perspective",
        "practical support operations",
        "What the original support role could not show",
        "may indicate",
        "can be examined as process signals",
        "not directly measured",
        "do not prove causation",
    ):
        assert phrase.lower() in normalized
    assert "customer messages, sentiment, CSAT, NPS" in text
    assert "queue and staffing levels" in text
    assert "made_sla" in text
    assert "Senior Technician at Dell" in text
    assert "no Dell records, outcomes, confidential data" in text
    assert "employee performance score" not in text.lower()
    assert "Dell outcome" not in text


def test_app_shows_setup_state_when_prepared_dataset_is_absent(monkeypatch):
    monkeypatch.setattr(main, "_load_or_none", lambda: None)
    with TestClient(main.app) as test_client:
        response = test_client.get("/")
        health = test_client.get("/health").json()
    assert response.status_code == 503
    assert "No analytics data has been prepared" in response.text
    assert "does not create substitute or sample incidents" in response.text
    assert health["dataset_ready"] is False

def test_methodology_shows_numeric_source_validation(client):
    page = client.get("/methodology").text
    assert "View invalid numeric source values" in page
    assert "No invalid numeric values were found in retained source rows." in page



@pytest.mark.parametrize("params", [
    {"start": "not-a-date"},
    {"end": "2020-02-30"},
    {"start": "01/02/2020"},
    {"start": "2020-01-01T00:00:00Z"},
    {"start": "2020-01-02", "end": "2020-01-01"},
])
def test_api_rejects_invalid_calendar_filters(client, params):
    for endpoint in ("/api/v1/overview", "/api/v1/incidents",
                     "/api/v1/analysis/reassignments", "/api/v1/analysis/sla"):
        response = client.get(endpoint, params=params)
        assert response.status_code == 422
        assert "YYYY-MM-DD" in response.json()["detail"]


def test_api_calendar_range_includes_entire_end_day(client):
    response = client.get("/api/v1/incidents", params={"start": "2020-01-01", "end": "2020-01-01"})
    assert response.status_code == 200
    assert response.json()["total"] == 1


def test_resolution_buckets_include_exact_lower_boundaries(sample_dataset):
    from src.research_analytics import sla_analysis

    frame = pd.concat([sample_dataset.incidents] * 5, ignore_index=True)
    frame["resolution_minutes"] = [0, 240, 1440, 4320, None]
    result = sla_analysis(frame)
    assert [row["count"] for row in result["resolution_distribution"]] == [1, 1, 1, 1]
    assert result["resolution_distribution"][-1]["label"] == "72 hours or more"
    assert result["duration_unavailable_count"] == 1


def test_zero_duration_group_medians_are_displayed(client, sample_dataset, monkeypatch):
    frame = pd.concat([sample_dataset.incidents] * 50, ignore_index=True)
    frame["resolution_minutes"] = 0
    dataset = ResearchDataset(incidents=frame, events=sample_dataset.events, report=sample_dataset.report)
    monkeypatch.setattr(main, "_load_or_none", lambda: dataset)
    page = client.get("/sla").text
    assert "<td>Category 1</td><td>50</td><td>50</td><td>0.0</td>" in page
    assert "<td>Group 2</td><td>50</td><td>50</td><td>0.0</td>" in page


def test_incident_api_preserves_unknown_event_timestamp(client, sample_dataset):
    sample_dataset.events.loc[0, "event_at"] = pd.NaT
    response = client.get("/api/v1/incidents/INC-TEST-1")
    assert response.status_code == 200
    assert response.json()["timeline"][0]["at"] is None



def test_filtered_csv_export_uses_all_matching_rows(client, sample_dataset):
    import csv
    import io

    response = client.get("/api/v1/exports/incidents.csv", params={"q": "INC-TEST-1", "page": 99})
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert 'filename="carepulse-incidents.csv"' in response.headers["content-disposition"]
    rows = list(csv.DictReader(io.StringIO(response.text)))
    assert [row["incident_id"] for row in rows] == ["INC-TEST-1"]
    assert client.get("/api/v1/exports/incidents.csv", params={"q": "missing"}).text.count("\n") == 1
    assert client.get("/api/v1/exports/incidents.csv", params={"start": "bad"}).status_code == 422
    assert "/api/v1/exports/incidents.csv?q=INC-TEST-1" in client.get("/tickets", params={"q": "INC-TEST-1"}).text


def test_csv_export_escapes_formula_like_text():
    import csv
    import io
    from src.research_analytics import incident_export_csv

    frame = pd.DataFrame({"incident_id": ["A", "B"], "category": [" =1+1", "Normal"], "count": [0, 1]})
    rows = list(csv.DictReader(io.StringIO(incident_export_csv(frame))))
    assert rows[0]["category"] == "' =1+1"
    assert rows[1]["category"] == "Normal"
    assert rows[0]["count"] == "0"
    assert frame.loc[0, "category"] == " =1+1"


@pytest.mark.parametrize("params", [
    {"start": "2020-01-01"},
    {"end": "2020-01-01"},
    {"start": "2020-01-01", "end": "2020-01-02"},
])
def test_date_filters_exclude_unknown_opened_times(client, sample_dataset, params):
    sample_dataset.incidents.loc[:, "opened_at"] = pd.NaT
    response = client.get("/api/v1/incidents", params=params)
    assert response.status_code == 200
    assert response.json()["total"] == 0
    export = client.get("/api/v1/exports/incidents.csv", params=params)
    assert export.status_code == 200
    assert len(export.text.splitlines()) == 1



def test_priority_strata_preserve_missing_counts_and_durations(sample_dataset):
    from src.research_analytics import priority_reassignment_strata

    frame = pd.concat([sample_dataset.incidents] * 4, ignore_index=True)
    frame["priority"] = ["High", "High", "High", None]
    frame["reassignment_count"] = [0, 0, None, 2]
    frame["closure_minutes"] = [60, None, 120, 0]
    rows = priority_reassignment_strata(frame)
    lookup = {(r["priority"], r["reassignment_band"]): r for r in rows}
    assert sum(r["incidents"] for r in rows) == 4
    assert lookup[("High", "0")]["incidents"] == 2
    assert lookup[("High", "0")]["duration_observations"] == 1
    assert lookup[("High", "0")]["median_closure_minutes"] == 60
    assert lookup[("High", "0")]["q1_closure_minutes"] == 60
    assert lookup[("High", "0")]["q3_closure_minutes"] == 60
    assert lookup[("High", "Unknown")]["median_closure_minutes"] == 120
    assert lookup[("Unknown", "2+")]["median_closure_minutes"] == 0


def test_priority_strata_are_available_in_api_and_page(client):
    result = client.get("/api/v1/analysis/reassignments").json()["priority_strata"]
    assert result["duration_definition"] == "closed_at - opened_at"
    assert result["rows"][0]["incidents"] == 1
    assert "Closure time by priority and reassignment" in client.get("/reassignments").text

def test_paired_endpoint_api_and_dashboard_respect_filters(client):
    response = client.get("/api/v1/analysis/reassignments")
    assert response.status_code == 200
    result = response.json()["paired_endpoints"]
    assert result["lag_definition"] == "closed_at - resolved_at"
    assert result["rows"][0]["incidents"] >= 1
    assert "Resolution to closure time" in client.get("/reassignments").text
    empty = client.get("/api/v1/analysis/reassignments", params={"priority": "not-a-priority"})
    assert empty.json()["paired_endpoints"]["rows"] == []


def test_quarter_lag_export_matches_api_and_active_filters(client):
    import csv
    import io

    params = {"priority": "3 - Moderate"}
    api = client.get("/api/v1/analysis/reassignments", params=params)
    exported = client.get("/api/v1/exports/closure-lag-quarters.csv", params=params)
    assert exported.status_code == 200
    assert exported.headers["content-type"].startswith("text/csv")
    assert exported.headers["x-content-type-options"] == "nosniff"
    rows = list(csv.DictReader(io.StringIO(exported.text)))
    expected = api.json()["closure_lag_quarter_reassignment"]
    assert len(rows) == len(expected) == 1
    for field, value in expected[0].items():
        assert rows[0][field] == str(value)
    assert rows[0]["near_five_days_pct"] == "0.00"
    assert rows[0]["at_least_seven_days_pct"] == "0.00"
    assert "priority=3+-+Moderate" in client.get("/reassignments", params=params).text
    empty = client.get("/api/v1/exports/closure-lag-quarters.csv",
                       params={"priority": "not-a-priority"})
    assert len(empty.text.splitlines()) == 1
    assert client.get("/api/v1/exports/closure-lag-quarters.csv",
                      params={"start": "invalid"}).status_code == 422


def test_quarter_export_percentage_uses_paired_denominator(client, sample_dataset, monkeypatch):
    frame = sample_dataset.incidents.copy()
    frame["incident_id"] = ["PAIR"]
    frame["resolution_minutes"] = [60.0]
    frame["closure_minutes"] = [7260.0]
    from src.research_analytics import ResearchDataset
    monkeypatch.setattr(main, "_load_or_none", lambda: ResearchDataset(
        incidents=frame, events=sample_dataset.events, report=sample_dataset.report))
    import csv
    import io
    response = client.get("/api/v1/exports/closure-lag-quarters.csv")
    row = list(csv.DictReader(io.StringIO(response.text)))[0]
    assert row["paired_observations"] == "1"
    assert row["near_five_days"] == "1"
    assert row["near_five_days_pct"] == "100.00"
    assert row["at_least_seven_days_pct"] == "0.00"
