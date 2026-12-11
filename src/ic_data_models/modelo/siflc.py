"""
SIFLC — Sistema de Inferência Fuzzy do limiarScore (IC × coScoreMedio → limiarScore).

Base de regras (15 regras, completa):

| IC \\ coScoreMedio | Muito Incoerente | Incoerente | Neutro | Coerente | Muito Coerente |
|---|---|---|---|---|---|
| Inconvicto    | Extr. Baixo     | Extr. Baixo     | Muito Baixo   | Muito Baixo    | Baixo          |
| Intermediário | Levemente Baixo | Levemente Baixo | Intermediário | Levemente Alto | Levemente Alto |
| Convicto      | Alto            | Muito Alto      | Muito Alto    | Extr. Alto     | Extr. Alto     |

Normalização (``config.NORMALIZAR_LIMIARSCORE``):
    limiarScore_norm = (z* - z*(0, 0)) / (z*(1, 1) - z*(0, 0))

Valores com o padrão (skfuzzy, 101 pontos): z*(0,0) ≈ 0,1137; z*(1,1) ≈ 0,8863;
z*(0,75; 0,50) ≈ 0,669 (bruto) e ≈ 0,7188 (normalizado).
"""
from functools import lru_cache

import numpy as np

from ic_data_models import config
from ic_data_models.modelo.mamdani import SistemaMamdani

# Índices dos conjuntos do limiarScore (0 = Extremamente Baixo ... 8 = Extremamente Alto)
REGRAS_SIFLC = (
    (0, 0, 1, 1, 2),   # Inconvicto
    (3, 3, 4, 5, 5),   # Intermediário
    (6, 7, 7, 8, 8),   # Convicto
)


@lru_cache(maxsize=None)
def _sistema(n_pontos, metodo):
    s = SistemaMamdani("IC", "coScoreMedio", "limiarScore", REGRAS_SIFLC, n_pontos, metodo)
    z00 = s.inferir(0.0, 0.0)
    z11 = s.inferir(1.0, 1.0)
    return s, z00, z11


def sistema_siflc(n_pontos=None, metodo=None):
    """(sistema, z*(0,0), z*(1,1)) para a configuração dada (ou a de ``config``)."""
    return _sistema(n_pontos or config.N_PONTOS_UNIVERSO, metodo or config.METODO_CENTROIDE)


def limiarScore(IC, coScoreMedio, normalizar=None, metodo=None, n_pontos=None):
    """
    limiarScore do SIFLC. Aceita escalares ou arrays.

    :param IC: Índice de Convicção em [0, 1]
    :param coScoreMedio: coerência média do grupo em [0, 1]
    :param normalizar: None → ``config.NORMALIZAR_LIMIARSCORE``
    """
    s, z00, z11 = sistema_siflc(n_pontos, metodo)
    z = s.inferir(IC, coScoreMedio)
    normalizar = config.NORMALIZAR_LIMIARSCORE if normalizar is None else normalizar
    if normalizar:
        return np.clip((z - z00) / (z11 - z00), 0.0, 1.0)   # garante [0, 1] após a normalização mín-máx
    return z
