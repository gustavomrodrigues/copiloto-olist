from datetime import date
from typing import Self

from pydantic import BaseModel, model_validator


class Pedido(BaseModel):
    id: str
    comprado_em: date
    prazo: date
    entregue_em: date | None = None

    @model_validator(mode="after")
    def validar_datas(self) -> Self:
        if self.entregue_em and self.entregue_em < self.comprado_em:
            raise ValueError(
                f"data invalida | id: {self.id} | comprado_em: {self.comprado_em} | entregue_em {self.entregue_em}"
            )

        return self


def dias_de_atraso(pedido: Pedido, hoje: date) -> int:
    ref_date = pedido.entregue_em if pedido.entregue_em is not None else hoje

    diff = ref_date - pedido.prazo
    return max(0, diff.days)
