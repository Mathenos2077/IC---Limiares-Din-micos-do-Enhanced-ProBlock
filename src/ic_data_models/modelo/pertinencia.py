"""
Funções de pertinência gaussianas.

    Gauss(x, c, σ) = exp(-(x - c)² / (2σ²)),   σ = (c2 - c1) / (2·sqrt(2·ln 2))

Os centros são igualmente espaçados em [0, 1] e conjuntos vizinhos se cruzam em
pertinência 0,5.
"""
import numpy as np

from ic_data_models import config

# Conjuntos de cada variável, em ordem crescente de centro.
CONJUNTOS = {
    "accuracyLevel": ("Erro Gravíssimo", "Erro Grave", "Erro Razoável", "Acerto Razoável", "Acerto Completo"),
    "confidenceScore": ("Não Confiante", "Confiante", "Altamente Confiante"),
    "coScoreAv": ("Muito Incoerente", "Incoerente", "Neutro", "Coerente", "Muito Coerente"),
    "IC": ("Inconvicto", "Intermediário", "Convicto"),
    "coScoreMedio": ("Muito Incoerente", "Incoerente", "Neutro", "Coerente", "Muito Coerente"),
    "limiarScore": (
        "Extremamente Baixo", "Muito Baixo", "Baixo", "Levemente Baixo", "Intermediário",
        "Levemente Alto", "Alto", "Muito Alto", "Extremamente Alto",
    ),
}


def gauss(x, c, sigma):
    """Função de pertinência gaussiana."""
    x = np.asarray(x, dtype=float)
    return np.exp(-((x - c) ** 2) / (2.0 * sigma ** 2))


def calcular_sigma(c1, c2):
    """σ tal que gaussianas centradas em c1 e c2 se cruzam em pertinência 0,5."""
    return abs(c2 - c1) / (2.0 * np.sqrt(2.0 * np.log(2.0)))


def centros(n_conjuntos):
    """Centros igualmente espaçados em [0, 1]."""
    return np.linspace(0.0, 1.0, n_conjuntos)


def sigma_para(n_conjuntos):
    """σ para n conjuntos igualmente espaçados em [0, 1]."""
    return calcular_sigma(0.0, 1.0 / (n_conjuntos - 1))


def universo(n_pontos=None):
    """Universo discretizado em [0, 1]."""
    return np.linspace(0.0, 1.0, n_pontos or config.N_PONTOS_UNIVERSO)


def pertinencias(variavel, x):
    """
    Graus de pertinência de x em todos os conjuntos da variável.

    :return: array de forma (n_conjuntos, *x.shape)
    """
    n = len(CONJUNTOS[variavel])
    s = sigma_para(n)
    return np.stack([gauss(x, c, s) for c in centros(n)])
