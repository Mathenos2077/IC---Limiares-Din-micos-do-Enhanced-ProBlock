"""
Figuras do E1 e do E2:
e1_ic_por_N, e2_conclusoes_por_modelo, e2_conclusao_por_faixa_ic,
e2_conclusao_por_faixa_coScoreMedio, e2_sensibilidade_N,
e2_matriz_confusao_v4_vs_fixo04, e2_matriz_confusao_v4_vs_N1.

e2_conclusao_por_faixa_ic é um gráfico de linhas (modelo dinâmico × Limiares 0–3
do Enhanced); e2_conclusao_por_faixa_coScoreMedio continua em barras agrupadas.
"""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import PowerNorm
from matplotlib.ticker import FuncFormatter

from ic_data_models import config
from ic_data_models.figuras import estilo
from ic_data_models.modelo.limiares import ROTULOS_CURTOS
from ic_data_models.modelo.modelos import id_v4, modelo_v4, modelos_fixos, modelos_padrao
from ic_data_models.simulacoes._io import ler_csv

MODO = "padrao"
ROT = (-2, -1, 0, 1, 2)
MARCADORES = ["o", "s", "^", "D", "v", "P", "X", "*"]


def _pct(ax, eixo="y"):
    f = FuncFormatter(lambda v, _p: estilo.num(round(v, 6)) + "%")
    (ax.yaxis if eixo == "y" else ax.xaxis).set_major_formatter(f)


def fig_e1_ic_por_N(dir_dados=None, dir_saida=None):
    curva = ler_csv("e1", "curva_ic_N", dir_dados)
    res = ler_csv("e1", "resultados", dir_dados)
    res = res[res["tipo"] == "v4"]
    fig, ax = plt.subplots(figsize=(estilo.LARGURA, 3.4))
    for k, (cen, d) in enumerate(curva.groupby("cenario")):
        cor = estilo.CATEGORICA[k]
        ax.plot(d["N"], d["IC"], color=cor, linewidth=1.8)
        p = res[res["cenario"] == cen]
        ax.plot(p["N"], p["IC"], linestyle="none", marker=MARCADORES[k], color=cor, mec="#ffffff", mew=1.0,
                markersize=7, label=f"#{cen}", clip_on=False, zorder=3)
        # o primeiro ponto de 1004 coincide com outros cenários (IC = 0): marcadores distintos resolvem
    ax.set_xlim(1, 3)
    ax.set_ylim(-0.02, 1)
    ax.set_xticks(config.VALORES_N)
    ax.set_xlabel("N")
    ax.set_ylabel("IC")
    estilo.virgula(ax)
    ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), title="Cenário")
    return estilo.salvar(fig, "e1_ic_por_N", dir_saida)


def fig_e2_conclusoes(dir_dados=None, dir_saida=None):
    t = ler_csv("e2", "taxas_modelo", dir_dados)
    t = t[t["modo"] == MODO].set_index("modelo")
    modelos = modelos_padrao()
    total = t[[f"n_{r}" for r in ROT]].sum(axis=1)
    fig, ax = plt.subplots(figsize=(estilo.LARGURA, 4.2))
    y = np.arange(len(modelos))[::-1]
    esquerda = np.zeros(len(modelos))
    for r in ROT:
        v = np.array([100 * t.loc[m.id, f"n_{r}"] / total[m.id] for m in modelos])
        ax.barh(y, v, left=esquerda, color=estilo.CORES_CONCLUSAO[r], edgecolor="#ffffff", linewidth=1.0,
                height=0.72, label=ROTULOS_CURTOS[r])
        for yi, e, vi in zip(y, esquerda, v):
            if vi >= 6:
                ax.text(e + vi / 2, yi, estilo.num(vi, 0), ha="center", va="center",
                        fontsize=estilo.FONTE - 3, color=estilo.TEXTO_SOBRE_CONCLUSAO[r])
        esquerda += v
    ax.set_yticks(y)
    ax.set_yticklabels([m.rotulo for m in modelos])
    ax.set_xlim(0, 100)
    ax.set_xlabel("Rodadas (%)")
    ax.grid(axis="y", visible=False)
    _pct(ax, "x")
    ax.legend(loc="lower center", bbox_to_anchor=(0.42, 1.0), ncol=3, fontsize=estilo.FONTE - 2,
              handlelength=1.2, columnspacing=1.0)
    return estilo.salvar(fig, "e2_conclusoes_por_modelo", dir_saida)


def _fig_faixas(variavel, nome, rotulo_x, dir_dados, dir_saida):
    f = ler_csv("e2", "faixas", dir_dados)
    f = f[(f["variavel"] == variavel) & (f["modo"] == MODO)]
    faixas = list(dict.fromkeys(f["faixa"]))   # ordem de gravação = ordem das faixas
    serie = [modelo_v4(config.N_REFERENCIA)] + sorted(modelos_fixos(), key=lambda m: m.ls)
    n = len(serie)
    larg = 0.8 / n
    x = np.arange(len(faixas))
    fig, ax = plt.subplots(figsize=(estilo.LARGURA, 3.4))
    for k, m in enumerate(serie):
        d = f[f["modelo"] == m.id].set_index("faixa").loc[faixas]
        ax.bar(x - 0.4 + larg * (k + 0.5), 100 * d["taxa_conclusao"], width=larg, color=estilo.CATEGORICA[k],
               edgecolor="#ffffff", linewidth=0.8, label=m.rotulo)
    nrod = f[f["modelo"] == serie[0].id].set_index("faixa").loc[faixas, "n_rodadas"]
    ax.set_xticks(x)
    ax.set_xticklabels([f"{fx}\nn = {int(n_):,}".replace(f"{int(n_):,}", f"{int(n_):,}".replace(",", "."))
                        for fx, n_ in zip(faixas, nrod)])
    ax.set_ylim(0, 100)
    ax.set_xlabel(rotulo_x)
    ax.set_ylabel("Taxa de conclusão")
    ax.grid(axis="x", visible=False)
    _pct(ax)
    ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5))
    return estilo.salvar(fig, nome, dir_saida)


# Linhas do modelo dinâmico contra os limiares fixos do Enhanced ProBlock (Limiar 0 a 3),
# por faixa de IC. Substitui o gráfico de barras e2_conclusao_por_faixa_ic.
LIMIARES_ENHANCED = [  # (id do modelo fixo, rótulo); ls 0,8 / 0,6 / 0,4 / 0,2
    ("fixo_01_09", "Limiar 3 fixo (inconclusivo entre 0,1 e 0,9)"),
    ("fixo_02_08", "Limiar 2 fixo (inconclusivo entre 0,2 e 0,8)"),
    ("fixo_03_07", "Limiar 1 fixo (inconclusivo entre 0,3 e 0,7)"),
    ("fixo_04_06", "Limiar 0 fixo (inconclusivo entre 0,4 e 0,6)"),
]


def _milhar(n):
    return f"{int(n):,}".replace(",", ".")


def fig_e2_faixa_ic_linhas(dir_dados=None, dir_saida=None):
    f = ler_csv("e2", "faixas", dir_dados)
    f = f[(f["variavel"] == "IC") & (f["modo"] == MODO)]
    faixas = list(dict.fromkeys(f["faixa"]))   # ordem de gravação = ordem das faixas
    dinamico = id_v4(config.N_REFERENCIA)
    serie = [(dinamico, f"Modelo dinâmico (N = {estilo.num(config.N_REFERENCIA)})",
              estilo.CATEGORICA[0], 3.0, "o", "-", 7, 3)]
    for (mid, rot), cor, mk in zip(LIMIARES_ENHANCED,
                                   [estilo.CATEGORICA[i] for i in (1, 2, 4, 5)], ["s", "^", "v", "D"]):
        serie.append((mid, rot, cor, 1.6, mk, "--", 5.5, 2))

    x = np.arange(len(faixas))
    fig, ax = plt.subplots(figsize=(estilo.LARGURA, 4.8))
    for mid, rot, cor, lw, mk, ls, ms, z in serie:
        d = f[f["modelo"] == mid].set_index("faixa").loc[faixas]
        ax.plot(x, 100 * d["taxa_conclusao"], ls, color=cor, lw=lw, marker=mk, ms=ms, label=rot, zorder=z)
    nrod = f[f["modelo"] == dinamico].set_index("faixa").loc[faixas, "n_rodadas"]
    ax.set_xticks(x)
    ax.set_xticklabels([f"{fx}\n({_milhar(n_)} rodadas)" for fx, n_ in zip(faixas, nrod)])
    ax.set_ylim(-3, 103)
    ax.set_xlabel("Faixa de IC da rodada avaliativa", labelpad=8)
    ax.set_ylabel("Rodadas concluídas")
    ax.grid(axis="x", visible=False)
    _pct(ax)
    fig.legend(*ax.get_legend_handles_labels(), loc="lower center", ncol=1, frameon=False, fontsize=10)
    fig.tight_layout(rect=(0, 0.28, 1, 1))
    return estilo.salvar(fig, "e2_conclusao_por_faixa_ic", dir_saida)


def fig_e2_faixas(dir_dados=None, dir_saida=None):
    return [
        fig_e2_faixa_ic_linhas(dir_dados, dir_saida),
        _fig_faixas("coScoreMedio", "e2_conclusao_por_faixa_coScoreMedio", "Faixa de coScoreMedio",
                    dir_dados, dir_saida),
    ]


def fig_e2_sensibilidade(dir_dados=None, dir_saida=None):
    s = ler_csv("e2", "sensibilidade_N", dir_dados)
    s = s[s["modo"] == MODO].sort_values("N")
    fig, ax = plt.subplots(figsize=(estilo.LARGURA, 3.0))
    series = [("pct_muda_rotulo", "Mudam de rótulo"),
              ("pct_muda_conclusividade", "Mudam de conclusivo ↔ inconclusivo")]
    for k, (col, rot) in enumerate(series):
        ax.plot(s["N"], s[col], color=estilo.CATEGORICA[k], marker=MARCADORES[k], mec="#ffffff", mew=1.0,
                markersize=7, label=rot, clip_on=False, zorder=3)
    ax.set_xlim(1, 3)
    ax.set_xticks(config.VALORES_N)
    ax.set_ylim(0, max(1.0, s["pct_muda_rotulo"].max() * 1.15))
    ax.set_xlabel("N")
    ax.set_ylabel("Rodadas alteradas\n(em relação a N = 1)")
    estilo.virgula(ax, y=False)
    _pct(ax)
    ax.legend(loc="upper left")
    return estilo.salvar(fig, "e2_sensibilidade_N", dir_saida)


def _fig_confusao(comparacao, nome, rotulo_coluna, dir_dados, dir_saida):
    c = ler_csv("e2", "confusao", dir_dados)
    c = c[(c["comparacao"] == comparacao) & (c["modo"] == MODO)]
    M = c.pivot(index="rotulo_linha", columns="rotulo_coluna", values="n").loc[list(ROT), list(ROT)].to_numpy()
    fig, ax = plt.subplots(figsize=(estilo.LARGURA * 0.8, 4.4))
    norm = PowerNorm(gamma=0.4, vmin=0, vmax=M.max())
    im = ax.imshow(M, cmap=estilo.CMAP_SEQ, norm=norm)
    for i in range(5):
        for j in range(5):
            cor = estilo.cor_texto(estilo.CMAP_SEQ(norm(M[i, j])))
            ax.text(j, i, f"{M[i, j]:,}".replace(",", "."), ha="center", va="center",
                    fontsize=estilo.FONTE - 1, color=cor, fontweight="bold" if i == j else "normal")
    rot = [ROTULOS_CURTOS[r].replace(" ", "\n") for r in ROT]
    ax.set_xticks(range(5))
    ax.set_xticklabels([ROTULOS_CURTOS[r] for r in ROT], fontsize=estilo.FONTE - 2, rotation=35,
                       ha="right", rotation_mode="anchor")
    ax.set_yticks(range(5))
    ax.set_yticklabels(rot, fontsize=estilo.FONTE - 2)
    ax.set_xlabel(rotulo_coluna)
    ax.set_ylabel(modelo_v4(config.N_REFERENCIA).rotulo)
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    cb = fig.colorbar(im, ax=ax, pad=0.02, shrink=0.85)
    cb.set_label("Rodadas")
    cb.outline.set_visible(False)
    cb.ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _p: f"{int(v):,}".replace(",", ".")))
    return estilo.salvar(fig, nome, dir_saida)


def fig_e2_confusao(dir_dados=None, dir_saida=None):
    fixo = [m for m in modelos_fixos() if m.id == "fixo_02_08"][0]
    return [
        _fig_confusao("v4_vs_fixo04", "e2_matriz_confusao_v4_vs_fixo04", fixo.rotulo, dir_dados, dir_saida),
        _fig_confusao("v4_vs_N1", "e2_matriz_confusao_v4_vs_N1", modelo_v4(1.0).rotulo, dir_dados, dir_saida),
    ]


def gerar(dir_dados=None, dir_saida=None):
    estilo.aplicar()
    return ([fig_e1_ic_por_N(dir_dados, dir_saida), fig_e2_conclusoes(dir_dados, dir_saida)]
            + fig_e2_faixas(dir_dados, dir_saida) + [fig_e2_sensibilidade(dir_dados, dir_saida)]
            + fig_e2_confusao(dir_dados, dir_saida))


if __name__ == "__main__":
    for a in gerar():
        print(a)
