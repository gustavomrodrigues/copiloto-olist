import pandas as pd
from sklearn.metrics import f1_score, precision_score, recall_score
from sklearn.model_selection import (
    GroupShuffleSplit,
    StratifiedGroupKFold,
    cross_val_predict,
    cross_validate,
)
from sqlalchemy import create_engine

from copiloto_olist.classificador import Classificador, criar_modelo
from copiloto_olist.config import Config

CONSULTA = """
SELECT review_id, review_score <= 2 AS reclamacao, review_comment_message AS texto
FROM order_reviews
WHERE review_comment_message IS NOT NULL AND review_score <> 3
ORDER BY review_id, order_id
"""

ALPHAS = [0.01, 0.1, 1.0, 10.0, 100.0]
LIMIARES = [0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6]
PRECISAO_MINIMA = 0.80


def titulo(texto: str) -> None:
    print(f"\n=== {texto} ===", flush=True)


def separar(dados: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Sempre o mesmo sorteio: 80% para estudar e 20% guardados para o teste."""
    divisao = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
    i_estudo, i_teste = next(divisao.split(dados, groups=dados["review_id"]))
    return dados.iloc[i_estudo], dados.iloc[i_teste]


def comparar_alphas(estudo: pd.DataFrame, rodadas: list) -> pd.DataFrame:
    linhas = []
    for alpha in ALPHAS:
        notas = cross_validate(
            criar_modelo(alpha=alpha),
            estudo["texto"],
            estudo["reclamacao"],
            cv=rodadas,
            scoring="f1",
            return_train_score=True,
            n_jobs=-1,
        )
        treino, validacao = 100 * notas["train_score"], 100 * notas["test_score"]
        linhas.append(
            {
                "alpha": alpha,
                "f1 treino": treino.mean().round(1),
                "f1 validacao": validacao.mean().round(1),
                "distancia": (treino.mean() - validacao.mean()).round(1),
                "desvio": validacao.std().round(2),
                "rodadas": validacao.round(1).tolist(),
            }
        )
    return pd.DataFrame(linhas)


def comparar_limiares(real: pd.Series, probabilidades) -> pd.DataFrame:
    linhas = []
    for limiar in LIMIARES:
        previsto = probabilidades >= limiar
        linhas.append(
            {
                "limiar": limiar,
                "precisao": precision_score(real, previsto, zero_division=0),
                "recall": recall_score(real, previsto),
            }
        )
    return pd.DataFrame(linhas)


def main() -> None:
    pd.set_option("display.width", 200, "display.max_columns", None)
    config = Config()
    engine = create_engine(config.database_url.get_secret_value())
    dados = pd.read_sql(CONSULTA, engine)

    estudo, teste = separar(dados)
    print(f"para estudar={len(estudo)} guardadas para o teste={len(teste)}")

    cinco_partes = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    rodadas = list(
        cinco_partes.split(estudo, estudo["reclamacao"], groups=estudo["review_id"])
    )

    titulo("1. Qual alpha? (5 rodadas de validação cruzada)")
    alphas = comparar_alphas(estudo, rodadas)
    print(alphas.to_string(index=False))
    alpha = float(alphas.loc[alphas["f1 validacao"].idxmax(), "alpha"])
    print(f"escolhido: alpha={alpha}")

    titulo("2. Qual limiar? (ainda na validação)")
    probabilidades = cross_val_predict(
        criar_modelo(alpha=alpha),
        estudo["texto"],
        estudo["reclamacao"],
        cv=rodadas,
        method="predict_proba",
        n_jobs=-1,
    )[:, 1]
    limiares = comparar_limiares(estudo["reclamacao"], probabilidades)
    print((100 * limiares).round(1).assign(limiar=LIMIARES).to_string(index=False))
    aceitos = limiares[limiares["precisao"] >= PRECISAO_MINIMA]
    if aceitos.empty:
        raise SystemExit("Nenhum limiar atinge a precisão mínima.")
    limiar = float(aceitos.loc[aceitos["recall"].idxmax(), "limiar"])
    print(f"escolhido: {limiar} (maior recall com precisão >= {PRECISAO_MINIMA:.0%})")

    titulo("3. A prova final, uma vez só")
    modelo = criar_modelo(alpha=alpha).fit(estudo["texto"], estudo["reclamacao"])
    real = teste["reclamacao"]
    previsto = modelo.predict_proba(teste["texto"])[:, 1] >= limiar
    print(f"precisao: {100 * precision_score(real, previsto):.1f}%")
    print(f"recall:   {100 * recall_score(real, previsto):.1f}%")
    print(f"f1:       {100 * f1_score(real, previsto):.1f}%")

    Classificador(modelo, limiar).salvar(config.caminho_modelo)
    print(f"\nmodelo salvo em {config.caminho_modelo}")


if __name__ == "__main__":
    main()
