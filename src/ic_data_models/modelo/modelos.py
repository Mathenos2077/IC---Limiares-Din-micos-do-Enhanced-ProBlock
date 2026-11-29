"""
Catálogo dos modelos de limiar comparados nas simulações.

- V4 (dinâmico): IC V4 com parâmetro N + SIFLC.  id = "v4_N<N>"  (ex.: "v4_N1.5")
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
    N: float | None = None
    ls: float | None = None

    @property
    def rotulo(self):
        """Nome para figuras e tabelas (decimal com vírgula)."""
        if self.tipo == "v4":
            return f"V4 (N = {self.N:g})".replace(".", ",")
        return f"Fixo (ls = {self.ls:g})".replace(".", ",")


def id_v4(N):
    return f"v4_N{N:g}"


def modelo_v4(N):
    return Modelo(id_v4(N), "v4", N=float(N))


def modelos_fixos():
    return [Modelo(nome, "fixo", ls=ls) for nome, ls in config.LIMIARES_FIXOS.items()]


def modelos_padrao(valores_N=None):
    """V4 para cada N de ``config.VALORES_N`` seguidos dos fixos."""
    return [modelo_v4(N) for N in (valores_N or config.VALORES_N)] + modelos_fixos()


def limiarScore_modelo(modelo, IC, coScoreMedio):
    """limiarScore do modelo (o IC deve ter sido calculado com o N do modelo, se V4)."""
    if modelo.tipo == "fixo":
        return np.full(np.broadcast(np.asarray(IC), np.asarray(coScoreMedio)).shape, modelo.ls, dtype=float)
    return siflc.limiarScore(IC, coScoreMedio)
