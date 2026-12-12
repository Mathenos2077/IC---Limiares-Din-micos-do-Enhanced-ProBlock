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

## 5. Fluxo completo: primeira verificação do consenso no 4º voto (N − 1)

**Regra nova.** Na simulação do fluxo completo (`simulacoes/fluxo_completo_ld.py`), a votação
de cada notícia aloca `FC_GRUPO_INICIAL` = 5 checadores, mas o consenso passa a ser verificado
pela primeira vez com `FC_VOTOS_PRIMEIRA_VERIFICACAO` = 4 votos (N − 1). Isso segue a
**Decisão 1 do Enhanced ProBlock** (dissertação do Pedro): dados N checadores alocados, se com
N − 1 votos a apuração chegar ao estado de consenso, a votação é finalizada.

- Se C(CDF, limiarScore) ≠ 0 com 4 votos, a notícia encerra e o 5º checador não vota: não
  entra no grupo e não tem frequência, accScore nem coScore atualizados.
- Caso contrário, verifica de novo após cada novo voto: o 5º e, depois, cada checador convocado
  enquanto o resultado for inconclusivo, até concluir ou esgotar os 100.
- Em cada verificação, freqScore normalizado, weightedVotes, CDF, IC, coScoreMedio e
  limiarScore são recalculados só com quem já votou, reaproveitando os votos anteriores. O
  coScore de cada checador fica constante durante a notícia e só é atualizado depois do
  encerramento (sem mudança).
- Não havia nem há condição de "maioria": o encerramento depende só de C ≠ 0.
- A regra vale igualmente para o modelo dinâmico e para os Limiares 0–3 (comparação justa).

Antes, a primeira verificação era no 5º voto. Testes novos em `tests/test_fluxo_completo.py`:
encerramento no 4º voto (o 5º não vota), encerramento no 5º e inconclusivo com 5 votos que
convoca um 6º checador.

**S1, S2, E1, E2, E3:** não usam essa regra. Depois da nova execução completa de
`rodar_tudo.py`, todos os arquivos de dados, tabelas e figuras dessas simulações estão
idênticos byte a byte aos da versão anterior (87 arquivos; `git diff` só acusa o fluxo
completo).

**Antes × depois (fluxo completo).** Média de 10 repetições de 10.000 notícias; mesmas
seeds e mesma população. "Concl. com 4" é a taxa de notícias que concluem já na primeira
verificação; "Concl. até 5" é a taxa que conclui sem convocar checador além dos 5 alocados.
Antes, as duas coincidiam na verificação do 5º voto.

| Modelo | Checadores por notícia (média) antes → depois | Mediana | P95 | Concl. com 4 | Concl. até 5 antes → depois | Taxa de conclusão final antes → depois |
|---|---|---|---|---|---|---|
| Dinâmico (R<sub>s</sub> = 1,5) | 8,88 → 7,66 (−1,22) | 6 → 5 | 22,1 → 20,2 | 44,2% | 43,7% → 56,4% | 99,99% → 99,99% |
| Limiar 0 (0,4–0,6) | 5,30 → 4,34 (−0,97) | 5 → 4 | 7,0 → 6,0 | 76,6% | 79,1% → 92,8% | 100% → 100% |
| Limiar 1 (0,3–0,7) | 6,29 → 5,37 (−0,91) | 5 → 4 | 11,0 → 10,0 | 54,7% | 57,9% → 70,1% | 100% → 100% |
| Limiar 2 (0,2–0,8) | 8,48 → 7,61 (−0,86) | 6 → 6 | 18,9 → 18,0 | 36,4% | 39,2% → 49,0% | 100% → 100% |
| Limiar 3 (0,1–0,9) | 13,97 → 13,30 (−0,67) | 10 → 9,7 | 36,2 → 35,5 | 18,0% | 21,0% → 26,7% | 99,97% → 99,98% |

Distribuição dos rótulos finais (% das notícias, todas as repetições), antes → depois:

| Modelo | −2 | −1 | 0 | 1 | 2 |
|---|---|---|---|---|---|
| Dinâmico (R<sub>s</sub> = 1,5) | 20,81 → 19,52 | 29,16 → 30,35 | 0,007 → 0,006 | 29,15 → 30,43 | 20,87 → 19,69 |
| Limiar 0 (0,4–0,6) | 19,61 → 18,22 | 30,45 → 31,69 | 0 → 0 | 30,34 → 31,85 | 19,60 → 18,25 |
| Limiar 1 (0,3–0,7) | 16,12 → 15,65 | 33,89 → 34,34 | 0 → 0 | 33,82 → 34,21 | 16,17 → 15,80 |
| Limiar 2 (0,2–0,8) | 13,20 → 12,00 | 36,76 → 37,92 | 0 → 0 | 36,79 → 37,84 | 13,25 → 12,24 |
| Limiar 3 (0,1–0,9) | 14,63 → 15,86 | 35,39 → 34,08 | 0,027 → 0,025 | 35,10 → 33,90 | 14,86 → 16,14 |

Médias finais da população (accScore; coScore), antes → depois: dinâmico 4,33 → 4,42;
0,663 → 0,671. Limiar 0: 4,52 → 4,69; 0,676 → 0,694. Limiar 1: 4,49 → 4,62;
0,683 → 0,694. Limiar 2: 4,37 → 4,44; 0,681 → 0,689. Limiar 3: 4,13 → 4,15; 0,657 → 0,660.

**Leitura.**

- Verificar no 4º voto reduz o custo em todos os modelos: de 0,7 a 1,2 checador a menos
  por notícia. A maior redução é no modelo dinâmico.
- A taxa de conclusão sem convocar ninguém além dos 5 alocados sobe
  de 5,7 (Limiar 3) a 13,7 (Limiar 0) pontos percentuais, porque há duas chances de concluir
  (4º e 5º votos) em vez de uma.
- A taxa de conclusão final continua praticamente 100%, e o esgotamento segue raro (só no
  dinâmico e no Limiar 3).
- Com menos votos, as conclusões tendem a ser menos extremas: a fração de rótulos ±2 cai em
  todos os modelos, exceto no Limiar 3. Há uma passagem correspondente para ±1.
- A ordem entre os modelos não muda. O modelo dinâmico continua com custo médio um pouco acima
  do Limiar 2 (7,66 × 7,61; antes, 8,88 × 8,48) e com cauda mais longa (P95 20,2 × 18,0).
