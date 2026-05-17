import logging
from datetime import datetime

from sqlalchemy.orm import Session

from backend.services.kpi_service import calculate_dashboard_overview

logger = logging.getLogger(__name__)


def build_weekly_report(db: Session) -> dict:
    overview = calculate_dashboard_overview(db=db)
    return {
        "generated_at": datetime.utcnow().isoformat(),
        "summary": overview["kpis"],
        "charts": overview["charts"],
        "period": overview["period"],
    }


def send_weekly_email_report(report: dict, recipients: list[str]) -> dict:
    logger.info("Weekly report send requested to recipients=%s", recipients)
    # Stub for SMTP/provider integration.
    return {
        "status": "queued",
        "recipients": recipients,
        "report_generated_at": report["generated_at"],
    }

