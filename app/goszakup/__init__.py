from functools import lru_cache

from app.config import get_settings
from app.goszakup.base import DataSource


@lru_cache
def get_source() -> DataSource:
    settings = get_settings()
    if settings.data_source == "goszakup":
        from app.goszakup.client import GoszakupSource
        return GoszakupSource(settings.goszakup_api_url, settings.goszakup_token)
    from app.goszakup.mock import MockSource
    return MockSource()
