import os

from dotenv import load_dotenv
from sqlalchemy import select

from backend.celery_app import celery_app
from backend.database import SessionLocal
from backend.integrations.factory import create_integration
from backend.models import DataSource
from backend.services import alert_service, kpi_service, report_service

load_dotenv()


@celery_app.task(name="backend.tasks.sync_source")
def sync_source(data_source_id: int) -> dict:
    db = SessionLocal()
    try:
        source = db.get(DataSource, data_source_id)
        if not source or not source.is_active:
            return {"status": "skipped", "data_source_id": data_source_id}

        integration = create_integration(source.source_type)
        records = integration.fetch_records(source.config or {})
        count = kpi_service.upsert_sales_records(db, source, records)

        return {
            "status": "success",
            "data_source_id": data_source_id,
            "records_synced": count,
        }
    finally:
        db.close()


@celery_app.task(name="backend.tasks.sync_all_sources")
def sync_all_sources() -> dict:
    db = SessionLocal()
    try:
        ids = db.execute(
            select(DataSource.id).where(DataSource.is_active.is_(True))
        ).scalars().all()
    finally:
        db.close()

    results = [sync_source(data_source_id) for data_source_id in ids]
    return {"status": "success", "sources_processed": len(ids), "results": results}


@celery_app.task(name="backend.tasks.evaluate_alerts")
def evaluate_alerts() -> dict:
    db = SessionLocal()
    try:
        triggered = []
        sales_drop = alert_service.check_sales_drop(db=db, drop_threshold_percent=20.0)
        if sales_drop:
            triggered.append(sales_drop.alert_type)

        goal_value = float(os.getenv("DEFAULT_MONTHLY_GOAL", "50000"))
        goal_alert = alert_service.check_goal_achieved(db=db, monthly_goal=goal_value)
        if goal_alert:
            triggered.append(goal_alert.alert_type)

        return {"status": "success", "triggered_alerts": triggered}
    finally:
        db.close()


@celery_app.task(name="backend.tasks.send_weekly_report")
def send_weekly_report() -> dict:
    db = SessionLocal()
    try:
        report = report_service.build_weekly_report(db)
        recipients = [
            email.strip()
            for email in os.getenv("REPORT_RECIPIENTS", "ops@company.com").split(",")
            if email.strip()
        ]
        dispatch = report_service.send_weekly_email_report(report, recipients)
        return {"status": "success", "dispatch": dispatch}
    finally:
        db.close()

