import pandas as pd
from sqlalchemy import create_engine

from copiloto_olist.config import Config

CONSULTA = """
SELECT
    r.review_score AS nota,
    r.review_comment_message AS comentario,
    o.order_delivered_customer_date::date - o.order_estimated_delivery_date::date AS atraso
FROM order_reviews AS r
JOIN orders AS o ON o.order_id = r.order_id
"""

FAIXAS = [-1000, 0, 3, 7, 14, 1000]
NOMES = ["no prazo", "1 a 3 dias", "4 a 7 dias", "8 a 14 dias", "15 dias ou mais"]


def resumir(grupo) -> pd.DataFrame:
    tabela = grupo.agg(
        avaliacoes=("nota", "size"),
        nota_media=("nota", "mean"),
        reclamacoes=("reclamacao", "mean"),
    )
    tabela["reclamacoes"] = (100 * tabela["reclamacoes"]).round(1)
    tabela["nota_media"] = tabela["nota_media"].round(2)
    return tabela.rename(columns={"reclamacoes": "% reclamacoes"})


def mostrar(titulo: str, conteudo) -> None:
    print(f"\n=== {titulo} ===")
    print(conteudo)


def mostrar_comentarios(titulo: str, dados: pd.DataFrame, quantos: int = 8) -> None:
    print(f"\n=== {titulo} ({len(dados)} no total) ===")
    for texto in dados["comentario"].sample(min(quantos, len(dados)), random_state=42):
        print("-", " ".join(texto.split())[:150])


def main() -> None:
    engine = create_engine(Config().database_url.get_secret_value())
    df = pd.read_sql(CONSULTA, engine)

    df["reclamacao"] = df["nota"] <= 2
    df["tem_comentario"] = df["comentario"].notna()
    df["entrega"] = pd.cut(df["atraso"], bins=FAIXAS, labels=NOMES)
    df["entrega"] = (
        df["entrega"].cat.add_categories("não entregue").fillna("não entregue")
    )

    mostrar("1. Com e sem comentário", resumir(df.groupby("tem_comentario")))
    mostrar("2. Atraso na entrega", resumir(df.groupby("entrega", observed=True)))

    comentadas = df[df["tem_comentario"]]
    mostrar_comentarios(
        "3. O que dizem as notas 3", comentadas[comentadas["nota"] == 3]
    )

    problema = comentadas["comentario"].str.contains(
        "não recebi|nao recebi|não chegou|nao chegou|defeito|quebrad", case=False
    )
    mostrar_comentarios(
        "4. Notas 4 e 5 com palavras de problema",
        comentadas[problema & (comentadas["nota"] >= 4)],
    )


if __name__ == "__main__":
    main()
