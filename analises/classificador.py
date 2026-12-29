import pandas as pd
from sklearn.metrics import confusion_matrix
from sklearn.model_selection import GroupShuffleSplit
from sqlalchemy import create_engine

from copiloto_olist.classificador import criar_modelo, pesos_das_palavras
from copiloto_olist.config import Config

CONSULTA = """
SELECT review_id, review_score AS nota, review_comment_message AS texto
FROM order_reviews
WHERE review_comment_message IS NOT NULL
"""

MENSAGENS_POR_DIA = 300
LIGACOES_POR_DIA = 50


def titulo(texto: str) -> None:
    print(f"\n=== {texto} ===")


def medir(nome: str, real, previsto) -> dict:
    normais_certas, alarmes, perdidas, achadas = confusion_matrix(
        real, previsto, labels=[False, True]
    ).ravel()
    apontadas = achadas + alarmes
    precisao = achadas / apontadas if apontadas else 0.0
    recall = achadas / (achadas + perdidas)
    soma = precisao + recall
    return {
        "modelo": nome,
        "achadas": achadas,
        "perdidas": perdidas,
        "alarmes": alarmes,
        "normais certas": normais_certas,
        "precisao": round(100 * precisao, 1),
        "recall": round(100 * recall, 1),
        "f1": round(100 * 2 * precisao * recall / soma, 1) if soma else 0.0,
        "acerto": round(100 * (achadas + normais_certas) / len(real), 1),
    }


def mostrar_textos(linhas: pd.DataFrame, quantos: int = 6) -> None:
    for linha in linhas.head(quantos).itertuples():
        texto = " ".join(linha.texto.split())[:130]
        print(f"- p={linha.probabilidade:.2f} nota={linha.nota} | {texto}")


def main() -> None:
    pd.set_option("display.width", 200, "display.max_columns", None)
    engine = create_engine(Config().database_url.get_secret_value())
    todas = pd.read_sql(CONSULTA, engine)

    dados = todas[todas["nota"] != 3].reset_index(drop=True)
    dados["reclamacao"] = dados["nota"] <= 2

    divisao = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
    i_treino, i_teste = next(divisao.split(dados, groups=dados["review_id"]))
    treino, teste = dados.iloc[i_treino], dados.iloc[i_teste].copy()
    print(f"treino={len(treino)} teste={len(teste)}")
    print(f"reclamacoes no teste: {100 * teste['reclamacao'].mean():.1f}%")

    palavras = criar_modelo(tamanho_max_ngrama=1).fit(
        treino["texto"], treino["reclamacao"]
    )
    pares = criar_modelo(tamanho_max_ngrama=2).fit(
        treino["texto"], treino["reclamacao"]
    )

    real = teste["reclamacao"]
    titulo("1. Comparação no teste (limiar 0,5)")
    resultados = [
        medir("sempre não", real, [False] * len(teste)),
        medir("palavras soltas", real, palavras.predict(teste["texto"])),
        medir("palavras + pares", real, pares.predict(teste["texto"])),
    ]
    print(pd.DataFrame(resultados).to_string(index=False))

    teste["probabilidade"] = pares.predict_proba(teste["texto"])[:, 1]
    titulo("2. O mesmo modelo com limiares diferentes")
    limiares = [
        medir(f"limiar {limiar}", real, teste["probabilidade"] >= limiar)
        for limiar in (0.2, 0.35, 0.5, 0.65, 0.8)
    ]
    print(pd.DataFrame(limiares).to_string(index=False))

    titulo("3. O que o modelo aprendeu")
    puxam, afastam = pesos_das_palavras(pares)
    print("puxam para reclamação:", puxam)
    print("afastam:", afastam)
    for frase in ("gostei", "não gostei"):
        sem_pares = palavras.predict_proba([frase])[0, 1]
        com_pares = pares.predict_proba([frase])[0, 1]
        print(f'"{frase}": palavras soltas={sem_pares:.2f} com pares={com_pares:.2f}')

    titulo("4. Um dia de trabalho: 300 mensagens, 50 ligações")
    dia = teste.sample(min(MENSAGENS_POR_DIA, len(teste)), random_state=7)
    fila = dia.sort_values("probabilidade", ascending=False).head(LIGACOES_POR_DIA)
    print(f"reclamações que chegaram: {dia['reclamacao'].sum()}")
    print(f"reclamações entre as {len(fila)} ligações: {fila['reclamacao'].sum()}")

    titulo("5. Erros com mais certeza")
    print("Apontou como reclamação, mas a nota foi 4 ou 5:")
    mostrar_textos(teste[~real].sort_values("probabilidade", ascending=False))
    print("Deixou passar, mas a nota foi 1 ou 2:")
    mostrar_textos(teste[real].sort_values("probabilidade"))

    titulo("6. Notas 3, que o modelo nunca viu")
    neutras = todas[todas["nota"] == 3].copy()
    neutras["probabilidade"] = pares.predict_proba(neutras["texto"])[:, 1]
    apontadas = 100 * (neutras["probabilidade"] >= 0.5).mean()
    print(f"{len(neutras)} textos, {apontadas:.1f}% apontados como reclamação")


if __name__ == "__main__":
    main()
