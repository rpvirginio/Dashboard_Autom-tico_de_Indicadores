from __future__ import annotations

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from backend.models import AlertEvent
from backend.services.kpi_service import calculate_dashboard_overview, get_revenue_last_days


def _create_alert(
    db: Session,
    alert_type: str,
    message: str,
    severity: str = "warning",
    payload: dict | None = None,
) -> AlertEvent:
    event = AlertEvent(
        alert_type=alert_type,
        message=message,
        severity=severity,
        payload=payload or {},
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def check_sales_drop(db: Session, drop_threshold_percent: float = 20.0) -> AlertEvent | None:
    current_window = get_revenue_last_days(db, 7)
    previous_window = get_revenue_last_days(db, 14) - current_window

    if previous_window <= 0:
        return None

    drop_pct = ((previous_window - current_window) / previous_window) * 100
    if drop_pct >= drop_threshold_percent:
        return _create_alert(
            db=db,
            alert_type="queda_vendas",
            severity="high",
            message=f"Sales dropped {drop_pct:.2f}% in the last 7 days.",
            payload={
                "current_7_days": round(current_window, 2),
                "previous_7_days": round(previous_window, 2),
                "drop_pct": round(drop_pct, 2),
            },
        )
    return None


def check_goal_achieved(db: Session, monthly_goal: float) -> AlertEvent | None:
    overview = calculate_dashboard_overview(db)
    current_revenue = overview["kpis"]["faturamento_mes"]
    if current_revenue >= monthly_goal:
        return _create_alert(
            db=db,
            alert_type="meta_atingida",
            severity="info",
            message="Monthly revenue goal achieved.",
            payload={"goal": monthly_goal, "current_revenue": current_revenue},
        )
    return None


def list_recent_alerts(db: Session, limit: int = 20) -> list[AlertEvent]:
    query = select(AlertEvent).order_by(desc(AlertEvent.created_at)).limit(limit)
    return db.execute(query).scalars().all()

