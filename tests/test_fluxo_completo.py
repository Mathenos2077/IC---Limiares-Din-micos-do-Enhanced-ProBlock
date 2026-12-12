"""Regras e reprodutibilidade da simulação do fluxo completo (votação dinâmica)."""
from pathlib import Path

import numpy as np
import pytest

from ic_data_models import config
from ic_data_models.modelo import limiares, mme, sifc
from ic_data_models.modelo.cdf import getCDF
from ic_data_models.modelo.modelos import Modelo
from ic_data_models.simulacoes import fluxo_completo_ld as fc


# ---- freqScore -------------------------------------------------------------------
def test_freqScore_normalizado_entre_participantes():
    np.testing.assert_allclose(fc.normalizar_freqScore([0.1, 0.5]), [0.0, 2.0])
    np.testing.assert_allclose(fc.normalizar_freqScore([1.0, 2.0, 3.0]), [0.0, 1.0, 2.0])


def test_freqScore_todos_iguais_vale_1():
    np.testing.assert_array_equal(fc.normalizar_freqScore([0.0, 0.0, 0.0]), [1.0, 1.0, 1.0])


def test_freqScore_bruto_janela_de_12_meses():
    p = fc.Populacao({"yrsScore": np.array([1, 1]), "orgScore": np.array([1, 1])}, n_meses=20)
    p.avaliacoes_mes[0, [0, 5, 12]] = [12, 6, 3]
    # no mês 12 a janela é 1..12: o mês 0 sai
    np.testing.assert_allclose(p.freqScore_bruto(12), [(6 + 3) / 12, 0.0])
    np.testing.assert_allclose(p.freqScore_bruto(11), [(12 + 6) / 12, 0.0])


# ---- accScore --------------------------------------------------------------------
def test_accScore_inicial_e_escala():
    np.testing.assert_allclose(fc.calcular_accScore([0, 3, 4], [0, 4, 4]), [4.0, 6.0, 8.0])


def test_acerto_e_pela_direcao():
    v = np.array([-2, -1, 0, 1, 2])
    np.testing.assert_array_equal(fc.voto_correto(v, 2), [False, False, False, True, True])
    np.testing.assert_array_equal(fc.voto_correto(v, 1), [False, False, False, True, True])
    np.testing.assert_array_equal(fc.voto_correto(v, -1), [True, True, False, False, False])


def _populacao(n=5):
    return fc.Populacao({"yrsScore": np.ones(n, int), "orgScore": np.ones(n, int)}, n_meses=3)


def test_atualizacao_com_conclusao():
    p = _populacao()
    tab = sifc.tabela_pontos_regras()
    g = np.array([0, 1, 2])
    v, cs = np.array([2, -1, 0]), np.array([3, 1, 2])
    p.atualizar(g, 1, v, cs, 1, tab, 10)
    np.testing.assert_array_equal(p.total, [1, 1, 1, 0, 0])
    np.testing.assert_array_equal(p.corretos, [1, 0, 0, 0, 0])
    np.testing.assert_array_equal(p.avaliacoes_mes[:, 1], [1, 1, 1, 0, 0])
    av = sifc.coScoreAv(sifc.accuracyLevel(v, 1), sifc.mapear_confidenceScore(cs))
    np.testing.assert_allclose(p.coScore[:3], mme.atualizar_coScore(0.5, av, 10))
    np.testing.assert_array_equal(p.coScore[3:], [0.5, 0.5])


def test_inconclusiva_nao_mexe_no_accScore_mas_mexe_no_coScore():
    p = _populacao()
    tab = sifc.tabela_pontos_regras()
    g = np.array([0, 1])
    v, cs = np.array([2, 0]), np.array([3, 3])
    p.atualizar(g, 0, v, cs, 0, tab, 10)
    np.testing.assert_array_equal(p.total, 0)
    np.testing.assert_array_equal(p.avaliacoes_mes[:, 0], [1, 1, 0, 0, 0])
    # voto 2 com conclusão inconclusiva: accuracyLevel 0,5 → coerência menor que a do voto 0
    assert p.coScore[0] < p.coScore[1]
    av = sifc.coScoreAv(sifc.accuracyLevel(v, 0), sifc.mapear_confidenceScore(cs))
    np.testing.assert_allclose(p.coScore[:2], mme.atualizar_coScore(0.5, av, 10))


# ---- votação dinâmica ------------------------------------------------------------
def _noticia(rng, n):
    return rng.permutation(n), rng.integers(-2, 3, n), rng.integers(1, 4, n), rng.uniform(1, 5, n)


def test_votacao_para_na_primeira_conclusao_e_recalcula_o_grupo():
    rng = np.random.default_rng(0)
    m = Modelo("fixo_01_09", "fixo", ls=0.2)
    n = 30
    for _ in range(50):
        p = _populacao(n)
        p.corretos = rng.integers(0, 5, n)
        p.total = p.corretos + rng.integers(0, 5, n)
        p.avaliacoes_mes[:, 0] = rng.integers(0, 10, n)
        ordem, v, cs, s = _noticia(rng, n)
        r = fc.avaliar_noticia(m, p, 0, ordem, v, cs, s, config.FC_VOTOS_PRIMEIRA_VERIFICACAO)
        k = r["n_checadores"]
        assert k >= 4
        # recalcula à mão: conclusões de todos os grupos 4..k (1ª verificação no 4º voto)
        acc, freq = p.accScore(), p.freqScore_bruto(0)
        rot = []
        for kk in range(4, k + 1):
            g = ordem[:kk]
            wv = (2 + fc.normalizar_freqScore(freq[g]) + acc[g] + s[g]) * v[g] * (0.9 + (cs[g] - 1) * 0.1)
            rot.append(limiares.concluir(getCDF(wv), 0.2, legado=False))
        assert all(c == 0 for c in rot[:-1])
        assert rot[-1] == r["rotulo"]
        assert r["rotulo"] != 0 or k == n
        np.testing.assert_array_equal(r["grupo"], ordem[:k])


def test_esgota_a_populacao_e_termina_inconclusiva():
    # todos votam 0 → CDF = 0,5 → sempre inconclusivo
    n = 12
    p = _populacao(n)
    m = Modelo("fixo_04_06", "fixo", ls=0.8)
    r = fc.avaliar_noticia(m, p, 0, np.arange(n), np.zeros(n, int), np.full(n, 2), np.full(n, 3.0), 4)
    assert r["n_checadores"] == n and r["rotulo"] == 0 and r["esgotou"]


# ---- 1ª verificação no 4º voto (Decisão 1 do Enhanced ProBlock: N − 1) -------------
def test_primeira_verificacao_e_no_voto_n_menos_1():
    assert config.FC_GRUPO_INICIAL == 5
    assert config.FC_VOTOS_PRIMEIRA_VERIFICACAO == config.FC_GRUPO_INICIAL - 1 == 4


def _votar(votos, ls=0.8):
    """Notícia com checadores idênticos (yrs = org = 1, cs = 3, subject = 3), na ordem 0, 1, 2, ..."""
    n = len(votos)
    p = _populacao(n)
    v = np.array(votos)
    cs, s = np.full(n, 3), np.full(n, 3.0)
    m = Modelo("fixo_04_06", "fixo", ls=ls)        # limDown = 0,4; limUp = 0,6
    r = fc.avaliar_noticia(m, p, 0, np.arange(n), v, cs, s, config.FC_VOTOS_PRIMEIRA_VERIFICACAO)
    return p, v, cs, r


def _cdf_a_mao(v):
    # checadores idênticos: freqScore normalizado = 1, accScore = 4 → peso (1 + 1 + 1 + 4 + 3) · 1,1
    return float(getCDF((1 + 1 + 1 + 4 + 3.0) * v * 1.1))


def test_encerra_no_4o_voto_e_o_5o_nao_vota():
    # 3 votos 2 e um −2: CDF ≈ 0,854 ≥ limUp (0,6) já com 4 votos
    p, v, cs, r = _votar([2, 2, 2, -2, -2, -2, -2, -2])
    assert r["n_checadores"] == 4 and r["rotulo"] != 0
    np.testing.assert_array_equal(r["grupo"], [0, 1, 2, 3])
    assert r["rotulo_primeira"] == r["rotulo"]
    assert r["cdf"] == pytest.approx(_cdf_a_mao(v[:4]))
    assert r["rotulo"] == limiares.concluir(_cdf_a_mao(v[:4]), 0.8, legado=False)
    # o 5º checador não vota: depois da atualização, só os 4 primeiros têm avaliação
    p.atualizar(r["grupo"], 0, v[r["grupo"]], cs[r["grupo"]], r["rotulo"], sifc.tabela_pontos_regras(), 10)
    np.testing.assert_array_equal(p.avaliacoes_mes[:, 0], [1, 1, 1, 1, 0, 0, 0, 0])
    np.testing.assert_array_equal(p.total, [1, 1, 1, 1, 0, 0, 0, 0])
    assert p.coScore[4] == config.COSCORE_INICIAL


def test_inconclusivo_no_4o_e_encerra_no_5o():
    # 2 × 2 e 2 × −2: CDF = 0,5 no 4º voto (inconclusivo); com o 5º voto (2) passa de 0,6
    p, v, cs, r = _votar([2, 2, -2, -2, 2, 2, 2, 2])
    assert r["rotulo_primeira"] == 0 and r["cdf_primeira"] == pytest.approx(0.5)
    assert r["n_checadores"] == 5 and r["rotulo"] == 1
    np.testing.assert_array_equal(r["grupo"], [0, 1, 2, 3, 4])
    assert r["cdf"] == pytest.approx(_cdf_a_mao(v[:5]))
    p.atualizar(r["grupo"], 0, v[r["grupo"]], cs[r["grupo"]], r["rotulo"], sifc.tabela_pontos_regras(), 10)
    np.testing.assert_array_equal(p.avaliacoes_mes[:, 0], [1, 1, 1, 1, 1, 0, 0, 0])


def test_inconclusivo_com_5_convoca_novos_checadores():
    # inconclusivo no 4º (CDF 0,5) e no 5º (voto 0, CDF 0,5); conclui no 6º
    p, v, cs, r = _votar([2, 2, -2, -2, 0, 2, 2, 2, 2])
    assert r["rotulo_primeira"] == 0
    for k in (4, 5):
        assert limiares.concluir(_cdf_a_mao(v[:k]), 0.8, legado=False) == 0
    assert r["n_checadores"] == 6 and r["rotulo"] == 1
    np.testing.assert_array_equal(r["grupo"], np.arange(6))
    assert r["cdf"] == pytest.approx(_cdf_a_mao(v[:6]))


def test_coScore_constante_durante_a_votacao():
    # o coScoreMedio de cada verificação usa o coScore de antes da notícia
    n = 8
    p = _populacao(n)
    p.coScore = np.linspace(0.2, 0.9, n)
    antes = p.coScore.copy()
    m = Modelo("v4_Rs1.5", "v4", Rs=config.RS_REFERENCIA)
    v = np.array([2, 2, -2, -2, 0, 2, 2, 2])
    r = fc.avaliar_noticia(m, p, 0, np.arange(n), v, np.full(n, 3), np.full(n, 3.0),
                           config.FC_VOTOS_PRIMEIRA_VERIFICACAO)
    np.testing.assert_array_equal(p.coScore, antes)
    assert r["coScoreMedio_primeira"] == pytest.approx(float(mme.coScoreMedio(antes[:4])))
    assert r["coScoreMedio"] == pytest.approx(float(mme.coScoreMedio(antes[:r["n_checadores"]])))


def test_modelos_comparados():
    assert [m.id for m in fc.modelos_fluxo()] == [f"v4_Rs{config.RS_REFERENCIA:g}", "fixo_04_06", "fixo_03_07",
                                                 "fixo_02_08", "fixo_01_09"]


# ---- seeds e reprodutibilidade -----------------------------------------------------
def test_sorteios_iguais_para_todos_os_modelos():
    """Números aleatórios comuns: população e notícias dependem só da repetição."""
    a = fc.sortear_noticias(config.gerador(fc.NOME, 0, fc.FLUXO_NOTICIAS), 20, 10)
    b = fc.sortear_noticias(config.gerador(fc.NOME, 0, fc.FLUXO_NOTICIAS), 20, 10)
    c = fc.sortear_noticias(config.gerador(fc.NOME, 1, fc.FLUXO_NOTICIAS), 20, 10)
    for k in a:
        np.testing.assert_array_equal(a[k], b[k])
    assert not np.array_equal(a["newsVote"], c["newsVote"])
    assert all(sorted(o) == list(range(10)) for o in a["ordem"])


def _arquivos(d):
    return {p.name: p.read_bytes() for p in sorted(Path(d).iterdir())}


@pytest.mark.parametrize("n_rep", [2])
def test_execucao_reprodutivel(tmp_path, n_rep):
    a = fc.executar(tmp_path / "a", n_noticias=60, n_repeticoes=n_rep, n_checadores=15)
    b = fc.executar(tmp_path / "b", n_noticias=60, n_repeticoes=n_rep, n_checadores=15)
    fa, fb = _arquivos(a), _arquivos(b)
    assert fa.keys() == fb.keys() == {"resumo_repeticoes.csv", "distribuicao_n_checadores.csv",
                                      "checadores_finais.csv", "noticias.csv", "evolucao_checadores.csv",
                                      "metadados.json"}
    assert fa == fb
