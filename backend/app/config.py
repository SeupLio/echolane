from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    llm_mode: str = "mock"  # "mock" | "live"
    llm_base_url: str = "https://api.openai.com/v1"
    llm_api_key: str = ""

    fast_model: str = "gpt-4o-mini"
    fast_base_url: str = ""
    fast_api_key: str = ""

    smart_model: str = "gpt-4o"
    smart_base_url: str = ""
    smart_api_key: str = ""

    llm_timeout_seconds: float = 25.0
    llm_max_concurrency: int = 8
    llm_temperature_chat: float = 0.82
    llm_temperature_judge: float = 0.20

    host: str = "127.0.0.1"
    port: int = 8000
    auto_sim_interval_seconds: int = 90
    database_path: Path = DATA_DIR / "echolane.db"

    @property
    def effective_fast_base_url(self) -> str:
        return self.fast_base_url or self.llm_base_url

    @property
    def effective_fast_api_key(self) -> str:
        return self.fast_api_key or self.llm_api_key

    @property
    def effective_smart_base_url(self) -> str:
        return self.smart_base_url or self.llm_base_url

    @property
    def effective_smart_api_key(self) -> str:
        return self.smart_api_key or self.llm_api_key

    @property
    def is_live_llm(self) -> bool:
        return self.llm_mode.lower() == "live" and bool(self.effective_smart_api_key)


settings = Settings()
