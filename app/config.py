from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # "mock" — local demo dataset, "goszakup" — live OWS API of goszakup.gov.kz
    data_source: Literal["mock", "goszakup"] = "mock"
    goszakup_api_url: str = "https://ows.goszakup.gov.kz/v3/graphql"
    goszakup_token: str = ""

    # LLM for the agent. Without a key the agent falls back to a rule-based mode.
    anthropic_api_key: str = ""
    llm_model: str = "claude-sonnet-5-5"
    agent_max_steps: int = 6


@lru_cache
def get_settings() -> Settings:
    return Settings()
