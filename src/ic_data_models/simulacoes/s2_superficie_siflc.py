"""
S2 — Superfície do SIFLC (IC × coScoreMedio → limiarScore).

1. Grade ``S2_N_GRADE`` × ``S2_N_GRADE``; limiarScore bruto e normalizado.
2. Monotonicidade por diferenças finitas em cada direção (sobre o bruto; a
   normalização é afim crescente, logo preserva o sinal).
3. Curvas para os cortes ``S2_CORTES`` (tiradas da própria grade).
4. Pontos de teste e ponto de maior queda.
5. Limiares (limDown, largura do intervalo de inconclusão) sobre a grade.

Determinística (não usa números aleatórios).

Uso: ``python -m ic_data_models.simulacoes.s2_superficie_siflc``
"""
import numpy as np
import pandas as pd

from ic_data_models import config
from ic_data_models.modelo import limiares, siflc
from ic_data_models.simulacoes._io import dir_simulacao, salvar_csv, salvar_metadados

NOME = "s2"
PONTOS_TESTE = [(0.0, 0.0), (1.0, 1.0), (1.0, 0.0), (0.0, 1.0), (1.0, 0.65), (0.75, 0.5)]
TOL_RUIDO = 1e-12   # diferenças menores que isso em módulo são tratadas como ruído numérico


def superficie(n):
    x = np.linspace(0, 1, n)
    IC, CO = np.meshgrid(x, x, indexing="ij")   # linhas: IC; colunas: coScoreMedio
    bruto = siflc.limiarScore(IC, CO, normalizar=False)
    _, z00, z11 = siflc.sistema_siflc()
    norm = (bruto - z00) / (z11 - z00)
    return x, bruto, norm


def analisar_direcao(x, Z, eixo, nome):
    d = np.diff(Z, axis=eixo)
    neg = d < -TOL_RUIDO
    i, j = np.unravel_index(np.argmin(d), d.shape)
    if eixo == 0:
        ic0, ic1, co0, co1 = x[i], x[i + 1], x[j], x[j]
    else:
        ic0, ic1, co0, co1 = x[i], x[i], x[j], x[j + 1]
    tem_queda = bool(neg.any())
    return {
        "direcao": nome, "n_passos": d.size,
        "n_passos_negativos": int(neg.sum()), "pct_passos_negativos": 100 * neg.mean(),
        "menor_diferenca": float(d.min()), "maior_diferenca": float(d.max()),
        # maior queda = menor diferença, se negativa; local = passo onde ocorre
        "maior_queda": float(d.min()) if tem_queda else 0.0,
        "IC_inicio": ic0 if tem_queda else np.nan, "IC_fim": ic1 if tem_queda else np.nan,
        "coScoreMedio_inicio": co0 if tem_queda else np.nan, "coScoreMedio_fim": co1 if tem_queda else np.nan,
        "soma_quedas": float(d[neg].sum()),
    }


def executar(dir_base=None, n_grade=None):
    n = n_grade or config.S2_N_GRADE
    saida = dir_simulacao(NOME, dir_base)
    x, bruto, norm = superficie(n)
    IC, CO = np.meshgrid(x, x, indexing="ij")
    lim = limiares.calcular_limiares(norm if config.NORMALIZAR_LIMIARSCORE else bruto, legado=False)

    df = pd.DataFrame({
        "IC": IC.ravel(), "coScoreMedio": CO.ravel(),
        "limiarScore_bruto": bruto.ravel(), "limiarScore_normalizado": norm.ravel(),
        **{k: v.ravel() for k, v in lim.items()},
    })
    df["largura_inconclusao"] = df["limUp"] - df["limDown"]
    salvar_csv(df, saida, "superficie")

    mono = pd.DataFrame([
        analisar_direcao(x, bruto, 0, "IC"),
        analisar_direcao(x, bruto, 1, "coScoreMedio"),
    ])
    _, z00, z11 = siflc.sistema_siflc()
    mono["maior_queda_normalizado"] = mono["maior_queda"] / (z11 - z00)
    salvar_csv(mono, saida, "monotonicidade")

    # Pontos de teste + extremidades da maior queda em coScoreMedio
    q = mono.set_index("direcao").loc["coScoreMedio"]
    pontos = list(PONTOS_TESTE) + [(q["IC_inicio"], q["coScoreMedio_inicio"]), (q["IC_fim"], q["coScoreMedio_fim"])]
    descr = ["(0, 0)", "(1, 1)", "(1, 0)", "(0, 1)", "(1; 0,65)", "(0,75; 0,5)",
             "maior queda (início)", "maior queda (fim)"]
    P = np.array(pontos)
    pt = pd.DataFrame({
        "ponto": descr, "IC": P[:, 0], "coScoreMedio": P[:, 1],
        "limiarScore_bruto": siflc.limiarScore(P[:, 0], P[:, 1], normalizar=False),
        "limiarScore_normalizado": siflc.limiarScore(P[:, 0], P[:, 1], normalizar=True),
    })
    salvar_csv(pt, saida, "pontos_teste")

    # Curvas (cortes da grade)
    idx = [int(round(c * (n - 1))) for c in config.S2_CORTES]
    curvas = []
    for c, k in zip(config.S2_CORTES, idx):
        curvas.append(pd.DataFrame({"tipo": "IC_fixo", "valor_fixo": c, "x": x,
                                    "limiarScore_bruto": bruto[k, :], "limiarScore_normalizado": norm[k, :]}))
        curvas.append(pd.DataFrame({"tipo": "coScoreMedio_fixo", "valor_fixo": c, "x": x,
                                    "limiarScore_bruto": bruto[:, k], "limiarScore_normalizado": norm[:, k]}))
    salvar_csv(pd.concat(curvas, ignore_index=True), saida, "curvas")

    resumo = {
        "z00": z00, "z11": z11,
        "bruto_min": float(bruto.min()), "bruto_max": float(bruto.max()),
        "normalizado_min": float(norm.min()), "normalizado_max": float(norm.max()),
        "argmin_bruto_IC_coScoreMedio": [float(IC.ravel()[bruto.argmin()]), float(CO.ravel()[bruto.argmin()])],
        "argmax_bruto_IC_coScoreMedio": [float(IC.ravel()[bruto.argmax()]), float(CO.ravel()[bruto.argmax()])],
    }
    salvar_metadados(saida, NOME, {"n_grade": n, "cortes": config.S2_CORTES, "tol_ruido": TOL_RUIDO,
                                   "pontos_teste": PONTOS_TESTE},
                     resumo=resumo, seed="não usa números aleatórios")
    return saida


if __name__ == "__main__":
    print(f"S2 salvo em {executar()}")
