from dataclasses import dataclass

from openai import OpenAI
from pydantic import BaseModel, Field

ENDERECO_GEMINI = "https://generativelanguage.googleapis.com/v1beta/openai/"


class Analise(BaseModel):
    """O formato que o LLM é obrigado a devolver."""

    motivo: str = Field(description="Uma frase curta que explica a decisão")
    reclamacao: bool


@dataclass
class RespostaLLM:
    analise: Analise
    tokens_entrada: int
    tokens_saida: int


def criar_cliente(chave: str) -> OpenAI:
    return OpenAI(api_key=chave, base_url=ENDERECO_GEMINI, timeout=30)


class ClassificadorLLM:
    def __init__(self, cliente: OpenAI, modelo: str, instrucoes: str):
        self.cliente = cliente
        self.modelo = modelo
        self.instrucoes = instrucoes

    def classificar(self, texto: str) -> RespostaLLM:
        resposta = self.cliente.chat.completions.parse(
            model=self.modelo,
            messages=[
                {"role": "system", "content": self.instrucoes},
                {"role": "user", "content": texto},
            ],
            response_format=Analise,
        )
        analise = resposta.choices[0].message.parsed
        if analise is None:
            raise ValueError("O LLM não respondeu no formato combinado")
        uso = resposta.usage
        return RespostaLLM(
            analise=analise,
            tokens_entrada=uso.prompt_tokens,
            # total - entrada inclui os tokens que o modelo gasta raciocinando
            tokens_saida=uso.total_tokens - uso.prompt_tokens,
        )
