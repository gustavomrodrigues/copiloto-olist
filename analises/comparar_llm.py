"""Compara o LLM com o nosso classificador em avaliações reais.

ajuste: 100 avaliações para melhorar a instrução, quantas vezes você quiser.
prova:  200 avaliações do teste, as mesmas para os dois. Rode uma vez, no fim.
"""

import hashlib
import json
import re
import sys
import time
from pathlib import Path

import pandas as pd
from openai import RateLimitError
from sqlalchemy import create_engine
from treinar import CONSULTA, separar, titulo

from copiloto_olist.classificador import Classificador
from copiloto_olist.config import Config
from copiloto_olist.llm import ClassificadorLLM, criar_cliente

ARQUIVO_RESPOSTAS = Path("data/respostas_llm.jsonl")
TAMANHOS = {"ajuste": 100, "prova": 200}
TENTATIVAS = 5
ESPERA = 30


def esconder_contatos(texto: str) -> str:
    """Tira e-mails e números longos (telefone, CPF, pedido) antes de enviar."""
    texto = re.sub(r"\S+@\S+", "[email]", texto)
    return re.sub(r"\d[\d .()/-]{6,}\d", "[numero]", texto)


class RespostasGuardadas:
    """Guarda cada resposta em disco: se parar no meio, continua de onde estava."""

    def __init__(self, llm: ClassificadorLLM, arquivo: Path):
        self.llm = llm
        self.arquivo = arquivo
        self.respostas = {}
        if arquivo.exists():
            for linha in arquivo.read_text(encoding="utf-8").splitlines():
                resposta = json.loads(linha)
                self.respostas[resposta["chave"]] = resposta

    def classificar(self, texto: str) -> dict:
        partes = json.dumps([self.llm.modelo, self.llm.instrucoes, texto])
        chave = hashlib.sha256(partes.encode()).hexdigest()
        if chave not in self.respostas:
            resposta = self.perguntar(texto)
            self.respostas[chave] = {
                "chave": chave,
                "reclamacao": resposta.analise.reclamacao,
                "motivo": resposta.analise.motivo,
            }
            self.arquivo.parent.mkdir(exist_ok=True)
            with self.arquivo.open("a", encoding="utf-8") as saida:
                saida.write(json.dumps(self.respostas[chave]) + "\n")
        return self.respostas[chave]

    def perguntar(self, texto: str):
        for _ in range(TENTATIVAS):
            try:
                return self.llm.classificar(texto)
            except RateLimitError:
                print(f"  limite do plano grátis, esperando {ESPERA}s", flush=True)
                time.sleep(ESPERA)
        raise SystemExit(
            "O limite de hoje parece ter acabado. O que já foi feito está guardado:"
            " rode de novo mais tarde e ele continua."
        )


def medir(nome: str, real: pd.Series, previsto: pd.Series) -> dict:
    achadas = int((real & previsto).sum())
    alarmes = int((~real & previsto).sum())
    perdidas = int((real & ~previsto).sum())
    apontadas = achadas + alarmes
    return {
        "modelo": nome,
        "achadas": achadas,
        "perdidas": perdidas,
        "alarmes": alarmes,
        "precisao": round(100 * achadas / apontadas, 1) if apontadas else 0.0,
        "recall": round(100 * achadas / (achadas + perdidas), 1),
        "acerto": round(100 * float((real == previsto).mean()), 1),
    }


def mostrar(linhas: pd.DataFrame, quantas: int = 8) -> None:
    for linha in linhas.head(quantas).itertuples():
        print(f"- nota={linha.nota} | {' '.join(linha.texto.split())[:160]}")
        print(f"    LLM: {linha.motivo}")


def main() -> None:
    conjunto = sys.argv[1] if len(sys.argv) > 1 else ""
    if conjunto not in TAMANHOS:
        raise SystemExit("Use: comparar_llm.py ajuste   ou   comparar_llm.py prova")
    pd.set_option("display.width", 200, "display.max_columns", None)
    config = Config()
    if not config.gemini_api_key:
        raise SystemExit("Coloque GEMINI_API_KEY no arquivo .env")

    engine = create_engine(config.database_url.get_secret_value())
    consulta = CONSULTA.replace("SELECT ", "SELECT review_score AS nota, ", 1)
    estudo, teste = separar(pd.read_sql(consulta, engine))
    origem = estudo if conjunto == "ajuste" else teste
    amostra = origem.sample(min(TAMANHOS[conjunto], len(origem)), random_state=1)
    amostra = amostra.reset_index(drop=True)

    instrucoes = config.caminho_instrucoes.read_text(encoding="utf-8")
    print(f"conjunto={conjunto} avaliacoes={len(amostra)}\ninstruções:\n{instrucoes}")
    cliente = criar_cliente(config.gemini_api_key.get_secret_value())
    llm = RespostasGuardadas(
        ClassificadorLLM(cliente, config.modelo_llm, instrucoes), ARQUIVO_RESPOSTAS
    )
    respostas = []
    for numero, texto in enumerate(amostra["texto"], start=1):
        respostas.append(llm.classificar(esconder_contatos(texto)))
        if numero % 20 == 0:
            print(f"  {numero}/{len(amostra)}", flush=True)
    amostra["llm"] = [resposta["reclamacao"] for resposta in respostas]
    amostra["motivo"] = [resposta["motivo"] for resposta in respostas]
    real = amostra["reclamacao"]

    titulo("1. Resultado")
    resultados = [medir("LLM", real, amostra["llm"])]
    if conjunto == "prova":
        nosso = Classificador.carregar(config.caminho_modelo)
        probabilidade = amostra["texto"].map(nosso.probabilidade)
        amostra["nosso"] = probabilidade >= nosso.limiar
        duvida = probabilidade.between(0.2, 0.8, inclusive="left")
        cascata = amostra["llm"].where(duvida, probabilidade >= 0.8)
        resultados.insert(0, medir("nosso", real, amostra["nosso"]))
        resultados.append(medir("cascata", real, cascata.astype(bool)))
    print(pd.DataFrame(resultados).to_string(index=False))

    if conjunto == "prova":
        titulo("2. Frente a frente")
        nosso_certo, llm_certo = amostra["nosso"] == real, amostra["llm"] == real
        print(f"os dois acertaram: {(nosso_certo & llm_certo).sum()}")
        print(f"só o nosso acertou: {(nosso_certo & ~llm_certo).sum()}")
        print(f"só o LLM acertou: {(~nosso_certo & llm_certo).sum()}")
        print(f"os dois erraram: {(~nosso_certo & ~llm_certo).sum()}")
        print(f"mensagens que a cascata mandou para o LLM: {duvida.sum()}")

    titulo("LLM disse que é reclamação, mas a nota foi 4 ou 5")
    mostrar(amostra[amostra["llm"] & ~real])
    titulo("LLM disse que não é, mas a nota foi 1 ou 2")
    mostrar(amostra[~amostra["llm"] & real])


if __name__ == "__main__":
    main()
