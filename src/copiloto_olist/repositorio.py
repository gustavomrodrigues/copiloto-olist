import psycopg
from psycopg.rows import dict_row

from copiloto_olist.pedidos import PedidoDetalhado

BUSCAR_PEDIDO = """
SELECT
    o.order_id AS id,
    o.order_status AS status,
    o.order_purchase_timestamp::date AS comprado_em,
    o.order_estimated_delivery_date::date AS prazo,
    o.order_delivered_customer_date::date AS entregue_em,
    coalesce(sum(i.price + i.freight_value), 0) AS valor
FROM orders AS o
LEFT JOIN order_items AS i ON i.order_id = o.order_id
WHERE o.order_id = %(pedido_id)s
GROUP BY o.order_id
"""


class RepositorioPedidos:
    def __init__(self, conexao: psycopg.Connection) -> None:
        self.conexao = conexao

    def buscar(self, pedido_id: str) -> PedidoDetalhado | None:
        with self.conexao.cursor(row_factory=dict_row) as cursor:
            cursor.execute(BUSCAR_PEDIDO, {"pedido_id": pedido_id})
            linha = cursor.fetchone()
        if linha is None:
            return None
        return PedidoDetalhado(**linha)
