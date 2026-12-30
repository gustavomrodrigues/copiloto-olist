from dataclasses import dataclass
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline


def criar_modelo(tamanho_max_ngrama: int = 2, alpha: float = 1.0) -> Pipeline:
    """TF-IDF + regressão logística. O Pipeline garante que os dois aprendem só com o treino."""
    return Pipeline(
        [
            (
                "tfidf",
                TfidfVectorizer(
                    ngram_range=(1, tamanho_max_ngrama), min_df=3, sublinear_tf=True
                ),
            ),
            ("regressao", LogisticRegression(alpha=alpha, max_iter=1000)),
        ]
    )


def pesos_das_palavras(modelo: Pipeline, quantas: int = 12) -> tuple[list, list]:
    """As palavras que mais puxam para reclamação e as que mais afastam."""
    nomes = modelo.named_steps["tfidf"].get_feature_names_out()
    pesos = modelo.named_steps["regressao"].coef_[0]
    ordem = pesos.argsort()
    puxam = [(nomes[i], round(float(pesos[i]), 1)) for i in ordem[::-1][:quantas]]
    afastam = [(nomes[i], round(float(pesos[i]), 1)) for i in ordem[:quantas]]
    return puxam, afastam


@dataclass
class Classificador:
    """O modelo treinado junto com o limiar escolhido para ele."""

    modelo: Pipeline
    limiar: float

    def probabilidade(self, texto: str) -> float:
        return float(self.modelo.predict_proba([texto])[0, 1])

    def salvar(self, caminho: Path) -> None:
        caminho.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({"modelo": self.modelo, "limiar": self.limiar}, caminho)

    @classmethod
    def carregar(cls, caminho: Path) -> "Classificador":
        """Só abra arquivos gerados por você: abrir um joblib pode executar código."""
        return cls(**joblib.load(caminho))
