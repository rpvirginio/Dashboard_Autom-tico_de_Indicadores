from backend.integrations.api_integration import APIIntegration
from backend.integrations.csv_integration import CSVIntegration
from backend.integrations.database_integration import DatabaseIntegration
from backend.integrations.google_sheets_integration import GoogleSheetsIntegration


def create_integration(source_type: str):
    integration_map = {
        "csv": CSVIntegration,
        "google_sheets": GoogleSheetsIntegration,
        "api": APIIntegration,
        "database": DatabaseIntegration,
    }
    integration_class = integration_map.get(source_type)
    if not integration_class:
        supported = ", ".join(sorted(integration_map.keys()))
        raise ValueError(f"Unsupported source_type '{source_type}'. Supported: {supported}")
    return integration_class()

