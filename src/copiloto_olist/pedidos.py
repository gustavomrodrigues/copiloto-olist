from dataclasses import dataclass
from datetime import date


@dataclass
class Pedido:
    id: str
    comprado_em: date
    prazo: date
    entregue_em: date | None = None

    def __post_init__(self) -> None:
        if self.entregue_em and self.entregue_em < self.comprado_em:
            raise ValueError("data inválida")


def dias_de_atraso(pedido: Pedido, hoje: date) -> int:
    ref_date = pedido.entregue_em if pedido.entregue_em is not None else hoje

    diff = ref_date - pedido.prazo
    return max(0, diff.days)
