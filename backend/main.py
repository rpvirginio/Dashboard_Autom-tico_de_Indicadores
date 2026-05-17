from __future__ import annotations

from datetime import date

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database import engine, get_db
from backend.integrations.factory import create_integration
from backend.models import Base, DataSource
from backend.services import alert_service, kpi_service, report_service
from backend.tasks import (
    evaluate_alerts as evaluate_alerts_task,
    send_weekly_report as send_weekly_report_task,
    sync_all_sources as sync_all_sources_task,
)


class DataSourceCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    source_type: str = Field(..., description="csv | google_sheets | api | database")
    config: dict = Field(default_factory=dict)
    is_active: bool = True


class DataSourceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    source_type: str
    config: dict
    is_active: bool


class GoalRequest(BaseModel):
    monthly_goal: float = Field(..., gt=0)


class ReportRequest(BaseModel):
    recipients: list[str] = Field(default_factory=list)


app = FastAPI(title="SaaS KPI Dashboard API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    Base.metadata.create_all(bind=engine)


@app.get("/health")
def health_check() -> dict:
    return {"status": "ok"}


@app.post("/api/data-sources", response_model=DataSourceResponse)
def create_data_source(payload: DataSourceCreate, db: Session = Depends(get_db)) -> DataSource:
    try:
        create_integration(payload.source_type)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    source = DataSource(
        name=payload.name,
        source_type=payload.source_type,
        config=payload.config,
        is_active=payload.is_active,
    )
    db.add(source)
    db.commit()
    db.refresh(source)
    return source


@app.get("/api/data-sources", response_model=list[DataSourceResponse])
def list_data_sources(db: Session = Depends(get_db)) -> list[DataSource]:
    return db.execute(select(DataSource).order_by(DataSource.id.asc())).scalars().all()


@app.post("/api/data-sources/{source_id}/sync")
def sync_data_source(source_id: int, db: Session = Depends(get_db)) -> dict:
    source = db.get(DataSource, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Data source not found")
    if not source.is_active:
        raise HTTPException(status_code=400, detail="Data source is inactive")

    try:
        integration = create_integration(source.source_type)
        records_df = integration.fetch_records(source.config or {})
        synced = kpi_service.upsert_sales_records(db=db, data_source=source, records_df=records_df)
        return {"status": "success", "records_synced": synced, "source_id": source_id}
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"Sync failed: {exc}") from exc


@app.post("/api/data-sources/sync/all")
def sync_all_sources(async_mode: bool = Query(default=True)) -> dict:
    if async_mode:
        task = sync_all_sources_task.delay()
        return {"status": "queued", "task_id": task.id}

    return sync_all_sources_task()


@app.get("/api/dashboard/overview")
def dashboard_overview(
    reference_date: date | None = Query(default=None, description="YYYY-MM-DD"),
    db: Session = Depends(get_db),
) -> dict:
    return kpi_service.calculate_dashboard_overview(db=db, reference_date=reference_date)


@app.get("/api/alerts")
def get_alerts(db: Session = Depends(get_db), limit: int = Query(default=20, ge=1, le=100)) -> dict:
    alerts = alert_service.list_recent_alerts(db, limit=limit)
    return {
        "items": [
            {
                "id": item.id,
                "alert_type": item.alert_type,
                "severity": item.severity,
                "message": item.message,
                "payload": item.payload,
                "created_at": item.created_at.isoformat(),
            }
            for item in alerts
        ]
    }


@app.post("/api/alerts/evaluate")
def evaluate_alerts(async_mode: bool = Query(default=True)) -> dict:
    if async_mode:
        task = evaluate_alerts_task.delay()
        return {"status": "queued", "task_id": task.id}

    return evaluate_alerts_task()


@app.post("/api/alerts/check-goal")
def check_goal(payload: GoalRequest, db: Session = Depends(get_db)) -> dict:
    alert = alert_service.check_goal_achieved(db=db, monthly_goal=payload.monthly_goal)
    return {
        "status": "success",
        "goal_reached": bool(alert),
        "alert_id": alert.id if alert else None,
    }


@app.get("/api/reports/weekly/preview")
def preview_weekly_report(db: Session = Depends(get_db)) -> dict:
    return report_service.build_weekly_report(db=db)


@app.post("/api/reports/weekly/send")
def send_weekly_report(
    payload: ReportRequest,
    async_mode: bool = Query(default=True),
    db: Session = Depends(get_db),
) -> dict:
    if async_mode:
        task = send_weekly_report_task.delay()
        return {"status": "queued", "task_id": task.id}

    recipients = payload.recipients or ["ops@company.com"]
    report = report_service.build_weekly_report(db=db)
    dispatch = report_service.send_weekly_email_report(report=report, recipients=recipients)
    return {"status": "success", "dispatch": dispatch}
