# Divergências entre o código antigo e a especificação

Registro das diferenças encontradas na reorganização (branch `reorganizacao-simulacoes`).
"Código antigo" = estado da branch `develop` no commit `63de7ef`.

## 1. Modelo fuzzy

| # | Item | Código antigo | Especificação / decisão | Situação atual |
|---|---|---|---|---|
| 1.1 | Centroide do SIFLC | scikit-fuzzy: universo reamostrado nos pontos de corte e integração por trapézios → z\*(0,0) = 0,1137; z\*(1,1) = 0,8863; (0,75; 0,5) normalizado = 0,7188 | Valores de referência da especificação (0,107 / 0,893 / 0,716) vinham de uma reimplementação com soma discreta Σz·μ/Σμ em 101 pontos | Padrão `METODO_CENTROIDE = "skfuzzy"` (valores corrigidos para 0,1137 / 0,8863 / 0,7188); `"discreto"` disponível e testado |
| 1.2 | Pertinência das entradas | skfuzzy interpola linearmente a curva amostrada em 101 pontos (não usa a gaussiana exata fora da grade) | Gaussianas | Mantido no método `"skfuzzy"` (reprodução exata); o método `"discreto"` usa a gaussiana exata |
| 1.3 | Normalização do coScoreAv (SIFC) | `(z − z(0;1)) / (z(1;1) − z(0;1))`; saída bruta fica em [0,1195; 0,8805] | Não mencionada | `NORMALIZAR_COSCOREAV = True` (padrão, por decisão). Na grade 101×101 o normalizado fica exatamente em [0; 1] |
| 1.4 | Normalização do limiarScore | `isNormalizado=True` nas simulações | `NORMALIZAR_LIMIARSCORE = True` | Igual. z\*(0,0) e z\*(1,1) são o mínimo e o máximo globais da superfície (normalizado ∈ [0; 1] na grade 201×201) |
| 1.5 | Ordem dos argumentos do SIFLC | `getLimiarScore_v4(coScoreTotal, IC)` | Tabela IC × coScoreMedio | `siflc.limiarScore(IC, coScoreMedio)` |
| 1.6 | IC V4 | `getIC_v4(..., min=0.5, max=1.5, square=True)` (padrão R<sub>s</sub> = 3); opção `square=False` (média linear) | Só a forma quadrática; parâmetro R<sub>s</sub> | `ic.calcular_ic(votos, S, Rs=...)` ou `(a=..., b=...)`; `square=False` não foi mantido |
| 1.7 | Nomes `v4_IC_aaa_bbb` | (a, b) arredondados a 2 casas | (a, b) = (1 − P_s, 1 + P_s) | `080_120` = R<sub>s</sub> 1,5 e `050_150` = R<sub>s</sub> 3 são exatos; `066_133` (b/a ≈ 2,015) e `057_143` (b/a ≈ 2,509) são aproximações de R<sub>s</sub> = 2 e 2,5 e nem são simétricos em torno de 1 |
| 1.8 | σ no gráfico do confidenceScore | `SIFC_graficos.py` usava σ = 0,2012 e rótulo "Muito Confiante" | σ = 0,2123; "Altamente Confiante" | Só afetava a figura; corrigido em `fp_confidenceScore` |
| 1.9 | Nomenclatura | `assertLevel`, `coEscore`, atributo `coScoreMedio` do checador, `coScoreTotal` | accuracyLevel, coScoreAv, coScore, coScoreMedio | Atualizada em todo o código novo |
| 1.10 | CDF | `getCDF` em `simulacao_cdf/utils.py`, com 4σ² no denominador do expoente | Eq. 2-8 da dissertação do Enhanced ProBlock (já corrigida em artigo publicado pelo grupo): exp(−(x_i − μ)²/(2σ²)) | **Corrigido** em `modelo/cdf.py` (2σ²; só esse fator mudou). A versão antiga continua disponível com `config.CDF_LEGADO = True` (reproduz o Relatório 5.13, tag `relatorio-5.13`). Efeito nos resultados: `docs/correcao_cdf.md` (ver 4.2) |

## 2. Limiares e função de conclusão

| # | Item | Código antigo | Especificação | Situação atual |
|---|---|---|---|---|
| 2.1 | Fronteiras | `0 <= cdf <= limDownEx`, `limDownEx < cdf <= limDown`, `limDown < cdf <= limUp`, `limUp < cdf <= limUpEx`, `> limUpEx` | Especificação original: `< ls/4`, `< ls/2`, `<= 1 − ls/2`, `<= 1 − ls/4`, resto. Desde a verificação de fronteiras: convenção do Enhanced ProBlock, `<= ls/4`, `<= ls/2`, `< 1 − ls/2`, `< 1 − ls/4`, resto (ls = 1 e CDF = 0,5 → inconclusivo) | Padrão = convenção do Enhanced; `MODO_LEGADO_LIMIARES = True` reproduz o antigo. Nenhum resultado mudou (ver `docs/verificacao_fronteiras_monotonicidade.md`) |
| 2.2 | Arredondamento | CDF e limiarScore a 4 casas; limiares a 2 casas, com `limDownEx = round(limDown/2, 2)` e `limUpEx = round((1 + limUp)/2, 2)` | Sem arredondamento | Reproduzido no modo legado |
| 2.3 | Tipo do arredondamento | `round()` sobre `np.float64` (CDF e limiarScore dinâmico) segue o numpy (×10ⁿ e metade-para-par); sobre `float` do Python (limiarScore fixo) segue o Python | — | Reproduzido: `arredondamento_ls="numpy"` para V4 e `"python"` para fixos. O modo legado reproduz exatamente as 108 conclusões gravadas no banco para #1001–#1006 |
| 2.4 | Fixo 0,225–0,775 no legado | `round(0,45/2, 2)` = 0,23 (Python) → limiares 0,12 / 0,23 / 0,78 / 0,89 | 0,1125 / 0,225 / 0,775 / 0,8875 | Diferença real nas conclusões (ver 3.1) |

### 2.5 Efeito do modo legado nas taxas (E2, 10.000 rodadas)

| Modelo | Taxa padrão | Taxa legado | Diferença (p.p.) | Rodadas com rótulo diferente | Rodadas com conclusividade diferente |
|---|---|---|---|---|---|
| V4 (R<sub>s</sub> = 1) | 38,93% | 38,94% | −0,01 | 74 | 37 |
| V4 (R<sub>s</sub> = 1,25) | 38,95% | 38,94% | +0,01 | 54 | 21 |
| V4 (R<sub>s</sub> = 1,5) | 38,84% | 38,81% | +0,03 | 49 | 21 |
| V4 (R<sub>s</sub> = 2) | 38,87% | 38,90% | −0,03 | 52 | 23 |
| V4 (R<sub>s</sub> = 2,5) | 38,83% | 38,79% | +0,04 | 57 | 20 |
| V4 (R<sub>s</sub> = 3) | 38,65% | 38,80% | −0,15 | 72 | 31 |
| Fixo 0,8 | 78,66% | 78,65% | +0,01 | 2 | 1 |
| Fixo 0,6 | 57,77% | 57,77% | 0,00 | 0 | 0 |
| Fixo 0,45 | 43,12% | 43,04% | +0,08 | 167 | 78 |
| Fixo 0,4 | 38,88% | 38,87% | +0,01 | 1 | 1 |
| Fixo 0,2 | 20,74% | 20,74% | 0,00 | 1 | 0 |

Fonte: `resultados/dados/e2/padrao_vs_legado.csv`.

## 3. Dados, banco e apresentação (E1)

| # | Item | Observação |
|---|---|---|
| 3.1 | Banco × código | O código que gerou #1001–#1006 não existe mais: `simulacao_extendida_database_addAvaliacao.py` contém hoje a configuração de #1009/#1010 (2 checadores S = 5 votando +2 contra 3 de S = 1 votando −2; o comentário diz "4 avaliadores", mas a lista tem 3). O banco é a única fonte dos cenários; foi extraído para `simulacoes/dados_entrada/e1_checadores.csv`. |
| 3.2 | Banco × apresentação | Composição dos votos, subjectScore e CDF batem nos 6 cenários. Única diferença: o CDF de #1003 é 0,2656 e aparece como "0,26" (truncado; arredondado seria 0,27). |
| 3.3 | "Todos os modelos" | Na apresentação, "todos os modelos" se refere aos dinâmicos (v3 e V4). Os fixos divergem, por exemplo #1001 com `fixo_01_09` = sugestivamente verídico e #1002 com `fixo_04_06` = sugestivamente verídico. |
| 3.4 | Teste 3 (#1003) | Confirmado: só `nao_podado_v3` (R<sub>s</sub> = 1) é inconclusivo; todos os V4 dão "sugestivamente inverídico" (no banco e no recálculo). |
| 3.5 | Cenários extras | O banco tem #1007–#1010 (fora do escopo); #1009 e #1010 são idênticos. |
| 3.6 | Cenários com 6 checadores | #1004, #1005 e #1006 têm 6 checadores (os demais, 5). Todos têm coScore = 1, logo coScoreMedio = 1. |

## 4. Enhanced ProBlock (E3)

| # | Item | Observação |
|---|---|---|
| 4.1 | Numeração das iterações | A especificação listava os vetores na ordem 1, 9, 6. Numeração correta (Apêndice A, relatório e planilha do Enhanced, `sim_Enhanced_1.PNG`): nº 1 = [−96, −44, −66, −42, −10] (CDF 0,0021); nº 6 = [26, −28, −52, −11, 0] (CDF 0,2156); nº 9 = [−26, 68, 24, 32, −40] (CDF 0,6836). Corrigido no E3. |
| 4.2 | CDF antigo | As capturas `sim6_enhanced.PNG`, `sim7_enhanced.PNG` e `sim8_enhanced.PNG` mostram CDF = 0,6635 para [−26, 68, 24, 32, −40], enquanto o Apêndice A da dissertação e a planilha do Enhanced trazem 0,6836 (0,68). **Resolvido:** 0,6836 vem do `getCDF` antigo, com 4σ² no expoente; com a fórmula correta (Eq. 2-8, 2σ²) o CDF é 0,663455, que bate com as capturas. Iterações nº 1, 6 e 9: publicado 0,0021 / 0,2156 / 0,6836; corrigido 0,007958 / 0,254828 / 0,663455. As conclusões nos Limiares 0–3 não mudam. O E3 agora compara as duas versões (ver 1.10 e `docs/correcao_cdf.md`). |
| 4.3 | Fronteiras do Enhanced | A dissertação do Enhanced define os limiares com desigualdades não estritas (CDF ≤ 0,10 ou CDF ≥ 0,90); a regra de 3 rótulos usada no E3 agora segue essa convenção (CDF ≤ ls/2 é inverídico; CDF ≥ 1 − ls/2 é verídico). Para os 3 CDFs verificados não há empate, então o resultado não mudou. |
| 4.4 | "Fora de todos os limiares" | Na planilha do Enhanced, a iteração nº 9, [−26, 68, 24, 32, −40] (CDF 0,68), está "fora de todos os limiares" (1 a 3). No E3 ela só é conclusiva no Limiar 0 (criado depois), o que é consistente; com o CDF corrigido (0,6635) o resultado é o mesmo. |

## 5. Simulação aleatória (E2)

| # | Item | Observação |
|---|---|---|
| 5.1 | Aleatoriedade | O código antigo usava `random` sem seed e sorteava checador a checador. O novo usa `numpy.random.Generator` com seed fixa e sorteia atributo a atributo (vetor de 5 checadores). As distribuições são as mesmas. |
| 5.2 | Tamanho | O banco antigo tinha 1.000 rodadas aleatórias (o `relatorio_final.txt` também); os `.txt` de divergências foram analisados como 10.000. O E2 novo tem 10.000 rodadas. Foram descartadas e repostas 2 rodadas com desvio-padrão zero. |
| 5.3 | Taxas | Antigo (1.000 rodadas): `nao_podado_v3` 0,38–0,39. Novo: V4 R<sub>s</sub> = 1 = 38,93%. Consistente. |
| 5.4 | Modelos removidos | `podado_v1/v2` e `nao_podado_v1/v2` (3 entradas) não entram, conforme a especificação. |
