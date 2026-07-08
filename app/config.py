"""
Configuration management for ClauseFinder.
Reads from environment variables and sets defaults.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict
import os

class Settings(BaseSettings):
    """Application settings mapped from environment variables."""
    openai_api_key: str = ""
    database_url: str = "postgresql://postgres:postgres@localhost:5432/clausefinder"
    embed_model: str = "text-embedding-3-small"
    llm_model: str = "gpt-4o-mini"
    
    # RRF and retrieval parameters
    rrf_k: int = 60
    topn_candidates: int = 20
    topn_reranked: int = 5
    
    # Rate limiting
    rate_limit_per_minute: int = 10

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

settings = Settings()
