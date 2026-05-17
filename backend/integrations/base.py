from __future__ import annotations

from abc import ABC, abstractmethod

import pandas as pd

REQUIRED_COLUMNS = ["date", "revenue", "new_customer", "leads", "conversions"]


class BaseIntegration(ABC):
    @abstractmethod
    def fetch_records(self, config: dict) -> pd.DataFrame:
        """Return a DataFrame containing sales records."""

    def normalize(self, df: pd.DataFrame) -> pd.DataFrame:
        normalized = df.copy()

        alias_map = {
            "record_date": "date",
            "data": "date",
            "valor": "revenue",
            "faturamento": "revenue",
            "novo_cliente": "new_customer",
            "leads_total": "leads",
            "vendas": "conversions",
        }
        normalized.rename(columns=alias_map, inplace=True)

        for column in REQUIRED_COLUMNS:
            if column not in normalized.columns:
                normalized[column] = 0 if column != "date" else pd.Timestamp.utcnow().date()

        normalized["date"] = pd.to_datetime(normalized["date"], errors="coerce").dt.date
        normalized["revenue"] = pd.to_numeric(normalized["revenue"], errors="coerce").fillna(0.0)

        bool_map = {
            "true": True,
            "1": True,
            "yes": True,
            "y": True,
            "sim": True,
            "false": False,
            "0": False,
            "no": False,
            "n": False,
            "nao": False,
        }
        normalized["new_customer"] = (
            normalized["new_customer"]
            .astype(str)
            .str.strip()
            .str.lower()
            .map(bool_map)
            .fillna(False)
            .astype(bool)
        )
        normalized["leads"] = pd.to_numeric(normalized["leads"], errors="coerce").fillna(0).astype(int)
        normalized["conversions"] = (
            pd.to_numeric(normalized["conversions"], errors="coerce").fillna(0).astype(int)
        )

        normalized = normalized[REQUIRED_COLUMNS]
        normalized.dropna(subset=["date"], inplace=True)
        return normalized
