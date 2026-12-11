"""
Histórico de coerência do checador por Média Móvel Exponencial (MME).

    coScore_0 = 0,5
    coScore_t = α · coScoreAv_t + (1 - α) · coScore_{t-1},    α = 1 - 2^(-1/h)

h é a meia-vida: após h avaliações o peso do histórico anterior cai para 1/2.
A coerência do grupo é a média simples dos coScore dos checadores da rodada.
"""
import numpy as np

from ic_data_models import config


def alpha(h):
    """α = 1 - 2^(-1/h)."""
    if np.any(np.asarray(h) <= 0):
        raise ValueError("A meia-vida h deve ser positiva.")
    return 1.0 - 2.0 ** (-1.0 / np.asarray(h, dtype=float))


def atualizar_coScore(coScore_anterior, coScoreAv, h):
    """Um passo da MME."""
    a = alpha(h)
    return a * np.asarray(coScoreAv, dtype=float) + (1.0 - a) * np.asarray(coScore_anterior, dtype=float)


def trajetoria_coScore(coScoreAv, h, coScore_inicial=None):
    """
    Trajetória do coScore para uma sequência de coScoreAv.

    :param coScoreAv: array (..., T) — a última dimensão é o tempo (avaliações)
    :return: array (..., T + 1), com coScore_0 na posição 0
    """
    c0 = config.COSCORE_INICIAL if coScore_inicial is None else coScore_inicial
    av = np.asarray(coScoreAv, dtype=float)
    a = alpha(h)
    saida = np.empty(av.shape[:-1] + (av.shape[-1] + 1,))
    saida[..., 0] = c0
    for t in range(av.shape[-1]):
        saida[..., t + 1] = a * av[..., t] + (1.0 - a) * saida[..., t]
    return saida


def coScoreMedio(coScores):
    """Coerência do grupo: média simples dos coScore dos checadores (última dimensão)."""
    return np.mean(np.asarray(coScores, dtype=float), axis=-1)
