"""
CDF do Enhanced ProBlock (ProBit).

ATENÇÃO: ``getCDF`` foi copiado **sem alterações** de ``simulacao_cdf/utils.py``
(hoje ``modelo/factchecker.py`` no histórico do git). Há suspeita de um bug antigo
neste cálculo, herdado de outro código. Por decisão de projeto ele **não** é
corrigido nem investigado aqui; os valores de referência estão em
``tests/test_cdf.py``. (Observação, não verificada: o expoente usa 4σ² no
denominador, enquanto a densidade normal usaria 2σ².)
"""
import numpy as np
from scipy.stats import norm


def getCDF(weightedVotes):

    '''
    Calcula e retorna o CDF de um conjunto de weightedVotes

    :param weightedVotes: array contendo os weightedVotes
    '''
    media = np.average(weightedVotes)
    desvioPadrao = np.std(weightedVotes)

    if desvioPadrao == 0:
        if weightedVotes[0] < 0:
            return 0
        elif weightedVotes[0] > 0:
            return 1
        else:
            return 0.5

    componentesBetaX = []

    for item in weightedVotes:
        betaI = (1 / (desvioPadrao * np.sqrt(np.pi * 2))) * np.exp(-(np.square(item - media) / (4 * np.square(desvioPadrao))))
        componentesBetaX.append(betaI * item)

    betaX = sum(componentesBetaX)
    cdf = norm.cdf(betaX)
    return cdf
