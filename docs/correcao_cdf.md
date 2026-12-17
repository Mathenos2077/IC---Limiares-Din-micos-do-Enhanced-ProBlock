# Correção do CDF (4σ² → 2σ²): comparação dos resultados

## Problema e correção

O `getCDF` (`src/ic_data_models/modelo/cdf.py`) foi copiado do código antigo do Enhanced
ProBlock com **4σ²** no denominador do expoente. A fórmula correta (Eq. 2-8 da dissertação
do Enhanced ProBlock, já corrigida em artigo publicado pelo grupo) é

    β_i = 1/(σ√(2π)) · exp(−(x_i − μ)² / (2σ²)),   βX = Σ β_i·x_i,   CDF = Φ(βX),

com μ = média e σ = desvio-padrão populacional (`np.std`) dos weightedVotes. Só o fator
4 → 2 mudou. A versão antiga continua disponível com `config.CDF_LEGADO = True` (ou
`getCDF(..., legado=True)`), que reproduz exatamente o Relatório 5.13 (tag `relatorio-5.13`).

**Antes** = resultados da `main` em `fc63220` (4σ²). **Depois** = este branch (2σ²), com
`scripts/rodar_tudo.py` completo e `scripts/verificar_monotonicidade.py`. As seeds são as
mesmas: as entradas (weightedVotes, IC, coScoreMedio, limiarScore) de cada rodada são
idênticas antes e depois; só o CDF muda.

**S1 e S2** não usam o CDF: todos os arquivos de dados, tabelas e figuras são idênticos byte a
byte (a menos do fim de linha CRLF/LF do checkout no Windows; o `git diff` não mostra mudança).

## E3 — Apêndice A da dissertação

| Iteração | weightedVotes | CDF publicado | CDF antigo (4σ²) | CDF corrigido (2σ²) | Diferença |
|---|---|---|---|---|---|
| 1 | [−96, −44, −66, −42, −10] | 0,0021 | 0,002129 | 0,007958 | +0,005858 |
| 6 | [26, −28, −52, −11, 0] | 0,2156 | 0,215630 | 0,254828 | +0,039228 |
| 9 | [−26, 68, 24, 32, −40] | 0,6836 | 0,683599 | 0,663455 | −0,020145 |

O CDF da implementação antiga coincide com o publicado nas 3 iterações. Com o CDF corrigido,
**as conclusões nos Limiares 0–3 não mudam**: nº 1 é inverídica em todos (mais restritivo:
Limiar 3); nº 6 é inverídica nos Limiares 0 e 1; nº 9 é verídica só no Limiar 0. O valor
corrigido da iteração nº 9 (0,6635) é o que aparece nas capturas antigas do Enhanced
(`docs/divergencias.md`, item 4.2).

## Conclusões qualitativas

- **O CDF corrigido é, em geral, menos extremo.** Com 2σ², β_i diminui para todo voto com
  x_i ≠ μ (exp(−d²/(2σ²)) ≤ exp(−d²/(4σ²))), o que na maioria dos casos reduz |βX| e aproxima
  o CDF de 0,5. Isso não vale sempre: no cenário #1001 do E1, por exemplo, o CDF vai de 0,9325
  para 0,9356. Na E2, o desvio-padrão do CDF na E2 cai de
  0,290 para 0,273 e as rodadas com CDF ≤ 0,1 ou ≥ 0,9 passam de 20,7% para 17,1%.
  Consequência: **todas as taxas de conclusão caem** (E2: −1,4 a −5,4 p.p.; fluxo completo:
  mais checadores por notícia) e os rótulos "notoriamente" (NI/NV) perdem espaço para os
  "sugestivamente" (SI/SV).
- **O dinâmico continua mais restritivo com IC baixo e mais brando com IC alto** em relação ao
  Limiar 2: IC ≤ 0,25: 0,0% × 0,3%; IC ∈ (0,25; 0,5]: 35,7% × 36,5%; IC ∈ (0,5; 0,75]:
  94,8% × 77,3%; IC > 0,75: 100% × 98,1%. O padrão é o mesmo de antes.
- **Continua sem vereditos opostos ao Limiar 2** (0 antes, 0 depois). A concordância de
  rótulos sobe um pouco (87,9% → 88,6%).
- **Limiar fixo mais próximo do dinâmico (taxa de conclusão geral na E2): mudou.** Antes era o
  Limiar 2 (38,88% × 38,84% do dinâmico). Depois, o dinâmico (36,54%) fica entre o fixo
  ls = 0,45 (38,90%, o mais próximo, a 2,36 p.p.) e o Limiar 2 (33,71%, a 2,83 p.p.): a
  correção reduz mais a taxa dos fixos de limiar baixo do que a do dinâmico. No fluxo
  completo, o dinâmico e o Limiar 2 continuam praticamente empatados em checadores por
  notícia (8,51 × 8,49; antes 7,66 × 7,61).
- **Sensibilidade a Rs e monotonicidade:** continuam pequenas, e um pouco menores.
- **E1:** as 66 conclusões dos cenários #1001–#1006 não mudam. As verificações com o banco
  antigo passaram a usar o CDF antigo e continuam conferindo (CDF 6/6; conclusões 108/108).

## Números

### E1

| Cenário | Checadores | CDF antes | CDF depois | Diferença |
|---|---|---|---|---|
| 1001 | 5 | 0,9325 | 0,9356 | 0,0031 |
| 1002 | 5 | 0,6265 | 0,6445 | 0,0181 |
| 1003 | 5 | 0,2656 | 0,2707 | 0,0051 |
| 1004 | 6 | 0,5000 | 0,5000 | 0,0000 |
| 1005 | 6 | 0,4295 | 0,4450 | 0,0155 |
| 1006 | 6 | 0,4809 | 0,4852 | 0,0042 |

Conclusões (padrão de limiares), antes → depois (em negrito quando muda):

| Modelo | 1001 | 1002 | 1003 | 1004 | 1005 | 1006 |
|---|---|---|---|---|---|---|
| V4 (Rs = 1) | NV | I | I | I | I | I |
| V4 (Rs = 1,25) | NV | I | SI | I | I | I |
| V4 (Rs = 1,5) | NV | I | SI | I | I | I |
| V4 (Rs = 2) | NV | I | SI | I | I | I |
| V4 (Rs = 2,5) | NV | I | SI | I | I | I |
| V4 (Rs = 3) | NV | I | SI | I | I | I |
| Fixo (ls = 0,8) | NV | SV | SI | I | I | I |
| Fixo (ls = 0,6) | NV | I | SI | I | I | I |
| Fixo (ls = 0,45) | NV | I | I | I | I | I |
| Fixo (ls = 0,4) | NV | I | I | I | I | I |
| Fixo (ls = 0,2) | SV | I | I | I | I | I |

Conclusões que mudam: 0 de 66. limiarScore idêntico: True.

Verificação de consistência com o banco antigo e a apresentação (com o CDF antigo; o 5/6 da apresentação é o #1003, 0,2656 × 0,26, já divergente antes): `cdf_antigo_confere_banco` = 6/6; `cdf_antigo_confere_apresentacao` = 5/6.
Comparação com as conclusões do banco (`comparacao_banco_confere_legado`): antes 108/108, depois 108/108.

### E2

CDF das 10.000 rodadas: |depois − antes| médio = 0,0247, máximo = 0,0895; rodadas com CDF ≤ 0,1 ou ≥ 0,9: antes 20,74%, depois 17,10%; desvio-padrão do CDF: antes 0,2902, depois 0,2731. Entradas idênticas (coScoreMedio e IC): True.

**Taxa de conclusão geral e distribuição dos rótulos (modo padrão)**

| Modelo | Taxa antes | Taxa depois | Δ | NI | SI | I | SV | NV |
|---|---|---|---|---|---|---|---|---|
| Dinâmico (Rs = 1,5) | 38,84% | 36,54% | −2,30 p.p. | 1254 → 1085 | 677 → 728 | 6116 → 6346 | 689 → 736 | 1264 → 1105 |
| Limiar 0 (ls = 0,8) | 78,66% | 77,26% | −1,40 p.p. | 1938 → 1676 | 2019 → 2208 | 2134 → 2274 | 1959 → 2147 | 1950 → 1695 |
| Limiar 1 (ls = 0,6) | 57,77% | 52,38% | −5,39 p.p. | 1511 → 1215 | 1395 → 1417 | 4223 → 4762 | 1364 → 1368 | 1507 → 1238 |
| Fixo ls = 0,45 | 43,12% | 38,90% | −4,22 p.p. | 1120 → 927 | 1038 → 1004 | 5688 → 6110 | 1010 → 995 | 1144 → 964 |
| Limiar 2 (ls = 0,4) | 38,88% | 33,71% | −5,17 p.p. | 1027 → 839 | 911 → 837 | 6112 → 6629 | 903 → 824 | 1047 → 871 |
| Limiar 3 (ls = 0,2) | 20,74% | 17,10% | −3,64 p.p. | 675 → 486 | 352 → 353 | 7926 → 8290 | 357 → 370 | 690 → 501 |

Fixo com taxa mais próxima do dinâmico: antes Limiar 2 (ls = 0,4), depois Fixo ls = 0,45.
Demais modelos V4: Rs = 1: 38,93% → 36,55%; Rs = 1,25: 38,95% → 36,43%; Rs = 1,5: 38,84% → 36,54%; Rs = 2: 38,87% → 36,56%; Rs = 2,5: 38,83% → 36,54%; Rs = 3: 38,65% → 36,41%.

limiarScore médio do dinâmico (Rs = 1,5): antes 0,3710, depois 0,3710 (não depende do CDF).

**Taxa de conclusão por faixa de IC** (antes → depois; n = rodadas na faixa)

| Modelo | [0; 0,25] (n = 4001) | (0,25; 0,5] (n = 3507) | (0,5; 0,75] (n = 1770) | (0,75; 1] (n = 722) |
|---|---|---|---|---|
| Dinâmico (Rs = 1,5) | 0,3% → 0,0% | 41,5% → 35,7% | 95,8% → 94,8% | 100,0% → 100,0% |
| Limiar 0 (ls = 0,8) | 55,3% → 53,4% | 90,3% → 88,6% | 99,7% → 99,6% | 100,0% → 100,0% |
| Limiar 1 (ls = 0,6) | 20,5% → 11,9% | 71,7% → 66,5% | 97,0% → 96,4% | 100,0% → 100,0% |
| Fixo ls = 0,45 | 6,4% → 2,6% | 50,0% → 44,3% | 89,5% → 85,9% | 99,3% → 98,9% |
| Limiar 2 (ls = 0,4) | 4,9% → 0,3% | 42,6% → 36,5% | 83,8% → 77,3% | 98,8% → 98,1% |
| Limiar 3 (ls = 0,2) | 0,0% → 0,0% | 17,5% → 13,4% | 48,0% → 38,9% | 84,3% → 76,3% |

**Taxa de conclusão por faixa de coScoreMedio** (antes → depois; n = rodadas na faixa)

| Modelo | [0; 0,4] (n = 2288) | (0,4; 0,5] (n = 2735) | (0,5; 0,6] (n = 2764) | (0,6; 1] (n = 2213) |
|---|---|---|---|---|
| Dinâmico (Rs = 1,5) | 33,4% → 31,4% | 38,0% → 35,7% | 41,2% → 39,0% | 42,5% → 39,8% |
| Limiar 0 (ls = 0,8) | 77,7% → 75,7% | 78,8% → 77,8% | 78,7% → 77,9% | 79,4% → 77,5% |
| Limiar 1 (ls = 0,6) | 56,9% → 51,1% | 58,5% → 53,4% | 57,9% → 53,4% | 57,6% → 51,1% |
| Fixo ls = 0,45 | 42,3% → 37,6% | 44,1% → 39,2% | 43,7% → 39,9% | 42,1% → 38,5% |
| Limiar 2 (ls = 0,4) | 37,9% → 32,8% | 39,7% → 33,7% | 39,3% → 34,8% | 38,3% → 33,3% |
| Limiar 3 (ls = 0,2) | 20,8% → 17,3% | 21,0% → 16,9% | 20,6% → 17,3% | 20,6% → 16,9% |

Concordância dinâmico × Limiar 2 (antes): rótulo igual em 87,90%; conclusividade igual em 92,96%; vereditos opostos: 0.
Concordância dinâmico × Limiar 2 (depois): rótulo igual em 88,55%; conclusividade igual em 94,01%; vereditos opostos: 0.

Matriz 5×5 (linhas = dinâmico Rs = 1,5; colunas = Limiar 2), antes → depois:

| Dinâmico \ Limiar 2 | NI | SI | I | SV | NV |
|---|---|---|---|---|---|
| NI | 1013 → 821 | 241 → 264 | 0 → 0 | 0 → 0 | 0 → 0 |
| SI | 14 → 18 | 488 → 504 | 175 → 206 | 0 → 0 | 0 → 0 |
| I | 0 → 0 | 182 → 69 | 5762 → 6188 | 172 → 89 | 0 → 0 |
| SV | 0 → 0 | 0 → 0 | 175 → 235 | 497 → 486 | 17 → 15 |
| NV | 0 → 0 | 0 → 0 | 0 → 0 | 234 → 249 | 1030 → 856 |

**Sensibilidade a Rs** (% das rodadas que mudam em relação a Rs = 1)

| Rs | Muda conclusividade (antes → depois) | Muda rótulo (antes → depois) |
|---|---|---|
| 1 | 0,00% → 0,00% | 0,00% → 0,00% |
| 1,25 | 1,36% → 0,96% | 1,95% → 1,54% |
| 1,5 | 2,17% → 1,87% | 3,16% → 2,87% |
| 2 | 3,38% → 2,95% | 4,93% → 4,65% |
| 2,5 | 4,16% → 3,85% | 6,17% → 6,15% |
| 3 | 4,80% → 4,46% | 7,13% → 7,10% |

Padrão × legado de limiares (dinâmico Rs = 1,5): rodadas com rótulo diferente 49 → 52.

### Monotonicidade (efeito na E2)

| Item | Antes | Depois |
|---|---|---|
| Rodadas em que o limiarScore muda | 2642 | 2642 |
| Rodadas em que o rótulo muda | 31 | 29 |
| Rodadas em que a conclusividade muda | 14 | 11 |
| Taxa de conclusão (original) | 38,84% | 36,54% |
| Taxa de conclusão (monotônico) | 38,98% | 36,65% |

### Fluxo completo

Médias das 10 repetições (antes → depois):

| Modelo | Checadores/notícia | Concl. com 4 votos | Concl. até 5 votos | Conclusão final | Esgotou |
|---|---|---|---|---|---|
| Dinâmico (Rs = 1,5) | 7,66 → 8,51 | 44,2% → 40,5% | 56,4% → 52,8% | 99,99% → 99,97% | 0,01% → 0,03% |
| Limiar 0 (ls = 0,8) | 4,34 → 4,38 | 76,6% → 74,6% | 92,8% → 91,9% | 100,00% → 100,00% | 0,00% → 0,00% |
| Limiar 1 (ls = 0,6) | 5,37 → 5,78 | 54,7% → 49,8% | 70,1% → 64,7% | 100,00% → 100,00% | 0,00% → 0,00% |
| Limiar 2 (ls = 0,4) | 7,61 → 8,49 | 36,4% → 32,8% | 49,0% → 44,2% | 100,00% → 100,00% | 0,00% → 0,00% |
| Limiar 3 (ls = 0,2) | 13,30 → 15,49 | 18,0% → 16,0% | 26,7% → 23,6% | 99,98% → 99,91% | 0,03% → 0,09% |

Distribuição dos rótulos finais (% das notícias, média das repetições; antes → depois):

| Modelo | NI | SI | I | SV | NV |
|---|---|---|---|---|---|
| Dinâmico (Rs = 1,5) | 19,5% → 17,1% | 30,4% → 32,8% | 0,0% → 0,0% | 30,4% → 32,7% | 19,7% → 17,4% |
| Limiar 0 (ls = 0,8) | 18,2% → 16,4% | 31,7% → 33,6% | 0,0% → 0,0% | 31,8% → 33,6% | 18,3% → 16,4% |
| Limiar 1 (ls = 0,6) | 15,7% → 11,4% | 34,3% → 38,5% | 0,0% → 0,0% | 34,2% → 38,6% | 15,8% → 11,5% |
| Limiar 2 (ls = 0,4) | 12,0% → 10,0% | 37,9% → 40,0% | 0,0% → 0,0% | 37,8% → 40,0% | 12,2% → 10,1% |
| Limiar 3 (ls = 0,2) | 15,9% → 11,6% | 34,1% → 38,3% | 0,0% → 0,1% | 33,9% → 38,3% | 16,1% → 11,8% |

Outros indicadores (antes → depois): Dinâmico (Rs = 1,5): P95 20,2 → 23,9, accScore final 4,420 → 4,369, coScore final 0,671 → 0,673; Limiar 0 (ls = 0,8): P95 6,0 → 6,0, accScore final 4,688 → 4,701, coScore final 0,694 → 0,699; Limiar 1 (ls = 0,6): P95 10,0 → 11,7, accScore final 4,622 → 4,601, coScore final 0,694 → 0,703; Limiar 2 (ls = 0,4): P95 18,0 → 21,0, accScore final 4,442 → 4,391, coScore final 0,689 → 0,691; Limiar 3 (ls = 0,2): P95 35,5 → 42,8, accScore final 4,154 → 4,095, coScore final 0,659 → 0,661.
