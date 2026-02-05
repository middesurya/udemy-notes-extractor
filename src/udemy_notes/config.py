"""Configuration management using Pydantic."""
from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import SecretStr, Field

class Settings(BaseSettings):
    # API Keys
    anthropic_api_key: SecretStr = Field(..., description="Anthropic API key")

    # Paths
    cookies_path: Path = Path.home() / ".udemy_notes" / "cookies.json"
    db_path: Path = Path.home() / ".udemy_notes" / "progress.db"
    output_dir: Path = Path("./output")

    # Browser settings
    headless: bool = True
    slow_mo: int = 100  # ms between actions
    timeout: int = 30000  # page load timeout ms

    # Rate limiting
    request_delay_min: float = 2.0
    request_delay_max: float = 5.0
    max_retries: int = 3

    # Claude settings
    claude_model: str = "claude-sonnet-4-20250514"
    max_tokens: int = 4096

    class Config:
        env_file = ".env"
        env_prefix = ""

def get_settings() -> Settings:
    return Settings()
