import pytest
from fastapi.testclient import TestClient

from copiloto_olist.api import abrir_classificador, app

cliente = TestClient(app)


class ClassificadorFalso:
    limiar = 0.35

    def probabilidade(self, texto):
        return {"não recebi": 0.9, "no limite": 0.35}.get(texto, 0.1)


@pytest.fixture
def classificador_falso():
    app.dependency_overrides[abrir_classificador] = ClassificadorFalso
    yield
    app.dependency_overrides.clear()


@pytest.mark.parametrize(
    "texto, reclamacao, probabilidade",
    [("não recebi", True, 0.9), ("no limite", True, 0.35), ("adorei", False, 0.1)],
)
def test_classificar(classificador_falso, texto, reclamacao, probabilidade):
    resposta = cliente.post("/classificar", json={"texto": texto})

    assert resposta.status_code == 200
    assert resposta.json() == {
        "reclamacao": reclamacao,
        "probabilidade": probabilidade,
    }


@pytest.mark.parametrize("texto", ["", "   "])
def test_texto_vazio_e_recusado(classificador_falso, texto):
    assert cliente.post("/classificar", json={"texto": texto}).status_code == 422


def test_sem_modelo_treinado_devolve_503(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_URL", "postgresql://teste")
    monkeypatch.setenv("CAMINHO_MODELO", str(tmp_path / "nao_existe.joblib"))
    abrir_classificador.cache_clear()

    assert cliente.post("/classificar", json={"texto": "oi"}).status_code == 503
