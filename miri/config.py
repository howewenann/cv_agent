
from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    """
    Application configuration for MIRI.

    Pydantic Settings automatically:
    - Reads values from environment variables and the .env file.
    - Matches environment variable names to class fields (case-insensitive).
    - Converts values to their declared Python types.
    - Validates required fields.

    Environment variables take priority over values in .env.
    """

    model_config = SettingsConfigDict(
        env_file=".env",   # Load local settings from .env
        frozen=True,       # Prevent accidental changes after initialization
        extra="ignore",    # Ignore undeclared .env variables
    )

    # Environment selection
    miri_env: Literal["local", "cloudflare"] = "local"

    # Local JeV classifier
    local_jev_model: str
    local_jev_base_url: str
    local_jev_api_key: str

    # Local main LLM
    local_llm_model: str
    local_llm_base_url: str
    local_llm_api_key: str

    # Cloudflare JeV classifier
    cloudflare_jev_model: str
    cloudflare_jev_base_url: str
    cloudflare_jev_api_key: str

    # Cloudflare main LLM
    cloudflare_llm_model: str
    cloudflare_llm_base_url: str
    cloudflare_llm_api_key: str

    # Shared settings
    jev_threshold: float = 0.5
    debug: bool = False
    maintenance_mode: bool = False


# Load and validate configuration once when this module is imported.
config = Config()
