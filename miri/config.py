from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict

class Config(BaseSettings):
    """
    Application configuration for MIRI.

    Pydantic Settings automatically:
    - Reads values from environment variables and the .env file.
    - Matches environment variable names to class fields (case-insensitive).
    - Converts values to their declared Python types (str, float, int, bool).
    - Validates required fields and raises an error if values are missing/invalid.

    Environment variables take priority over values in .env.
    """

    model_config = SettingsConfigDict(
        env_file=".env",   # Load local settings from .env
        frozen=True,       # Prevent accidental changes after initialization
        extra="ignore",    # Ignore .env variables not declared in this class
    )

    # JeV classifier
    jev_provider: Literal["lmstudio", "cloudflare"] = "lmstudio"
    jev_model: str
    jev_base_url: str
    jev_api_key: str
    jev_threshold: float = 0.5

    # Main LLM
    llm_provider: str
    llm_model: str
    llm_base_url: str
    llm_api_key: str

    # Application
    debug: bool = False


# Load and validate configuration once when this module is imported.
# Fields without defaults must be provided via .env or environment variables.
config = Config()
