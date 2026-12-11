"""
Índice de Convicção (IC V4).

Para o checador k que votou no rótulo i ∈ {-2, -1, 0, 1, 2}, com subjectScore S ∈ [1, 5]:

    Ŝ_{i,k} = a + (S_{i,k} - 1)(b - a) / 4,   a = 1 - P_s,  b = 1 + P_s,  P_s = (Rs - 1)/(Rs + 1)
    Q_i = Σ_k Ŝ_{i,k}
    IC  = ½ · | Σ_i Q_i² · i / Σ_i Q_i² |      (IC = 0 se Σ_i Q_i² = 0)

Rs (R_s; antes chamado de N) = nº de checadores de especialidade mínima (S = 1) que anulam um de especialidade
máxima (S = 5), pois b/a = Rs. Com Rs = 1 (a = b = 1) recupera-se o IC de contagem de
votos (antigo ``ic_calculo.getIC`` / modelo ``nao_podado_v3``).

Nomes antigos ``v4_IC_aaa_bbb`` correspondem a (a, b) = (0,aaa; 1,bbb); por exemplo,
``v4_IC_080_120`` = Rs 1,5 e ``v4_IC_050_150`` = Rs 3.
"""
import numpy as np

ROTULOS = np.array([-2, -1, 0, 1, 2])


def Ps_de_Rs(Rs):
    """P_s = (Rs - 1) / (Rs + 1)."""
    if np.any(np.asarray(Rs) < 1):
        raise ValueError("Rs deve ser >= 1.")
    return (np.asarray(Rs, dtype=float) - 1.0) / (np.asarray(Rs, dtype=float) + 1.0)


def ab_de_Rs(Rs):
    """(a, b) = (1 - P_s, 1 + P_s)."""
    ps = Ps_de_Rs(Rs)
    return 1.0 - ps, 1.0 + ps


def Rs_de_ab(a, b):
    """Rs equivalente a (a, b): Rs = b / a."""
    return b / a


def normalizar_subjectScore(subjectScore, a, b):
    """Ŝ = a + (S - 1)(b - a)/4."""
    return a + (np.asarray(subjectScore, dtype=float) - 1.0) * (b - a) / 4.0


def _resolver_ab(Rs, a, b):
    if Rs is not None and (a is not None or b is not None):
        raise ValueError("Informe Rs ou (a, b), não ambos.")
    if Rs is not None:
        return ab_de_Rs(Rs)
    if a is None or b is None:
        raise ValueError("Informe Rs ou (a, b).")
    return float(a), float(b)


def pontuacoes(newsVotes, subjectScores, Rs=None, a=None, b=None):
    """
    Q_i de cada rótulo. Aceita uma rodada (vetores de tamanho K) ou um lote
    (matrizes R × K, uma rodada por linha).

    :return: array (..., 5) com Q_{-2}, Q_{-1}, Q_0, Q_1, Q_2
    """
    a, b = _resolver_ab(Rs, a, b)
    v = np.asarray(newsVotes)
    s_hat = normalizar_subjectScore(subjectScores, a, b)
    if not np.all(np.isin(v, ROTULOS)):
        raise ValueError("newsVote deve estar em {-2, -1, 0, 1, 2}.")
    return np.stack([np.where(v == r, s_hat, 0.0).sum(axis=-1) for r in ROTULOS], axis=-1)


def ic_de_pontuacoes(Q):
    """IC = ½ |Σ Q_i² i / Σ Q_i²| (0 se Σ Q_i² = 0)."""
    Q2 = np.asarray(Q, dtype=float) ** 2
    den = Q2.sum(axis=-1)
    num = (Q2 * ROTULOS).sum(axis=-1)
    with np.errstate(divide="ignore", invalid="ignore"):
        ic = np.where(den == 0, 0.0, 0.5 * np.abs(num / np.where(den == 0, 1.0, den)))
    return float(ic) if np.ndim(ic) == 0 else ic


def calcular_ic(newsVotes, subjectScores, Rs=None, a=None, b=None):
    """
    IC V4 de uma rodada (vetores) ou de um lote de rodadas (matrizes R × K).

    :param Rs: parâmetro de projeto (>= 1). Alternativamente, informe (a, b).
    """
    return ic_de_pontuacoes(pontuacoes(newsVotes, subjectScores, Rs, a, b))


def calcular_ic_contagem(contagens):
    """
    IC de contagem de votos (= IC V4 com Rs = 1).

    :param contagens: quantidade de votos [-2, -1, 0, 1, 2]
    """
    return ic_de_pontuacoes(np.asarray(contagens, dtype=float))
