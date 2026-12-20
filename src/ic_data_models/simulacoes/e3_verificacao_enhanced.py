"""
E3 — Verificação das simulações do Enhanced ProBlock (Apêndice A da dissertação).

Compara, para as iterações nº 1, 6 e 9 do Apêndice A, o CDF publicado (gerado com
a implementação antiga do ``getCDF``, com 4σ² no denominador do expoente) com:

- o CDF da implementação antiga (``getCDF(..., legado=True)``), que deve coincidir
  com o publicado (arredondado a 4 casas);
- o CDF corrigido (``getCDF(..., legado=False)``, Eq. 2-8 da dissertação, 2σ²).

Para o CDF publicado e para o corrigido registra a conclusão nos 4 limiares fixos
do Enhanced (``config.LIMIARES_ENHANCED``), com 3 rótulos (limDownEx = limDown e
limUpEx = limUp): Inverídico (CDF <= ls/2), Inconclusivo, Verídico (CDF >= 1 - ls/2),
e o limiar mais restritivo alcançado (verificação em cascata, do Limiar 3 ao
Limiar 0, como na votação dinâmica do Enhanced).

Determinística (não usa números aleatórios).

Uso: ``python -m ic_data_models.simulacoes.e3_verificacao_enhanced``
"""
import pandas as pd

from ic_data_models import config
from ic_data_models.modelo import limiares
from ic_data_models.modelo.cdf import getCDF
from ic_data_models.simulacoes._io import dir_simulacao, salvar_csv, salvar_metadados

NOME = "e3"
# Numeração das iterações do Apêndice A da dissertação do Enhanced ProBlock
ITERACOES = {
    1: [-96, -44, -66, -42, -10],
    6: [26, -28, -52, -11, 0],
    9: [-26, 68, 24, 32, -40],
}
# CDFs publicados no Apêndice A (gerados com a implementação antiga, 4σ²)
CDF_PUBLICADO = {1: 0.0021, 6: 0.2156, 9: 0.6836}
VERSOES = ("publicado", "corrigido")


def _col(nome):
    return nome.replace(" ", "_")


def concluir_limiares(cdf):
    """Conclusões nos 4 limiares do Enhanced e o limiar mais restritivo alcançado."""
    conclusoes = {nome: limiares.concluir_enhanced(cdf, ls) for nome, ls in config.LIMIARES_ENHANCED.items()}
    mais_restritivo = "Fora de todos os limiares"
    for nome, _ in sorted(config.LIMIARES_ENHANCED.items(), key=lambda kv: kv[1]):   # Limiar 3 → 0
        if conclusoes[nome] != 0:
            mais_restritivo = nome
            break
    return conclusoes, mais_restritivo


def executar(dir_base=None):
    saida = dir_simulacao(NOME, dir_base)
    linhas = []
    for it, wv in ITERACOES.items():
        cdf_antigo = float(getCDF(wv, legado=True))
        cdf_corrigido = float(getCDF(wv, legado=False))
        cdfs = {"publicado": CDF_PUBLICADO[it], "corrigido": cdf_corrigido}
        lin = {"iteracao": it, "weightedVotes": " ".join(str(v) for v in wv),
               "cdf_publicado": CDF_PUBLICADO[it], "cdf_antigo": cdf_antigo,
               "cdf_antigo_confere_publicado": bool(round(cdf_antigo, 4) == CDF_PUBLICADO[it]),
               "cdf_corrigido": cdf_corrigido, "diferenca": cdf_corrigido - CDF_PUBLICADO[it]}
        mudou = False
        for versao in VERSOES:
            conclusoes, mais_restritivo = concluir_limiares(cdfs[versao])
            for nome, c in conclusoes.items():
                lin[f"conclusao_{versao}_{_col(nome)}"] = c
                lin[f"rotulo_{versao}_{_col(nome)}"] = limiares.ROTULOS_ENHANCED[c]
            lin[f"limiar_mais_restritivo_{versao}"] = mais_restritivo
        for nome in config.LIMIARES_ENHANCED:
            mudou |= lin[f"conclusao_publicado_{_col(nome)}"] != lin[f"conclusao_corrigido_{_col(nome)}"]
        lin["conclusao_mudou"] = bool(mudou)
        linhas.append(lin)
    r = pd.DataFrame(linhas)
    salvar_csv(r, saida, "resultados")
    salvar_metadados(saida, NOME, {"iteracoes": ITERACOES, "cdf_publicado": CDF_PUBLICADO,
                                   "limiares": config.LIMIARES_ENHANCED,
                                   "cdf_antigo": "getCDF com 4σ² no denominador (config.CDF_LEGADO = True)",
                                   "cdf_corrigido": "getCDF com 2σ² (Eq. 2-8 da dissertação)",
                                   "regra": "-2 se CDF <= ls/2; 0 se ls/2 < CDF < 1 - ls/2; 2 se CDF >= 1 - ls/2"},
                     resumo={"cdf_antigo_confere_publicado": f"{int(r['cdf_antigo_confere_publicado'].sum())}/{len(r)}",
                             "iteracoes_com_conclusao_diferente": int(r["conclusao_mudou"].sum())},
                     seed="não usa números aleatórios")
    return saida


if __name__ == "__main__":
    print(f"E3 salvo em {executar()}")
