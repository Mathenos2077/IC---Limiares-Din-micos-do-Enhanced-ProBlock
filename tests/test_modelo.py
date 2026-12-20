"""Testes de regressão do modelo (valores de referência da especificação)."""
import numpy as np
import pytest

from ic_data_models import config
from ic_data_models.modelo import cdf, ic, limiares, mme, sifc, siflc
from ic_data_models.modelo.pertinencia import calcular_sigma, gauss, sigma_para


# ----------------------------------------------------------------------------
# Funções de pertinência
# ----------------------------------------------------------------------------
@pytest.mark.parametrize("n, sigma", [(3, 0.2123), (5, 0.1062), (9, 0.0531)])
def test_sigma(n, sigma):
    assert sigma_para(n) == pytest.approx(sigma, abs=5e-5)


def test_cruzamento_em_meio():
    s = calcular_sigma(0.25, 0.5)
    assert gauss(0.375, 0.25, s) == pytest.approx(0.5)
    assert gauss(0.375, 0.5, s) == pytest.approx(0.5)


# ----------------------------------------------------------------------------
# IC V4
# ----------------------------------------------------------------------------
@pytest.mark.parametrize("k, esperado", [(1, 0.98), (2, 0.92), (3, 0.83), (4, 0.72)])
def test_ic_contagem_Rs1(k, esperado):
    votos = [2] * 10 + [-2] * k
    S = np.random.default_rng(0).uniform(1, 5, len(votos))   # S é irrelevante com Rs = 1
    assert ic.calcular_ic(votos, S, Rs=1) == pytest.approx(esperado, abs=5e-3)
    assert ic.calcular_ic_contagem([k, 0, 0, 0, 10]) == pytest.approx(esperado, abs=5e-3)


@pytest.mark.parametrize("Rs", [2, 3])
def test_anulacao(Rs):
    votos = [2] + [-2] * Rs
    S = [5] + [1] * Rs
    assert ic.calcular_ic(votos, S, Rs=Rs) == pytest.approx(0.0, abs=1e-12)


def test_Ps():
    assert ic.Ps_de_Rs(1) == 0
    assert ic.Ps_de_Rs(3) == pytest.approx(0.5)
    assert ic.ab_de_Rs(1.5) == pytest.approx((0.8, 1.2))        # = v4_IC_080_120
    assert ic.Rs_de_ab(0.8, 1.2) == pytest.approx(1.5)


def test_ic_por_ab_igual_por_Rs():
    rng = np.random.default_rng(1)
    v = rng.integers(-2, 3, (50, 5))
    S = rng.uniform(1, 5, (50, 5))
    np.testing.assert_allclose(ic.calcular_ic(v, S, a=0.5, b=1.5), ic.calcular_ic(v, S, Rs=3))


def test_ic_Rs1_igual_contagem_lote():
    rng = np.random.default_rng(2)
    v = rng.integers(-2, 3, (200, 5))
    S = rng.uniform(1, 5, (200, 5))
    contagens = np.stack([(v == r).sum(axis=1) for r in (-2, -1, 0, 1, 2)], axis=1)
    np.testing.assert_allclose(ic.calcular_ic(v, S, Rs=1), ic.calcular_ic_contagem(contagens))


def test_ic_zero_sem_votos_nao_nulos():
    # Σ Q² = 0 não ocorre com S >= 1; mas votos todos 0 dão IC = 0
    assert ic.calcular_ic([0, 0, 0], [5, 1, 3], Rs=2) == 0


def test_ic_parametros_invalidos():
    with pytest.raises(ValueError):
        ic.calcular_ic([2], [5], Rs=2, a=0.5, b=1.5)
    with pytest.raises(ValueError):
        ic.calcular_ic([2], [5])
    with pytest.raises(ValueError):
        ic.Ps_de_Rs(0.5)


# ----------------------------------------------------------------------------
# SIFC
# ----------------------------------------------------------------------------
def test_accuracyLevel():
    assert sifc.accuracyLevel(2, -2) == 0
    assert sifc.accuracyLevel(-1, 0) == 0.75
    assert sifc.accuracyLevel(1, 1) == 1


def test_mapear_confidenceScore():
    np.testing.assert_allclose(sifc.mapear_confidenceScore([1, 2, 3]), [0, 0.5, 1])


def test_sifc_pontos_regras_normalizado():
    # Regressão contra o código antigo (calculo_coScore_gauss.py, normalizado)
    esperado = np.array([
        [0.1751, 0.0000, 0.0000],
        [0.2053, 0.2053, 0.0681],
        [0.5000, 0.5000, 0.2417],
        [0.7947, 0.7583, 0.7583],
        [0.8249, 1.0000, 1.0000],
    ])
    np.testing.assert_allclose(sifc.tabela_pontos_regras(normalizar=True), esperado, atol=1e-4)


def test_sifc_extremos_brutos():
    _, zmin, zmax = sifc.sistema_sifc()
    assert zmin == pytest.approx(0.1195, abs=1e-4)
    assert zmax == pytest.approx(0.8805, abs=1e-4)


# ----------------------------------------------------------------------------
# SIFLC
# ----------------------------------------------------------------------------
def test_siflc_referencias_skfuzzy():
    _, z00, z11 = siflc.sistema_siflc(metodo="skfuzzy")
    assert z00 == pytest.approx(0.1137, abs=1e-4)
    assert z11 == pytest.approx(0.8863, abs=1e-4)
    assert siflc.limiarScore(0.75, 0.50, normalizar=False, metodo="skfuzzy") == pytest.approx(0.669, abs=1e-3)
    assert siflc.limiarScore(0.75, 0.50, normalizar=True, metodo="skfuzzy") == pytest.approx(0.7188, abs=1e-4)


def test_siflc_referencias_discreto():
    _, z00, z11 = siflc.sistema_siflc(metodo="discreto")
    assert z00 == pytest.approx(0.107, abs=1e-3)
    assert z11 == pytest.approx(0.893, abs=1e-3)
    assert siflc.limiarScore(0.75, 0.50, normalizar=True, metodo="discreto") == pytest.approx(0.716, abs=1e-3)


def test_siflc_extremos_normalizados():
    assert siflc.limiarScore(0, 0, normalizar=True) == pytest.approx(0.0, abs=1e-12)
    assert siflc.limiarScore(1, 1, normalizar=True) == pytest.approx(1.0, abs=1e-12)


def test_siflc_padrao_e_config(monkeypatch):
    assert config.METODO_CENTROIDE == "skfuzzy"
    assert config.NORMALIZAR_LIMIARSCORE is True
    monkeypatch.setattr(config, "NORMALIZAR_LIMIARSCORE", False)
    assert siflc.limiarScore(0.75, 0.5) == pytest.approx(0.669, abs=1e-3)


# ----------------------------------------------------------------------------
# Limiares
# ----------------------------------------------------------------------------
@pytest.mark.parametrize("legado", [False, True])
def test_ordem_limiares(legado):
    ls = np.linspace(0, 1, 1001)
    L = limiares.calcular_limiares(ls, legado=legado)
    assert np.all(0 <= L["limDownEx"])
    assert np.all(L["limDownEx"] <= L["limDown"])
    assert np.all(L["limDown"] <= 0.5)
    assert np.all(0.5 <= L["limUp"])
    assert np.all(L["limUp"] <= L["limUpEx"])
    assert np.all(L["limUpEx"] <= 1)


def test_fronteiras_especificacao():
    ls = 0.4   # limDownEx 0,1; limDown 0,2; limUp 0,8; limUpEx 0,9
    # convenção do Enhanced ProBlock: fronteiras pertencem ao rótulo conclusivo
    casos = {0.0: -2, 0.0999: -2, 0.1: -2, 0.1999: -1, 0.2: -1, 0.2001: 0, 0.7999: 0, 0.8: 1, 0.8999: 1,
             0.9: 2, 1.0: 2}
    for c, esperado in casos.items():
        assert limiares.concluir(c, ls, legado=False) == esperado, c


def _conclusao_codigo_antigo(cdf_, limiarScore):
    """Cópia da lógica de simulacao_extendida_database.py."""
    cdf_ = round(cdf_, 4)
    limiarScore = round(limiarScore, 4)
    limDown = round(limiarScore / 2, 2)
    limDownEx = round(limDown / 2, 2)
    limUp = round(1 - (limiarScore / 2), 2)
    limUpEx = round((1 + limUp) / 2, 2)
    if 0 <= cdf_ <= limDownEx:
        return -2
    elif limDownEx < cdf_ <= limDown:
        return -1
    elif limDown < cdf_ <= limUp:
        return 0
    elif limUp < cdf_ <= limUpEx:
        return 1
    elif limUpEx < cdf_ <= 1:
        return 2


def test_modo_legado_reproduz_codigo_antigo_dinamico():
    # Modelos dinâmicos: CDF e limiarScore eram np.float64
    rng = np.random.default_rng(3)
    c = np.concatenate([rng.random(5000), [0, 0.1, 0.2, 0.25, 0.5, 0.75, 0.8, 0.9, 1]])
    ls = np.concatenate([rng.random(5000), [0.4, 0.4, 0.4, 0.45, 0.8, 0.45, 0.4, 0.4, 0.2]])
    novo = limiares.concluir(c, ls, legado=True, arredondamento_ls="numpy")
    antigo = np.array([_conclusao_codigo_antigo(a, b) for a, b in zip(c, ls)])   # elementos np.float64
    np.testing.assert_array_equal(novo, antigo)


@pytest.mark.parametrize("ls", [0.8, 0.6, 0.45, 0.4, 0.2])
def test_modo_legado_reproduz_codigo_antigo_fixo(ls):
    # Modelos fixos: limiarScore era float do Python; CDF era np.float64
    rng = np.random.default_rng(4)
    c = np.concatenate([rng.random(5000), np.linspace(0, 1, 2001)])
    novo = limiares.concluir(c, np.full_like(c, ls), legado=True, arredondamento_ls="python")
    antigo = np.array([_conclusao_codigo_antigo(a, float(ls)) for a in c])
    np.testing.assert_array_equal(novo, antigo)


def test_legado_fixo_0225_0775():
    L = limiares.calcular_limiares(0.45, legado=True, arredondamento_ls="python")
    assert (float(L["limDownEx"]), float(L["limDown"])) == (0.12, 0.23)


def test_enhanced_3_rotulos():
    assert limiares.concluir_enhanced(0.0021, 0.8) == -2
    assert limiares.concluir_enhanced(0.5, 0.2) == 0
    assert limiares.concluir_enhanced(0.95, 0.2) == 2


# ----------------------------------------------------------------------------
# MME
# ----------------------------------------------------------------------------
@pytest.mark.parametrize("h", [5, 10, 20])
def test_meia_vida(h):
    traj = mme.trajetoria_coScore(np.zeros(h), h, coScore_inicial=1.0)
    assert traj[h] == pytest.approx(0.5, abs=1e-12)
    assert traj[h - 1] > 0.5


def test_alpha():
    assert mme.alpha(1) == pytest.approx(0.5)
    assert mme.atualizar_coScore(0.5, 1.0, 1) == pytest.approx(0.75)


def test_coScoreMedio():
    assert mme.coScoreMedio([0.2, 0.4, 0.6]) == pytest.approx(0.4)


# ----------------------------------------------------------------------------
# CDF (Eq. 2-8 da dissertação do Enhanced ProBlock, 2σ²)
# ----------------------------------------------------------------------------
# Iterações nº 1, 6 e 9 do Apêndice A: CDF corrigido e CDF da implementação antiga
# (4σ², config.CDF_LEGADO = True), que é o publicado no Apêndice A e no Relatório 5.13.
CASOS_CDF = [
    ([-96, -44, -66, -42, -10], 0.007958, 0.002129),
    ([26, -28, -52, -11, 0], 0.254828, 0.215630),
    ([-26, 68, 24, 32, -40], 0.663455, 0.683599),
]


@pytest.mark.parametrize("wv, esperado, _", CASOS_CDF)
def test_cdf(wv, esperado, _):
    assert config.CDF_LEGADO is False
    assert cdf.getCDF(wv) == pytest.approx(esperado, abs=1e-6)


@pytest.mark.parametrize("wv, _, esperado", CASOS_CDF)
def test_cdf_legado(wv, _, esperado, monkeypatch):
    monkeypatch.setattr(config, "CDF_LEGADO", True)
    assert cdf.getCDF(wv) == pytest.approx(esperado, abs=1e-6)
    monkeypatch.setattr(config, "CDF_LEGADO", False)
    assert cdf.getCDF(wv, legado=True) == pytest.approx(esperado, abs=1e-6)


def test_cdf_desvio_zero():
    for leg in (False, True):
        assert cdf.getCDF([-3, -3], legado=leg) == 0
        assert cdf.getCDF([3, 3], legado=leg) == 1
        assert cdf.getCDF([0, 0], legado=leg) == 0.5


# ----------------------------------------------------------------------------
# E3 — iterações do Apêndice A da dissertação do Enhanced
# ----------------------------------------------------------------------------
@pytest.mark.parametrize("it, wv, publicado", [
    (1, [-96, -44, -66, -42, -10], 0.0021),
    (6, [26, -28, -52, -11, 0], 0.2156),
    (9, [-26, 68, 24, 32, -40], 0.6836),
])
def test_e3_numeracao_e_cdf_publicado(it, wv, publicado):
    from ic_data_models.simulacoes import e3_verificacao_enhanced as e3
    assert e3.ITERACOES[it] == wv
    assert e3.CDF_PUBLICADO[it] == publicado
    # o publicado foi gerado com a implementação antiga
    assert round(float(cdf.getCDF(wv, legado=True)), 4) == publicado


@pytest.mark.parametrize("legado", [False, True])
def test_e3_conclusoes(legado):
    from ic_data_models.simulacoes import e3_verificacao_enhanced as e3
    # nº 9 (CDF 0,66 corrigido / 0,68 publicado): conclusiva só no Limiar 0;
    # nº 6 (0,25 / 0,22): até o Limiar 1; nº 1 (0,008 / 0,002): em todos.
    # As conclusões não mudam com a correção do CDF.
    def c(it):
        return [limiares.concluir_enhanced(cdf.getCDF(e3.ITERACOES[it], legado=legado), ls)
                for ls in (0.8, 0.6, 0.4, 0.2)]
    assert c(9) == [2, 0, 0, 0]
    assert c(6) == [-2, -2, 0, 0]
    assert c(1) == [-2, -2, -2, -2]


def test_e3_executar(tmp_path):
    from ic_data_models.simulacoes import e3_verificacao_enhanced as e3
    from ic_data_models.simulacoes._io import ler_csv
    e3.executar(tmp_path)
    r = ler_csv("e3", "resultados", tmp_path).set_index("iteracao")
    assert r["cdf_antigo_confere_publicado"].all()
    assert r.loc[1, "cdf_corrigido"] == pytest.approx(0.007958, abs=1e-6)
    assert r.loc[9, "diferenca"] == pytest.approx(0.663455 - 0.6836, abs=1e-6)
    assert not r["conclusao_mudou"].any()
    assert list(r["limiar_mais_restritivo_corrigido"]) == ["Limiar 3", "Limiar 1", "Limiar 0"]
