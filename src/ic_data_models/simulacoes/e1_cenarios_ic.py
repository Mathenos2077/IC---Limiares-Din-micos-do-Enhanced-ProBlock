"""
E1 — Cenários manuais do IC (#1001–#1006).

Fonte: ``dados_entrada/e1_checadores.csv`` (extraído do banco antigo por
``extrair_cenarios_e1.py``). Para cada cenário: weightedVotes, CDF, coScoreMedio,
IC, limiarScore e conclusão para Rs ∈ ``config.VALORES_RS`` e para os modelos fixos,
no modo padrão e no modo legado de limiares. Também registra a curva IC × Rs e
confere a consistência entre banco, código e apresentação ("Índice de Convicção (V4)").
O banco antigo e a apresentação foram gerados com o ``getCDF`` antigo (4σ²): as
verificações de consistência e a comparação com as conclusões do banco usam o CDF
antigo (``cdf_antigo``); os resultados (``resultados.csv``) usam o CDF corrigido.

Determinística (não usa números aleatórios).

Uso: ``python -m ic_data_models.simulacoes.e1_cenarios_ic``
"""
import re

import numpy as np
import pandas as pd

from ic_data_models import config
from ic_data_models.modelo import ic as mic
from ic_data_models.modelo import limiares, mme
from ic_data_models.modelo.cdf import getCDF
from ic_data_models.modelo.factchecker import FactChecker
from ic_data_models.modelo.modelos import limiarScore_modelo, modelos_padrao
from ic_data_models.simulacoes._io import dir_simulacao, salvar_csv, salvar_metadados

NOME = "e1"
GRADE_RS = np.round(np.arange(1.0, 3.0001, 0.025), 6)


def carregar_entradas(dir_entradas=None):
    d = dir_entradas or config.DIR_ENTRADAS
    return (pd.read_csv(d / "e1_checadores.csv", encoding="utf-8"),
            pd.read_csv(d / "e1_avaliacoes_banco.csv", encoding="utf-8"),
            pd.read_csv(d / "e1_interpreta_banco.csv", encoding="utf-8"),
            pd.read_csv(d / "e1_apresentacao.csv", encoding="utf-8"))


def _Rs_do_nome_antigo(nome):
    """'v4_IC_080_120' → Rs = 1,2/0,8 = 1,5; 'nao_podado_v3' → 1."""
    if nome == "nao_podado_v3":
        return 1.0
    m = re.fullmatch(r"v4_IC_(\d{3})_(\d{3})", nome)
    if m:
        a, b = int(m.group(1)) / 100, int(m.group(2)) / 100
        return b / a
    return None


def avaliar_cenario(g):
    checkers = [FactChecker(r.yrsScore, r.orgScore, r.freqScore, r.accScore, r.subjectScore,
                            r.newsVote, r.confidenceScore, r.coScore) for r in g.itertuples()]
    wv = np.array([c.getWeightedVote() for c in checkers])
    return {
        "weightedVotes": wv,
        "cdf": float(getCDF(wv)),
        # implementação antiga (4σ²), com a qual o banco antigo e a apresentação foram gerados
        "cdf_antigo": float(getCDF(wv, legado=True)),
        "coScoreMedio": float(mme.coScoreMedio(g["coScore"].to_numpy())),
        "newsVotes": g["newsVote"].to_numpy(),
        "subjectScores": g["subjectScore"].to_numpy(),
        "n_checadores": len(g),
    }


def executar(dir_base=None, dir_entradas=None):
    saida = dir_simulacao(NOME, dir_base)
    checadores, aval_banco, interp_banco, apres = carregar_entradas(dir_entradas)
    modelos = modelos_padrao()

    linhas, curva, verif, comp = [], [], [], []
    for cen, g in checadores.groupby("cenario", sort=True):
        r = avaliar_cenario(g)
        for m in modelos:
            IC = mic.calcular_ic(r["newsVotes"], r["subjectScores"], Rs=m.Rs) if m.tipo == "v4" \
                else mic.calcular_ic(r["newsVotes"], r["subjectScores"], Rs=config.RS_REFERENCIA)
            ls = float(limiarScore_modelo(m, IC, r["coScoreMedio"]))
            arr = "numpy" if m.tipo == "v4" else "python"
            linhas.append({
                "cenario": cen, "modelo": m.id, "tipo": m.tipo, "Rs": m.Rs, "rotulo_modelo": m.rotulo,
                "n_checadores": r["n_checadores"], "cdf": r["cdf"], "coScoreMedio": r["coScoreMedio"],
                "IC": IC if m.tipo == "v4" else np.nan, "limiarScore": ls,
                **{k: float(v) for k, v in limiares.calcular_limiares(ls, legado=False).items()},
                "conclusao": limiares.concluir(r["cdf"], ls, legado=False),
                "conclusao_legado": limiares.concluir(r["cdf"], ls, legado=True, arredondamento_ls=arr),
            })
        for Rs in GRADE_RS:
            curva.append({"cenario": cen, "Rs": Rs,
                          "IC": mic.calcular_ic(r["newsVotes"], r["subjectScores"], Rs=Rs)})

        # ---- verificações de consistência -------------------------------------
        b = aval_banco.set_index("cenario").loc[cen]
        a = apres.set_index("cenario").loc[cen]
        v = r["newsVotes"]
        s = r["subjectScores"]
        verif.append({
            "cenario": cen, "teste_apresentacao": int(a["teste"]), "n_checadores": r["n_checadores"],
            "votos_mais2": int((v == 2).sum()), "votos_menos2": int((v == -2).sum()),
            "subjectScore_mais2": ",".join(f"{x:g}" for x in sorted(set(s[v == 2]))),
            "subjectScore_menos2": ",".join(f"{x:g}" for x in sorted(set(s[v == -2]))),
            "composicao_confere_apresentacao": bool(
                (v == 2).sum() == a["votos_mais2"] and (v == -2).sum() == a["votos_menos2"]
                and set(s[v == 2]) == {a["subjectScore_mais2"]} and set(s[v == -2]) == {a["subjectScore_menos2"]}),
            "weightedVote_max_dif_banco": float(np.max(np.abs(r["weightedVotes"] - g["weightedVote_banco"].to_numpy()))),
            "cdf": r["cdf"], "cdf_antigo": r["cdf_antigo"], "cdf_banco": b["cdf_banco"],
            "cdf_apresentacao": a["cdf_apresentacao"],
            "cdf_antigo_confere_banco": bool(round(r["cdf_antigo"], 4) == b["cdf_banco"]),
            "cdf_antigo_confere_apresentacao": bool(round(r["cdf_antigo"], 2) == a["cdf_apresentacao"]),
            "IC_Rs1": mic.calcular_ic(v, s, Rs=1), "IC_banco": b["IC_banco"],
            "IC_Rs1_confere_banco": bool(round(mic.calcular_ic(v, s, Rs=1), 4) == b["IC_banco"]),
            "coScoreMedio": r["coScoreMedio"], "coScoreMedio_banco": b["coScoreMedio_banco"],
            "conclusao_apresentacao": a["conclusao_apresentacao"],
        })

        # ---- comparação com as conclusões gravadas no banco ------------------
        # (com o CDF antigo, que é o que o banco usou; isola o efeito dos limiares)
        for row in interp_banco[interp_banco["cenario"] == cen].itertuples():
            Rs = _Rs_do_nome_antigo(row.modelo_banco)
            if Rs is not None:
                IC = mic.calcular_ic(v, s, Rs=Rs)
                ls_novo = float(limiarScore_modelo(modelos_padrao([Rs])[0], IC, r["coScoreMedio"]))
                arr = "numpy"
            elif row.modelo_banco in config.LIMIARES_FIXOS:
                ls_novo, arr = config.LIMIARES_FIXOS[row.modelo_banco], "python"
            else:
                continue   # modelos de 3 entradas (podado_v1) fora do escopo
            comp.append({
                "cenario": cen, "modelo_banco": row.modelo_banco, "Rs_equivalente": Rs,
                "limiarScore_banco": row.limiarScore_banco, "limiarScore_recalculado": ls_novo,
                "limiarScore_dif": ls_novo - row.limiarScore_banco,
                "conclusao_banco": row.conclusao_banco,
                "conclusao_recalculada_legado": limiares.ROTULOS_CONCLUSAO[
                    limiares.concluir(r["cdf_antigo"], ls_novo, legado=True, arredondamento_ls=arr)],
                "conclusao_recalculada_padrao": limiares.ROTULOS_CONCLUSAO[
                    limiares.concluir(r["cdf_antigo"], ls_novo, legado=False)],
            })

    res = pd.DataFrame(linhas)
    comp = pd.DataFrame(comp)
    comp["confere_legado"] = comp["conclusao_banco"] == comp["conclusao_recalculada_legado"]
    comp["confere_padrao"] = comp["conclusao_banco"] == comp["conclusao_recalculada_padrao"]
    salvar_csv(res, saida, "resultados")
    salvar_csv(pd.DataFrame(curva), saida, "curva_ic_Rs")
    salvar_csv(pd.DataFrame(verif), saida, "verificacao")
    salvar_csv(comp, saida, "comparacao_banco")

    resumo = {
        "conclusoes_diferem_padrao_vs_legado": int((res["conclusao"] != res["conclusao_legado"]).sum()),
        "comparacao_banco_confere_legado": f"{int(comp['confere_legado'].sum())}/{len(comp)}",
        "comparacao_banco_max_dif_limiarScore": float(comp["limiarScore_dif"].abs().max()),
    }
    salvar_metadados(saida, NOME, {"cenarios": sorted(checadores["cenario"].unique().tolist()),
                                   "valores_Rs": config.VALORES_RS, "fixos": config.LIMIARES_FIXOS,
                                   "grade_Rs": [float(GRADE_RS[0]), float(GRADE_RS[-1]), 0.025],
                                   "fonte": "dados_entrada/e1_checadores.csv (banco antigo)"},
                     resumo=resumo, seed="não usa números aleatórios")
    return saida


if __name__ == "__main__":
    print(f"E1 salvo em {executar()}")
