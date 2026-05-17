from __future__ import annotations

from datetime import date, datetime, timedelta

import pandas as pd
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from backend.models import DataSource, KpiSnapshot, SaleRecord


def upsert_sales_records(db: Session, data_source: DataSource, records_df: pd.DataFrame) -> int:
    db.execute(delete(SaleRecord).where(SaleRecord.data_source_id == data_source.id))
    db.flush()

    payload = records_df.to_dict(orient="records")
    entities = []
    for row in payload:
        entities.append(
            SaleRecord(
                data_source_id=data_source.id,
                record_date=row["date"],
                revenue=float(row["revenue"]),
                is_new_customer=bool(row["new_customer"]),
                leads=int(row["leads"]),
                conversions=int(row["conversions"]),
                raw_payload=row,
            )
        )

    db.add_all(entities)
    db.commit()
    return len(entities)


def _month_bounds(reference_date: date | None = None) -> tuple[date, date]:
    ref = reference_date or date.today()
    first_day = ref.replace(day=1)
    next_month = (first_day + timedelta(days=32)).replace(day=1)
    last_day = next_month - timedelta(days=1)
    return first_day, last_day


def _records_to_dataframe(records: list[SaleRecord]) -> pd.DataFrame:
    if not records:
        return pd.DataFrame(columns=["date", "revenue", "new_customer", "leads", "conversions"])

    rows = [
        {
            "date": r.record_date,
            "revenue": r.revenue,
            "new_customer": r.is_new_customer,
            "leads": r.leads,
            "conversions": r.conversions,
        }
        for r in records
    ]
    return pd.DataFrame(rows)


def calculate_dashboard_overview(db: Session, reference_date: date | None = None) -> dict:
    first_day, last_day = _month_bounds(reference_date)
    query = select(SaleRecord).where(
        SaleRecord.record_date >= first_day,
        SaleRecord.record_date <= last_day,
    )
    records = db.execute(query).scalars().all()
    df = _records_to_dataframe(records)

    if df.empty:
        return {
            "period": {"start": str(first_day), "end": str(last_day)},
            "kpis": {
                "vendas_mes": 0,
                "faturamento_mes": 0.0,
                "novos_clientes": 0,
                "taxa_conversao": 0.0,
            },
            "charts": {"faturamento_diario": []},
        }

    vendas_mes = int(df["conversions"].sum())
    faturamento_mes = float(df["revenue"].sum())
    novos_clientes = int(df["new_customer"].sum())
    leads_total = int(df["leads"].sum())
    taxa_conversao = round((vendas_mes / leads_total * 100) if leads_total else 0.0, 2)

    revenue_daily = (
        df.groupby("date", as_index=False)["revenue"]
        .sum()
        .sort_values("date")
        .rename(columns={"date": "day", "revenue": "value"})
    )
    chart = [
        {"day": str(row["day"]), "value": round(float(row["value"]), 2)}
        for _, row in revenue_daily.iterrows()
    ]

    return {
        "period": {"start": str(first_day), "end": str(last_day)},
        "kpis": {
            "vendas_mes": vendas_mes,
            "faturamento_mes": round(faturamento_mes, 2),
            "novos_clientes": novos_clientes,
            "taxa_conversao": taxa_conversao,
        },
        "charts": {"faturamento_diario": chart},
    }


def persist_snapshot(db: Session, snapshot_date: date | None = None) -> dict:
    ref = snapshot_date or date.today()
    overview = calculate_dashboard_overview(db=db, reference_date=ref)

    snapshot = KpiSnapshot(
        snapshot_date=ref,
        sales_month=overview["kpis"]["vendas_mes"],
        billing_month=overview["kpis"]["faturamento_mes"],
        new_customers=overview["kpis"]["novos_clientes"],
        conversion_rate=overview["kpis"]["taxa_conversao"],
        details=overview,
    )
    db.add(snapshot)
    db.commit()

    return overview


def get_revenue_last_days(db: Session, days: int) -> float:
    end_date = date.today()
    start_date = end_date - timedelta(days=days - 1)
    stmt = select(func.coalesce(func.sum(SaleRecord.revenue), 0.0)).where(
        SaleRecord.record_date >= start_date,
        SaleRecord.record_date <= end_date,
    )
    return float(db.execute(stmt).scalar_one())

