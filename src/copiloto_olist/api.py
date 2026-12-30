import logging
from collections.abc import Iterator
from datetime import date
from decimal import Decimal
from functools import lru_cache
from typing import Annotated

import psycopg
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from copiloto_olist.classificador import Classificador
from copiloto_olist.config import Config
from copiloto_olist.pedidos import dias_de_atraso, situacao
from copiloto_olist.repositorio import RepositorioPedidos

logger = logging.getLogger(__name__)

app = FastAPI(title="Copiloto Olist")


def abrir_repositorio() -> Iterator[RepositorioPedidos]:
    config = Config()
    conexao = psycopg.connect(config.database_url.get_secret_value())
    try:
        yield RepositorioPedidos(conexao)
    finally:
        conexao.close()


@lru_cache
def abrir_classificador() -> Classificador:
    """O lru_cache guarda o resultado: o arquivo é lido só no primeiro pedido."""
    caminho = Config().caminho_modelo
    if not caminho.exists():
        logger.error("modelo nao encontrado caminho=%s", caminho)
        raise HTTPException(status_code=503, detail="Classificador indisponível")
    return Classificador.carregar(caminho)


@app.exception_handler(psycopg.OperationalError)
def banco_indisponivel(
    request: Request, erro: psycopg.OperationalError
) -> JSONResponse:
    logger.error(
        "banco indisponivel rota=%s erro=%s", request.url.path, type(erro).__name__
    )
    return JSONResponse(
        status_code=503,
        content={
            "detail": "Serviço indisponível no momento. Tente de novo em instantes."
        },
    )


class PedidoResposta(BaseModel):
    id: str
    status: str
    comprado_em: date
    prazo: date
    entregue_em: date | None
    valor: Decimal
    dias_de_atraso: int | None
    situacao: str


@app.get("/pedidos/{pedido_id}")
def consultar_pedido(
    pedido_id: str,
    repositorio: Annotated[RepositorioPedidos, Depends(abrir_repositorio)],
) -> PedidoResposta:
    pedido = repositorio.buscar(pedido_id)
    if pedido is None:
        raise HTTPException(status_code=404, detail="Pedido não encontrado")
    hoje = date.today()
    texto = situacao(pedido, hoje)
    return PedidoResposta(
        id=pedido.id,
        status=pedido.status,
        comprado_em=pedido.comprado_em,
        prazo=pedido.prazo,
        entregue_em=pedido.entregue_em,
        valor=pedido.valor,
        dias_de_atraso=None
        if texto == "não entregue"
        else dias_de_atraso(pedido, hoje),
        situacao=texto,
    )


class Mensagem(BaseModel):
    texto: str = Field(pattern=r"\S", max_length=5000)


class ClassificacaoResposta(BaseModel):
    reclamacao: bool
    probabilidade: float


@app.post("/classificar")
def classificar(
    mensagem: Mensagem,
    classificador: Annotated[Classificador, Depends(abrir_classificador)],
) -> ClassificacaoResposta:
    probabilidade = classificador.probabilidade(mensagem.texto)
    return ClassificacaoResposta(
        reclamacao=probabilidade >= classificador.limiar,
        probabilidade=round(probabilidade, 3),
    )
