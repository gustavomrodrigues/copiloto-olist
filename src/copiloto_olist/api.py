from datetime import date

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from copiloto_olist.pedidos import Pedido, dias_de_atraso

app = FastAPI(title="Copiloto Olist")

PEDIDOS = {
    "A1": Pedido(
        id="A1",
        comprado_em=date(2018, 5, 1),
        prazo=date(2018, 5, 10),
        entregue_em=date(2018, 5, 8),
    ),
    "B2": Pedido(
        id="B2",
        comprado_em=date(2018, 5, 1),
        prazo=date(2018, 5, 10),
        entregue_em=date(2018, 5, 13),
    ),
}


class PedidoResposta(BaseModel):
    id: str
    comprado_em: date
    prazo: date
    entregue_em: date | None = None
    dias_de_atraso: int
    atrasado: bool


@app.get("/pedidos/{pedido_id}")
def consultar_pedido(pedido_id: str) -> PedidoResposta:
    if pedido_id not in PEDIDOS:
        raise HTTPException(status_code=404, detail="Pedido não encontrado")
    pedido = PEDIDOS[pedido_id]
    dias = dias_de_atraso(pedido, date.today())
    return PedidoResposta(
        id=pedido.id,
        comprado_em=pedido.comprado_em,
        prazo=pedido.prazo,
        entregue_em=pedido.entregue_em,
        dias_de_atraso=dias,
        atrasado=dias > 0,
    )
