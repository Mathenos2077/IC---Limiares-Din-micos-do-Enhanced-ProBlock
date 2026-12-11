# Arquivos depreciados

Esta pasta contém arquivos de versões anteriores do modelo. Eles não são mais
utilizados, mas foram mantidos (movidos com `git mv`, preservando o histórico)
para resgatar informações anteriores e para fins de documentação.

**Atenção:** os scripts aqui **não são executáveis** na estrutura atual — os
imports apontam para caminhos antigos (`ic_data_models.entradas...`,
`ic_data_models.saida...`, `simulacao_cdf/utils.py`). O modelo atual está em
`src/ic_data_models/modelo/`.

Nomenclatura antiga → atual: `assertLevel` → accuracyLevel; `coEscore` →
coScoreAv (saída do SIFC) ou coScore; atributo `coScoreMedio` do checador →
coScore (histórico do checador); `coScoreTotal` → coScoreMedio (grupo).

## IC — `ic/`

| Arquivo | O que era | Por que foi depreciado | Substituído por |
|---|---|---|---|
| `ic_calculo.py` | IC por contagem de votos (`getIC(quantidadeAval)`) | Caso particular do IC V4 com R<sub>s</sub> = 1 | `modelo/ic.py` (`calcular_ic(..., Rs=1)`) |
| `ic_calculo_testes.py` | Arquivo vazio | Sem conteúdo | — |
| `func_ic_3var.py`, `func_ic_5var.py` | Gráficos das funções de pertinência do IC (3 e 5 conjuntos) | O IC atual tem 3 conjuntos e os gráficos são gerados por `figuras/` | `figuras/fig_pertinencia.py` |
| `ic_func_pert.png` | Figura antiga das funções de pertinência do IC | Figura antiga | `resultados/figuras/fp_ic.*` |
| `__init__.py` | Pacote `entradas.IC` | Pacote removido | — |

## SIFC triangular — `sifc_triangular/`

| Arquivo | O que era | Por que foi depreciado | Substituído por |
|---|---|---|---|
| `calculo_coScore.py`, `calculo_coScore_3var.py` | SIFC com funções triangulares (5 e 3 conjuntos) | Funções de pertinência agora são gaussianas | `modelo/sifc.py` |
| `func_assertLevel.py`, `func_confidenceScore.py`, `func_coScore.py`, `func_coScore_3var.py` | Gráficos das triangulares | Idem | `figuras/fig_pertinencia.py` |
| `graphs/*.png` | Figuras das triangulares | Idem | — |

## SIFC gaussiano (scripts de gráfico) — `sifc_gauss_graficos/`

| Arquivo | O que era | Por que foi depreciado | Substituído por |
|---|---|---|---|
| `func_assertLevel_gauss.py`, `func_confidenceScore_gauss.py`, `func_coScore_gauss.py` | Gráficos das gaussianas do SIFC | Apenas plot; nomenclatura antiga (assertLevel) | `figuras/fig_pertinencia.py` |
| `graphs/*.png`, `graphs/teste_gauss.py` | Figuras e exemplo de curva gaussiana | Idem | `resultados/figuras/fp_*` |

O cálculo do SIFC gaussiano (`calculo_coScore_gauss.py`) **não** foi depreciado:
foi movido para `modelo/sifc.py` e reescrito.

## Coerência — `coerencia/`

| Arquivo | O que era | Por que foi depreciado | Substituído por |
|---|---|---|---|
| `coScoreTotal.py` | Média simples dos coScore dos checadores (usada em `simulacao_cdf/utils.py`) | Duplicata de `coScoreMedio.py`; nome antigo | `modelo/mme.py` (`coScoreMedio`) |
| `coScoreMedio.py` | Mesma média simples | Duplicata | `modelo/mme.py` (`coScoreMedio`) |
| `coScoreTotal_gauss.py` | Gráfico das funções de pertinência do coScoreMedio | Apenas plot | `figuras/fig_pertinencia.py` |
| `__init__.py`, `entradas__init__.py` | Pacotes `entradas.coScore` e `entradas` | Pacotes removidos | — |

## subjectScore como entrada — `subjectScore/`

| Arquivo | O que era | Por que foi depreciado | Substituído por |
|---|---|---|---|
| `getSubjectScoreTotal.py` | Média dos subjectScore (entrada do SIFLC de 3 entradas) | A especialidade agora entra no IC V4 | `modelo/ic.py` |
| `subjectScoreFuzzy.py`, `subjectScore_func_pert.png` | Funções de pertinência do subjectScoreTotal | Idem | — |
| `__init__.py` | Pacote | — | — |

## SIFLC de 3 entradas — `siflc_3entradas/`

| Arquivo | O que era | Por que foi depreciado | Substituído por |
|---|---|---|---|
| `limiarScore_podado.py` (podado_v1), `limiarScore_podado_v2.py` | SIFLC IC × coScoreTotal × subjectScoreTotal, regras podadas | subjectScore saiu do SIFLC | `modelo/siflc.py` (2 entradas) |
| `limiarScore_nao_podado.py` (v1), `limiarScore_nao_podado_v2.py` | Idem, base completa | Idem | `modelo/siflc.py` |
| `func_limiarScore.py` | Gráficos antigos do limiarScore (triangulares) | Antigo | `figuras/fig_pertinencia.py` |
| `limiarScore_fixo_02.py` | Esboço incompleto (não compila) de limiar fixo | Incompleto; fixos são constantes | `modelo/limiares.py` (`LIMIARES_FIXOS`) |
| `limiarScore_func_pert.png` | Figura antiga | Antiga | `resultados/figuras/fp_limiarScore.*` |
| `__init__.py` | Pacote `saida` | Pacote removido | — |

## SIFLC v3 — `siflc_v3/`

| Arquivo | O que era | Por que foi depreciado | Substituído por |
|---|---|---|---|
| `limiarScore_nao_podado_v3.py` | SIFLC de 2 entradas, 15 regras | Idêntico a `limiarScore_v4.py` (só muda o nome da função); com o IC de contagem equivale ao V4 com R<sub>s</sub> = 1 | `modelo/siflc.py` |

## Simulações — `simulacoes/`

| Arquivo | O que era | Por que foi depreciado | Substituído por |
|---|---|---|---|
| `simulacao_cdf/simulacao_extendida_database.py` | Simulação aleatória (`random`, sem seed) gravando em DuckDB | Sem seed; inclui modelos de 3 entradas | `simulacoes/e2_simulacao_aleatoria.py` |
| `simulacao_cdf/simulacao_extendida_database_addAvaliacao.py` | Inserção manual de cenários (#1001–#1010) no banco | Substituído pelos cenários em CSV | `simulacoes/e1_cenarios_ic.py` |
| `simulacao_cdf/simulacao_extendida_database_addModelo.py` | Reavalia o banco com um novo modelo | Idem | `simulacoes/e2_simulacao_aleatoria.py` |
| `simulacao_cdf/db_create.py`, `db_drop.py`, `db_insert.py`, `db_search.py` | Esquema, inserção e consultas (matrizes de confusão, histogramas) do DuckDB | Resultados agora em CSV + metadados JSON | `simulacoes/`, `figuras/`, `tabelas/` |
| `simulacao_cdf/simulacao_extendida.py` | Simulação aleatória sem banco | Substituída | `simulacoes/e2_simulacao_aleatoria.py` |
| `simulacao_cdf/simulacao_individual.py`, `simulacao_arrays.py`, `simulacao_individual_simplificada_old*.py` | Cenários individuais (assinaturas antigas do FactChecker) | Antigos / quebrados | `simulacoes/e1_cenarios_ic.py`, `e3_verificacao_enhanced.py` |
| `simulacao_cdf/simulacao_mudanca_confidence.py` | Efeito do confidenceScore no CDF | Análise antiga, fora do escopo atual | — |
| `simulacao_cdf/simulacao_iterativa.py` | Arquivo vazio | Sem conteúdo | — |
| `simulacao_cdf/__init__.py` | Pacote | — | — |
| `analise_grafica/func_pertinencia_graficos.py`, `SIFC_graficos.py`, `limiarScore_v3.py`, `utils.py` | Gráficos das funções de pertinência e superfície do SIFLC v3 (`SIFC_graficos.py` usava σ = 0,2012 para o confidenceScore) | Substituídos por scripts que leem `resultados/dados/` | `figuras/` |
| `simulacao_search.py` | Taxa de divergência a partir dos `.txt` de divergências | Resultados antigos | `tabelas/tab_e2.py` |

## Resultados antigos — `resultados_antigos/`

| Arquivo | O que era | Por que foi depreciado | Substituído por |
|---|---|---|---|
| `simulacoes.duckdb` | Banco com 1.010 avaliações (1–1000 aleatórias, 1001–1010 manuais) | Gerado sem seed, com limiares arredondados; ainda é a fonte dos cenários do E1 (extraídos para CSV) | `resultados/dados/e2/`, `simulacoes/dados_entrada/e1_cenarios.csv` |
| `relatorio_final.txt`, `avaliacoes.txt`, `avaliacoes_IC_v4.txt` | Relatórios de texto das simulações antigas | Idem | `resultados/tabelas/` |
| `divergencias_*.txt` | Divergências nao_podado_v3 × fixos / podado_v1 | Idem | `resultados/tabelas/e2_*` |
| `*.png` (raiz) | Figuras de funções de pertinência e resultados soltas na raiz | Idem | `resultados/figuras/` |
| `funcoes_pertinencia/*.png` | Antigo `pictures/funções de pertinência/deprecated/` | Figuras antigas | `resultados/figuras/fp_*` |

## Figuras — `figuras/`

| Arquivo | O que era | Por que foi depreciado | Substituído por |
|---|---|---|---|
| `fig_e2_faixas_barras.py` | `_fig_faixas`: barras agrupadas da taxa de conclusão por faixa de IC e de coScoreMedio (V4 R<sub>s</sub> = 1,5 + os 5 fixos), retirada de `figuras/fig_e.py` | Difícil de ler no relatório | `figuras/fig_e.py` (`_fig_faixas_linhas`: linhas, dinâmico × Limiares 0–3) |

## `new_deprecated/`

Pasta pré-existente com simulações ainda mais antigas (`simulacao*.py`). Mantida como estava.
