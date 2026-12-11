"""
Figuras das funções de pertinência (fp_*), dos limiares dinâmicos e da função de conclusão.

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


def fig_funcao_conclusao(dir_saida=None, ls=0.6):
    """
    Função de conclusão C(CDF, limiarScore) como função degrau do CDF, para um
    limiarScore ilustrativo (só posiciona os limiares no eixo). Bolinhas cheias =
    fronteira incluída; vazias = excluída. Convenção do Enhanced ProBlock: a faixa
    inconclusiva é aberta nas duas pontas; −1 e +1 são fechados na ponta voltada
    para o centro (limDown e limUp); −2 e +2 são fechados em limDownEx e limUpEx.
    """
    L = {k: float(v) for k, v in limiares.calcular_limiares(ls, legado=False).items()}
    # (início, fim, conclusão, início fechado?, fim fechado?)
    intervalos = [
        (0.0, L["limDownEx"], -2, True, True),          # CDF <= limDownEx
        (L["limDownEx"], L["limDown"], -1, False, True),  # limDownEx < CDF <= limDown
        (L["limDown"], L["limUp"], 0, False, False),     # limDown < CDF < limUp
        (L["limUp"], L["limUpEx"], 1, True, False),      # limUp <= CDF < limUpEx
        (L["limUpEx"], 1.0, 2, True, True),              # CDF >= limUpEx
    ]
    # Paleta das conclusões; o cinza do inconclusivo é escurecido para ser visível como linha
    cores = {**estilo.CORES_CONCLUSAO, 0: "#8c8c8c"}

    fig, ax = plt.subplots(figsize=(estilo.LARGURA, 3.6))
    for x in L.values():
        ax.axvline(x, color=estilo.EIXO, linestyle="--", linewidth=0.8, zorder=0)
    for ini, fim, c, ini_f, fim_f in intervalos:
        cor = cores[c]
        ax.hlines(c, ini, fim, colors=cor, linewidth=2.5, zorder=2)
        for x, fechado in ((ini, ini_f), (fim, fim_f)):
            ax.plot(x, c, "o", markersize=6, zorder=3, color=cor, mew=1.5,
                    markerfacecolor=cor if fechado else "#ffffff", clip_on=False)

    # Larguras dos intervalos, acima do gráfico
    y_seta = 2.75
    quarto = r"$\frac{\mathrm{limiarScore}}{4}$"
    larguras = [(0.0, L["limDownEx"], quarto), (L["limDownEx"], L["limDown"], quarto),
                (L["limDown"], L["limUp"], r"$1 - \mathrm{limiarScore}$"),
                (L["limUp"], L["limUpEx"], quarto), (L["limUpEx"], 1.0, quarto)]
    for ini, fim, texto in larguras:
        ax.annotate("", xy=(ini, y_seta), xytext=(fim, y_seta),
                    arrowprops={"arrowstyle": "<->", "color": estilo.TINTA_2, "lw": 0.9})
        ax.text((ini + fim) / 2, y_seta + 0.15, texto, ha="center", va="bottom",
                fontsize=estilo.FONTE - 1, color=estilo.TINTA)

    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(-2.6, 3.5)
    ax.set_xticks([0, L["limDownEx"], L["limDown"], 0.5, L["limUp"], L["limUpEx"], 1])
    ax.set_xticklabels(["0", "limDownEx", "limDown", "0,5", "limUp", "limUpEx", "1"],
                       fontsize=estilo.FONTE - 2)
    ax.set_yticks(list(limiares.ROTULOS_CURTOS))
    ax.set_yticklabels([f"{estilo.num(c)}  {limiares.ROTULOS_CURTOS[c]}" for c in limiares.ROTULOS_CURTOS])
    ax.set_xlabel("CDF")
    ax.set_ylabel("C(CDF, limiarScore)")
    ax.spines["left"].set_bounds(-2, 2)
    ax.grid(axis="x", visible=False)
    return estilo.salvar(fig, "funcao_conclusao", dir_saida)


def gerar(dir_dados=None, dir_saida=None):
    estilo.aplicar()
    arquivos = [fig_pertinencia(v, dir_saida) for v in ARQUIVOS]
    arquivos.append(fig_limiares_dinamicos(dir_saida))
    arquivos.append(fig_funcao_conclusao(dir_saida))
    return arquivos


if __name__ == "__main__":
    for a in gerar():
        print(a)
