import pandas as pd

from backend.integrations.base import BaseIntegration


class CSVIntegration(BaseIntegration):
    def fetch_records(self, config: dict) -> pd.DataFrame:
        file_path = config.get("file_path")
        delimiter = config.get("delimiter", ",")

        if not file_path:
            raise ValueError("config.file_path is required for CSV integration")

        df = pd.read_csv(file_path, delimiter=delimiter)
        return self.normalize(df)

