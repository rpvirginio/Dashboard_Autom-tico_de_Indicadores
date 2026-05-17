import pandas as pd

from backend.integrations.base import BaseIntegration


class GoogleSheetsIntegration(BaseIntegration):
    def fetch_records(self, config: dict) -> pd.DataFrame:
        sheet_url = config.get("sheet_url")
        if not sheet_url:
            raise ValueError("config.sheet_url is required for Google Sheets integration")

        csv_url = self._to_csv_url(sheet_url)
        df = pd.read_csv(csv_url)
        return self.normalize(df)

    @staticmethod
    def _to_csv_url(sheet_url: str) -> str:
        if "/export?format=csv" in sheet_url:
            return sheet_url

        if "/edit" in sheet_url:
            return sheet_url.split("/edit")[0] + "/export?format=csv"

        return sheet_url

