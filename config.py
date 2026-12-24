"""
EduCycle Centralized Configuration Module
Provides enterprise-grade configuration management via Pydantic Settings.
Reads environment variables with safe development defaults.
"""

import os
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    APP_NAME: str = "LearnLens Backend API"
    APP_VERSION: str = "1.0.0"
    APP_DESCRIPTION: str = "LearnLens - UN SDG 12 Responsible Consumption & Production Education Decision-Support Platform"
    APP_ENV: str = "development"
    DEBUG: bool = False

    # Server binding
    HOST: str = "127.0.0.1"
    PORT: int = 8000

    # CORS configuration
    # By default, allow all origins for flexible local development.
    # In production, specify explicit frontend origins (e.g. ["http://localhost:3000", "http://localhost:5173"]).
    ALLOWED_ORIGINS: List[str] = ["*"]

    # Storage paths
    BASE_DIR: str = os.path.dirname(os.path.abspath(__file__))
    DATA_DIR: str = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
    PROCESSED_DIR: str = os.path.join(os.path.dirname(os.path.abspath(__file__)), "processed")
    SAMPLE_RESPONSES_DIR: str = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sample_responses")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @property
    def cors_allow_credentials(self) -> bool:
        """
        W3C CORS Spec Invariant:
        When allow_origins is ["*"], allow_credentials MUST be False.
        When explicit origins are configured, allow_credentials can safely be True.
        """
        return "*" not in self.ALLOWED_ORIGINS


settings = Settings()
