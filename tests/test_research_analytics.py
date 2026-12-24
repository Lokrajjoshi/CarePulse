import pandas as pd
import pytest

from src.research_analytics import (
    filter_incidents,
    filter_options,
    overview_metrics,
    reassignment_analysis,
    sla_analysis,
    incident_timeline,
)


@pytest.fixture
def incidents():
    return pd.DataFrame([
        {"incident_id": "INC-1", "opened_at": "2020-01-01", "final_status": "Closed", "category": "Cat A", "priority": "1 - Critical", "assignment_group": "G1", "event_count": 2, "resolution_minutes": 120, "reassignment_count": 0, "reopen_count": 0, "made_sla_flag": True, "sla_flag_changed_during_lifecycle": False},
        {"incident_id": "INC-2", "opened_at": "2020-01-10", "final_status": "Closed", "category": "Cat A", "priority": "2 - High", "assignment_group": "G2", "event_count": 3, "resolution_minutes": 240, "reassignment_count": 1, "reopen_count": 1, "made_sla_flag": False, "sla_flag_changed_during_lifecycle": True},
        {"incident_id": "INC-3", "opened_at": "2020-02-01", "final_status": "Resolved", "category": "Cat B", "priority": "3 - Moderate", "assignment_group": "G1", "event_count": 1, "resolution_minutes": 360, "reassignment_count": 2, "reopen_count": 0, "made_sla_flag": True, "sla_flag_changed_during_lifecycle": False},
        {"incident_id": "INC-4", "opened_at": "2020-02-04", "final_status": "Unknown", "category": None, "priority": None, "assignment_group": None, "event_count": 1, "resolution_minutes": None, "reassignment_count": None, "reopen_count": None, "made_sla_flag": None, "sla_flag_changed_during_lifecycle": False},
    ]).assign(opened_at=lambda frame: pd.to_datetime(frame["opened_at"]), closure_minutes=[180, 300, 420, None])


def test_overview_rates_and_raw_source_flag_counts(incidents):
    metrics = overview_metrics(incidents, {"raw_event_count": 9})
    assert metrics["duration_definition"] == "resolved_at - opened_at"
    assert metrics["incident_count"] == 4
    assert metrics["event_count"] == 7
    assert metrics["median_resolution_hours"] == 4.0
    assert metrics["reassignment_rate"] == {"value": 66.7, "numerator": 2, "denominator": 3}
    assert metrics["reopened_rate"] == {"value": 33.3, "numerator": 1, "denominator": 3}
    assert metrics["final_closed_rate"] == {"value": 50.0, "numerator": 2, "denominator": 4}
    assert metrics["made_sla_flag_counts"] == {"true": 2, "false": 1, "unknown": 1}
    assert metrics["category_delays"] == []
    assert metrics["all_final_states_closed"] is False


def test_reassignment_and_reopening_comparisons_exclude_unknown_counts(incidents):
    result = reassignment_analysis(incidents)
    assert result["duration_definition"] == "resolved_at - opened_at"
    assert result["resolution_by_reassignment"] == {"yes": 300.0, "no": 120.0}
    assert result["resolution_by_reopen"] == {"yes": 240.0, "no": 240.0}
    assert result["unknown_reassignment_records"] == 1
    assert sum(bucket["count"] for bucket in result["distribution"]) == 3


def test_resolution_analysis_reports_uninterpreted_source_flags(incidents):
    result = sla_analysis(incidents)
    assert result["duration_definition"] == "resolved_at - opened_at"
    assert result["made_sla_flag_counts"] == {"true": 2, "false": 1, "unknown": 1}
    assert result["by_priority"][0]["made_sla_flag_true"] == 1
    assert [item["count"] for item in result["resolution_distribution"]] == [1, 2, 0, 0]
    assert result["thresholds_hours"] == [4, 24, 72]


def test_filters_apply_incident_id_status_category_priority_group_and_dates(incidents):
    params = {"q": "inc-2", "status": "Closed", "category": "Cat A", "priority": "2 - High", "assignment_group": "G2", "start": "2020-01-10", "end": "2020-01-10"}
    result = filter_incidents(incidents, params)
    assert result["incident_id"].tolist() == ["INC-2"]
    assert filter_incidents(incidents, {"q": "no-such-ticket"}).empty


def test_unknown_is_filterable_and_event_count_tracks_the_selected_incidents(incidents):
    assert "Unknown" in filter_options(incidents)["category"]
    unknown = filter_incidents(incidents, {"category": "Unknown"})
    assert unknown["incident_id"].tolist() == ["INC-4"]
    assert overview_metrics(unknown, {"raw_event_count": 99})["event_count"] == 1


def test_source_flag_counts_do_not_coerce_non_boolean_values(incidents):
    incidents.loc[0, "made_sla_flag"] = 1
    incidents.loc[1, "made_sla_flag"] = "true"

    result = overview_metrics(incidents, {"raw_event_count": 9})

    assert result["made_sla_flag_counts"] == {"true": 1, "false": 0, "unknown": 3}


def test_timeline_keeps_missing_event_counts_as_unknown():
    events = pd.DataFrame([
        {
            "incident_id": "INC-4",
            "event_at": pd.Timestamp("2020-02-04"),
            "sys_mod_count": 1,
            "source_row": 9,
            "incident_state": None,
            "assignment_group": None,
            "reassignment_count": pd.NA,
            "reopen_count": pd.NA,
            "made_sla": pd.NA,
        }
    ])

    timeline = incident_timeline(events, "INC-4")

    assert timeline == [{
        "source_row": 9,
        "at": pd.Timestamp("2020-02-04"),
        "state": "Unknown",
        "assignment_group": "Unknown",
        "reassignments": None,
        "reopens": None,
        "made_sla_flag": None,
    }]
