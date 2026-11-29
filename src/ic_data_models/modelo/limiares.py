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


def _arredondar_legado(x, casas, tipo):
    """
    Arredondamento do modo legado.

    O código antigo chamava ``round()`` sobre valores de tipos diferentes:
    - "numpy": ``np.float64`` (CDF e limiarScore dos modelos dinâmicos, vindos do
      scipy/skfuzzy) → ``round`` delega a ``np.round`` (multiplica por 10^casas e
      arredonda metade para o par);
    - "python": ``float`` do Python (limiarScore dos modelos fixos) → arredondamento
      decimal correto do Python.
    As duas regras diferem, por exemplo, em round(0,225; 2): numpy → 0,22; Python → 0,23.
    """
    x = np.asarray(x, dtype=float)
    if tipo == "numpy":
        return np.round(x, casas)
    if tipo == "python":
        if x.ndim == 0:
            return np.asarray(round(float(x), casas))
        return np.vectorize(lambda v: round(float(v), casas), otypes=[float])(x)
    raise ValueError("tipo de arredondamento deve ser 'numpy' ou 'python'.")


def calcular_limiares(ls, legado=None, arredondamento_ls="numpy"):
    """
    Limiares (limDownEx, limDown, limUp, limUpEx).

    :param ls: limiarScore (escalar ou array)
    :param legado: None → ``config.MODO_LEGADO_LIMIARES``
    :param arredondamento_ls: só no modo legado — "numpy" para modelos dinâmicos,
        "python" para modelos fixos (ver ``_arredondar_legado``)
    :return: dict com arrays
    """
    legado = config.MODO_LEGADO_LIMIARES if legado is None else legado
    ls = np.asarray(ls, dtype=float)
    if legado:
        r = lambda v, n: _arredondar_legado(v, n, arredondamento_ls)  # noqa: E731
        ls = r(ls, 4)
        limDown = r(ls / 2, 2)
        limDownEx = r(limDown / 2, 2)
        limUp = r(1 - ls / 2, 2)
        limUpEx = r((1 + limUp) / 2, 2)
    else:
        limDown = ls / 2
        limDownEx = ls / 4
        limUp = 1 - ls / 2
        limUpEx = 1 - ls / 4
    return {"limDownEx": limDownEx, "limDown": limDown, "limUp": limUp, "limUpEx": limUpEx}


def concluir(cdf, ls, legado=None, arredondamento_ls="numpy"):
    """
    Função de conclusão C(CDF, ls) com 5 rótulos {-2, -1, 0, 1, 2}.

    No modo legado, o CDF (np.float64 no código antigo) e o limiarScore são
    arredondados a 4 casas antes, como em ``simulacao_extendida_database.py``.
    """
    legado = config.MODO_LEGADO_LIMIARES if legado is None else legado
    cdf = np.asarray(cdf, dtype=float)
    lim = calcular_limiares(ls, legado, arredondamento_ls)
    if legado:
        cdf = _arredondar_legado(cdf, 4, "numpy")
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
