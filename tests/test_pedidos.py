from datetime import date

import pytest

from copiloto_olist.pedidos import Pedido, dias_de_atraso, situacao

COMPRA = date(2018, 5, 1)
PRAZO = date(2018, 5, 10)
HOJE = date(2018, 5, 20)
HOJE_ANTES = date(2018, 5, 5)


@pytest.mark.parametrize(
    ("entregue_em", "esperado"),
    [
        (date(2018, 5, 13), 3),
        (date(2018, 5, 10), 0),
        (date(2018, 5, 11), 1),
        (date(2018, 5, 8), 0),
    ],
)
def test_pedido_entregue(entregue_em, esperado):
    pedido = Pedido(id="abc", comprado_em=COMPRA, prazo=PRAZO, entregue_em=entregue_em)
    assert dias_de_atraso(pedido, HOJE) == esperado


def test_nao_entregue_e_prazo_vencido():
    pedido = Pedido(id="abc", comprado_em=COMPRA, prazo=PRAZO)
    assert dias_de_atraso(pedido, HOJE) == 10


def test_nao_entregue_e_dentro_do_prazo():
    pedido = Pedido(id="abc", comprado_em=COMPRA, prazo=PRAZO)
    assert dias_de_atraso(pedido, HOJE_ANTES) == 0


def test_entrega_antes_da_compra_da_erro():
    with pytest.raises(ValueError):
        Pedido(id="abc", comprado_em=COMPRA, prazo=PRAZO, entregue_em=date(2018, 4, 25))


@pytest.mark.parametrize(
    ("entregue_em", "hoje", "esperado"),
    [
        (date(2018, 5, 8), HOJE, "entregue no prazo"),
        (date(2018, 5, 13), HOJE, "entregue com atraso"),
        (None, HOJE_ANTES, "a caminho"),
        (None, HOJE, "atrasado"),
        (None, date(2026, 12, 28), "não entregue"),
    ],
)
def test_situacao(entregue_em, hoje, esperado):
    pedido = Pedido(id="abc", comprado_em=COMPRA, prazo=PRAZO, entregue_em=entregue_em)
    assert situacao(pedido, hoje) == esperado
