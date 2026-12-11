"""
Catálogo dos modelos de limiar comparados nas simulações.

- V4 (dinâmico): IC V4 com parâmetro Rs + SIFLC.  id = "v4_Rs<Rs>"  (ex.: "v4_Rs1.5")
- Fixo: limiarScore constante.                  id = nome antigo (ex.: "fixo_02_08")
"""
from dataclasses import dataclass

import numpy as np

from ic_data_models import config
from ic_data_models.modelo import siflc


@dataclass(frozen=True)
class Modelo:
    id: str
    tipo: str              # "v4" ou "fixo"
    Rs: float | None = None
    ls: float | None = None

    @property
    def rotulo(self):
        """Nome para figuras e tabelas (decimal com vírgula)."""
        if self.tipo == "v4":
            return f"V4 ($R_s$ = {self.Rs:g})".replace(".", ",")
        return f"Fixo (ls = {self.ls:g})".replace(".", ",")


def id_v4(Rs):
    return f"v4_Rs{Rs:g}"


def modelo_v4(Rs):
    return Modelo(id_v4(Rs), "v4", Rs=float(Rs))


def modelos_fixos():
    return [Modelo(nome, "fixo", ls=ls) for nome, ls in config.LIMIARES_FIXOS.items()]


def modelos_padrao(valores_Rs=None):
    """V4 para cada Rs de ``config.VALORES_RS`` seguidos dos fixos."""
    return [modelo_v4(Rs) for Rs in (valores_Rs or config.VALORES_RS)] + modelos_fixos()


def limiarScore_modelo(modelo, IC, coScoreMedio):
    """limiarScore do modelo (o IC deve ter sido calculado com o Rs do modelo, se V4)."""
    if modelo.tipo == "fixo":
        return np.full(np.broadcast(np.asarray(IC), np.asarray(coScoreMedio)).shape, modelo.ls, dtype=float)
    return siflc.limiarScore(IC, coScoreMedio)
