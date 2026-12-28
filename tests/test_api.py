from fastapi.testclient import TestClient

from copiloto_olist.api import app

cliente = TestClient(app)


def test_pedido_em_dia():
    resposta = cliente.get("/pedidos/A1")

    assert resposta.status_code == 200
    assert resposta.json()["atrasado"] is False


def test_pedido_atrasado():
    resposta = cliente.get("/pedidos/B2")

    assert resposta.status_code == 200
    assert resposta.json()["atrasado"] is True
    assert resposta.json()["dias_de_atraso"] == 3


def test_pedido_que_nao_existe():
    resposta = cliente.get("/pedidos/ZZZ")

    assert resposta.status_code == 404
    assert resposta.json() == {"detail": "Pedido não encontrado"}
