# Verificação: convenção das fronteiras, corte em [0, 1] e monotonicidade do SIFLC

Parâmetro do IC: `Rs` (razão de especialidade), referência `config.RS_REFERENCIA = 1,5`;
não foi alterado.

## 1. Mudanças feitas

| Arquivo | Função / trecho | Mudança |
|---|---|---|
| `src/ic_data_models/modelo/limiares.py` | `concluir()` (modo não legado) | Convenção do Enhanced ProBlock: −2 se CDF ≤ limDownEx; −1 se limDownEx < CDF ≤ limDown; 0 se limDown < CDF < limUp; 1 se limUp ≤ CDF < limUpEx; 2 se CDF ≥ limUpEx. Caso especial: limDown = limUp (limiarScore = 1) e CDF = 0,5 → 0. O modo legado não mudou. |
| `src/ic_data_models/modelo/limiares.py` | `concluir_enhanced()` | −2 se CDF ≤ ls/2; 2 se CDF ≥ 1 − ls/2; 0 caso contrário. Mesmo caso especial (ls = 1 e CDF = 0,5 → 0), para manter a convenção. |
| `src/ic_data_models/modelo/limiares.py` | docstring do módulo | Descreve a nova convenção. |
| `src/ic_data_models/config.py` | comentário de `MODO_LEGADO_LIMIARES` | Descreve a nova convenção. |
| `src/ic_data_models/figuras/fig_pertinencia.py` | `fig_funcao_conclusao()` | Marcadores: faixa inconclusiva aberta nas duas pontas; −1 e +1 fechados na ponta voltada para o centro (limDown e limUp); −2 e +2 fechados em limDownEx e limUpEx. **A figura não foi regerada.** |
| `src/ic_data_models/modelo/siflc.py` | `limiarScore()` | `np.clip(..., 0, 1)` depois da normalização mín-máx. |
| `src/ic_data_models/modelo/sifc.py` | `coScoreAv()` | `np.clip(..., 0, 1)` depois da normalização mín-máx. |
| `tests/test_fronteiras.py` | novo | Testes das fronteiras (seção 2). |
| `tests/test_modelo.py` | `test_fronteiras_especificacao` | Valores esperados atualizados para a nova convenção (o teste antigo verificava a convenção anterior). |
| `scripts/verificar_monotonicidade.py` | novo | Calcula os números da seção 3 e grava em `resultados/dados/verificacao_monotonicidade/`. |
| `README.md`, `docs/divergencias.md` | descrição das fronteiras | Atualizadas. |

## 2. Testes

`tests/test_fronteiras.py` tem 60 testes:

- 49 casos parametrizados com limiarScore ∈ {0; 0,4; 0,6; 0,8; 1}, com o CDF exatamente em
  cada limiar e a ±1e-12 dele (pontos fora de [0, 1] não entram). Nos casos degenerados, os
  limiares coincidem:
  - ls = 0: limDownEx = limDown = 0 e limUp = limUpEx = 1;
  - ls = 1: limDown = limUp = 0,5.
- O mesmo conjunto chamado de forma vetorizada.
- Casos especiais: CDF = 0,5 com ls = 1 → 0; CDF = 0 e CDF = 1 com ls = 0 → −2 e 2.
- Fronteiras fixadas à mão com ls = 0,4.
- `concluir_enhanced` com os mesmos valores de ls.
- Uma verificação de que o modo legado não mudou.

Padrão esperado (0 < ls < 1), com rótulos em (t − 1e-12, t, t + 1e-12):

| Limiar t | Rótulos |
|---|---|
| limDownEx | −2, −2, −1 |
| limDown | −1, −1, 0 |
| limUp | 0, 1, 1 |
| limUpEx | 1, 2, 2 |

Com ls = 1 (0,25 / 0,5 / 0,75), o ponto 0,5 dá −1, **0**, 1.

**Resultado:** suíte completa com **126 testes passando** (66 anteriores + 60 novos).

## 3. Monotonicidade do SIFLC (S2)

Grade 201 × 201 do limiarScore normalizado (eixo 0 = IC, eixo 1 = coScoreMedio),
d = `np.diff(Z, axis)`, d.size = 40.200 em cada direção.

| N_PONTOS_UNIVERSO | Direção | d < 0 | d < −1e-9 | d < −1e-6 | Maior queda | Onde |
|---|---|---|---|---|---|---|
| 101 | coScoreMedio (axis = 1) | 11.416 (28,40%) | 10.600 (26,37%) | 10.598 (26,36%) | −0,00509 | IC = 0,155; c de 0,625 → 0,63 |
| 101 | IC (axis = 0) | 0 (0%) | 0 (0%) | 0 (0%) | — (nenhuma queda) | — |
| 1001 | coScoreMedio (axis = 1) | 11.327 (28,18%) | 10.588 (26,34%) | 10.586 (26,33%) | −0,00513 | IC = 0,155; c de 0,625 → 0,63 |
| 1001 | IC (axis = 0) | 0 (0%) | 0 (0%) | 0 (0%) | — (nenhuma queda) | — |

- **Na direção do IC**, o limiarScore é monotônico crescente.
- **Na direção do coScoreMedio**, cerca de 26% dos passos são quedas reais (acima de 1e-6). A
  maior queda é de cerca de 0,005 em limiarScore normalizado.
- **Resolução do universo:** com 1.001 pontos o resultado praticamente não muda, então as quedas
  vêm da base de regras e das funções de pertinência, e não da discretização.
- **Diferença entre tol = 0 e tol = 1e-9:** os cerca de 800 passos a mais com tol = 0 são ruído
  numérico em regiões planas.

Fonte: `resultados/dados/verificacao_monotonicidade/monotonicidade_s2.csv`.

### Efeito prático na E2

O limiarScore monotônico é o envelope superior na direção do coScoreMedio:

ls_mono(IC, c) = max ls(IC, c') para c' ≤ c

Ele foi calculado numa grade IC × c de 1.001 × 1.001 pontos (`np.maximum.accumulate` no
eixo do coScoreMedio). Para as 10.000 rodadas da E2 (mesma semente, Rs = 1,5):

ls_mono = ls_exato + interpolação bilinear de D, com D = envelope − ls ≥ 0

Onde a superfície é monotônica, D = 0 e ls_mono é exatamente o original. O ls e os rótulos
originais recalculados conferem com os gravados na E2.

- **Pontos da grade com envelope maior que o original:** 475.511 de 1.002.001 (47%). Diferença
  máxima de 0,0665.
- **Rodadas com ls alterado:** 2.642 de 10.000 (aumento máximo de 0,0651).
- **Rodadas com rótulo diferente:** 31 (0,31%). Destas, 14 mudam de conclusividade.
- **Taxa de conclusão:** 38,84% com o original e 38,98% com o monotônico (+0,14 p.p.).

Matriz de rótulos (linhas = original; colunas = monotônico):

| original \ monotônico | −2 | −1 | 0 | 1 | 2 |
|---|---|---|---|---|---|
| −2 | 1.254 | 0 | 0 | 0 | 0 |
| −1 | 7 | 670 | 0 | 0 | 0 |
| 0 | 0 | 8 | 6.102 | 6 | 0 |
| 1 | 0 | 0 | 0 | 679 | 10 |
| 2 | 0 | 0 | 0 | 0 | 1.264 |

Como o envelope só aumenta o limiarScore, as faixas inconclusivas só encolhem. Todas as
mudanças vão na direção de mais conclusão: 0 → ±1 e ±1 → ±2.

Fonte: `resultados/dados/verificacao_monotonicidade/` (`matriz_original_x_monotonico.csv`, `resumo.json`).

## 4. Verificação: S1, S2, E1, E2, E3 (e fluxo completo)

As simulações foram rodadas de novo depois das tarefas 1 e 2 (sem gerar figuras), e as tabelas
foram regeradas. Comparei byte a byte com uma cópia de `resultados/dados` e `resultados/tabelas`
feita antes das mudanças:

- **S1, S2, E1, E2, E3:** todos os arquivos de dados e todas as tabelas (CSV e .tex) idênticos.
  **Nenhuma diferença.**
- **Fluxo completo com votação dinâmica:** usa `concluir()`, então também foi rodado de novo
  (10 repetições × 5 modelos × 10.000 notícias). Todos os arquivos idênticos. **Nenhuma diferença.**

Nenhum CDF das simulações cai exatamente sobre um limiar, então a mudança de convenção não
altera resultado algum.

O corte em [0, 1] também não muda nada. Nas grades 201 × 201 do SIFLC e do SIFC, o valor
normalizado já fica exatamente em [0; 1], com 0 pontos fora antes do corte, porque os pontos
de referência da normalização são o mínimo e o máximo globais.

**Figuras:** não foram regeradas. Só `funcao_conclusao` depende da mudança (marcadores); o PNG
e o PDF em `resultados/figuras/` ainda mostram a convenção antiga até a próxima
`rodar_tudo.py --somente-figuras`.
