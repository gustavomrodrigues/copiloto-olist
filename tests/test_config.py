import pytest
from pydantic import ValidationError

from copiloto_olist.config import Config


def test_log_level_padrao_e_info(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://teste")
    monkeypatch.delenv("LOG_LEVEL", raising=False)
    config = Config(_env_file=None)
    assert config.log_level == "INFO"


def test_sem_database_url_nao_inicia(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(ValidationError):
        Config(_env_file=None)
