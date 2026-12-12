"""
Figuras do fluxo completo com limiares dinâmicos (votação dinâmica):
fluxo_n_checadores, fluxo_evolucao_checadores.

Mesmas cores e marcadores das figuras do E2 por faixa: modelo dinâmico em azul (linha
cheia) e Limiares 0–3 do Enhanced em linhas tracejadas.
"""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FuncFormatter

from ic_data_models import config
from ic_data_models.figuras import estilo
from ic_data_models.simulacoes._io import ler_csv
from ic_data_models.simulacoes.fluxo_completo_ld import NOME, modelos_fluxo, rotulo_modelo

# Cor e marcador por modelo fixo (as mesmas de fig_e: Limiar 3, 2, 1, 0 → CATEGORICA 1, 2, 4, 5)
_FIXOS = {"fixo_01_09": (1, "s"), "fixo_02_08": (2, "^"), "fixo_03_07": (4, "v"), "fixo_04_06": (5, "D")}


def _series():
    """(modelo, rótulo, cor, largura, marcador, tracejado, zorder), na ordem da legenda: dinâmico, Limiar 3…0."""
    ms = modelos_fluxo()
    din = [(ms[0], rotulo_modelo(ms[0]), estilo.CATEGORICA[0], 2.6, "o", "-", 3)]
    fixos = sorted(ms[1:], key=lambda m: m.ls)
    return din + [(m, rotulo_modelo(m), estilo.CATEGORICA[_FIXOS[m.id][0]], 1.6, _FIXOS[m.id][1], "--", 2)
                  for m in fixos]


def _legenda(fig, ax, rect_inferior):
    fig.legend(*ax.get_legend_handles_labels(), loc="lower center", ncol=1, frameon=False,
               fontsize=estilo.FONTE - 1)
    fig.tight_layout(rect=(0, rect_inferior, 1, 1))


def fig_n_checadores(dir_dados=None, dir_saida=None, k_max=60):
    """Porcentagem de notícias ainda inconclusivas depois de k checadores (todas as repetições)."""
    d = ler_csv(NOME, "distribuicao_n_checadores", dir_dados)
    k0 = config.FC_VOTOS_PRIMEIRA_VERIFICACAO          # 1ª verificação do consenso (N − 1 votos)
    fig, ax = plt.subplots(figsize=(estilo.LARGURA, 4.6))
    for m, rot, cor, lw, mk, ls, z in _series():
        dm = d[d["modelo"] == m.id].groupby("n_checadores")["n_noticias"].sum()
        k = np.arange(k0, max(k_max, int(dm.index.max())) + 1)
        n = dm.reindex(k, fill_value=0).to_numpy()
        ainda = 100 * (1 - np.cumsum(n) / n.sum())        # P(K > k)
        marc = (np.arange(len(k)) % 5 == 0) & (k <= k_max)
        ax.plot(k, ainda, ls, color=cor, lw=lw, label=rot, zorder=z)
        ax.plot(k[marc], ainda[marc], linestyle="none", marker=mk, color=cor, ms=5.5, zorder=z, clip_on=False)
    # legenda com linha + marcador
    hs = [plt.Line2D([], [], color=c, lw=lw, ls=ls, marker=mk, ms=5.5) for _m, _r, c, lw, mk, ls, _z in _series()]
    ax.set_xlim(k0, k_max)
    ax.set_ylim(0, 100)
    ax.set_xlabel("Checadores consultados na notícia")
    ax.set_ylabel("Notícias ainda inconclusivas")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _p: estilo.num(round(v, 6)) + "%"))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _p: estilo.num(round(v, 6))))
    fig.legend(hs, [s[1] for s in _series()], loc="lower center", ncol=1, frameon=False, fontsize=estilo.FONTE - 1)
    fig.tight_layout(rect=(0, 0.27, 1, 1))
    return estilo.salvar(fig, "fluxo_n_checadores", dir_saida)


def fig_evolucao(dir_dados=None, dir_saida=None):
    """Média do accScore e do coScore da população ao longo das notícias (repetição detalhada)."""
    e = ler_csv(NOME, "evolucao_checadores", dir_dados)
    fig, axs = plt.subplots(1, 2, figsize=(estilo.LARGURA, 4.4))
    paineis = (("accScore", "(a) accScore médio", config.FC_ACCSCORE_ESCALA * config.FC_ACCSCORE_INICIAL),
               ("coScore", "(b) coScore médio", config.COSCORE_INICIAL))
    for ax, (col, titulo, inicial) in zip(axs, paineis):
        ax.axhline(inicial, color=estilo.TINTA_2, lw=0.8, ls=":", zorder=1)   # valor inicial
        for m, rot, cor, lw, mk, ls, z in _series():
            g = e[e["modelo"] == m.id].groupby("noticias_avaliadas")[col].mean()
            ax.plot(g.index / 1000, g.to_numpy(), ls, color=cor, lw=lw, label=rot, zorder=z)
        ax.set_title(titulo, loc="left", fontsize=estilo.FONTE - 1, color=estilo.TINTA, pad=4)
        ax.set_xlabel("Notícias avaliadas (mil)")
        ax.set_xlim(0, e["noticias_avaliadas"].max() / 1000)
        estilo.virgula(ax)
    _legenda(fig, axs[0], 0.27)
    return estilo.salvar(fig, "fluxo_evolucao_checadores", dir_saida)


def gerar(dir_dados=None, dir_saida=None):
    estilo.aplicar()
    return [fig_n_checadores(dir_dados, dir_saida), fig_evolucao(dir_dados, dir_saida)]


if __name__ == "__main__":
    for a in gerar():
        print(a)
