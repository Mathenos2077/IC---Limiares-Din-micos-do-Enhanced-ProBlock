"""
Tabelas do relatório (CSV + .tex), lidas de ``resultados/dados/``.

Uso: ``python -m ic_data_models.tabelas.gerar_tabelas``
"""
import pandas as pd

from ic_data_models import config
from ic_data_models.modelo.limiares import ROTULOS_CURTOS
from ic_data_models.modelo.modelos import id_v4, modelo_v4, modelos_fixos, modelos_padrao
from ic_data_models.simulacoes._io import ler_csv
from ic_data_models.tabelas._latex import escapar, inteiro, num, salvar, tabular

SIGLAS = {-2: "NI", -1: "SI", 0: "I", 1: "SV", 2: "NV"}
NOTA_SIGLAS = ("Siglas: NI = notoriamente inverídico; SI = sugestivamente inverídico; I = inconclusivo; "
               "SV = sugestivamente verídico; NV = notoriamente verídico.")
NOMES_PERFIS = {
    "competente": "Competente", "incompetente_confiante": "Incompetente confiante", "cauteloso": "Cauteloso",
    "aleatorio": "Aleatório", "piora": "Piora", "melhora": "Melhora",
}


def _rot(m):
    return escapar(m.rotulo)


# ---------------------------------------------------------------------------- SIFC
def tab_sifc_pontos(dd, ds):
    p = ler_csv("s1", "pontos_sifc", dd)
    linhas = [[str(r.regra), num(r.accuracyLevel, 2), num(r.confidenceScore, 1), r.conjunto_accuracyLevel,
               r.conjunto_confidenceScore, r.conjunto_coScoreAv, num(r.coScoreAv_bruto, 4),
               num(r.coScoreAv_normalizado, 4)] for r in p.itertuples()]
    cab = ["Nº", "accuracyLevel", "confidenceScore", "Conj. accuracyLevel", "Conj. confidenceScore",
           "Conj. coScoreAv", "coScoreAv (bruto)", "coScoreAv (norm.)"]
    return salvar(p, tabular(linhas, cab, "rrrlllrr"), "sifc_pontos", ds)


# ---------------------------------------------------------------------------- S1
def tab_s1(dd, ds):
    e = ler_csv("s1", "estacionarios", dd)
    hs = sorted(e["h"].unique())
    linhas, bruto = [], []
    for (perfil, fase), g in e.groupby(["perfil", "fase"], sort=False):
        g = g.set_index("h")
        rotulo = NOMES_PERFIS[perfil] + (f" (aval. {g['avaliacoes'].iloc[0].replace('-', '–')})"
                                         if perfil in config.S1_PERFIS_MUDANCA else "")
        linhas.append([escapar(rotulo)] + [num(g.loc[h, "coScore_estacionario"], 3) for h in hs]
                      + [num(g["esperanca_coScoreAv"].iloc[0], 3)])
        bruto.append([rotulo] + [g.loc[h, "coScore_estacionario"] for h in hs] + [g["esperanca_coScoreAv"].iloc[0]])
    cab = ["Perfil"] + [f"$h = {h}$" for h in hs] + [r"$E[\text{coScoreAv}]$"]
    notas = [f"coScore médio nas últimas {config.S1_JANELA_ESTACIONARIA} avaliações de cada fase; "
             "E[coScoreAv] é o valor estacionário teórico da MME."]
    a = salvar(pd.DataFrame(bruto, columns=["perfil"] + [f"h_{h}" for h in hs] + ["esperanca_coScoreAv"]),
               tabular(linhas, cab, "l" + "r" * (len(hs) + 1), notas), "s1_estacionarios", ds)

    c = ler_csv("s1", "cruzamentos", dd)
    linhas = [[NOMES_PERFIS[r.perfil], str(r.h), num(r.coScore_medio_na_mudanca, 3),
               inteiro(r.cruzamento_trajetoria_media), num(r.cruzamento_teorico, 1),
               inteiro(r.cruzamento_mediana), f"{inteiro(r.cruzamento_p5)}–{inteiro(r.cruzamento_p95)}",
               num(r.razao_cruzamento_h, 2)] for r in c.itertuples()]
    cab = ["Perfil", "$h$", "coScore na mudança", "Cruz. (média)", "Cruz. (teórico)", "Mediana", "P5–P95",
           "Cruz./$h$"]
    notas = ["Avaliações após a mudança até o coScore cruzar 0,5. 'Média' = trajetória média; "
             "'teórico' = h·log2((E[c_mud] − m_depois)/(0,5 − m_depois))."]
    b = salvar(c, tabular(linhas, cab, "lrrrrrrr", notas), "s1_cruzamentos", ds)
    return [a, b]


# ---------------------------------------------------------------------------- S2
def tab_siflc(dd, ds):
    p = ler_csv("s2", "pontos_teste", dd)
    linhas = [[escapar(r.ponto), num(r.IC, 3), num(r.coScoreMedio, 3), num(r.limiarScore_bruto, 4),
               num(r.limiarScore_normalizado, 4)] for r in p.itertuples()]
    cab = ["Ponto", "IC", "coScoreMedio", "limiarScore (bruto)", "limiarScore (norm.)"]
    a = salvar(p, tabular(linhas, cab, "lrrrr"), "siflc_pontos_teste", ds)

    m = ler_csv("s2", "monotonicidade", dd)
    linhas = []
    for r in m.itertuples():
        local = "--" if r.n_passos_negativos == 0 else \
            f"IC = {num(r.IC_inicio, 3)}; coScoreMedio {num(r.coScoreMedio_inicio, 3)} → {num(r.coScoreMedio_fim, 3)}" \
            if r.direcao == "coScoreMedio" else \
            f"coScoreMedio = {num(r.coScoreMedio_inicio, 3)}; IC {num(r.IC_inicio, 3)} → {num(r.IC_fim, 3)}"
        linhas.append([r.direcao, inteiro(r.n_passos), inteiro(r.n_passos_negativos),
                       num(r.pct_passos_negativos, 2, pct=True), num(r.maior_queda, 4),
                       num(r.maior_queda_normalizado, 4), local])
    cab = ["Direção", "Passos", "Passos neg.", "\\% neg.", "Maior queda (bruto)", "Maior queda (norm.)", "Local"]
    b = salvar(m, tabular(linhas, cab, "lrrrrrl"), "siflc_monotonicidade", ds)
    return [a, b]


# ---------------------------------------------------------------------------- E1
def tab_e1(dd, ds):
    r = ler_csv("e1", "resultados", dd)
    v4 = r[r["tipo"] == "v4"]
    Ns = sorted(v4["N"].unique())
    base = r.drop_duplicates("cenario").set_index("cenario")
    # IC por N
    linhas, bruto = [], []
    for cen, g in v4.groupby("cenario"):
        g = g.set_index("N")
        linhas.append([f"\\#{cen}", str(int(base.loc[cen, "n_checadores"])), num(base.loc[cen, "cdf"], 4),
                       num(base.loc[cen, "coScoreMedio"], 2)] + [num(g.loc[N, "IC"], 4) for N in Ns])
        bruto.append([cen, base.loc[cen, "n_checadores"], base.loc[cen, "cdf"], base.loc[cen, "coScoreMedio"]]
                     + [g.loc[N, "IC"] for N in Ns])
    cab = [["Cenário", "Checadores", "CDF", "coScoreMedio", rf"\multicolumn{{{len(Ns)}}}{{c}}{{IC}}"],
           ["", "", "", ""] + [f"$N = {num(N, 2).rstrip('0').rstrip(',').replace(',', '{,}')}$" for N in Ns]]
    a = salvar(pd.DataFrame(bruto, columns=["cenario", "n_checadores", "cdf", "coScoreMedio"] +
                            [f"IC_N{N:g}" for N in Ns]),
               tabular(linhas, cab, "lrrr" + "r" * len(Ns), cmidrules=[(5, 4 + len(Ns))]), "e1_ic", ds)
    # limiarScore e conclusão por N
    linhas, bruto = [], []
    for cen, g in v4.groupby("cenario"):
        g = g.set_index("N")
        linhas.append([f"\\#{cen}"] + [f"{num(g.loc[N, 'limiarScore'], 3)} ({SIGLAS[int(g.loc[N, 'conclusao'])]})"
                                       for N in Ns])
        bruto.append([cen] + [g.loc[N, "limiarScore"] for N in Ns] + [SIGLAS[int(g.loc[N, "conclusao"])] for N in Ns])
    cab = ["Cenário"] + [f"$N = {num(N, 2).rstrip('0').rstrip(',').replace(',', '{,}')}$" for N in Ns]
    b = salvar(pd.DataFrame(bruto, columns=["cenario"] + [f"ls_N{N:g}" for N in Ns] + [f"conclusao_N{N:g}" for N in Ns]),
               tabular(linhas, cab, "l" + "r" * len(Ns), ["limiarScore (conclusão). " + NOTA_SIGLAS]),
               "e1_limiarScore", ds)
    # fixos
    fixos = sorted(modelos_fixos(), key=lambda m: m.ls)
    fx = r[r["tipo"] == "fixo"]
    linhas, bruto = [], []
    for cen, g in fx.groupby("cenario"):
        g = g.set_index("modelo")
        linhas.append([f"\\#{cen}", num(base.loc[cen, "cdf"], 4)] + [SIGLAS[int(g.loc[m.id, "conclusao"])] for m in fixos])
        bruto.append([cen, base.loc[cen, "cdf"]] + [SIGLAS[int(g.loc[m.id, "conclusao"])] for m in fixos])
    cab = ["Cenário", "CDF"] + [f"ls = {num(m.ls, 2).rstrip('0').rstrip(',')}" for m in fixos]
    c = salvar(pd.DataFrame(bruto, columns=["cenario", "cdf"] + [m.id for m in fixos]),
               tabular(linhas, cab, "lr" + "c" * len(fixos), ["Conclusões dos modelos fixos. " + NOTA_SIGLAS]),
               "e1_fixos", ds)
    return [a, b, c]


# ---------------------------------------------------------------------------- E2
def tab_e2(dd, ds):
    t = ler_csv("e2", "taxas_modelo", dd)
    p = t[t["modo"] == "padrao"].set_index("modelo")
    l_ = t[t["modo"] == "legado"].set_index("modelo")
    modelos = modelos_padrao()
    linhas = []
    for m in modelos:
        r = p.loc[m.id]
        linhas.append([_rot(m)] + [inteiro(r[f"n_{k}"]) for k in (-2, -1, 0, 1, 2)]
                      + [num(100 * r["taxa_conclusao"], 2), num(100 * l_.loc[m.id, "taxa_conclusao"], 2),
                         num(100 * (r["taxa_conclusao"] - l_.loc[m.id, "taxa_conclusao"]), 2),
                         num(r["limiarScore_media"], 3), num(r["limiarScore_dp"], 3)])
    cab = ["Modelo", "NI", "SI", "I", "SV", "NV", "Taxa (\\%)", "Taxa legado (\\%)", "Dif. (p.p.)",
           "ls médio", "ls dp"]
    a = salvar(t, tabular(linhas, cab, "l" + "r" * 10, [NOTA_SIGLAS + " Contagens no modo padrão."]),
               "e2_taxas_modelo", ds)

    f = ler_csv("e2", "faixas", dd)
    f = f[f["modo"] == "padrao"]
    serie = [modelo_v4(N) for N in (1.0, config.N_REFERENCIA, 3.0)] + sorted(modelos_fixos(), key=lambda m: m.ls)
    saidas = [a]
    for var, nome in (("IC", "e2_faixas_ic"), ("coScoreMedio", "e2_faixas_coScoreMedio")):
        fv = f[f["variavel"] == var]
        faixas = list(dict.fromkeys(fv["faixa"]))
        linhas = []
        for fx in faixas:
            g = fv[fv["faixa"] == fx].set_index("modelo")
            linhas.append([escapar(fx), inteiro(g["n_rodadas"].iloc[0])]
                          + [num(100 * g.loc[m.id, "taxa_conclusao"], 1) for m in serie])
        cab = [("Faixa de IC" if var == "IC" else "Faixa de coScoreMedio"), "Rodadas"] + [_rot(m) for m in serie]
        nota = [f"Taxa de conclusão (%) no modo padrão. Faixas de IC calculadas com N = {config.N_REFERENCIA:g}."]
        saidas.append(salvar(fv, tabular(linhas, cab, "lr" + "r" * len(serie), nota), nome, ds))

    s = ler_csv("e2", "sensibilidade_N", dd)
    sp = s[s["modo"] == "padrao"].set_index("N")
    sl = s[s["modo"] == "legado"].set_index("N")
    linhas = []
    for N in sorted(sp.index):
        r = sp.loc[N]
        linhas.append([num(N, 2).rstrip("0").rstrip(","), inteiro(r["n_muda_conclusividade"]),
                       num(r["pct_muda_conclusividade"], 2), inteiro(r["n_conclusivo_para_inconclusivo"]),
                       inteiro(r["n_inconclusivo_para_conclusivo"]), inteiro(r["n_muda_rotulo"]),
                       num(r["pct_muda_rotulo"], 2), num(sl.loc[N, "pct_muda_conclusividade"], 2)])
    cab = ["$N$", "Muda concl.", "\\%", "Concl. → inconcl.", "Inconcl. → concl.", "Muda rótulo", "\\%",
           "\\% muda concl. (legado)"]
    saidas.append(salvar(s, tabular(linhas, cab, "r" * 8, ["Mudanças em relação a N = 1 (modo padrão, "
                                                             "exceto a última coluna)."]), "e2_sensibilidade_N", ds))

    c = ler_csv("e2", "correlacoes", dd)
    linhas = [[num(r.N, 2).rstrip("0").rstrip(","), num(r.pearson_IC, 3), num(r.spearman_IC, 3),
               num(r.pearson_coScoreMedio, 3), num(r.spearman_coScoreMedio, 3)] for r in c.itertuples()]
    cab = [["$N$", r"\multicolumn{2}{c}{limiarScore × IC}", r"\multicolumn{2}{c}{limiarScore × coScoreMedio}"],
           ["", "Pearson", "Spearman", "Pearson", "Spearman"]]
    saidas.append(salvar(c, tabular(linhas, cab, "rrrrr", cmidrules=[(2, 3), (4, 5)]), "e2_correlacoes", ds))
    return saidas


# ---------------------------------------------------------------------------- E3
def tab_e3(dd, ds):
    r = ler_csv("e3", "resultados", dd)
    nomes = list(config.LIMIARES_ENHANCED)
    linhas = []
    for x in r.itertuples():
        wv = ", ".join(num(int(v), 0) for v in x.weightedVotes.split())
        linhas.append([str(x.simulacao), f"[{wv}]", num(x.cdf, 4)]
                      + [getattr(x, f"rotulo_{n.replace(' ', '_')}") for n in nomes] + [x.limiar_mais_restritivo])
    cab = ["Sim.", "weightedVotes", "CDF"] + \
          [f"{n} (ls = {num(config.LIMIARES_ENHANCED[n], 1)})" for n in nomes] + ["Limiar mais restritivo"]
    return salvar(r, tabular(linhas, cab, "llr" + "c" * len(nomes) + "l"), "e3_enhanced", ds)


def gerar(dir_dados=None, dir_saida=None):
    a = [tab_sifc_pontos(dir_dados, dir_saida)]
    a += tab_s1(dir_dados, dir_saida)
    a += tab_siflc(dir_dados, dir_saida)
    a += tab_e1(dir_dados, dir_saida)
    a += tab_e2(dir_dados, dir_saida)
    a.append(tab_e3(dir_dados, dir_saida))
    return a


if __name__ == "__main__":
    for x in gerar():
        print(x)
