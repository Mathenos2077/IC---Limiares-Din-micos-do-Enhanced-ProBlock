"""
Convenção das fronteiras (Enhanced ProBlock): consenso se CDF <= limDown ou CDF >= limUp;
inconclusivo se limDown < CDF < limUp.

    -2: CDF <= limDownEx | -1: limDownEx < CDF <= limDown | 0: limDown < CDF < limUp
     1: limUp <= CDF < limUpEx | 2: CDF >= limUpEx
    Caso especial: limDown = limUp (ls = 1) e CDF = 0,5 → 0.
"""
import numpy as np
import pytest

from ic_data_models.modelo import limiares

EPS = 1e-12
LS = (0.0, 0.4, 0.6, 0.8, 1.0)

# Para 0 < ls < 1: rótulo em (t − ε, t, t + ε) para cada limiar t
PADRAO = {"limDownEx": (-2, -2, -1), "limDown": (-1, -1, 0), "limUp": (0, 1, 1), "limUpEx": (1, 2, 2)}
# ls = 0: limDownEx = limDown = 0 e limUp = limUpEx = 1 (pontos fora de [0, 1] não são testados)
LS_0 = {0.0: (None, -2, 0), 1.0: (0, 2, None)}
# ls = 1: limDownEx = 0,25; limDown = limUp = 0,5; limUpEx = 0,75
LS_1 = {0.25: (-2, -2, -1), 0.5: (-1, 0, 1), 0.75: (1, 2, 2)}


def _casos():
    for ls in LS:
        L = {k: float(v) for k, v in limiares.calcular_limiares(ls, legado=False).items()}
        if ls == 0.0:
            tabela = LS_0
        elif ls == 1.0:
            tabela = LS_1
        else:
            tabela = {L[k]: v for k, v in PADRAO.items()}
        for t, esperados in tabela.items():
            for cdf, esp in zip((t - EPS, t, t + EPS), esperados):
                if esp is not None:
                    yield ls, cdf, esp


CASOS = list(_casos())


@pytest.mark.parametrize("ls, cdf, esperado", CASOS, ids=[f"ls{c[0]}-cdf{c[1]!r}" for c in CASOS])
def test_concluir_fronteiras(ls, cdf, esperado):
    assert limiares.concluir(cdf, ls, legado=False) == esperado


def test_concluir_vetorizado_igual_escalar():
    ls = np.array([c[0] for c in CASOS])
    cdf = np.array([c[1] for c in CASOS])
    np.testing.assert_array_equal(limiares.concluir(cdf, ls, legado=False), [c[2] for c in CASOS])


def test_numero_de_casos():
    # 3 limiares distintos com ls = 1, 2 com ls = 0 e 4 nos demais: (3·3) + 4 + 3·(4·3) = 49
    assert len(CASOS) == 49


def test_casos_especiais():
    assert limiares.concluir(0.5, 1.0, legado=False) == 0        # limDown = limUp
    assert limiares.concluir(0.0, 0.0, legado=False) == -2
    assert limiares.concluir(1.0, 0.0, legado=False) == 2
    assert limiares.concluir(0.5, 0.0, legado=False) == 0


def test_fronteiras_fixadas_em_ls_04():
    """limDownEx 0,1; limDown 0,2; limUp 0,8; limUpEx 0,9."""
    casos = {0.0: -2, 0.1: -2, 0.1001: -1, 0.2: -1, 0.2001: 0, 0.7999: 0, 0.8: 1, 0.8999: 1, 0.9: 2, 1.0: 2}
    for c, esperado in casos.items():
        assert limiares.concluir(c, 0.4, legado=False) == esperado, c


@pytest.mark.parametrize("ls", LS)
def test_concluir_enhanced_fronteiras(ls):
    down, up = ls / 2, 1 - ls / 2
    if ls == 1.0:
        assert limiares.concluir_enhanced(0.5, ls) == 0
        assert limiares.concluir_enhanced(0.5 - EPS, ls) == -2
        assert limiares.concluir_enhanced(0.5 + EPS, ls) == 2
        return
    assert limiares.concluir_enhanced(down, ls) == -2
    assert limiares.concluir_enhanced(up, ls) == 2
    if down - EPS >= 0:
        assert limiares.concluir_enhanced(down - EPS, ls) == -2
    if up + EPS <= 1:
        assert limiares.concluir_enhanced(up + EPS, ls) == 2
    assert limiares.concluir_enhanced(down + EPS, ls) == 0
    assert limiares.concluir_enhanced(up - EPS, ls) == 0


def test_concluir_enhanced_ls0():
    assert limiares.concluir_enhanced(0.0, 0.0) == -2
    assert limiares.concluir_enhanced(1.0, 0.0) == 2
    assert limiares.concluir_enhanced(0.5, 0.0) == 0


def test_modo_legado_inalterado():
    """O modo legado continua com <= em todas as fronteiras (ls = 0,4: 0,1 / 0,2 / 0,8 / 0,9)."""
    casos = {0.1: -2, 0.2: -1, 0.8: 0, 0.9: 1, 0.9001: 2}
    for c, esperado in casos.items():
        assert limiares.concluir(c, 0.4, legado=True) == esperado, c
