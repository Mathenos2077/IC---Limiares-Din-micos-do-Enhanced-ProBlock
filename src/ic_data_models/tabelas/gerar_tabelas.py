"""
Tabelas do relatório (CSV + .tex), lidas de ``resultados/dados/``.

Uso: ``python -m ic_data_models.tabelas.gerar_tabelas``
"""
import pandas as pd

from ic_data_models import config
from ic_data_models.modelo.limiares import ROTULOS_CURTOS
from ic_data_models.modelo.modelos import id_v4, modelo_v4, modelos_fixos, modelos_padrao
from ic_data_models.simulacoes import fluxo_completo_ld as fc
from ic_data_models.simulacoes._io import ler_csv
from ic_data_models.tabelas._latex import escapar, inteiro, num, salvar, tabular

SIGLAS = {-2: "NI", -1: "SI", 0: "I", 1: "SV", 2: "NV"}
NOTA_SIGLAS = ("Siglas: NI = notoriamente inverídico; SI = sugestivamente inverídico; I = inconclusivo; "
               "SV = sugestivamente verídico; NV = notoriamente verídico.")
NOMES_PERFIS = config.S1_NOMES_PERFIS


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
    valores_rs = sorted(v4["Rs"].unique())
    base = r.drop_duplicates("cenario").set_index("cenario")
    # IC por Rs
    linhas, bruto = [], []
    for cen, g in v4.groupby("cenario"):
        g = g.set_index("Rs")
        linhas.append([f"\\#{cen}", str(int(base.loc[cen, "n_checadores"])), num(base.loc[cen, "cdf"], 4),
                       num(base.loc[cen, "coScoreMedio"], 2)] + [num(g.loc[Rs, "IC"], 4) for Rs in valores_rs])
        bruto.append([cen, base.loc[cen, "n_checadores"], base.loc[cen, "cdf"], base.loc[cen, "coScoreMedio"]]
                     + [g.loc[Rs, "IC"] for Rs in valores_rs])
    cab = [["Cenário", "Checadores", "CDF", "coScoreMedio", rf"\multicolumn{{{len(valores_rs)}}}{{c}}{{IC}}"],
           ["", "", "", ""] + [f"$R_s = {num(Rs, 2).rstrip('0').rstrip(',').replace(',', '{,}')}$" for Rs in valores_rs]]
    a = salvar(pd.DataFrame(bruto, columns=["cenario", "n_checadores", "cdf", "coScoreMedio"] +
                            [f"IC_Rs{Rs:g}" for Rs in valores_rs]),
               tabular(linhas, cab, "lrrr" + "r" * len(valores_rs), cmidrules=[(5, 4 + len(valores_rs))]), "e1_ic", ds)
    # limiarScore e conclusão por Rs
    linhas, bruto = [], []
    for cen, g in v4.groupby("cenario"):
        g = g.set_index("Rs")
        linhas.append([f"\\#{cen}"] + [f"{num(g.loc[Rs, 'limiarScore'], 3)} ({SIGLAS[int(g.loc[Rs, 'conclusao'])]})"
                                       for Rs in valores_rs])
        bruto.append([cen] + [g.loc[Rs, "limiarScore"] for Rs in valores_rs] + [SIGLAS[int(g.loc[Rs, "conclusao"])] for Rs in valores_rs])
    cab = ["Cenário"] + [f"$R_s = {num(Rs, 2).rstrip('0').rstrip(',').replace(',', '{,}')}$" for Rs in valores_rs]
    b = salvar(pd.DataFrame(bruto, columns=["cenario"] + [f"ls_Rs{Rs:g}" for Rs in valores_rs] + [f"conclusao_Rs{Rs:g}" for Rs in valores_rs]),
               tabular(linhas, cab, "l" + "r" * len(valores_rs), ["limiarScore (conclusão). " + NOTA_SIGLAS]),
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
    serie = [modelo_v4(Rs) for Rs in (1.0, config.RS_REFERENCIA, 3.0)] + sorted(modelos_fixos(), key=lambda m: m.ls)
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
        nota = [f"Taxa de conclusão (%) no modo padrão. Faixas de IC calculadas com R_s = {config.RS_REFERENCIA:g}."]
        saidas.append(salvar(fv, tabular(linhas, cab, "lr" + "r" * len(serie), nota), nome, ds))

    s = ler_csv("e2", "sensibilidade_Rs", dd)
    sp = s[s["modo"] == "padrao"].set_index("Rs")
    sl = s[s["modo"] == "legado"].set_index("Rs")
    linhas = []
    for Rs in sorted(sp.index):
        r = sp.loc[Rs]
        linhas.append([num(Rs, 2).rstrip("0").rstrip(","), inteiro(r["n_muda_conclusividade"]),
                       num(r["pct_muda_conclusividade"], 2), inteiro(r["n_conclusivo_para_inconclusivo"]),
                       inteiro(r["n_inconclusivo_para_conclusivo"]), inteiro(r["n_muda_rotulo"]),
                       num(r["pct_muda_rotulo"], 2), num(sl.loc[Rs, "pct_muda_conclusividade"], 2)])
    cab = ["$R_s$", "Muda concl.", "\\%", "Concl. → inconcl.", "Inconcl. → concl.", "Muda rótulo", "\\%",
           "\\% muda concl. (legado)"]
    saidas.append(salvar(s, tabular(linhas, cab, "r" * 8, ["Mudanças em relação a R_s = 1 (modo padrão, "
                                                             "exceto a última coluna)."]), "e2_sensibilidade_Rs", ds))

    c = ler_csv("e2", "correlacoes", dd)
    linhas = [[num(r.Rs, 2).rstrip("0").rstrip(","), num(r.pearson_IC, 3), num(r.spearman_IC, 3),
               num(r.pearson_coScoreMedio, 3), num(r.spearman_coScoreMedio, 3)] for r in c.itertuples()]
    cab = [["$R_s$", r"\multicolumn{2}{c}{limiarScore × IC}", r"\multicolumn{2}{c}{limiarScore × coScoreMedio}"],
           ["", "Pearson", "Spearman", "Pearson", "Spearman"]]
    saidas.append(salvar(c, tabular(linhas, cab, "rrrrr", cmidrules=[(2, 3), (4, 5)]), "e2_correlacoes", ds))
    return saidas


# ---------------------------------------------------------------------------- E3
def tab_e3(dd, ds):
    """CDF publicado no Apêndice A × implementação antiga × corrigido, e as conclusões nos Limiares 0–3."""
    r = ler_csv("e3", "resultados", dd)
    nomes = list(config.LIMIARES_ENHANCED)

    def wv_tex(x):
        return "[" + ", ".join(num(int(v), 0) for v in x.weightedVotes.split()) + "]"

    # ---- CDFs
    linhas = [[str(x.iteracao), wv_tex(x), num(x.cdf_publicado, 4), num(x.cdf_antigo, 6), num(x.cdf_corrigido, 6),
               num(x.diferenca, 6)] for x in r.itertuples()]
    cab = ["Iteração", "weightedVotes", "CDF publicado", "CDF antigo ($4\\sigma^2$)", "CDF corrigido ($2\\sigma^2$)",
           "Diferença"]
    notas = ["CDF publicado: Apêndice A da dissertação do Enhanced ProBlock (implementação antiga). "
             "Diferença = CDF corrigido − CDF publicado."]
    saidas = [salvar(r[["iteracao", "weightedVotes", "cdf_publicado", "cdf_antigo", "cdf_antigo_confere_publicado",
                        "cdf_corrigido", "diferenca"]],
                     tabular(linhas, cab, "llrrrr", notas), "e3_cdf", ds)]

    # ---- conclusões (uma linha por iteração e versão do CDF)
    linhas, bruto = [], []
    for x in r.itertuples():
        for i, (versao, rot) in enumerate((("publicado", "Publicado"), ("corrigido", "Corrigido"))):
            cdf = getattr(x, f"cdf_{versao}")
            rotulos = [getattr(x, f"rotulo_{versao}_{n.replace(' ', '_')}") for n in nomes]
            mr = getattr(x, f"limiar_mais_restritivo_{versao}")
            linhas.append([str(x.iteracao) if i == 0 else "", rot, num(cdf, 4)] + rotulos + [mr])
            bruto.append([x.iteracao, versao, cdf] + rotulos + [mr])
    cab = ["Iteração", "CDF", "Valor"] + \
          [f"{n} (ls = {num(config.LIMIARES_ENHANCED[n], 1)})" for n in nomes] + ["Limiar mais restritivo"]
    b = pd.DataFrame(bruto, columns=["iteracao", "versao_cdf", "cdf"] + [_col_lim(n) for n in nomes]
                     + ["limiar_mais_restritivo"])
    saidas.append(salvar(b, tabular(linhas, cab, "llr" + "c" * len(nomes) + "l"), "e3_enhanced", ds))
    return saidas


def _col_lim(nome):
    return nome.replace(" ", "_")


# ---------------------------------------------------------------------------- Fluxo completo (LD)
def tab_fluxo(dd, ds):
    """Resumo por modelo: média entre repetições (desvio-padrão entre repetições entre parênteses)."""
    r = ler_csv(fc.NOME, "resumo_repeticoes", dd)
    n_rep = r["repeticao"].nunique()
    linhas, brutas = [], []
    for m in fc.modelos_fluxo():
        g = r[r["modelo"] == m.id]
        med, dp = g.mean(numeric_only=True), g.std(numeric_only=True, ddof=1)

        def md(col, casas, escala=1.0):
            s = num(escala * med[col], casas)
            return s + (f" ({num(escala * dp[col], casas)})" if n_rep > 1 else "")

        linhas.append([escapar(fc.rotulo_modelo(m)), md("taxa_conclusao_primeira_verificacao", 1, 100),
                       md("taxa_conclusao_grupo_inicial", 1, 100), md("n_checadores_media", 2), num(med["n_checadores_mediana"], 1),
                       num(med["n_checadores_p95"], 1), inteiro(g["n_checadores_max"].max()),
                       num(100 * med["taxa_esgotamento"], 2), num(med["accScore_final_media"], 2),
                       num(med["coScore_final_media"], 3)])
        brutas.append({"modelo": m.id, "rotulo": fc.rotulo_modelo(m), "repeticoes": n_rep,
                       **{f"{c}_media": med[c] for c in med.index if c != "repeticao"},
                       **{f"{c}_dp": dp[c] for c in ("taxa_conclusao_primeira_verificacao",
                                                     "taxa_conclusao_grupo_inicial", "n_checadores_media",
                                                     "taxa_esgotamento")}})
    cab = ["Modelo", f"Concl. com {config.FC_VOTOS_PRIMEIRA_VERIFICACAO} (\\%)",
           f"Concl. até {config.FC_GRUPO_INICIAL} (\\%)", "Checadores (média)", "Mediana", "P95",
           "Máx.", "Esgotou (\\%)", "accScore final", "coScore final"]
    nota = [f"Média de {n_rep} repetições de {inteiro(r['n_noticias'].iloc[0])} notícias "
            "(desvio-padrão entre repetições entre parênteses); máximo = maior valor entre as repetições. "
            f"O consenso é verificado a partir do {config.FC_VOTOS_PRIMEIRA_VERIFICACAO}º voto "
            f"(N − 1, com N = {config.FC_GRUPO_INICIAL} checadores alocados) e depois a cada novo voto."]
    return salvar(pd.DataFrame(brutas), tabular(linhas, cab, "l" + "r" * 9, nota), "fluxo_resumo", ds)


def gerar(dir_dados=None, dir_saida=None):
    a = [tab_sifc_pontos(dir_dados, dir_saida)]
    a += tab_s1(dir_dados, dir_saida)
    a += tab_siflc(dir_dados, dir_saida)
    a += tab_e1(dir_dados, dir_saida)
    a += tab_e2(dir_dados, dir_saida)
    a += tab_e3(dir_dados, dir_saida)
    a.append(tab_fluxo(dir_dados, dir_saida))
    return a


if __name__ == "__main__":
    for x in gerar():
        print(x)
