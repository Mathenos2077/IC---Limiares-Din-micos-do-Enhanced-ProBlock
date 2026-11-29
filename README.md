# Limiares Dinâmicos do Enhanced ProBlock

Código da Iniciação Científica sobre limiares dinâmicos para o Enhanced ProBlock.
O repositório contém o modelo fuzzy atual (IC V4 + SIFC + MME + SIFLC), as
simulações S1, S2, E1, E2 e E3, e os scripts que geram todas as figuras e tabelas
do relatório. Versões antigas ficam em `deprecated/` (ver `deprecated/README.md`).

## Estrutura

```
src/ic_data_models/
  config.py                 parâmetros globais: seeds, N, h, normalizações, centroide, modo legado, caminhos
  modelo/
    pertinencia.py          gaussianas, σ e conjuntos de cada variável
    mamdani.py              inferência de Mamdani (2 entradas) e centroide
    ic.py                   IC V4 (por N ou por a, b)
    sifc.py                 accuracyLevel, mapeamento do confidenceScore, SIFC
    mme.py                  α(h), coScore por MME, coScoreMedio
    siflc.py                SIFLC + normalização
    limiares.py             limiares e função de conclusão C(CDF, ls), modo legado
    cdf.py                  getCDF do Enhanced (inalterado)
    factchecker.py          FactChecker, expScore e weightedVote
    modelos.py              catálogo dos modelos V4 e fixos
  simulacoes/
    s1_coerencia_mme.py     S1
    s2_superficie_siflc.py  S2
    e1_cenarios_ic.py       E1
    e2_simulacao_aleatoria.py  E2
    e3_verificacao_enhanced.py E3
    extrair_cenarios_e1.py  extrai #1001–#1006 do banco antigo para CSV
    dados_entrada/          entradas versionadas do E1 (CSV)
  figuras/                  um script por grupo de figuras (lê resultados/dados)
  tabelas/                  geração das tabelas CSV e .tex (lê resultados/dados)
scripts/rodar_tudo.py       roda simulações, figuras e tabelas
resultados/
  dados/<simulacao>/        saídas brutas (CSV) + metadados.json (seed, parâmetros, versões)
  figuras/                  PNG 300 dpi + PDF
  tabelas/                  CSV (';' e vírgula decimal) + .tex (booktabs)
tests/                      pytest (regressão do modelo, equivalência com skfuzzy, reprodutibilidade)
docs/divergencias.md        divergências entre o código antigo e a especificação
deprecated/                 código e resultados antigos (não executáveis)
```

## Instalação

Testado com Python 3.14 no Windows. As versões estão fixadas em `requirements.txt`.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pip install -e .
```

(O `pip install -e .` é opcional: `scripts/rodar_tudo.py` encontra o pacote sozinho, mas
os testes e o `python -m ic_data_models...` precisam dele.)

## Como rodar

```powershell
# Tudo: simulações + figuras + tabelas (cerca de 1 min)
.venv\Scripts\python scripts\rodar_tudo.py

# Só as figuras, a partir dos dados já salvos em resultados/dados
.venv\Scripts\python scripts\rodar_tudo.py --somente-figuras

# Só as tabelas
.venv\Scripts\python scripts\rodar_tudo.py --somente-tabelas

# Uma simulação isolada
.venv\Scripts\python -m ic_data_models.simulacoes.e2_simulacao_aleatoria

# Testes
.venv\Scripts\python -m pytest
```

Outras opções: `--somente-simulacoes`, `--sem-figuras`, `--reduzido` (execução rápida) e
`--dir-resultados PASTA`.

## Parâmetros e seeds

Tudo que altera resultados fica em `src/ic_data_models/config.py`:

| Parâmetro | Padrão | Significado |
|---|---|---|
| `METODO_CENTROIDE` | `"skfuzzy"` | Defuzzificação. `"skfuzzy"` reproduz exatamente o scikit-fuzzy 0.5.0: entradas fuzzificadas por interpolação linear das curvas amostradas, universo de saída reamostrado nos pontos em que cada conjunto cruza o seu nível de corte e **centroide por integração com trapézios**. `"discreto"` usa a soma discreta Σz·μ(z)/Σμ(z) nos pontos do universo. |
| `N_PONTOS_UNIVERSO` | 101 | Pontos dos universos em [0, 1] |
| `NORMALIZAR_COSCOREAV` | `True` | coScoreAv normalizado: (z − z(0; 1)) / (z(1; 1) − z(0; 1)), com (accuracyLevel, confidenceScore) |
| `NORMALIZAR_LIMIARSCORE` | `True` | limiarScore normalizado: (z − z(0, 0)) / (z(1, 1) − z(0, 0)), com (IC, coScoreMedio) |
| `MODO_LEGADO_LIMIARES` | `False` | `True` reproduz os limiares do código antigo (arredondamento e fronteiras `<=`) |
| `VALORES_N`, `N_REFERENCIA` | {1; 1,25; 1,5; 2; 2,5; 3}, 1,5 | Parâmetro N do IC V4 |
| `VALORES_H`, `H_REFERENCIA` | {5, 10, 20, 50}, 10 | Meia-vida da MME |
| `LIMIARES_FIXOS` | 0,8 / 0,6 / 0,45 / 0,4 / 0,2 | Modelos de limiar fixo |
| `SEED_BASE`, `CHAVES_SEED` | 20261129; s1 = 1, s2 = 2, e1 = 3, e2 = 4, e3 = 5 | Seeds |

**Normalizações das saídas** (padrão, skfuzzy com 101 pontos):

- **limiarScore (SIFLC)** — `NORMALIZAR_LIMIARSCORE = True`:
  limiarScore_norm = (z\* − z\*(0, 0)) / (z\*(1, 1) − z\*(0, 0)), com (IC, coScoreMedio).
  A saída bruta fica em [0,1137; 0,8863]; em (IC = 0,75; coScoreMedio = 0,50) vale
  0,669 (bruto) e 0,7188 (normalizado). Com `"discreto"`: 0,107, 0,893 e 0,716.
- **coScoreAv (SIFC)** — `NORMALIZAR_COSCOREAV = True`:
  coScoreAv_norm = (z\* − z\*(0; 1)) / (z\*(1; 1) − z\*(0; 1)), com (accuracyLevel, confidenceScore).
  A saída bruta fica em [0,1195; 0,8805] (mínimo em accuracyLevel = 0 com confidenceScore
  ≥ 0,5; máximo em accuracyLevel = 1 com confidenceScore ≥ 0,5); normalizada, ocupa [0; 1].
  Sem a normalização, o coScore de um checador nunca sairia desse intervalo pela MME.

Nos dois casos, os pontos de referência são o mínimo e o máximo globais da superfície
(conferido nas grades do S1 e do S2), então a saída normalizada fica exatamente em [0; 1].

**Seeds.** Toda aleatoriedade usa `numpy.random.Generator`. Cada simulação obtém o seu
gerador por `config.gerador(nome)` =
`default_rng(SeedSequence(SEED_BASE, spawn_key=(chave, ...)))`, então mudar uma
simulação não altera as outras. A seed e os parâmetros usados ficam gravados em
`resultados/dados/<simulacao>/metadados.json`. Rodar tudo duas vezes produz dados
idênticos byte a byte (`tests/test_reprodutibilidade.py`).

## Modelo (resumo)

- **IC V4:** Ŝ = a + (S − 1)(b − a)/4, com a = 1 − P_s, b = 1 + P_s e P_s = (N − 1)/(N + 1);
  Q_i = Σ Ŝ; IC = ½ |Σ Q_i² i / Σ Q_i²|. N = 1 recupera o IC de contagem de votos.
- **SIFC:** accuracyLevel = 1 − |newsVote − newsVoteFinal|/4 e confidenceScore ∈ {0; 0,5; 1} → coScoreAv (15 regras).
- **MME:** coScore_t = α·coScoreAv_t + (1 − α)·coScore_{t−1}, com α = 1 − 2^(−1/h) e coScore_0 = 0,5.
  coScoreMedio = média dos coScore da rodada.
- **SIFLC:** IC × coScoreMedio → limiarScore (15 regras).
- **Limiares:** limDownEx = ls/4, limDown = ls/2, limUp = 1 − ls/2, limUpEx = 1 − ls/4.
- **CDF:** `getCDF` do Enhanced ProBlock, sem alterações.

## Simulações

### S1 — Coerência (SIFC + MME)
- **Objetivo:** validar o caminho accuracyLevel/confidenceScore → coScoreAv → coScore.
- **Parâmetros:** mapa do SIFC em grade 101×101 e nos 15 pontos das regras; 6 perfis
  (`S1_PERFIS_BASE` e `S1_PERFIS_MUDANCA` em `config.py`), 200 avaliações, 500 repetições,
  h ∈ {5, 10, 20, 50}. Como accuracyLevel e confidenceScore são discretos, o coScoreAv sai da
  tabela dos 15 pontos. A mesma sequência de sorteios é usada para todos os h.
- **Saídas:** `trajetorias.csv` (média e percentis 5, 25, 50, 75 e 95 por avaliação),
  `estacionarios.csv` (inclui a esperança teórica E[coScoreAv]) e `cruzamentos.csv`
  (avaliações até cruzar 0,5 após a mudança, com o valor teórico da MME).
- **Limitação:** as probabilidades dos perfis são hipotéticas, e as entradas são sorteadas
  de forma independente em cada avaliação.

### S2 — Superfície do SIFLC
- **Objetivo:** caracterizar o limiarScore em todo o domínio e verificar a monotonicidade.
- **Parâmetros:** grade 201×201 de IC × coScoreMedio; cortes em {0; 0,25; 0,5; 0,75; 1}.
- **Saídas:** superfície bruta e normalizada com limiares; monotonicidade por direção; curvas; pontos de teste.
- **Determinística.**

### E1 — Cenários manuais do IC (#1001–#1006)
- **Objetivo:** refazer os testes da apresentação "Índice de Convicção (V4)" com N em vez de (a, b).
- **Fonte:** banco antigo (`deprecated/resultados_antigos/simulacoes.duckdb`), extraído para
  `simulacoes/dados_entrada/` por `extrair_cenarios_e1.py`.
- **Saídas:** IC, CDF, limiarScore e conclusão (padrão e legado) para cada N e para os fixos; curva IC × N;
  verificação contra o banco e a apresentação; comparação com as conclusões gravadas no banco.
- **Determinística.**

### E2 — Simulação aleatória de rodadas
- **Objetivo:** comparar a conclusividade dos modelos V4 (6 valores de N) e fixos.
- **Geração** (por rodada, 5 checadores, atributos sorteados nesta ordem):
  yrsScore inteiro 1–3; orgScore inteiro 1–5; freqScore ~ U(0, 2); accScore ~ U(0, 8);
  subjectScore ~ U(1, 5); newsVote inteiro −2 a 2; confidenceScore inteiro 1–3, que vira o peso
  0,9 + (c − 1)·0,1 ∈ {0,9; 1,0; 1,1}; coScore do checador ~ U(0, 1). Rodadas com desvio-padrão
  zero dos weightedVotes são descartadas e repostas, até fechar 10.000.
- **Saídas:** rodadas e checadores; taxas por modelo; taxas por faixa de IC (calculado com
  N = 1,5) e de coScoreMedio; sensibilidade a N (em relação a N = 1); matrizes de confusão
  (V4 N = 1,5 contra fixo 0,4 e contra V4 N = 1); correlações; padrão × legado.
- **Limitações:** o coScore dos checadores é sorteado (não vem do SIFC + MME) e não há
  resposta correta. A simulação mede **conclusividade, não acerto**.

### E3 — Verificação das simulações do Enhanced ProBlock
- **Objetivo:** recalcular o CDF das simulações nº 1, 6 e 9 e as conclusões para os 4 limiares
  fixos do Enhanced (3 rótulos: limDownEx = limDown e limUpEx = limUp).
- **Determinística.**

## Figuras e tabelas

As figuras (`resultados/figuras/`) estão em português, sem título (o título vai no `\caption`),
com vírgula decimal e paleta amigável a daltônicos. As tabelas `.tex` contêm só o ambiente
`tabular` (precisam de `\usepackage{booktabs}`) e devem ser usadas com `\input{}` dentro de um
`table`. Nas tabelas de conclusões: NI = notoriamente inverídico, SI = sugestivamente inverídico,
I = inconclusivo, SV = sugestivamente verídico, NV = notoriamente verídico.
