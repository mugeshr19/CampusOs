from app.core.config import settings
from app.data.base import DataSource
from app.data.classroom import ClassroomDataSource
from app.data.postgres import PostgresDataSource


def create_data_source() -> DataSource:
    """Return the configured data source. The caller must call connect() on it."""
    if settings.data_source == "postgres":
        return PostgresDataSource(settings.database_url)
    if settings.data_source == "classroom":
        return ClassroomDataSource()
    raise ValueError(f"unknown data source: {settings.data_source}")