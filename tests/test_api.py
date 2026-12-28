from datetime import date
from decimal import Decimal

import psycopg
import pytest
from fastapi.testclient import TestClient

from copiloto_olist.api import abrir_repositorio, app
from copiloto_olist.pedidos import PedidoDetalhado

cliente = TestClient(app)

PEDIDO_ATRASADO = PedidoDetalhado(
    id="B2",
    status="delivered",
    comprado_em=date(2018, 5, 1),
    prazo=date(2018, 5, 10),
    entregue_em=date(2018, 5, 13),
    valor=Decimal("120.50"),
)


class RepositorioFalso:
    def buscar(self, pedido_id):
        return PEDIDO_ATRASADO if pedido_id == "B2" else None


class RepositorioForaDoAr:
    def buscar(self, pedido_id):
        raise psycopg.OperationalError("senha=olist")


@pytest.fixture(autouse=True)
def usar_repositorio_falso():
    app.dependency_overrides[abrir_repositorio] = RepositorioFalso
    yield
    app.dependency_overrides.clear()


def test_pedido_atrasado():
    resposta = cliente.get("/pedidos/B2")

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["dias_de_atraso"] == 3
    assert corpo["situacao"] == "entregue com atraso"
    assert corpo["valor"] == "120.50"


def test_pedido_que_nao_existe():
    resposta = cliente.get("/pedidos/ZZZ")

    assert resposta.status_code == 404
    assert resposta.json() == {"detail": "Pedido não encontrado"}


def test_banco_fora_do_ar_devolve_503_sem_vazar_detalhes():
    app.dependency_overrides[abrir_repositorio] = RepositorioForaDoAr

    resposta = cliente.get("/pedidos/B2")

    assert resposta.status_code == 503
    assert "senha" not in resposta.text
