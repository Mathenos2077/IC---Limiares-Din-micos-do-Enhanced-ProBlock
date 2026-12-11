"""
S1 — Coerência (SIFC + MME).

Valida o caminho accuracyLevel/confidenceScore → coScoreAv → coScore.

1. Mapa do SIFC numa grade fina de accuracyLevel × confidenceScore e nos 15 pontos das regras.
2. Perfis de checadores (``config.S1_PERFIS_BASE`` e ``config.S1_PERFIS_MUDANCA``): em cada
   avaliação, accuracyLevel ∈ {0; 0,25; 0,5; 0,75; 1} e confidenceScore ∈ {0; 0,5; 1} são
   sorteados de forma independente com as probabilidades do perfil, e o coScoreAv é o valor
   do SIFC nesse ponto (como as entradas são discretas, ele vem da tabela dos 15 pontos).
3. Para cada perfil: ``S1_N_REPETICOES`` repetições de ``S1_N_AVALIACOES`` avaliações, com a
   mesma sequência de sorteios para todos os h (números aleatórios comuns).
4. Métricas: média e percentis do coScore ao longo do tempo; valor estacionário; nos perfis
   com mudança, avaliações até cruzar 0,5 depois da mudança.

Uso: ``python -m ic_data_models.simulacoes.s1_coerencia_mme``
"""
import numpy as np
import pandas as pd

from ic_data_models import config
from ic_data_models.modelo import mme, sifc
from ic_data_models.modelo.pertinencia import CONJUNTOS
from ic_data_models.simulacoes._io import dir_simulacao, salvar_csv, salvar_metadados

NOME = "s1"
PERCENTIS = (5, 25, 50, 75, 95)


def mapa_sifc(n=101):
    """coScoreAv bruto e normalizado numa grade n × n."""
    x = np.linspace(0, 1, n)
    A, C = np.meshgrid(x, x, indexing="ij")
    bruto = sifc.coScoreAv(A, C, normalizar=False)
    s, zmin, zmax = sifc.sistema_sifc()
    return pd.DataFrame({
        "accuracyLevel": A.ravel(), "confidenceScore": C.ravel(),
        "coScoreAv_bruto": bruto.ravel(), "coScoreAv_normalizado": ((bruto - zmin) / (zmax - zmin)).ravel(),
    })


def pontos_regras():
    """Tabela dos 15 pontos das regras."""
    linhas = []
    bruto = sifc.tabela_pontos_regras(normalizar=False)
    norm = sifc.tabela_pontos_regras(normalizar=True)
    for i, acc in enumerate(config.S1_VALORES_ACCURACY):
        for j, conf in enumerate(config.S1_VALORES_CONFIDENCE):
            linhas.append({
                "regra": 3 * i + j + 1,
                "accuracyLevel": acc, "confidenceScore": conf,
                "conjunto_accuracyLevel": CONJUNTOS["accuracyLevel"][i],
                "conjunto_confidenceScore": CONJUNTOS["confidenceScore"][j],
                "conjunto_coScoreAv": CONJUNTOS["coScoreAv"][sifc.REGRAS_SIFC[i][j]],
                "coScoreAv_bruto": bruto[i, j], "coScoreAv_normalizado": norm[i, j],
            })
    return pd.DataFrame(linhas)


def _probabilidades_fase(perfil, n_aval):
    """Lista de (inicio, fim, perfil_base) cobrindo as n_aval avaliações."""
    if perfil in config.S1_PERFIS_BASE:
        return [(0, n_aval, perfil)]
    antes, depois, t_mud = config.S1_PERFIS_MUDANCA[perfil]
    return [(0, t_mud, antes), (t_mud, n_aval, depois)]


def sortear_coScoreAv(perfil, rng, n_aval, n_rep, tabela):
    """Matriz (n_rep, n_aval) de coScoreAv do perfil."""
    idx_acc = np.empty((n_rep, n_aval), dtype=int)
    idx_conf = np.empty((n_rep, n_aval), dtype=int)
    for ini, fim, base in _probabilidades_fase(perfil, n_aval):
        p = config.S1_PERFIS_BASE[base]
        idx_acc[:, ini:fim] = rng.choice(5, size=(n_rep, fim - ini), p=p["accuracyLevel"])
        idx_conf[:, ini:fim] = rng.choice(3, size=(n_rep, fim - ini), p=p["confidenceScore"])
    return tabela[idx_acc, idx_conf]


def media_teorica(base, tabela):
    """E[coScoreAv] de um perfil base = valor estacionário da MME."""
    p = config.S1_PERFIS_BASE[base]
    return float(np.asarray(p["accuracyLevel"]) @ tabela @ np.asarray(p["confidenceScore"]))


def _cruzamento(traj, t_mud, sentido):
    """
    Avaliações após a mudança até o coScore cruzar 0,5.

    :param traj: (n_rep, T + 1)
    :param sentido: "desce" (piora) ou "sobe" (melhora)
    :return: array (n_rep,) com o nº de avaliações (NaN se não cruzar)
    """
    pos = traj[:, t_mud + 1:]
    cruzou = pos < 0.5 if sentido == "desce" else pos > 0.5
    k = np.where(cruzou.any(axis=1), cruzou.argmax(axis=1) + 1, np.nan)
    return k


def executar(dir_base=None, n_avaliacoes=None, n_repeticoes=None, valores_h=None, n_grade=101):
    n_aval = n_avaliacoes or config.S1_N_AVALIACOES
    n_rep = n_repeticoes or config.S1_N_REPETICOES
    valores_h = tuple(valores_h or config.VALORES_H)
    saida = dir_simulacao(NOME, dir_base)

    mapa = mapa_sifc(n_grade)
    pontos = pontos_regras()
    salvar_csv(mapa, saida, "mapa_sifc")
    salvar_csv(pontos, saida, "pontos_sifc")

    tabela = sifc.tabela_pontos_regras()   # com a normalização de config
    traj_linhas, est_linhas, cruz_linhas = [], [], []
    seeds = {}
    t = np.arange(n_aval + 1)
    janela = min(config.S1_JANELA_ESTACIONARIA, n_aval)

    for idx, perfil in enumerate(config.S1_ORDEM_PERFIS):
        rng = config.gerador(NOME, idx)
        seeds[perfil] = config.descrever_seed(NOME, idx)
        av = sortear_coScoreAv(perfil, rng, n_aval, n_rep, tabela)
        fases = _probabilidades_fase(perfil, n_aval)
        for h in valores_h:
            traj = mme.trajetoria_coScore(av, h)
            pct = np.percentile(traj, PERCENTIS, axis=0)
            df = pd.DataFrame({"perfil": perfil, "h": h, "avaliacao": t, "media": traj.mean(axis=0)})
            for p, v in zip(PERCENTIS, pct):
                df[f"p{p}"] = v
            traj_linhas.append(df)

            # Valor estacionário de cada fase: média das últimas `janela` avaliações da fase
            for fase, (ini, fim, base) in enumerate(fases):
                w = min(janela, fim - ini)
                ultimos = traj[:, fim - w + 1:fim + 1]
                est_linhas.append({
                    "perfil": perfil, "h": h, "fase": fase + 1, "perfil_fase": base,
                    "avaliacoes": f"{ini + 1}-{fim}", "janela": w,
                    "coScore_estacionario": ultimos.mean(),
                    "coScore_p5": np.percentile(ultimos.mean(axis=1), 5),
                    "coScore_p95": np.percentile(ultimos.mean(axis=1), 95),
                    "esperanca_coScoreAv": media_teorica(base, tabela),
                })

            if perfil in config.S1_PERFIS_MUDANCA:
                antes, depois, t_mud = config.S1_PERFIS_MUDANCA[perfil]
                m_a, m_b = media_teorica(antes, tabela), media_teorica(depois, tabela)
                sentido = "desce" if m_b < m_a else "sobe"
                k = _cruzamento(traj, t_mud, sentido)
                k_media = _cruzamento(traj.mean(axis=0, keepdims=True), t_mud, sentido)[0]
                # Esperança exata da MME: E[c_t] = m + (E[c_ini] - m)(1 - α)^t
                a = mme.alpha(h)
                c_mud = m_a + (config.COSCORE_INICIAL - m_a) * (1 - a) ** t_mud
                razao = (c_mud - m_b) / (0.5 - m_b)
                k_teo = h * np.log2(razao) if razao > 1 else np.nan
                cruz_linhas.append({
                    "perfil": perfil, "h": h, "avaliacao_mudanca": t_mud,
                    "coScore_medio_na_mudanca": traj[:, t_mud].mean(),
                    "cruzamento_trajetoria_media": k_media,
                    "cruzamento_teorico": k_teo,
                    "cruzamento_mediana": np.nanmedian(k) if np.isfinite(k).any() else np.nan,
                    "cruzamento_p5": np.nanpercentile(k, 5) if np.isfinite(k).any() else np.nan,
                    "cruzamento_p95": np.nanpercentile(k, 95) if np.isfinite(k).any() else np.nan,
                    "fracao_que_cruza": np.isfinite(k).mean(),
                    "fracao_ja_cruzada_na_mudanca": (traj[:, t_mud] < 0.5).mean() if sentido == "desce"
                    else (traj[:, t_mud] > 0.5).mean(),
                    "razao_cruzamento_h": k_media / h,
                })

    trajetorias = pd.concat(traj_linhas, ignore_index=True)
    estacionarios = pd.DataFrame(est_linhas)
    cruzamentos = pd.DataFrame(cruz_linhas)
    salvar_csv(trajetorias, saida, "trajetorias")
    salvar_csv(estacionarios, saida, "estacionarios")
    salvar_csv(cruzamentos, saida, "cruzamentos")

    resumo = {
        "coScoreAv_normalizado_min_grade": float(mapa["coScoreAv_normalizado"].min()),
        "coScoreAv_normalizado_max_grade": float(mapa["coScoreAv_normalizado"].max()),
        "coScoreAv_bruto_min_grade": float(mapa["coScoreAv_bruto"].min()),
        "coScoreAv_bruto_max_grade": float(mapa["coScoreAv_bruto"].max()),
    }
    salvar_metadados(saida, NOME, {
        "n_avaliacoes": n_aval, "n_repeticoes": n_rep, "valores_h": valores_h, "n_grade_mapa": n_grade,
        "perfis_base": config.S1_PERFIS_BASE, "perfis_mudanca": config.S1_PERFIS_MUDANCA,
        "valores_accuracyLevel": config.S1_VALORES_ACCURACY,
        "valores_confidenceScore": config.S1_VALORES_CONFIDENCE,
        "janela_estacionaria": janela, "percentis": PERCENTIS,
    }, resumo=resumo, seed={"por_perfil": seeds})
    return saida


if __name__ == "__main__":
    print(f"S1 salvo em {executar()}")
