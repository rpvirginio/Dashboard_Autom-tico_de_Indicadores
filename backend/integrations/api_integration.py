import pandas as pd
import requests

from backend.integrations.base import BaseIntegration


class APIIntegration(BaseIntegration):
    def fetch_records(self, config: dict) -> pd.DataFrame:
        url = config.get("url")
        method = config.get("method", "GET").upper()
        headers = config.get("headers", {})
        params = config.get("params", {})
        timeout = int(config.get("timeout", 20))
        data_key = config.get("data_key")

        if not url:
            raise ValueError("config.url is required for API integration")

        response = requests.request(
            method=method,
            url=url,
            headers=headers,
            params=params if method == "GET" else None,
            json=params if method in {"POST", "PUT", "PATCH"} else None,
            timeout=timeout,
        )
        response.raise_for_status()
        payload = response.json()

        if isinstance(payload, list):
            data = payload
        elif isinstance(payload, dict):
            if data_key:
                data = payload.get(data_key, [])
            else:
                data = payload.get("data", payload.get("results", []))
        else:
            data = []

        if not isinstance(data, list):
            raise ValueError("API integration payload must be a list or contain list in data key")

        df = pd.DataFrame(data)
        return self.normalize(df)

