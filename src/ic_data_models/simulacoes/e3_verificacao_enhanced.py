"""
E3 — Verificação das simulações do Enhanced ProBlock.

Recalcula o CDF das simulações nº 1, 6 e 9 e a conclusão para os 4 limiares fixos
do Enhanced (``config.LIMIARES_ENHANCED``), com 3 rótulos (limDownEx = limDown e
limUpEx = limUp): Inverídico (CDF < ls/2), Inconclusivo, Verídico (CDF > 1 - ls/2).
Também registra o limiar mais restritivo alcançado (verificação em cascata, do
Limiar 3 ao Limiar 0, como na votação dinâmica do Enhanced).

Determinística (não usa números aleatórios).

Uso: ``python -m ic_data_models.simulacoes.e3_verificacao_enhanced``
"""
import pandas as pd

from ic_data_models import config
from ic_data_models.modelo import limiares
from ic_data_models.modelo.cdf import getCDF
from ic_data_models.simulacoes._io import dir_simulacao, salvar_csv, salvar_metadados

NOME = "e3"
# Numeração do relatório e da planilha do Enhanced ProBlock
SIMULACOES = {
    1: [-96, -44, -66, -42, -10],
    6: [26, -28, -52, -11, 0],
    9: [-26, 68, 24, 32, -40],
}
CDF_REFERENCIA = {1: 0.0021, 6: 0.2156, 9: 0.6836}


def executar(dir_base=None):
    saida = dir_simulacao(NOME, dir_base)
    linhas = []
    for sim, wv in SIMULACOES.items():
        cdf = float(getCDF(wv))
        lin = {"simulacao": sim, "weightedVotes": " ".join(str(v) for v in wv), "cdf": cdf,
               "cdf_referencia": CDF_REFERENCIA[sim]}
        mais_restritivo = "Fora de todos os limiares"
        for nome, ls in sorted(config.LIMIARES_ENHANCED.items(), key=lambda kv: kv[1]):   # Limiar 3 → 0
            c = limiares.concluir_enhanced(cdf, ls)
            if c != 0 and mais_restritivo == "Fora de todos os limiares":
                mais_restritivo = nome
        for nome, ls in config.LIMIARES_ENHANCED.items():
            c = limiares.concluir_enhanced(cdf, ls)
            lin[f"conclusao_{nome.replace(' ', '_')}"] = c
            lin[f"rotulo_{nome.replace(' ', '_')}"] = limiares.ROTULOS_ENHANCED[c]
        lin["limiar_mais_restritivo"] = mais_restritivo
        linhas.append(lin)
    salvar_csv(pd.DataFrame(linhas), saida, "resultados")
    salvar_metadados(saida, NOME, {"simulacoes": SIMULACOES, "limiares": config.LIMIARES_ENHANCED,
                                   "regra": "-2 se CDF < ls/2; 0 se ls/2 <= CDF <= 1 - ls/2; 2 se CDF > 1 - ls/2"},
                     seed="não usa números aleatórios")
    return saida


if __name__ == "__main__":
    print(f"E3 salvo em {executar()}")
