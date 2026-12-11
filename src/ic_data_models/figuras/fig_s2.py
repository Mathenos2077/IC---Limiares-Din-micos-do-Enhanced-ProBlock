"""
Figuras do S2 (SIFLC): siflc_superficie_normalizado, siflc_superficie_bruto,
siflc_curvas_ic, siflc_curvas_coScoreMedio, siflc_monotonicidade.
"""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import TwoSlopeNorm

from ic_data_models import config
from ic_data_models.figuras import estilo
from ic_data_models.simulacoes._io import ler_csv


def _grade(df, col):
    ic = np.sort(df["IC"].unique())
    co = np.sort(df["coScoreMedio"].unique())
    Z = df.pivot(index="coScoreMedio", columns="IC", values=col).loc[co, ic].to_numpy()  # linhas: coScoreMedio
    return ic, co, Z


def _superficie(df, col, rotulo, nome, dir_saida):
    ic, co, Z = _grade(df, col)
    fig, ax = plt.subplots(figsize=(estilo.LARGURA, 4.2))
    im = ax.imshow(Z, origin="lower", extent=(0, 1, 0, 1), aspect="auto", cmap=estilo.CMAP_SEQ, interpolation="nearest")
    niveis = np.round(np.arange(0.1, 1.0, 0.1), 2)
    cs = ax.contour(ic, co, Z, levels=niveis, colors=[estilo.TINTA], linewidths=0.6, alpha=0.7)
    ax.clabel(cs, fmt=lambda v: estilo.num(v, 1), fontsize=estilo.FONTE - 3, inline_spacing=2)
    ax.grid(False)
    cb = fig.colorbar(im, ax=ax, pad=0.02)
    cb.set_label(rotulo)
    cb.outline.set_visible(False)
    estilo.virgula_colorbar(cb)
    ax.set_xlabel("IC")
    ax.set_ylabel("coScoreMedio")
    estilo.virgula(ax)
    return estilo.salvar(fig, nome, dir_saida)


def fig_superficies(dir_dados=None, dir_saida=None):
    df = ler_csv("s2", "superficie", dir_dados)
    return [
        _superficie(df, "limiarScore_normalizado", "limiarScore (normalizado)", "siflc_superficie_normalizado", dir_saida),
        _superficie(df, "limiarScore_bruto", "limiarScore (bruto)", "siflc_superficie_bruto", dir_saida),
    ]


def fig_curvas(dir_dados=None, dir_saida=None):
    cv = ler_csv("s2", "curvas", dir_dados)
    col = "limiarScore_normalizado" if config.NORMALIZAR_LIMIARSCORE else "limiarScore_bruto"
    rot_y = "limiarScore" + (" (normalizado)" if config.NORMALIZAR_LIMIARSCORE else " (bruto)")
    saidas = []
    for tipo, var_fixa, var_x, nome in (("IC_fixo", "IC", "coScoreMedio", "siflc_curvas_ic"),
                                        ("coScoreMedio_fixo", "coScoreMedio", "IC", "siflc_curvas_coScoreMedio")):
        d = cv[cv["tipo"] == tipo]
        valores = sorted(d["valor_fixo"].unique())
        cores = estilo.ordinal(len(valores))
        fig, ax = plt.subplots(figsize=(estilo.LARGURA, 3.4))
        for v, c in zip(valores, cores):
            dv = d[d["valor_fixo"] == v]
            ax.plot(dv["x"], dv[col], color=c, linewidth=1.8, label=f"{var_fixa} = {estilo.num(v)}")
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.set_xlabel(var_x)
        ax.set_ylabel(rot_y)
        estilo.virgula(ax)
        ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5))
        saidas.append(estilo.salvar(fig, nome, dir_saida))
    return saidas


def fig_monotonicidade(dir_dados=None, dir_saida=None):
    df = ler_csv("s2", "superficie", dir_dados)
    mono = ler_csv("s2", "monotonicidade", dir_dados).set_index("direcao").loc["coScoreMedio"]
    col = "limiarScore_normalizado" if config.NORMALIZAR_LIMIARSCORE else "limiarScore_bruto"
    ic, co, Z = _grade(df, col)
    D = np.diff(Z, axis=0)                      # passo em coScoreMedio
    co_meio = (co[:-1] + co[1:]) / 2
    passo = co[1] - co[0]
    lim = np.abs(D).max()
    fig, ax = plt.subplots(figsize=(estilo.LARGURA, 4.2))
    im = ax.imshow(D, origin="lower", extent=(0, 1, co_meio[0] - passo / 2, co_meio[-1] + passo / 2), aspect="auto",
                   cmap=estilo.CMAP_DIV, norm=TwoSlopeNorm(vcenter=0.0, vmin=-lim, vmax=lim), interpolation="nearest")
    ax.plot(mono["IC_inicio"], (mono["coScoreMedio_inicio"] + mono["coScoreMedio_fim"]) / 2, marker="o", ms=7,
            mfc="none", mec=estilo.TINTA, mew=1.5, linestyle="none", label="Maior queda")
    ax.grid(False)
    cb = fig.colorbar(im, ax=ax, pad=0.02)
    cb.set_label(f"Δ limiarScore (passo de {estilo.num(passo)} em coScoreMedio)")
    cb.outline.set_visible(False)
    cb.ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _p: estilo.num(round(v, 6))))
    ax.set_xlabel("IC")
    ax.set_ylabel("coScoreMedio")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=1)
    estilo.virgula(ax)
    return estilo.salvar(fig, "siflc_monotonicidade", dir_saida)


def gerar(dir_dados=None, dir_saida=None):
    estilo.aplicar()
    return fig_superficies(dir_dados, dir_saida) + fig_curvas(dir_dados, dir_saida) + \
        [fig_monotonicidade(dir_dados, dir_saida)]


if __name__ == "__main__":
    for a in gerar():
        print(a)
