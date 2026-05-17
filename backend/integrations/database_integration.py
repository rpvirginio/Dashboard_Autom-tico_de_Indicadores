import pandas as pd
from sqlalchemy import create_engine

from backend.integrations.base import BaseIntegration


class DatabaseIntegration(BaseIntegration):
    def fetch_records(self, config: dict) -> pd.DataFrame:
        connection_url = config.get("connection_url")
        query = config.get("query")

        if not connection_url:
            raise ValueError("config.connection_url is required for Database integration")
        if not query:
            raise ValueError("config.query is required for Database integration")

        engine = create_engine(connection_url, pool_pre_ping=True)
        try:
            df = pd.read_sql_query(query, engine)
        finally:
            engine.dispose()

        return self.normalize(df)

