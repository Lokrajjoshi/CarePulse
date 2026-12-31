"""CarePulse: IT support incident analytics for UCI dataset #498."""

from __future__ import annotations

import csv
import io
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from src.data_preparation import OUTPUT_DIR
from src.research_analytics import (
    DatasetUnavailable,
    filter_incidents,
    invalid_opened_date_filter,
    filter_options,
    incident_timeline,
    incident_export_csv,
    json_records,
    load_dataset,
    overview_metrics,
    reassignment_analysis,
    sla_analysis,
)

ROOT = Path(__file__).resolve().parents[1]
app = FastAPI(
    title="CarePulse: IT Support Incident Analytics",
    description="Descriptive analysis of the historical public UCI #498 incident event log.",
    version="2.0.0",
)
app.mount("/static", StaticFiles(directory=ROOT / "app" / "static"), name="static")
templates = Jinja2Templates(directory=ROOT / "app" / "templates")
templates.env.filters["format_number"] = lambda value: f"{int(value):,}" if value is not None else "Not available"


def _load_or_none() -> Any:
    try:
        return load_dataset(OUTPUT_DIR)
    except DatasetUnavailable:
        return None


def _unavailable(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "data_unavailable.html", {"request": request}, status_code=503)


def _context(request: Request, dataset: Any, frame: Any | None = None) -> dict[str, Any]:
    current = frame if frame is not None else dataset.incidents
    params = dict(request.query_params)
    options = filter_options(dataset.incidents)
    return {
        "request": request,
        "report": dataset.report,
        "filters": params,
        "filter_error": invalid_opened_date_filter(params),
        "filter_options": options,
        "filtered_count": int(len(current)),
        "available_count": int(len(dataset.incidents)),
        "dataset_label": "Historical public IT incident event-log dataset (UCI #498), analysed locally for academic research.",
    }


@app.get("/health")
def health() -> dict[str, Any]:
    dataset = _load_or_none()
    if dataset is None:
        return {"status": "dataset_required", "dataset_ready": False, "required_dataset": "UCI #498"}
    return {
        "status": "ok",
        "dataset_ready": True,
        "dataset": "UCI #498",
        "incidents": int(len(dataset.incidents)),
        "event_rows": int(len(dataset.events)),
    }


@app.get("/", response_class=HTMLResponse)
@app.get("/overview", response_class=HTMLResponse, include_in_schema=False)
@app.get("/dashboard", response_class=HTMLResponse, include_in_schema=False)
def overview_page(request: Request) -> HTMLResponse:
    dataset = _load_or_none()
    if dataset is None:
        return _unavailable(request)
    frame = filter_incidents(dataset.incidents, dict(request.query_params))
    context = _context(request, dataset, frame)
    context["metrics"] = overview_metrics(frame, dataset.report)
    return templates.TemplateResponse(request, "overview.html", context)


@app.get("/tickets", response_class=HTMLResponse)
@app.get("/explorer", response_class=HTMLResponse, include_in_schema=False)
@app.get("/cases", response_class=HTMLResponse, include_in_schema=False)
def ticket_explorer(request: Request, page: int = Query(default=1, ge=1)) -> HTMLResponse:
    dataset = _load_or_none()
    if dataset is None:
        return _unavailable(request)
    params = dict(request.query_params)
    frame = filter_incidents(dataset.incidents, params)
    frame = frame.sort_values(["opened_at", "incident_id"], ascending=[False, True], na_position="last")
    page_size = 50
    page_count = max(1, (len(frame) + page_size - 1) // page_size)
    page = min(page, page_count)
    current_page = frame.iloc[(page - 1) * page_size:page * page_size]
    selected_id = str(params.get("incident", "") or "").strip()
    selected = None
    timeline: list[dict[str, Any]] = []
    if selected_id:
        matches = dataset.incidents.loc[dataset.incidents["incident_id"] == selected_id]
        if not matches.empty:
            selected = json_records(matches)[0]
            timeline = incident_timeline(dataset.events, selected_id)
    context = _context(request, dataset, frame)
    context.update({
        "incidents": json_records(current_page),
        "is_detail": False,
        "page": page,
        "page_count": page_count,
        "page_size": page_size,
        "query_without_page": {key: value for key, value in params.items() if key != "page"},
        "previous_url": "/tickets?" + urlencode({**{key: value for key, value in params.items() if key != "page"}, "page": page - 1}),
        "next_url": "/tickets?" + urlencode({**{key: value for key, value in params.items() if key != "page"}, "page": page + 1}),
        "query_string": urlencode({key: value for key, value in params.items() if key != "page"}),
        "export_url": "/api/v1/exports/incidents.csv?" + urlencode({
            key: value for key, value in params.items()
            if key in {"q", "status", "category", "priority", "assignment_group", "start", "end"}
        }),
        "selected": selected,
        "timeline": timeline,
    })
    return templates.TemplateResponse(request, "ticket_explorer.html", context)


@app.get("/tickets/{incident_id}", response_class=HTMLResponse)
def ticket_detail(request: Request, incident_id: str) -> HTMLResponse:
    dataset = _load_or_none()
    if dataset is None:
        return _unavailable(request)
    match = dataset.incidents.loc[dataset.incidents["incident_id"].astype(str) == incident_id]
    if match.empty:
        raise HTTPException(status_code=404, detail="Incident not found in the UCI dataset.")
    params = dict(request.query_params)
    frame = filter_incidents(dataset.incidents, params)
    context = _context(request, dataset, frame)
    context.update({
        "incidents": [],
        "is_detail": True,
        "page": 1,
        "page_count": 1,
        "page_size": 50,
        "query_without_page": params,
        "previous_url": "",
        "next_url": "",
        "selected": json_records(match)[0],
        "back_to_results": "/tickets?" + urlencode(params) if params else "/tickets",
        "timeline": incident_timeline(dataset.events, incident_id),
    })
    return templates.TemplateResponse(request, "ticket_explorer.html", context)


@app.get("/reassignments", response_class=HTMLResponse)
def reassignment_page(request: Request) -> HTMLResponse:
    dataset = _load_or_none()
    if dataset is None:
        return _unavailable(request)
    frame = filter_incidents(dataset.incidents, dict(request.query_params))
    context = _context(request, dataset, frame)
    context["analysis"] = reassignment_analysis(frame)
    export_params = {key: value for key, value in request.query_params.items()
                     if key in {"q", "status", "category", "priority", "assignment_group", "start", "end"}}
    context["quarter_export_url"] = "/api/v1/exports/closure-lag-quarters.csv" + (
        "?" + urlencode(export_params) if export_params else ""
    )
    return templates.TemplateResponse(request, "reassignment_analysis.html", context)


@app.get("/sla", response_class=HTMLResponse)
def sla_page(request: Request) -> HTMLResponse:
    dataset = _load_or_none()
    if dataset is None:
        return _unavailable(request)
    frame = filter_incidents(dataset.incidents, dict(request.query_params))
    context = _context(request, dataset, frame)
    context["analysis"] = sla_analysis(frame)
    return templates.TemplateResponse(request, "sla_analysis.html", context)


@app.get("/methodology", response_class=HTMLResponse)
def methodology_page(request: Request) -> HTMLResponse:
    dataset = _load_or_none()
    if dataset is None:
        return _unavailable(request)
    context = _context(request, dataset)
    context["data_source"] = (ROOT / "data" / "raw" / "DATA_SOURCE.md").read_text(encoding="utf-8") if (ROOT / "data" / "raw" / "DATA_SOURCE.md").is_file() else "Dataset attribution file is missing."
    return templates.TemplateResponse(request, "methodology.html", context)


def _api_filter(frame: Any, params: dict[str, Any]) -> Any:
    if invalid_opened_date_filter(params):
        raise HTTPException(status_code=422, detail="Use YYYY-MM-DD dates with start on or before end.")
    return filter_incidents(frame, params)


@app.get("/api/v1/exports/incidents.csv")
def export_incidents(request: Request) -> Response:
    """Download all matching prepared incidents, independent of pagination."""
    dataset = _load_or_none()
    if dataset is None:
        raise HTTPException(status_code=503, detail="UCI #498 data is not prepared.")
    frame = _api_filter(dataset.incidents, dict(request.query_params))
    frame = frame.sort_values(["opened_at", "incident_id"], ascending=[False, True], na_position="last")
    return Response(
        content=incident_export_csv(frame),
        media_type="text/csv",
        headers={
            "Content-Disposition": 'attachment; filename="carepulse-incidents.csv"',
            "X-Content-Type-Options": "nosniff",
        },
    )


@app.get("/api/v1/exports/closure-lag-quarters.csv")
def export_closure_lag_quarters(request: Request) -> Response:
    """Export the displayed quarter × reassignment summary with its denominators."""
    dataset = _load_or_none()
    if dataset is None:
        raise HTTPException(status_code=503, detail="UCI #498 data is not prepared.")
    frame = _api_filter(dataset.incidents, dict(request.query_params))
    rows = reassignment_analysis(frame)["closure_lag_quarter_reassignment"]
    for row in rows:
        n = row["paired_observations"]
        row["near_five_days_pct"] = f'{100 * row["near_five_days"] / n:.2f}' if n else ""
        row["at_least_seven_days_pct"] = f'{100 * row["at_least_seven_days"] / n:.2f}' if n else ""
    columns = ("opening_quarter", "reassignment_band", "incidents",
               "paired_observations", "unavailable_endpoints", "reversed_endpoints",
               "near_five_days", "at_least_seven_days",
               "near_five_days_pct", "at_least_seven_days_pct")
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return Response(content=output.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="carepulse-closure-lag-quarters.csv"',
                             "X-Content-Type-Options": "nosniff"})


@app.get("/api/v1/overview")
def api_overview(request: Request) -> dict[str, Any]:
    dataset = _load_or_none()
    if dataset is None:
        raise HTTPException(status_code=503, detail="UCI #498 data is not prepared. Follow the local setup steps in the README.")
    frame = _api_filter(dataset.incidents, dict(request.query_params))
    return {"dataset": dataset.report["source_dataset"], "metrics": overview_metrics(frame, dataset.report), "validation": dataset.report}


@app.get("/api/v1/incidents")
def api_incidents(
    q: str = "", status: str = "", category: str = "", priority: str = "", assignment_group: str = "",
    start: str = "", end: str = "", page: int = Query(default=1, ge=1), page_size: int = Query(default=50, ge=1, le=200),
) -> dict[str, Any]:
    dataset = _load_or_none()
    if dataset is None:
        raise HTTPException(status_code=503, detail="UCI #498 data is not prepared. Follow the local setup steps in the README.")
    params = {"q": q, "status": status, "category": category, "priority": priority, "assignment_group": assignment_group, "start": start, "end": end}
    frame = _api_filter(dataset.incidents, params).sort_values(["opened_at", "incident_id"], ascending=[False, True], na_position="last")
    page_count = max(1, (len(frame) + page_size - 1) // page_size)
    page = min(page, page_count)
    selected = frame.iloc[(page - 1) * page_size:page * page_size]
    return {"total": int(len(frame)), "page": page, "page_size": page_size, "page_count": page_count, "incidents": json_records(selected)}


@app.get("/api/v1/incidents/{incident_id}")
def api_incident(incident_id: str) -> dict[str, Any]:
    dataset = _load_or_none()
    if dataset is None:
        raise HTTPException(status_code=503, detail="UCI #498 data is not prepared. Follow the local setup steps in the README.")
    match = dataset.incidents.loc[dataset.incidents["incident_id"].astype(str) == incident_id]
    if match.empty:
        raise HTTPException(status_code=404, detail="Incident not found in the UCI dataset.")
    incident = json_records(match)[0]
    return {"incident": incident, "timeline": incident_timeline(dataset.events, incident_id)}


@app.get("/api/v1/analysis/reassignments")
def api_reassignments(request: Request) -> dict[str, Any]:
    dataset = _load_or_none()
    if dataset is None:
        raise HTTPException(status_code=503, detail="UCI #498 data is not prepared.")
    return reassignment_analysis(_api_filter(dataset.incidents, dict(request.query_params)))


@app.get("/api/v1/analysis/sla")
def api_sla(request: Request) -> dict[str, Any]:
    dataset = _load_or_none()
    if dataset is None:
        raise HTTPException(status_code=503, detail="UCI #498 data is not prepared.")
    return sla_analysis(_api_filter(dataset.incidents, dict(request.query_params)))


@app.get("/legacy/{path:path}", include_in_schema=False)
def legacy_routes(path: str) -> RedirectResponse:
    """Redirect common bookmarks into the five-page academic project."""
    if path in {"dashboard", "overview"}:
        return RedirectResponse("/", status_code=302)
    if path in {"explorer", "cases", "journey"}:
        return RedirectResponse("/tickets", status_code=302)
    if path in {"risk-monitor", "recovery", "recommendations"}:
        return RedirectResponse("/reassignments", status_code=302)
    if path in {"promise-wait", "dsat-drivers"}:
        return RedirectResponse("/sla", status_code=302)
    return RedirectResponse("/methodology", status_code=302)

