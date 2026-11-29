"""Confere que a inferência em numpy reproduz o scikit-fuzzy (ControlSystemSimulation)."""
import numpy as np
import pytest
from skfuzzy import control as ctrl
import skfuzzy as fuzz

from ic_data_models.modelo import sifc, siflc
from ic_data_models.modelo.mamdani import centroide_trapezios
from ic_data_models.modelo.pertinencia import CONJUNTOS, pertinencias, universo


def _sistema_skfuzzy(e1, e2, saida, regras, n_pontos=101):
    U = universo(n_pontos)
    A, B, C = ctrl.Antecedent(U, e1), ctrl.Antecedent(U, e2), ctrl.Consequent(U, saida)
    for nome, var in ((e1, A), (e2, B), (saida, C)):
        for k, rotulo in enumerate(CONJUNTOS[nome]):
            var[rotulo] = pertinencias(nome, U)[k]
    rs = [ctrl.Rule(A[CONJUNTOS[e1][i]] & B[CONJUNTOS[e2][j]], C[CONJUNTOS[saida][regras[i][j]]])
          for i in range(len(regras)) for j in range(len(regras[0]))]
    return ctrl.ControlSystemSimulation(ctrl.ControlSystem(rs), cache=False)


def _pontos():
    rng = np.random.default_rng(42)
    extras = [[0, 0], [1, 1], [0, 1], [1, 0], [0.75, 0.5], [0.5, 0.5], [0.25, 0.75]]
    return np.vstack([rng.random((150, 2)), extras])


@pytest.mark.parametrize("n_pontos", [101, 201])
def test_siflc_igual_skfuzzy(n_pontos):
    ref = _sistema_skfuzzy("IC", "coScoreMedio", "limiarScore", siflc.REGRAS_SIFLC, n_pontos)
    P = _pontos()
    esperado = []
    for x, y in P:
        ref.input["IC"], ref.input["coScoreMedio"] = x, y
        ref.compute()
        esperado.append(ref.output["limiarScore"])
    obtido = siflc.limiarScore(P[:, 0], P[:, 1], normalizar=False, metodo="skfuzzy", n_pontos=n_pontos)
    np.testing.assert_allclose(obtido, esperado, atol=1e-12)


def test_sifc_igual_skfuzzy():
    ref = _sistema_skfuzzy("accuracyLevel", "confidenceScore", "coScoreAv", sifc.REGRAS_SIFC)
    P = _pontos()
    esperado = []
    for x, y in P:
        ref.input["accuracyLevel"], ref.input["confidenceScore"] = x, y
        ref.compute()
        esperado.append(ref.output["coScoreAv"])
    obtido = sifc.coScoreAv(P[:, 0], P[:, 1], normalizar=False, metodo="skfuzzy")
    np.testing.assert_allclose(obtido, esperado, atol=1e-12)


def test_centroide_igual_skfuzzy():
    rng = np.random.default_rng(7)
    x = np.sort(rng.random(60))
    y = rng.random(60)
    y[rng.random(60) < 0.3] = 0.0
    y[10:14] = 0.4
    assert centroide_trapezios(x, y) == pytest.approx(fuzz.defuzz(x, y, "centroid"), abs=1e-12)


def test_discreto_soma_discreta():
    s, _, _ = siflc.sistema_siflc(metodo="discreto")
    U = s.U
    cortes = s.forcas(np.array([0.3]), np.array([0.6]))[:, 0]
    agregado = np.max(np.minimum(cortes[:, None], s.mfz[s.saidas_usadas]), axis=0)
    assert s.inferir(0.3, 0.6) == pytest.approx((U * agregado).sum() / agregado.sum(), abs=1e-14)
