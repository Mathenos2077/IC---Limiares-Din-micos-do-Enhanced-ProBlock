"""Figuras do S1 (SIFC + MME): sifc_superficie, s1_trajetorias_perfis, s1_efeito_h."""
import matplotlib.pyplot as plt
import numpy as np

from ic_data_models import config
from ic_data_models.figuras import estilo
from ic_data_models.simulacoes._io import ler_csv

NOMES_PERFIS = config.S1_NOMES_PERFIS


def _titulo_painel(letra, perfil):
    """'(a) Preciso e confiante' → '(a) Preciso\\ne confiante' (evita sobreposição entre painéis)."""
    return f"({letra}) {NOMES_PERFIS[perfil]}".replace(" e ", "\ne ", 1)


def fig_sifc_superficie(dir_dados=None, dir_saida=None):
    mapa = ler_csv("s1", "mapa_sifc", dir_dados)
    pontos = ler_csv("s1", "pontos_sifc", dir_dados)
    col = "coScoreAv_normalizado" if config.NORMALIZAR_COSCOREAV else "coScoreAv_bruto"
    acc = np.sort(mapa["accuracyLevel"].unique())
    conf = np.sort(mapa["confidenceScore"].unique())
    Z = mapa.pivot(index="confidenceScore", columns="accuracyLevel", values=col).loc[conf, acc].to_numpy()
    fig, ax = plt.subplots(figsize=(estilo.LARGURA, 3.9))
    im = ax.imshow(Z, origin="lower", extent=(0, 1, 0, 1), aspect="auto", cmap=estilo.CMAP_SEQ,
                   vmin=np.nanmin(Z), vmax=np.nanmax(Z), interpolation="nearest")
    ax.grid(False)
    for r in pontos.itertuples():
        v = getattr(r, col)
        cor = estilo.cor_texto(estilo.CMAP_SEQ((v - np.nanmin(Z)) / (np.nanmax(Z) - np.nanmin(Z))))
        x = min(max(r.accuracyLevel, 0.06), 0.94)
        y = min(max(r.confidenceScore, 0.05), 0.95)
        ax.plot(r.accuracyLevel, r.confidenceScore, "o", ms=4, color=cor, clip_on=False, zorder=3)
        ax.text(x, y + (0.03 if r.confidenceScore < 1 else -0.03), estilo.num(v, 2), ha="center",
                va="bottom" if r.confidenceScore < 1 else "top", fontsize=estilo.FONTE - 2, color=cor)
    cb = fig.colorbar(im, ax=ax, pad=0.02)
    cb.set_label("coScoreAv" + (" (normalizado)" if config.NORMALIZAR_COSCOREAV else ""))
    cb.outline.set_visible(False)
    estilo.virgula_colorbar(cb)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1])
    ax.set_yticks([0, 0.5, 1])
    ax.set_xlabel("accuracyLevel")
    ax.set_ylabel("confidenceScore")
    estilo.virgula(ax)
    return estilo.salvar(fig, "sifc_superficie", dir_saida)


def _referencias(ax, perfil):
    ax.axhline(0.5, color=estilo.TINTA_2, linewidth=0.8, linestyle=":")
    if perfil in config.S1_PERFIS_MUDANCA:
        ax.axvline(config.S1_PERFIS_MUDANCA[perfil][2], color=estilo.TINTA_2, linewidth=0.8, linestyle="--")


def fig_trajetorias(dir_dados=None, dir_saida=None, h=None):
    h = h or config.H_REFERENCIA
    tr = ler_csv("s1", "trajetorias", dir_dados)
    tr = tr[tr["h"] == h]
    fig, axs = plt.subplots(2, 3, figsize=(estilo.LARGURA, 4.6), sharex=True, sharey=True)
    cor = estilo.CATEGORICA[0]
    for ax, (letra, perfil) in zip(axs.ravel(), zip("abcdef", config.S1_ORDEM_PERFIS)):
        d = tr[tr["perfil"] == perfil]
        ax.fill_between(d["avaliacao"], d["p5"], d["p95"], color=cor, alpha=0.22, linewidth=0, label="Faixa 5–95%")
        ax.plot(d["avaliacao"], d["media"], color=cor, linewidth=1.8, label="Média")
        _referencias(ax, perfil)
        ax.set_title(_titulo_painel(letra, perfil), loc="left", fontsize=estilo.FONTE - 1,
                     color=estilo.TINTA, pad=4)
        ax.set_ylim(0, 1)
        ax.set_xlim(0, d["avaliacao"].max())
        estilo.virgula(ax)
    for ax in axs[1]:
        ax.set_xlabel("Avaliações")
    for ax in axs[:, 0]:
        ax.set_ylabel("coScore")
    h_, l_ = axs[0, 0].get_legend_handles_labels()
    fig.legend(h_[::-1], l_[::-1], loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.04))
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    return estilo.salvar(fig, "s1_trajetorias_perfis", dir_saida)


def fig_efeito_h(dir_dados=None, dir_saida=None):
    tr = ler_csv("s1", "trajetorias", dir_dados)
    hs = sorted(tr["h"].unique())
    cores = estilo.ordinal(len(hs))
    fig, axs = plt.subplots(1, 2, figsize=(estilo.LARGURA, 3.0), sharey=True)
    for ax, (letra, perfil) in zip(axs, (("a", "piora"), ("b", "melhora"))):
        for h, c in zip(hs, cores):
            d = tr[(tr["perfil"] == perfil) & (tr["h"] == h)]
            ax.plot(d["avaliacao"], d["media"], color=c, linewidth=1.8, label=f"h = {h}")
        _referencias(ax, perfil)
        ax.set_title(_titulo_painel(letra, perfil), loc="left", fontsize=estilo.FONTE - 1,
                     color=estilo.TINTA, pad=4)
        ax.set_xlabel("Avaliações")
        ax.set_ylim(0, 1)
        ax.set_xlim(0, d["avaliacao"].max())
        estilo.virgula(ax)
    axs[0].set_ylabel("coScore médio")
    h_, l_ = axs[0].get_legend_handles_labels()
    fig.legend(h_, l_, loc="lower center", ncol=len(hs), bbox_to_anchor=(0.5, -0.06))
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    return estilo.salvar(fig, "s1_efeito_h", dir_saida)


def gerar(dir_dados=None, dir_saida=None):
    estilo.aplicar()
    return [fig_sifc_superficie(dir_dados, dir_saida), fig_trajetorias(dir_dados, dir_saida),
            fig_efeito_h(dir_dados, dir_saida)]


if __name__ == "__main__":
    for a in gerar():
        print(a)
