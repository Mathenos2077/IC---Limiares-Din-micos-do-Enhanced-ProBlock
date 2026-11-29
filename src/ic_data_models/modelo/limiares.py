"""
Limiares dinâmicos e função de conclusão C(CDF, ls).

    limDown = ls/2,  limUp = 1 - ls/2,  limDownEx = ls/4,  limUpEx = 1 - ls/4

             -2, 0 <= CDF < ls/4
             -1, ls/4 <= CDF < ls/2
    C =       0, ls/2 <= CDF <= 1 - ls/2
              1, 1 - ls/2 < CDF <= 1 - ls/4
              2, 1 - ls/4 < CDF <= 1

``config.MODO_LEGADO_LIMIARES = True`` reproduz o código antigo (ver ``config.py``).
"""
import numpy as np

from ic_data_models import config

ROTULOS_CONCLUSAO = {
    -2: "Conteúdo Notoriamente Inverídico",
    -1: "Conteúdo Sugestivamente Inverídico",
    0: "Inconclusivo",
    1: "Conteúdo Sugestivamente Verídico",
    2: "Conteúdo Notoriamente Verídico",
}
ROTULOS_CURTOS = {
    -2: "Notoriamente inverídico",
    -1: "Sugestivamente inverídico",
    0: "Inconclusivo",
    1: "Sugestivamente verídico",
    2: "Notoriamente verídico",
}
# Enhanced ProBlock (3 rótulos)
ROTULOS_ENHANCED = {-2: "Inverídico", 0: "Inconclusivo", 2: "Verídico"}


def _round_py(x, casas):
    """Arredondamento do Python (``round``), elemento a elemento — usado no modo legado."""
    x = np.asarray(x, dtype=float)
    return np.vectorize(lambda v: round(float(v), casas), otypes=[float])(x) if x.ndim else round(float(x), casas)


def calcular_limiares(ls, legado=None):
    """
    Limiares (limDownEx, limDown, limUp, limUpEx).

    :param ls: limiarScore (escalar ou array)
    :param legado: None → ``config.MODO_LEGADO_LIMIARES``
    :return: dict com arrays
    """
    legado = config.MODO_LEGADO_LIMIARES if legado is None else legado
    ls = np.asarray(ls, dtype=float)
    if legado:
        ls = _round_py(ls, 4)
        limDown = _round_py(ls / 2, 2)
        limDownEx = _round_py(limDown / 2, 2)
        limUp = _round_py(1 - ls / 2, 2)
        limUpEx = _round_py((1 + limUp) / 2, 2)
    else:
        limDown = ls / 2
        limDownEx = ls / 4
        limUp = 1 - ls / 2
        limUpEx = 1 - ls / 4
    return {"limDownEx": limDownEx, "limDown": limDown, "limUp": limUp, "limUpEx": limUpEx}


def concluir(cdf, ls, legado=None):
    """
    Função de conclusão C(CDF, ls) com 5 rótulos {-2, -1, 0, 1, 2}.

    No modo legado, o CDF e o limiarScore são arredondados a 4 casas antes,
    como em ``simulacao_extendida_database.py``.
    """
    legado = config.MODO_LEGADO_LIMIARES if legado is None else legado
    cdf = np.asarray(cdf, dtype=float)
    lim = calcular_limiares(ls, legado)
    if legado:
        cdf = _round_py(cdf, 4)
        c = np.select(
            [cdf <= lim["limDownEx"], cdf <= lim["limDown"], cdf <= lim["limUp"], cdf <= lim["limUpEx"]],
            [-2, -1, 0, 1], default=2)
    else:
        c = np.select(
            [cdf < lim["limDownEx"], cdf < lim["limDown"], cdf <= lim["limUp"], cdf <= lim["limUpEx"]],
            [-2, -1, 0, 1], default=2)
    return int(c) if c.ndim == 0 else c.astype(int)


def concluir_enhanced(cdf, ls):
    """
    Conclusão do Enhanced ProBlock (3 rótulos), em que limDownEx = limDown e limUpEx = limUp:
    -2 se CDF < ls/2; 0 se ls/2 <= CDF <= 1 - ls/2; 2 se CDF > 1 - ls/2.
    """
    cdf = np.asarray(cdf, dtype=float)
    ls = np.asarray(ls, dtype=float)
    c = np.select([cdf < ls / 2, cdf <= 1 - ls / 2], [-2, 0], default=2)
    return int(c) if c.ndim == 0 else c.astype(int)


def e_conclusivo(rotulo):
    """True se o rótulo não for inconclusivo."""
    return np.asarray(rotulo) != 0
