"""
E2 — Simulação aleatória de rodadas.

Geração (por rodada, ``E2_N_CHECADORES`` checadores; atributos sorteados nesta ordem,
cada um como vetor de tamanho K):
    yrsScore ~ inteiro U{1..3};  orgScore ~ inteiro U{1..5};  freqScore ~ U(0, 2);
    accScore ~ U(0, 8);  subjectScore ~ U(1, 5);  newsVote ~ inteiro U{-2..2};
    confidenceScore ~ inteiro U{1..3} → peso {0,9; 1,0; 1,1};  coScore ~ U(0, 1).
Rodadas com desvio-padrão zero dos weightedVotes são descartadas e repostas.

Modelos: V4 com Rs ∈ ``config.VALORES_RS`` e fixos ``config.LIMIARES_FIXOS``; cada
rodada é concluída no modo padrão e no modo legado de limiares.

Limitação: o coScore dos checadores é sorteado (não vem do SIFC + MME) e não há
resposta correta; a simulação mede conclusividade, não acerto.

Uso: ``python -m ic_data_models.simulacoes.e2_simulacao_aleatoria``
"""
import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr

from ic_data_models import config
from ic_data_models.modelo import ic as mic
from ic_data_models.modelo import limiares, mme
from ic_data_models.modelo.cdf import getCDF
from ic_data_models.modelo.factchecker import peso_confidenceScore, weightedVotes_lote
from ic_data_models.modelo.modelos import id_v4, limiarScore_modelo, modelos_padrao
from ic_data_models.simulacoes._io import dir_simulacao, salvar_csv, salvar_metadados

NOME = "e2"
MODOS = {"padrao": False, "legado": True}
ROTULOS = (-2, -1, 0, 1, 2)


def gerar_rodadas(rng, n_rodadas, n_chec):
    """Sorteia as rodadas válidas. Retorna (dict de matrizes R × K, nº de descartadas)."""
    campos = ("yrsScore", "orgScore", "freqScore", "accScore", "subjectScore", "newsVote",
              "confidenceScore_discreto", "coScore")
    dados = {c: [] for c in campos}
    descartadas = 0
    while len(dados["newsVote"]) < n_rodadas:
        r = {
            "yrsScore": rng.integers(1, 4, n_chec),
            "orgScore": rng.integers(1, 6, n_chec),
            "freqScore": rng.uniform(0, 2, n_chec),
            "accScore": rng.uniform(0, 8, n_chec),
            "subjectScore": rng.uniform(1, 5, n_chec),
            "newsVote": rng.integers(-2, 3, n_chec),
            "confidenceScore_discreto": rng.integers(1, 4, n_chec),
            "coScore": rng.uniform(0, 1, n_chec),
        }
        wv = weightedVotes_lote(r["yrsScore"], r["orgScore"], r["freqScore"], r["accScore"], r["subjectScore"],
                                r["newsVote"], peso_confidenceScore(r["confidenceScore_discreto"]))
        if np.std(wv) == 0:
            descartadas += 1
            continue
        for c in campos:
            dados[c].append(r[c])
    M = {c: np.array(v) for c, v in dados.items()}
    M["confidenceScore"] = peso_confidenceScore(M["confidenceScore_discreto"])
    M["weightedVote"] = weightedVotes_lote(M["yrsScore"], M["orgScore"], M["freqScore"], M["accScore"],
                                           M["subjectScore"], M["newsVote"], M["confidenceScore"])
    return M, descartadas


def _faixa(valores, cortes):
    rot = []
    for i in range(len(cortes) - 1):
        a, b = (f"{cortes[i]:g}".replace(".", ","), f"{cortes[i + 1]:g}".replace(".", ","))
        rot.append(f"[{a}; {b}]" if i == 0 else f"({a}; {b}]")
    return pd.cut(valores, bins=list(cortes), labels=rot, include_lowest=True, right=True)


def analisar(rod, modelos, saida):
    """Gera as tabelas de análise a partir de ``rodadas``."""
    # ---- taxas por modelo ----------------------------------------------------
    taxas = []
    for modo in MODOS:
        for m in modelos:
            rot = rod[f"rot_{modo}_{m.id}"]
            ls = rod[f"ls_{m.id}"]
            lin = {"modo": modo, "modelo": m.id, "rotulo_modelo": m.rotulo, "tipo": m.tipo, "Rs": m.Rs, "ls_fixo": m.ls}
            for r in ROTULOS:
                lin[f"n_{r}"] = int((rot == r).sum())
            lin["n_conclusivas"] = int((rot != 0).sum())
            lin["taxa_conclusao"] = (rot != 0).mean()
            lin["limiarScore_media"] = ls.mean()
            lin["limiarScore_dp"] = ls.std(ddof=1)
            taxas.append(lin)
    taxas = pd.DataFrame(taxas)
    salvar_csv(taxas, saida, "taxas_modelo")

    # ---- padrão × legado -----------------------------------------------------
    leg = []
    for m in modelos:
        p, l_ = rod[f"rot_padrao_{m.id}"], rod[f"rot_legado_{m.id}"]
        leg.append({"modelo": m.id, "rotulo_modelo": m.rotulo,
                    "taxa_padrao": (p != 0).mean(), "taxa_legado": (l_ != 0).mean(),
                    "diferenca_pp": 100 * ((p != 0).mean() - (l_ != 0).mean()),
                    "n_rodadas_rotulo_difere": int((p != l_).sum()),
                    "n_conclusividade_difere": int(((p != 0) != (l_ != 0)).sum())})
    salvar_csv(pd.DataFrame(leg), saida, "padrao_vs_legado")

    # ---- por faixa de IC (Rs de referência) e de coScoreMedio -----------------
    faixas = []
    ic_ref = rod[f"IC_{id_v4(config.RS_REFERENCIA)}"]
    for var, valores, cortes in (("IC", ic_ref, config.E2_FAIXAS_IC),
                                 ("coScoreMedio", rod["coScoreMedio"], config.E2_FAIXAS_COSCOREMEDIO)):
        fx = _faixa(valores, cortes)
        for modo in MODOS:
            for m in modelos:
                conc = rod[f"rot_{modo}_{m.id}"] != 0
                g = conc.groupby(fx, observed=False)
                for faixa, s in g:
                    faixas.append({"variavel": var, "faixa": faixa, "modo": modo, "modelo": m.id,
                                   "rotulo_modelo": m.rotulo, "n_rodadas": len(s), "n_conclusivas": int(s.sum()),
                                   "taxa_conclusao": s.mean() if len(s) else np.nan})
    salvar_csv(pd.DataFrame(faixas), saida, "faixas")

    # ---- sensibilidade a Rs (em relação a Rs = 1) ------------------------------
    sens = []
    base = id_v4(1.0)
    for modo in MODOS:
        r0 = rod[f"rot_{modo}_{base}"]
        for m in [m for m in modelos if m.tipo == "v4"]:
            r1 = rod[f"rot_{modo}_{m.id}"]
            c0, c1 = r0 != 0, r1 != 0
            sens.append({"modo": modo, "Rs": m.Rs, "modelo": m.id,
                         "n_muda_conclusividade": int((c0 != c1).sum()),
                         "pct_muda_conclusividade": 100 * (c0 != c1).mean(),
                         "n_conclusivo_para_inconclusivo": int((c0 & ~c1).sum()),
                         "n_inconclusivo_para_conclusivo": int((~c0 & c1).sum()),
                         "n_muda_rotulo": int((r0 != r1).sum()),
                         "pct_muda_rotulo": 100 * (r0 != r1).mean()})
    salvar_csv(pd.DataFrame(sens), saida, "sensibilidade_Rs")

    # ---- matrizes de confusão --------------------------------------------------
    ref = id_v4(config.RS_REFERENCIA)
    conf = []
    for nome, outro in (("v4_vs_fixo04", "fixo_02_08"), ("v4_vs_Rs1", id_v4(1.0))):
        for modo in MODOS:
            tab = pd.crosstab(rod[f"rot_{modo}_{ref}"], rod[f"rot_{modo}_{outro}"]).reindex(
                index=ROTULOS, columns=ROTULOS, fill_value=0)
            for a in ROTULOS:
                for b in ROTULOS:
                    conf.append({"comparacao": nome, "modo": modo, "modelo_linha": ref, "modelo_coluna": outro,
                                 "rotulo_linha": a, "rotulo_coluna": b, "n": int(tab.loc[a, b])})
    salvar_csv(pd.DataFrame(conf), saida, "confusao")

    # ---- correlações -----------------------------------------------------------
    cor = []
    for m in [m for m in modelos if m.tipo == "v4"]:
        ls, icm = rod[f"ls_{m.id}"], rod[f"IC_{m.id}"]
        cor.append({"modelo": m.id, "Rs": m.Rs,
                    "pearson_IC": pearsonr(ls, icm).statistic, "spearman_IC": spearmanr(ls, icm).statistic,
                    "pearson_coScoreMedio": pearsonr(ls, rod["coScoreMedio"]).statistic,
                    "spearman_coScoreMedio": spearmanr(ls, rod["coScoreMedio"]).statistic})
    salvar_csv(pd.DataFrame(cor), saida, "correlacoes")
    return taxas


def executar(dir_base=None, n_rodadas=None, n_checadores=None):
    n_rod = n_rodadas or config.E2_N_RODADAS
    n_chec = n_checadores or config.E2_N_CHECADORES
    saida = dir_simulacao(NOME, dir_base)
    rng = config.gerador(NOME)
    M, descartadas = gerar_rodadas(rng, n_rod, n_chec)
    modelos = modelos_padrao()

    R, K = M["newsVote"].shape
    chec = pd.DataFrame({"rodada": np.repeat(np.arange(1, R + 1), K), "checador": np.tile(np.arange(1, K + 1), R)})
    for c in ("yrsScore", "orgScore", "freqScore", "accScore", "subjectScore", "newsVote",
              "confidenceScore_discreto", "confidenceScore", "coScore", "weightedVote"):
        chec[c] = M[c].ravel()
    salvar_csv(chec, saida, "checadores")

    rod = pd.DataFrame({"rodada": np.arange(1, R + 1)})
    rod["cdf"] = [float(getCDF(list(w))) for w in M["weightedVote"]]
    rod["coScoreMedio"] = mme.coScoreMedio(M["coScore"])
    colunas = {}
    for m in modelos:
        if m.tipo == "v4":
            icm = mic.calcular_ic(M["newsVote"], M["subjectScore"], Rs=m.Rs)
            colunas[f"IC_{m.id}"] = icm
        else:
            icm = colunas[f"IC_{id_v4(config.RS_REFERENCIA)}"] if f"IC_{id_v4(config.RS_REFERENCIA)}" in colunas \
                else mic.calcular_ic(M["newsVote"], M["subjectScore"], Rs=config.RS_REFERENCIA)
        ls = limiarScore_modelo(m, icm, rod["coScoreMedio"].to_numpy())
        colunas[f"ls_{m.id}"] = ls
        arr = "numpy" if m.tipo == "v4" else "python"
        for modo, leg in MODOS.items():
            colunas[f"rot_{modo}_{m.id}"] = limiares.concluir(rod["cdf"].to_numpy(), ls, legado=leg,
                                                             arredondamento_ls=arr)
    rod = pd.concat([rod, pd.DataFrame(colunas)], axis=1)
    salvar_csv(rod, saida, "rodadas")

    taxas = analisar(rod, modelos, saida)
    p = taxas[taxas.modo == "padrao"].set_index("modelo")["taxa_conclusao"]
    salvar_metadados(saida, NOME, {
        "n_rodadas": n_rod, "n_checadores": n_chec, "valores_Rs": config.VALORES_RS,
        "Rs_referencia": config.RS_REFERENCIA, "fixos": config.LIMIARES_FIXOS,
        "faixas_IC": config.E2_FAIXAS_IC, "faixas_coScoreMedio": config.E2_FAIXAS_COSCOREMEDIO,
        "faixas_IC_calculadas_com_Rs": config.RS_REFERENCIA,
        "geracao": {
            "yrsScore": "inteiro U{1..3}", "orgScore": "inteiro U{1..5}", "freqScore": "U(0, 2)",
            "accScore": "U(0, 8)", "subjectScore": "U(1, 5)", "newsVote": "inteiro U{-2..2}",
            "confidenceScore": "inteiro U{1..3} -> 0,9 + (c-1)*0,1", "coScore": "U(0, 1)",
            "ordem_sorteio": "por rodada, atributo a atributo (vetor de K checadores)",
            "descarte": "rodadas com desvio-padrão zero dos weightedVotes são descartadas e repostas",
        },
    }, resumo={"rodadas_descartadas": descartadas, "taxa_conclusao_padrao": p.to_dict()},
        seed=config.descrever_seed(NOME))
    return saida


if __name__ == "__main__":
    print(f"E2 salvo em {executar()}")
