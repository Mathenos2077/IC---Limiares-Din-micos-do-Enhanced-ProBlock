"""
SIFC — Sistema de Inferência Fuzzy da Coerência (accuracyLevel × confidenceScore → coScoreAv).

    accuracyLevel = 1 - |newsVote - newsVoteFinal| / 4
    confidenceScore discreto {1, 2, 3} → {0; 0,5; 1}

Base de regras (15 regras):

| accuracyLevel \\ confidenceScore | Não Confiante | Confiante | Altamente Confiante |
|---|---|---|---|
| Erro Gravíssimo | Incoerente | Muito Incoerente | Muito Incoerente |
| Erro Grave      | Incoerente | Incoerente       | Muito Incoerente |
| Erro Razoável   | Neutro     | Neutro           | Incoerente       |
| Acerto Razoável | Coerente   | Coerente         | Coerente         |
| Acerto Completo | Coerente   | Muito Coerente   | Muito Coerente   |

Normalização (``config.NORMALIZAR_COSCOREAV``, padrão True, como no código antigo):
    coScoreAv_norm = (z* - z*(0, 1)) / (z*(1, 1) - z*(0, 1))
"""
from functools import lru_cache

import numpy as np

from ic_data_models import config
from ic_data_models.modelo.mamdani import SistemaMamdani

# Índices do coScoreAv (0 = Muito Incoerente ... 4 = Muito Coerente)
REGRAS_SIFC = (
    (1, 0, 0),   # Erro Gravíssimo
    (1, 1, 0),   # Erro Grave
    (2, 2, 1),   # Erro Razoável
    (3, 3, 3),   # Acerto Razoável
    (3, 4, 4),   # Acerto Completo
)

# Pontos de referência da normalização: (accuracyLevel, confidenceScore)
PONTO_MIN = (0.0, 1.0)
PONTO_MAX = (1.0, 1.0)


def accuracyLevel(newsVote, newsVoteFinal):
    """accuracyLevel = 1 - |newsVote - newsVoteFinal| / 4 (rótulos em {-2, ..., 2})."""
    return 1.0 - np.abs(np.asarray(newsVote, dtype=float) - np.asarray(newsVoteFinal, dtype=float)) / 4.0


def mapear_confidenceScore(confidenceScore):
    """confidenceScore discreto 1 (Não Confiante), 2 (Confiante), 3 (Altamente Confiante) → {0; 0,5; 1}."""
    c = np.asarray(confidenceScore, dtype=float)
    if np.any((c < 1) | (c > 3)):
        raise ValueError("confidenceScore discreto deve estar em {1, 2, 3}.")
    return (c - 1.0) / 2.0


@lru_cache(maxsize=None)
def _sistema(n_pontos, metodo):
    s = SistemaMamdani("accuracyLevel", "confidenceScore", "coScoreAv", REGRAS_SIFC, n_pontos, metodo)
    return s, s.inferir(*PONTO_MIN), s.inferir(*PONTO_MAX)


def sistema_sifc(n_pontos=None, metodo=None):
    """(sistema, z*(0,1), z*(1,1)) para a configuração dada (ou a de ``config``)."""
    return _sistema(n_pontos or config.N_PONTOS_UNIVERSO, metodo or config.METODO_CENTROIDE)


def coScoreAv(accuracyLevel, confidenceScore, normalizar=None, metodo=None, n_pontos=None):
    """
    Coerência de uma avaliação (saída do SIFC). Aceita escalares ou arrays.

    :param accuracyLevel: em [0, 1]
    :param confidenceScore: já mapeado para [0, 1] (ver ``mapear_confidenceScore``)
    :param normalizar: None → ``config.NORMALIZAR_COSCOREAV``
    """
    s, zmin, zmax = sistema_sifc(n_pontos, metodo)
    z = s.inferir(accuracyLevel, confidenceScore)
    normalizar = config.NORMALIZAR_COSCOREAV if normalizar is None else normalizar
    if normalizar:
        return np.clip((z - zmin) / (zmax - zmin), 0.0, 1.0)   # garante [0, 1] após a normalização mín-máx
    return z


def tabela_pontos_regras(normalizar=None, metodo=None, n_pontos=None):
    """
    coScoreAv nos 15 pontos das regras: accuracyLevel ∈ {0; 0,25; 0,5; 0,75; 1} × confidenceScore ∈ {0; 0,5; 1}.

    :return: array (5, 3)
    """
    acc = np.array([0.0, 0.25, 0.5, 0.75, 1.0])
    conf = np.array([0.0, 0.5, 1.0])
    A, C = np.meshgrid(acc, conf, indexing="ij")
    return coScoreAv(A, C, normalizar, metodo, n_pontos)
