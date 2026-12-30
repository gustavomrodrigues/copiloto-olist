from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: SecretStr
    log_level: Literal["INFO", "DEBUG", "ERROR", "WARNING"] = "INFO"
    caminho_modelo: Path = Path("modelos/classificador.joblib")
