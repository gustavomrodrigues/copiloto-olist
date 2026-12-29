import csv
import logging
from pathlib import Path

import psycopg

from copiloto_olist.config import Config

logger = logging.getLogger(__name__)

PASTA_DADOS = Path("data/raw")

CUSTOMERS = """
INSERT INTO customers (customer_id, customer_unique_id, customer_city, customer_state)
VALUES (%(customer_id)s, %(customer_unique_id)s, %(customer_city)s, %(customer_state)s)
ON CONFLICT DO NOTHING
"""

ORDERS = """
INSERT INTO orders (order_id, customer_id, order_status, order_purchase_timestamp, order_delivered_customer_date, order_estimated_delivery_date)
VALUES (%(order_id)s, %(customer_id)s, %(order_status)s, %(order_purchase_timestamp)s, %(order_delivered_customer_date)s, %(order_estimated_delivery_date)s)
ON CONFLICT DO NOTHING
"""

ORDER_ITEMS = """
INSERT INTO order_items (order_id, order_item_id, product_id, price, freight_value)
VALUES (%(order_id)s, %(order_item_id)s, %(product_id)s, %(price)s, %(freight_value)s)
ON CONFLICT DO NOTHING
"""

ORDER_REVIEWS = """
INSERT INTO order_reviews (review_id, order_id, review_score, review_comment_title, review_comment_message, review_creation_date)
VALUES (%(review_id)s, %(order_id)s, %(review_score)s, %(review_comment_title)s, %(review_comment_message)s, %(review_creation_date)s)
ON CONFLICT DO NOTHING
"""

CARGAS = [
    ("olist_customers_dataset.csv", CUSTOMERS),
    ("olist_orders_dataset.csv", ORDERS),
    ("olist_order_items_dataset.csv", ORDER_ITEMS),
    ("olist_order_reviews_dataset.csv", ORDER_REVIEWS),
]


def vazio_para_none(valor: str) -> str | None:
    if valor == "":
        return None
    return valor


def ler_csv(caminho: Path) -> list[dict[str, str | None]]:
    with open(caminho, encoding="utf-8", newline="") as arquivo:
        return [
            {coluna: vazio_para_none(valor) for coluna, valor in linha.items()}
            for linha in csv.DictReader(arquivo)
        ]


def carregar(database_url: str, pasta: Path) -> None:
    with psycopg.connect(database_url) as conexao:
        with conexao.cursor() as cursor:
            for arquivo, comando in CARGAS:
                linhas = ler_csv(pasta / arquivo)
                cursor.executemany(comando, linhas)
                logger.info("carga arquivo=%s lidas=%s", arquivo, len(linhas))


def main() -> None:
    config = Config()
    logging.basicConfig(
        level=config.log_level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    carregar(config.database_url.get_secret_value(), PASTA_DADOS)
