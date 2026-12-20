"""
CDF do Enhanced ProBlock (ProBit).

Fórmula (Eq. 2-8 da dissertação do Enhanced ProBlock, já corrigida em artigo
publicado pelo grupo), com μ = média e σ = desvio-padrão populacional
(``np.std``) dos weightedVotes x_i:

    β_i = 1/(σ√(2π)) · exp(−(x_i − μ)² / (2σ²)),   βX = Σ β_i·x_i,   CDF = Φ(βX)

Correção: a função foi copiada de ``simulacao_cdf/utils.py`` (código antigo do
Enhanced) com o denominador do expoente igual a 4σ² em vez de 2σ². Esse erro foi
confirmado e corrigido aqui; o resto da função não mudou. Os valores publicados
no Apêndice A da dissertação (0,0021; 0,2156; 0,6836) e os resultados do
Relatório 5.13 (tag ``relatorio-5.13``) foram gerados com a versão antiga, que
continua disponível com ``config.CDF_LEGADO = True`` (ou ``legado=True``).
"""
import numpy as np
from scipy.stats import norm

from ic_data_models import config


def getCDF(weightedVotes, *, legado=None):

    '''
    Calcula e retorna o CDF de um conjunto de weightedVotes

    :param weightedVotes: array contendo os weightedVotes
    :param legado: True usa o denominador antigo 4σ² (reprodução exata do
        Relatório 5.13 e do Apêndice A da dissertação); False usa o correto
        2σ². None (padrão) lê ``config.CDF_LEGADO`` no momento da chamada.
    '''
    if legado is None:
        legado = config.CDF_LEGADO
    fator = 4 if legado else 2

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
        betaI = (1 / (desvioPadrao * np.sqrt(np.pi * 2))) * np.exp(-(np.square(item - media) / (fator * np.square(desvioPadrao))))
        componentesBetaX.append(betaI * item)

    betaX = sum(componentesBetaX)
    cdf = norm.cdf(betaX)
    return cdf
