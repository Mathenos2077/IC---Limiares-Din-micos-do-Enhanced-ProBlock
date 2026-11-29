"""
Parâmetros globais do modelo e das simulações.

Toda opção que altera resultados fica aqui. Os módulos de `modelo/` leem estes
valores **no momento da chamada** (não na importação), de modo que testes e
scripts podem alterá-los (ex.: ``config.MODO_LEGADO_LIMIARES = True``) ou
passá-los explicitamente como argumento das funções.
"""
from pathlib import Path

import numpy as np

# ==============================================================================
# Caminhos
# ==============================================================================
RAIZ = Path(__file__).resolve().parents[2]
DIR_RESULTADOS = RAIZ / "resultados"
DIR_DADOS = DIR_RESULTADOS / "dados"
DIR_FIGURAS = DIR_RESULTADOS / "figuras"
DIR_TABELAS = DIR_RESULTADOS / "tabelas"
DIR_ENTRADAS = Path(__file__).resolve().parent / "simulacoes" / "dados_entrada"
# Banco antigo (somente leitura), fonte dos cenários do E1
DB_ANTIGO = RAIZ / "deprecated" / "resultados_antigos" / "simulacoes.duckdb"

# ==============================================================================
# Sistemas fuzzy
# ==============================================================================
# Número de pontos dos universos discretizados em [0, 1].
N_PONTOS_UNIVERSO = 101

# Método de defuzzificação pelo centroide:
#   "skfuzzy"  -> (PADRÃO) reproduz exatamente o scikit-fuzzy 0.5.0: pertinência
#                 das entradas por interpolação linear das curvas amostradas,
#                 universo de saída reamostrado nos pontos onde cada conjunto
#                 cruza o seu nível de corte, e centroide por integração com
#                 trapézios (interpolação linear entre pontos).
#   "discreto" -> soma discreta  z* = Σ z·μ(z) / Σ μ(z)  nos N_PONTOS_UNIVERSO
#                 pontos, com pertinência exata das gaussianas nas entradas.
METODO_CENTROIDE = "skfuzzy"

# Normaliza a saída do SIFC (coScoreAv) para [0, 1]:
#   coScoreAv_norm = (z* - z*(0, 1)) / (z*(1, 1) - z*(0, 1)),
# com (accuracyLevel, confidenceScore). Comportamento do código antigo.
NORMALIZAR_COSCOREAV = True

# Normaliza a saída do SIFLC (limiarScore) para [0, 1]:
#   limiarScore_norm = (z* - z*(0, 0)) / (z*(1, 1) - z*(0, 0)),
# com (IC, coScoreMedio).
NORMALIZAR_LIMIARSCORE = True

# ==============================================================================
# Limiares e conclusão
# ==============================================================================
# False (PADRÃO): fronteiras da especificação, sem arredondamento:
#   -2: CDF < ls/4 | -1: ls/4 <= CDF < ls/2 | 0: ls/2 <= CDF <= 1-ls/2
#    1: 1-ls/2 < CDF <= 1-ls/4 | 2: CDF > 1-ls/4
# True: reproduz o código antigo: CDF e limiarScore arredondados a 4 casas,
#   limiares arredondados a 2 casas (limDownEx = round(limDown/2, 2),
#   limUpEx = round((1 + limUp)/2, 2)) e fronteiras com "<=":
#   -2: CDF <= limDownEx | -1: <= limDown | 0: <= limUp | 1: <= limUpEx | 2: resto
MODO_LEGADO_LIMIARES = False

# Modelos de limiar fixo (limiarScore constante). Chave = nome antigo.
LIMIARES_FIXOS = {
    "fixo_04_06": 0.8,      # Limiar 0 do Enhanced ProBlock
    "fixo_03_07": 0.6,      # Limiar 1
    "fixo_0225_0775": 0.45,
    "fixo_02_08": 0.4,      # Limiar 2
    "fixo_01_09": 0.2,      # Limiar 3
}
# Os 4 limiares fixos do Enhanced ProBlock (E3)
LIMIARES_ENHANCED = {"Limiar 0": 0.8, "Limiar 1": 0.6, "Limiar 2": 0.4, "Limiar 3": 0.2}

# ==============================================================================
# IC V4
# ==============================================================================
# N = nº de checadores de especialidade mínima (S = 1) que anulam um de
# especialidade máxima (S = 5). N = 1 recupera o IC de contagem de votos.
VALORES_N = (1.0, 1.25, 1.5, 2.0, 2.5, 3.0)
N_REFERENCIA = 1.5          # = antigo v4_IC_080_120

# ==============================================================================
# Coerência (MME)
# ==============================================================================
COSCORE_INICIAL = 0.5
VALORES_H = (5, 10, 20, 50)   # meias-vidas testadas no S1
H_REFERENCIA = 10

# ==============================================================================
# Seeds
# ==============================================================================
# Cada simulação tem uma chave fixa; o gerador é
#   np.random.default_rng(np.random.SeedSequence(SEED_BASE, spawn_key=(chave, *sub)))
# Mudar uma simulação (ou acrescentar outra) não altera as demais.
SEED_BASE = 20261129
CHAVES_SEED = {
    "s1": 1,   # S1 — coerência (SIFC + MME); sub-chave = índice do perfil
    "s2": 2,   # S2 — superfície do SIFLC (determinística; reservado)
    "e1": 3,   # E1 — cenários manuais (determinística; reservado)
    "e2": 4,   # E2 — simulação aleatória de rodadas
    "e3": 5,   # E3 — verificação do Enhanced (determinística; reservado)
}


def seed_sequence(simulacao, *sub_chave):
    """SeedSequence documentada de uma simulação (e, opcionalmente, de um sub-fluxo)."""
    return np.random.SeedSequence(SEED_BASE, spawn_key=(CHAVES_SEED[simulacao], *sub_chave))


def gerador(simulacao, *sub_chave):
    """Gerador numpy próprio de cada simulação. Única fonte de aleatoriedade do projeto."""
    return np.random.default_rng(seed_sequence(simulacao, *sub_chave))


def descrever_seed(simulacao, *sub_chave):
    """Metadados da seed para gravar junto com os resultados."""
    return {"SEED_BASE": SEED_BASE, "spawn_key": [CHAVES_SEED[simulacao], *sub_chave]}


# ==============================================================================
# S1 — perfis de checadores
# ==============================================================================
# accuracyLevel = 1 - |newsVote - newsVoteFinal| / 4 só assume os valores abaixo
# (diferença de 4, 3, 2, 1 e 0 rótulos); confidenceScore discreto mapeado em {0; 0,5; 1}
# (Não Confiante, Confiante, Altamente Confiante). Em cada avaliação os dois são
# sorteados de forma independente com as probabilidades do perfil.
S1_VALORES_ACCURACY = (0.0, 0.25, 0.5, 0.75, 1.0)
S1_VALORES_CONFIDENCE = (0.0, 0.5, 1.0)

S1_PERFIS_BASE = {
    # Preciso e confiante: acerta muito (70% acerto completo, 20% acerto razoável), confiança alta.
    "preciso_confiante": {
        "accuracyLevel": (0.02, 0.03, 0.05, 0.20, 0.70),
        "confidenceScore": (0.05, 0.25, 0.70),
    },
    # Impreciso e confiante: erra muito (40% erro gravíssimo, 30% erro grave), confiança alta.
    "impreciso_confiante": {
        "accuracyLevel": (0.40, 0.30, 0.15, 0.10, 0.05),
        "confidenceScore": (0.05, 0.25, 0.70),
    },
    # Preciso e inseguro: acerta como o preciso e confiante, mas com confiança baixa.
    "preciso_inseguro": {
        "accuracyLevel": (0.02, 0.03, 0.05, 0.20, 0.70),
        "confidenceScore": (0.70, 0.25, 0.05),
    },
    # accuracyLevel e confiança uniformes.
    "aleatorio": {
        "accuracyLevel": (0.2, 0.2, 0.2, 0.2, 0.2),
        "confidenceScore": (1 / 3, 1 / 3, 1 / 3),
    },
}
# Perfis com mudança: (perfil antes, perfil depois, avaliação da mudança).
S1_PERFIS_MUDANCA = {
    "piora": ("preciso_confiante", "impreciso_confiante", 100),
    "melhora": ("impreciso_confiante", "preciso_confiante", 100),
}
S1_ORDEM_PERFIS = ("preciso_confiante", "impreciso_confiante", "preciso_inseguro", "aleatorio", "piora", "melhora")
# Nomes de exibição (figuras e tabelas)
S1_NOMES_PERFIS = {
    "preciso_confiante": "Preciso e confiante",
    "impreciso_confiante": "Impreciso e confiante",
    "preciso_inseguro": "Preciso e inseguro",
    "aleatorio": "Aleatório",
    "piora": "Piora",
    "melhora": "Melhora",
}
S1_N_AVALIACOES = 200
S1_N_REPETICOES = 500
S1_JANELA_ESTACIONARIA = 50   # últimas avaliações usadas para o valor estacionário

# ==============================================================================
# S2 — superfície do SIFLC
# ==============================================================================
S2_N_GRADE = 201
S2_CORTES = (0.0, 0.25, 0.5, 0.75, 1.0)

# ==============================================================================
# E2 — simulação aleatória
# ==============================================================================
E2_N_RODADAS = 10_000
E2_N_CHECADORES = 5
E2_FAIXAS_IC = (0.0, 0.25, 0.5, 0.75, 1.0)            # [0; 0,25], (0,25; 0,5], ...
E2_FAIXAS_COSCOREMEDIO = (0.0, 0.4, 0.5, 0.6, 1.0)    # [0; 0,4], (0,4; 0,5], ...
