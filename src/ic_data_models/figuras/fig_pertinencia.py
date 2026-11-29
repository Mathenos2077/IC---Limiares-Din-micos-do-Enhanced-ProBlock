"""
Figuras das funções de pertinência (fp_*) e dos limiares dinâmicos.

São definições do modelo (não dependem de dados simulados).
"""
import matplotlib.pyplot as plt
import numpy as np

from ic_data_models.figuras import estilo
from ic_data_models.modelo import limiares
from ic_data_models.modelo.pertinencia import CONJUNTOS, centros, pertinencias

ARQUIVOS = {
    "accuracyLevel": "fp_accuracyLevel", "confidenceScore": "fp_confidenceScore", "coScoreAv": "fp_coScoreAv",
    "IC": "fp_ic", "coScoreMedio": "fp_coScoreMedio", "limiarScore": "fp_limiarScore",
}


def fig_pertinencia(variavel, dir_saida=None):
    nomes = CONJUNTOS[variavel]
    n = len(nomes)
    x = np.linspace(0, 1, 1001)
    mf = pertinencias(variavel, x)
    cores = estilo.ordinal(n)
    estilos = estilo.tracejados(n)
    fig, ax = plt.subplots(figsize=(estilo.LARGURA, 2.9 if n < 9 else 3.2))
    for k in range(n):
        ax.plot(x, mf[k], color=cores[k], linestyle=estilos[k], label=nomes[k])
    if n <= 4:   # rótulo direto sobre o pico
        for k, c in enumerate(centros(n)):
            ha = "left" if c == 0 else ("right" if c == 1 else "center")
            ax.text(c, 1.03, nomes[k], ha=ha, va="bottom", fontsize=estilo.FONTE - 1, color=estilo.TINTA)
    ax.axhline(0.5, color=estilo.EIXO, linewidth=0.8, linestyle=":", zorder=0)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.12 if n <= 4 else 1.02)
    ax.set_xticks(centros(n) if n <= 5 else np.linspace(0, 1, 9))
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1])
    ax.set_xlabel(variavel)
    ax.set_ylabel("Grau de pertinência")
    estilo.virgula(ax)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=min(n, 3 if n == 9 else 5),
              handlelength=2.6, columnspacing=1.2)
    return estilo.salvar(fig, ARQUIVOS[variavel], dir_saida)


def fig_limiares_dinamicos(dir_saida=None):
    ls = np.linspace(0, 1, 501)
    L = limiares.calcular_limiares(ls, legado=False)
    fig, ax = plt.subplots(figsize=(estilo.LARGURA, 3.8))
    faixas = [(-2, np.zeros_like(ls), L["limDownEx"]), (-1, L["limDownEx"], L["limDown"]),
              (0, L["limDown"], L["limUp"]), (1, L["limUp"], L["limUpEx"]), (2, L["limUpEx"], np.ones_like(ls))]
    for r, a, b in faixas:
        ax.fill_between(ls, a, b, color=estilo.CORES_CONCLUSAO[r], linewidth=0)
    nomes = {"limDownEx": "limDownEx = ls/4", "limDown": "limDown = ls/2",
             "limUp": "limUp = 1 − ls/2", "limUpEx": "limUpEx = 1 − ls/4"}
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    fig.canvas.draw()
    xl = 0.42   # rótulos das linhas, inclinados ao longo de cada linha
    for k, v in L.items():
        ax.plot(ls, v, color=estilo.TINTA, linewidth=1.2)
        y = float(np.interp(xl, ls, v))
        p0 = ax.transData.transform((xl, y))
        p1 = ax.transData.transform((xl + 0.1, float(np.interp(xl + 0.1, ls, v))))
        ang = np.degrees(np.arctan2(p1[1] - p0[1], p1[0] - p0[0]))
        ax.text(xl, y, nomes[k], rotation=ang, rotation_mode="anchor", ha="center", va="center",
                fontsize=estilo.FONTE - 2, color=estilo.TINTA,
                bbox={"boxstyle": "round,pad=0.15", "facecolor": "#ffffff", "edgecolor": "none", "alpha": 0.85})
    # Rótulos das regiões (na parte direita, onde as regiões são largas)
    x0 = 0.79
    i0 = np.searchsorted(ls, x0)
    for r, a, b in faixas:
        y = (a[i0] + b[i0]) / 2
        ax.text(x0, y, limiares.ROTULOS_CURTOS[r], ha="center", va="center",
                fontsize=estilo.FONTE - 2, color=estilo.TEXTO_SOBRE_CONCLUSAO[r])
    ax.set_xlabel("limiarScore (ls)")
    ax.set_ylabel("CDF")
    ax.grid(False)
    estilo.virgula(ax)
    return estilo.salvar(fig, "limiares_dinamicos", dir_saida)


def gerar(dir_dados=None, dir_saida=None):
    estilo.aplicar()
    arquivos = [fig_pertinencia(v, dir_saida) for v in ARQUIVOS]
    arquivos.append(fig_limiares_dinamicos(dir_saida))
    return arquivos


if __name__ == "__main__":
    for a in gerar():
        print(a)
