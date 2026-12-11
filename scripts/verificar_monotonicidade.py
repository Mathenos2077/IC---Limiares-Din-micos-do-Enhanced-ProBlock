"""
Verificação da monotonicidade do SIFLC e do seu efeito prático na E2.

1. Superfície do limiarScore (normalizado, com o corte em [0, 1]) na grade 201 × 201
   (eixo 0 = IC, eixo 1 = coScoreMedio), com N_PONTOS_UNIVERSO = 101 e 1001:
   d = np.diff(Z, axis) em cada direção; nº e % de d < −tol para tol ∈ {0, 1e-9, 1e-6};
   maior queda.
2. limiarScore monotônico em coScoreMedio (envelope superior):
       ls_mono(IC, c) = max_{c' <= c} ls(IC, c')
   calculado numa grade IC × c de 1001 × 1001 pontos. Para cada rodada da E2
   (Rs = RS_REFERENCIA), ls_mono = ls_exato + interp(D), com D = envelope − ls >= 0
   interpolado bilinearmente na grade (onde a superfície é monotônica, D = 0 e o
   valor é exatamente o original). Classifica as 10.000 rodadas com os dois e compara.

Lê ``resultados/dados/e2/rodadas.csv``; grava em ``resultados/dados/verificacao_monotonicidade/``.

Uso: ``python scripts/verificar_monotonicidade.py``
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.interpolate import RegularGridInterpolator

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ic_data_models import config  # noqa: E402
from ic_data_models.modelo import limiares, siflc  # noqa: E402
from ic_data_models.modelo.modelos import id_v4  # noqa: E402
from ic_data_models.simulacoes._io import dir_simulacao, ler_csv, salvar_csv  # noqa: E402

NOME = "verificacao_monotonicidade"
TOLS = (0.0, 1e-9, 1e-6)
ROTULOS = (-2, -1, 0, 1, 2)


def monotonicidade(n_grade=201, n_pontos=101):
    x = np.linspace(0, 1, n_grade)
    IC, CO = np.meshgrid(x, x, indexing="ij")
    Z = siflc.limiarScore(IC, CO, n_pontos=n_pontos)
    linhas = []
    for eixo, nome in ((1, "coScoreMedio"), (0, "IC")):
        d = np.diff(Z, axis=eixo)
        i, j = np.unravel_index(np.argmin(d), d.shape)
        p0 = (x[i], x[j])
        p1 = (x[i + 1], x[j]) if eixo == 0 else (x[i], x[j + 1])
        lin = {"N_PONTOS_UNIVERSO": n_pontos, "direcao": nome, "eixo": eixo, "d_size": int(d.size),
               "maior_queda": float(min(d.min(), 0.0)),
               "maior_queda_de_IC_c": f"({p0[0]:g}; {p0[1]:g}) -> ({p1[0]:g}; {p1[1]:g})"}
        for tol in TOLS:
            n = int((d < -tol).sum())
            lin[f"n_neg_tol_{tol:g}"] = n
            lin[f"pct_neg_tol_{tol:g}"] = 100 * n / d.size
        linhas.append(lin)
    return linhas


def envelope_grade(n=1001):
    x = np.linspace(0, 1, n)
    IC, CO = np.meshgrid(x, x, indexing="ij")
    Z = siflc.limiarScore(IC, CO)
    env = np.maximum.accumulate(Z, axis=1)   # máximo para c' <= c (eixo 1 = coScoreMedio)
    return x, Z, env


def efeito_e2(x, Z, env):
    rod = ler_csv("e2", "rodadas")
    mid = id_v4(config.RS_REFERENCIA)
    IC, c, cdf = rod[f"IC_{mid}"].to_numpy(), rod["coScoreMedio"].to_numpy(), rod["cdf"].to_numpy()
    ls_orig = siflc.limiarScore(IC, c)
    assert np.allclose(ls_orig, rod[f"ls_{mid}"], rtol=0, atol=1e-11), "ls recalculado difere do gravado"
    D = RegularGridInterpolator((x, x), env - Z, method="linear")(np.column_stack([IC, c]))
    ls_mono = ls_orig + np.maximum(D, 0.0)
    r_orig = limiares.concluir(cdf, ls_orig, legado=False)
    r_mono = limiares.concluir(cdf, ls_mono, legado=False)
    assert np.array_equal(r_orig, rod[f"rot_padrao_{mid}"]), "rótulos recalculados diferem dos gravados"
    matriz = pd.crosstab(pd.Categorical(r_orig, ROTULOS), pd.Categorical(r_mono, ROTULOS), dropna=False)
    matriz.index.name, matriz.columns.name = "original", "monotonico"
    resumo = {
        "n_rodadas": int(len(rod)), "modelo": mid,
        "n_rodadas_ls_muda": int((ls_mono > ls_orig).sum()),
        "maior_aumento_ls": float((ls_mono - ls_orig).max()),
        "n_rodadas_rotulo_muda": int((r_orig != r_mono).sum()),
        "n_rodadas_conclusividade_muda": int(((r_orig != 0) != (r_mono != 0)).sum()),
        "taxa_conclusao_original": float((r_orig != 0).mean()),
        "taxa_conclusao_monotonico": float((r_mono != 0).mean()),
    }
    return matriz, resumo


def main():
    saida = dir_simulacao(NOME)
    t = time.perf_counter()
    mono = pd.DataFrame(monotonicidade(201, 101) + monotonicidade(201, 1001))
    salvar_csv(mono, saida, "monotonicidade_s2")
    print(mono.to_string(), f"\n({time.perf_counter() - t:.0f} s)", flush=True)

    t = time.perf_counter()
    x, Z, env = envelope_grade(1001)
    grade = {"n_grade_envelope": 1001, "pontos_grade_com_envelope_maior": int((env > Z).sum()),
             "maior_diferenca_envelope_grade": float((env - Z).max())}
    matriz, resumo = efeito_e2(x, Z, env)
    resumo.update(grade)
    salvar_csv(matriz.reset_index(), saida, "matriz_original_x_monotonico")
    with open(saida / "resumo.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(resumo, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(matriz.to_string(), "\n", json.dumps(resumo, indent=2), f"\n({time.perf_counter() - t:.0f} s)")


if __name__ == "__main__":
    main()
