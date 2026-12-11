"""
Versão em barras agrupadas das figuras do E2 por faixa (e2_conclusao_por_faixa_ic e
e2_conclusao_por_faixa_coScoreMedio), retirada de src/ic_data_models/figuras/fig_e.py.

Substituída por _fig_faixas_linhas (linhas: modelo dinâmico × Limiares 0–3 do
Enhanced ProBlock). Mantida só para documentação; usava os nomes do módulo fig_e
(ler_csv, MODO, _pct, modelo_v4, modelos_fixos, config, estilo, np, plt).
"""
import matplotlib.pyplot as plt
import numpy as np

from ic_data_models import config
from ic_data_models.figuras import estilo
from ic_data_models.figuras.fig_e import MODO, _pct
from ic_data_models.modelo.modelos import modelo_v4, modelos_fixos
from ic_data_models.simulacoes._io import ler_csv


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
