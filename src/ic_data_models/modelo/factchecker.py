"""
Checador (fact-checker) e voto ponderado do Enhanced ProBlock.

    expScore     = (yrsScore + orgScore) + (freqScore + accScore + subjectScore)
    cummVote     = newsVote · confidenceScore
    weightedVote = expScore · cummVote

Aqui o confidenceScore é o **peso** do voto em {0,9; 1,0; 1,1} (de {1, 2, 3});
no SIFC o mesmo confidenceScore discreto é mapeado para {0; 0,5; 1}
(``sifc.mapear_confidenceScore``).

Nomenclatura: o antigo atributo ``coScoreMedio`` do checador passou a se chamar
``coScore`` (histórico do checador); coScoreMedio agora é a média do grupo.
"""
import numpy as np


def peso_confidenceScore(confidenceScore):
    """confidenceScore discreto {1, 2, 3} → peso {0,9; 1,0; 1,1}."""
    return 0.9 + ((np.asarray(confidenceScore, dtype=float) - 1) / 2) * 0.2


class FactChecker:
    """
    Um checador no momento da avaliação de uma notícia.

    :param yrsScore: anos de experiência (inteiro, 1 a 3)
    :param orgScore: reputação da organização (inteiro, 1 a 5)
    :param freqScore: frequência média de avaliações (0 a 2)
    :param accScore: acurácia histórica (0 a 8)
    :param subjectScore: especialidade no assunto da notícia (1 a 5)
    :param newsVote: voto em {-2, -1, 0, 1, 2}
    :param confidenceScore: peso da confiança, em {0,9; 1,0; 1,1}
    :param coScore: coerência histórica do checador, em [0, 1]
    """

    def __init__(self, yrsScore, orgScore, freqScore, accScore, subjectScore, newsVote, confidenceScore, coScore):
        self.yrsScore = yrsScore
        self.orgScore = orgScore
        self.freqScore = freqScore
        self.accScore = accScore
        self.subjectScore = subjectScore
        self.newsVote = newsVote
        self.confidenceScore = confidenceScore
        self.coScore = coScore

    def getExpScoreEstatico(self):
        """Componente estática do expScore."""
        return self.yrsScore + self.orgScore

    def getExpScoreDinamico(self):
        """Componente dinâmica do expScore."""
        return self.freqScore + self.accScore + self.subjectScore

    def getExpScore(self):
        """expScore total."""
        return self.getExpScoreEstatico() + self.getExpScoreDinamico()

    def getCummVote(self):
        """cummVote = newsVote · confidenceScore."""
        return self.newsVote * self.confidenceScore

    def getWeightedVote(self):
        """weightedVote = expScore · cummVote."""
        return self.getExpScore() * self.getCummVote()


def weightedVotes_lote(yrsScore, orgScore, freqScore, accScore, subjectScore, newsVote, confidenceScore):
    """weightedVote vetorizado (mesma conta de ``FactChecker.getWeightedVote``)."""
    expScore = (yrsScore + orgScore) + (freqScore + accScore + subjectScore)
    return expScore * (newsVote * confidenceScore)
