"""
Fluxo completo com limiares dinâmicos (votação dinâmica).

Simula um sistema de avaliação com uma população fixa de checadores cujo histórico
evolui com as avaliações. **Não há resposta correta**: votos, confiança e
especialidade são aleatórios, e "acertar" significa concordar com a direção da
conclusão do próprio sistema. A simulação mede a dinâmica do modelo (quantos
checadores são necessários, com que frequência a população se esgota, como os
históricos evoluem), não o acerto.

População (sorteada uma vez por repetição):
    yrsScore inteiro 1–3 e orgScore inteiro 1–5, fixos.
    correctVote = totalVote = 0, coScore = ``config.COSCORE_INICIAL``, sem histórico de frequência.

Cada notícia (sorteios por checador, por notícia):
    newsVote inteiro −2 a 2; confidenceScore inteiro 1–3; subjectScore ~ U(1, 5);
    ordem de chamada = permutação uniforme da população.

Votação dinâmica: os ``FC_GRUPO_INICIAL`` (5) primeiros da ordem são alocados e votam
um a um. A primeira verificação do consenso ocorre com ``FC_VOTOS_PRIMEIRA_VERIFICACAO``
(4 = N − 1) votos, como na Decisão 1 do Enhanced ProBlock: se já houver conclusão, a
votação termina e o 5º checador não vota. Depois, a verificação ocorre a cada novo voto
(o 5º e os chamados depois de um resultado inconclusivo), até concluir ou esgotar a
população (nesse caso a notícia termina inconclusiva). Em cada verificação, tudo o que
depende do grupo é recalculado só com quem já votou: freqScore normalizado,
weightedVotes, CDF, IC, coScoreMedio, limiarScore e conclusão. O histórico dos
checadores (inclusive o coScore) não muda durante a notícia; só quem votou é atualizado.
Não há condição de maioria: o encerramento depende só de C(CDF, limiarScore) ≠ 0.

Variáveis do checador no momento da notícia:
    freqScore bruto = nº de avaliações nos últimos ``FC_JANELA_FREQ_MESES`` meses / 12,
        com ``FC_NOTICIAS_POR_MES`` notícias por mês; normalizado para [0, 2] entre os
        participantes (mín → 0, máx → 2; se todos forem iguais, 1).
    accScore = 8 · correctVote / totalVote (8 · ``FC_ACCSCORE_INICIAL`` sem votos avaliados);
        não é normalizado pelo grupo.
    coScore = MME (h = ``H_REFERENCIA``) do coScoreAv do SIFC.

Atualização ao fim da notícia, com conclusão final c ∈ {−2, …, 2} (0 se esgotou):
    frequência: +1 avaliação no mês para todos os participantes;
    accScore: só se c ≠ 0 — totalVote + 1 e correctVote + 1 se sinal(newsVote) = sinal(c)
        (direção: "sugestivamente" e "notoriamente" contam igual; voto 0 erra);
    coScore: sempre, com accuracyLevel = 1 − |newsVote − c| / 4 (o inconclusivo é um rótulo).

Cada modelo de limiar (dinâmico V4 com Rs = ``RS_REFERENCIA`` e os Limiares 0–3 do
Enhanced) roda separado, com a mesma população e os mesmos sorteios de notícias
(números aleatórios comuns), pois o histórico depende das conclusões do modelo.

Uso: ``python -m ic_data_models.simulacoes.fluxo_completo_ld``
"""
import numpy as np
import pandas as pd

from ic_data_models import config
from ic_data_models.modelo import ic, limiares, mme, sifc, siflc
from ic_data_models.modelo.cdf import getCDF
from ic_data_models.modelo.factchecker import peso_confidenceScore
from ic_data_models.modelo.modelos import modelo_v4, modelos_fixos
from ic_data_models.simulacoes._io import dir_simulacao, salvar_csv, salvar_metadados

NOME = "fluxo_completo_LD"
FLUXO_POPULACAO, FLUXO_NOTICIAS = 0, 1
ROTULOS = (-2, -1, 0, 1, 2)


def modelos_fluxo():
    """Dinâmico (V4, Rs de referência) seguido dos Limiares 0–3 do Enhanced."""
    fixos = {m.id: m for m in modelos_fixos()}
    return [modelo_v4(config.RS_REFERENCIA)] + [fixos[i] for i in config.FC_MODELOS_FIXOS]


def rotulo_modelo(m):
    """Nome para figuras e tabelas: 'Modelo dinâmico ($R_s$ = 1,5)' ou 'Limiar 2 fixo (0,2–0,8)'."""
    if m.tipo == "v4":
        return f"Modelo dinâmico ($R_s$ = {m.Rs:g})".replace(".", ",")
    nome = {ls: n for n, ls in config.LIMIARES_ENHANCED.items()}[m.ls]
    return f"{nome} fixo ({m.ls / 2:g}–{1 - m.ls / 2:g})".replace(".", ",")


# ---- sorteios -----------------------------------------------------------------
def sortear_populacao(rng, n_checadores):
    return {"yrsScore": rng.integers(1, 4, n_checadores), "orgScore": rng.integers(1, 6, n_checadores)}


def sortear_noticias(rng, n_noticias, n_checadores):
    """Matrizes (notícia × checador). ``ordem[j]`` é a ordem de chamada na notícia j."""
    return {
        "ordem": np.array([rng.permutation(n_checadores) for _ in range(n_noticias)]),
        "newsVote": rng.integers(-2, 3, (n_noticias, n_checadores)),
        "confidenceScore": rng.integers(1, 4, (n_noticias, n_checadores)),
        "subjectScore": rng.uniform(1, 5, (n_noticias, n_checadores)),
    }


# ---- regras do checador -------------------------------------------------------
def normalizar_freqScore(freq_bruto):
    """Normaliza para [0, 2] entre os participantes (mín → 0, máx → 2; todos iguais → 1)."""
    f = np.asarray(freq_bruto, dtype=float)
    fmin, fmax = f.min(), f.max()
    if fmax == fmin:
        return np.ones_like(f)
    return 2.0 * (f - fmin) / (fmax - fmin)


def calcular_accScore(corretos, total):
    """accScore = 8 · correctVote / totalVote (8 · valor inicial se totalVote = 0)."""
    corretos, total = np.asarray(corretos, dtype=float), np.asarray(total, dtype=float)
    taxa = np.where(total > 0, corretos / np.maximum(total, 1.0), config.FC_ACCSCORE_INICIAL)
    return config.FC_ACCSCORE_ESCALA * taxa


def voto_correto(newsVote, conclusao):
    """Acerto de direção: sinal(newsVote) = sinal(conclusão). Só faz sentido com conclusão ≠ 0."""
    return np.sign(np.asarray(newsVote)) == np.sign(conclusao)


class Populacao:
    """Estado mutável dos checadores ao longo das notícias."""

    def __init__(self, pop, n_meses):
        self.yrsScore = pop["yrsScore"]
        self.orgScore = pop["orgScore"]
        n = len(self.yrsScore)
        self.avaliacoes_mes = np.zeros((n, n_meses), dtype=np.int64)
        self.corretos = np.zeros(n, dtype=np.int64)
        self.total = np.zeros(n, dtype=np.int64)
        self.participacoes = np.zeros(n, dtype=np.int64)
        self.coScore = np.full(n, float(config.COSCORE_INICIAL))

    def freqScore_bruto(self, mes):
        ini = max(0, mes - config.FC_JANELA_FREQ_MESES + 1)
        return self.avaliacoes_mes[:, ini:mes + 1].sum(axis=1) / 12.0

    def accScore(self):
        return calcular_accScore(self.corretos, self.total)

    def atualizar(self, grupo, mes, newsVote, confidenceScore, conclusao, tabela_sifc, h):
        """Atualiza o histórico dos participantes com a conclusão final da notícia."""
        self.avaliacoes_mes[grupo, mes] += 1
        self.participacoes[grupo] += 1
        if conclusao != 0:
            self.total[grupo] += 1
            self.corretos[grupo] += voto_correto(newsVote, conclusao)
        # accuracyLevel = 1 − |v − c|/4 ∈ {0; 0,25; ...; 1} → índice 4 − |v − c| na tabela do SIFC
        av = tabela_sifc[4 - np.abs(newsVote - conclusao), confidenceScore - 1]
        self.coScore[grupo] = mme.atualizar_coScore(self.coScore[grupo], av, h)


# ---- uma notícia ----------------------------------------------------------------
def avaliar_noticia(modelo, popul, mes, ordem, newsVote, confidenceScore, subjectScore, primeira_verificacao):
    """
    Votação dinâmica de uma notícia.

    :param primeira_verificacao: nº de votos na primeira verificação do consenso
        (``config.FC_VOTOS_PRIMEIRA_VERIFICACAO``); depois, verifica a cada novo voto.
    :return: dict com o grupo que votou (índices dos checadores), a conclusão e as
        grandezas da última verificação e da primeira.
    """
    freq = popul.freqScore_bruto(mes)
    acc = popul.accScore()
    peso = peso_confidenceScore(confidenceScore)
    estatico = popul.yrsScore + popul.orgScore
    n = len(ordem)
    primeira = None
    for k in range(primeira_verificacao, n + 1):
        g = ordem[:k]
        f = normalizar_freqScore(freq[g])
        wv = (estatico[g] + f + acc[g] + subjectScore[g]) * (newsVote[g] * peso[g])
        cdf = float(getCDF(wv))
        IC_ref = ic.calcular_ic(newsVote[g], subjectScore[g], Rs=config.RS_REFERENCIA)
        coScoreMedio = float(mme.coScoreMedio(popul.coScore[g]))
        if modelo.tipo == "v4":
            IC_mod = IC_ref if modelo.Rs == config.RS_REFERENCIA else ic.calcular_ic(newsVote[g], subjectScore[g],
                                                                                   Rs=modelo.Rs)
            ls = float(siflc.limiarScore(IC_mod, coScoreMedio))
        else:
            ls = modelo.ls
        c = limiares.concluir(cdf, ls, legado=False)
        if primeira is None:
            primeira = {"rotulo_primeira": c, "cdf_primeira": cdf, "IC_primeira": IC_ref,
                        "coScoreMedio_primeira": coScoreMedio, "limiarScore_primeira": ls}
        if c != 0:
            break
    return {"grupo": g, "n_checadores": k, "rotulo": c, "esgotou": c == 0, "cdf": cdf, "IC": IC_ref,
            "coScoreMedio": coScoreMedio, "limiarScore": ls, **primeira}


# ---- um modelo, uma repetição ---------------------------------------------------
def simular_modelo(modelo, pop, noticias, detalhar=False, intervalo_evolucao=None):
    """
    Roda todas as notícias com um modelo de limiar.

    :return: (notícias DataFrame | None, evolução DataFrame | None, Populacao final)
    """
    n_not, n_chec = noticias["newsVote"].shape
    por_mes = config.FC_NOTICIAS_POR_MES
    popul = Populacao(pop, n_not // por_mes + 1)
    tabela = sifc.tabela_pontos_regras()
    h = config.H_REFERENCIA
    intervalo = intervalo_evolucao or config.FC_INTERVALO_EVOLUCAO
    reg = {c: np.empty(n_not) for c in ("n_checadores", "rotulo", "cdf", "IC", "coScoreMedio", "limiarScore",
                                        "rotulo_primeira", "cdf_primeira", "IC_primeira", "coScoreMedio_primeira",
                                        "limiarScore_primeira")}
    evol = []

    def registrar_estado(j):
        evol.append(pd.DataFrame({
            "modelo": modelo.id, "noticias_avaliadas": j, "checador": np.arange(n_chec),
            "participacoes": popul.participacoes.copy(), "votos_avaliados": popul.total.copy(),
            "accScore": popul.accScore(), "coScore": popul.coScore.copy(),
            "freqScore_bruto": popul.freqScore_bruto(min(j, n_not - 1) // por_mes),
        }))

    for j in range(n_not):
        if detalhar and j % intervalo == 0:
            registrar_estado(j)
        mes = j // por_mes
        v, cs = noticias["newsVote"][j], noticias["confidenceScore"][j]
        r = avaliar_noticia(modelo, popul, mes, noticias["ordem"][j], v, cs, noticias["subjectScore"][j],
                            config.FC_VOTOS_PRIMEIRA_VERIFICACAO)
        for c in reg:
            reg[c][j] = r[c]
        g = r["grupo"]
        popul.atualizar(g, mes, v[g], cs[g], r["rotulo"], tabela, h)
    if detalhar:
        registrar_estado(n_not)

    df = pd.DataFrame({"modelo": modelo.id, "noticia": np.arange(n_not), "mes": np.arange(n_not) // por_mes,
                       **reg})
    for c in ("n_checadores", "rotulo", "rotulo_primeira"):
        df[c] = df[c].astype(int)
    df["esgotou"] = (df["rotulo"] == 0).astype(int)
    return df, (pd.concat(evol, ignore_index=True) if detalhar else None), popul


# ---- resumos --------------------------------------------------------------------
def resumir(df, popul, rep, modelo):
    k = df["n_checadores"]
    lin = {"repeticao": rep, "modelo": modelo.id, "n_noticias": len(df),
           "taxa_conclusao_primeira_verificacao": (df["rotulo_primeira"] != 0).mean(),
           "taxa_conclusao_grupo_inicial": ((df["rotulo"] != 0) & (k <= config.FC_GRUPO_INICIAL)).mean(),
           "taxa_conclusao_final": (df["rotulo"] != 0).mean(),
           "taxa_esgotamento": df["esgotou"].mean(),
           "n_checadores_media": k.mean(), "n_checadores_dp": k.std(ddof=1),
           "n_checadores_mediana": k.median(), "n_checadores_p90": k.quantile(0.9),
           "n_checadores_p95": k.quantile(0.95), "n_checadores_p99": k.quantile(0.99), "n_checadores_max": k.max(),
           "checadores_extras_media": np.maximum(k - config.FC_GRUPO_INICIAL, 0).mean()}
    for r in ROTULOS:
        lin[f"n_{r}"] = int((df["rotulo"] == r).sum())
    lin["limiarScore_final_media"] = df["limiarScore"].mean()
    lin["coScoreMedio_final_media"] = df["coScoreMedio"].mean()
    acc = popul.accScore()
    lin.update({"accScore_final_media": acc.mean(), "accScore_final_dp": acc.std(ddof=1),
                "accScore_final_min": acc.min(), "accScore_final_max": acc.max(),
                "coScore_final_media": popul.coScore.mean(), "coScore_final_dp": popul.coScore.std(ddof=1),
                "coScore_final_min": popul.coScore.min(), "coScore_final_max": popul.coScore.max(),
                "participacoes_media": popul.participacoes.mean(), "participacoes_dp": popul.participacoes.std(ddof=1)})
    return lin


def checadores_finais(popul, rep, modelo):
    return pd.DataFrame({
        "repeticao": rep, "modelo": modelo.id, "checador": np.arange(len(popul.yrsScore)),
        "yrsScore": popul.yrsScore, "orgScore": popul.orgScore, "participacoes": popul.participacoes,
        "votos_avaliados": popul.total, "votos_corretos": popul.corretos, "accScore": popul.accScore(),
        "coScore": popul.coScore,
    })


def distribuicao_k(df, rep, modelo):
    d = df["n_checadores"].value_counts().sort_index()
    return pd.DataFrame({"repeticao": rep, "modelo": modelo.id, "n_checadores": d.index.astype(int),
                         "n_noticias": d.to_numpy()})


# ---- execução -------------------------------------------------------------------
def executar(dir_base=None, n_noticias=None, n_repeticoes=None, n_checadores=None, progresso=False):
    n_not = n_noticias or config.FC_N_NOTICIAS
    n_rep = n_repeticoes or config.FC_N_REPETICOES
    n_chec = n_checadores or config.FC_N_CHECADORES
    if n_chec < config.FC_GRUPO_INICIAL:
        raise ValueError("A população precisa ter pelo menos FC_GRUPO_INICIAL checadores.")
    if not 1 <= config.FC_VOTOS_PRIMEIRA_VERIFICACAO <= config.FC_GRUPO_INICIAL:
        raise ValueError("FC_VOTOS_PRIMEIRA_VERIFICACAO deve estar entre 1 e FC_GRUPO_INICIAL.")
    saida = dir_simulacao(NOME, dir_base)
    modelos = modelos_fluxo()
    rep_det = config.FC_REPETICAO_DETALHADA

    resumos, finais, dist, noticias_det, evol_det, seeds = [], [], [], [], [], {}
    for rep in range(n_rep):
        seeds[rep] = {"populacao": config.descrever_seed(NOME, rep, FLUXO_POPULACAO),
                      "noticias": config.descrever_seed(NOME, rep, FLUXO_NOTICIAS)}
        pop = sortear_populacao(config.gerador(NOME, rep, FLUXO_POPULACAO), n_chec)
        noticias = sortear_noticias(config.gerador(NOME, rep, FLUXO_NOTICIAS), n_not, n_chec)
        for m in modelos:
            detalhar = rep == rep_det
            df, evol, popul = simular_modelo(m, pop, noticias, detalhar=detalhar)
            resumos.append(resumir(df, popul, rep, m))
            finais.append(checadores_finais(popul, rep, m))
            dist.append(distribuicao_k(df, rep, m))
            if detalhar:
                noticias_det.append(df)
                evol_det.append(evol)
            if progresso:
                print(f"    repetição {rep + 1}/{n_rep}, {m.id}: k médio {df['n_checadores'].mean():.2f}", flush=True)

    resumo = pd.DataFrame(resumos)
    salvar_csv(resumo, saida, "resumo_repeticoes")
    salvar_csv(pd.concat(dist, ignore_index=True), saida, "distribuicao_n_checadores")
    salvar_csv(pd.concat(finais, ignore_index=True), saida, "checadores_finais")
    salvar_csv(pd.concat(noticias_det, ignore_index=True), saida, "noticias")
    salvar_csv(pd.concat(evol_det, ignore_index=True), saida, "evolucao_checadores")

    medias = resumo.groupby("modelo", sort=False)[["taxa_conclusao_primeira_verificacao",
                                                   "taxa_conclusao_grupo_inicial", "taxa_esgotamento",
                                                   "n_checadores_media"]].mean()
    salvar_metadados(saida, NOME, {
        "n_noticias": n_not, "n_repeticoes": n_rep, "n_checadores": n_chec,
        "grupo_inicial": config.FC_GRUPO_INICIAL,
        "votos_primeira_verificacao": config.FC_VOTOS_PRIMEIRA_VERIFICACAO, "noticias_por_mes": config.FC_NOTICIAS_POR_MES,
        "janela_freq_meses": config.FC_JANELA_FREQ_MESES, "accScore_inicial": config.FC_ACCSCORE_INICIAL,
        "accScore_escala": config.FC_ACCSCORE_ESCALA, "h": config.H_REFERENCIA,
        "Rs_referencia": config.RS_REFERENCIA, "modelos": [m.id for m in modelos],
        "repeticao_detalhada": rep_det, "intervalo_evolucao": config.FC_INTERVALO_EVOLUCAO,
        "modo_limiares": "padrao (especificação, sem arredondamento)",
    }, resumo={"medias_entre_repeticoes": medias.to_dict(orient="index")}, seed={"por_repeticao": seeds})
    return saida


if __name__ == "__main__":
    print(f"Fluxo completo salvo em {executar(progresso=True)}")
