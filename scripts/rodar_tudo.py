"""
Roda as simulações, as figuras e as tabelas do relatório.

Exemplos (na raiz do repositório, com o .venv ativo):
    python scripts/rodar_tudo.py                    # tudo (simulações + figuras + tabelas)
    python scripts/rodar_tudo.py --somente-figuras  # só refaz as figuras a partir de resultados/dados
    python scripts/rodar_tudo.py --somente-tabelas  # só refaz as tabelas
    python scripts/rodar_tudo.py --sem-figuras      # simulações + tabelas
    python scripts/rodar_tudo.py --sem-fluxo-completo   # pula a simulação do fluxo completo (~35 min)
    python scripts/rodar_tudo.py --reduzido --dir-resultados resultados/_tmp   # execução rápida (teste)
"""
import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ic_data_models import config  # noqa: E402
from ic_data_models.figuras import fig_e, fig_fluxo, fig_pertinencia, fig_s1, fig_s2  # noqa: E402
from ic_data_models.simulacoes import (  # noqa: E402
    e1_cenarios_ic, e2_simulacao_aleatoria, e3_verificacao_enhanced, fluxo_completo_ld, s1_coerencia_mme,
    s2_superficie_siflc)
from ic_data_models.tabelas import gerar_tabelas  # noqa: E402

# Parâmetros da execução reduzida (usada no teste de reprodutibilidade)
REDUZIDO = {
    "s1": {"n_avaliacoes": 120, "n_repeticoes": 10, "valores_h": (5, 10)},
    "s2": {"n_grade": 21},
    "e2": {"n_rodadas": 100},
    "fluxo": {"n_noticias": 60, "n_repeticoes": 2, "n_checadores": 15},
}


def _etapa(nome, f, *a, **k):
    t = time.perf_counter()
    r = f(*a, **k)
    print(f"  {nome:<28s} {time.perf_counter() - t:6.1f} s")
    return r


def rodar_simulacoes(dir_dados=None, reduzido=False, fluxo_completo=True):
    p = REDUZIDO if reduzido else {"s1": {}, "s2": {}, "e2": {}, "fluxo": {}}
    print("Simulações:")
    _etapa("S1 coerência (SIFC + MME)", s1_coerencia_mme.executar, dir_dados, **p["s1"])
    _etapa("S2 superfície do SIFLC", s2_superficie_siflc.executar, dir_dados, **p["s2"])
    _etapa("E1 cenários do IC", e1_cenarios_ic.executar, dir_dados)
    _etapa("E2 simulação aleatória", e2_simulacao_aleatoria.executar, dir_dados, **p["e2"])
    _etapa("E3 verificação Enhanced", e3_verificacao_enhanced.executar, dir_dados)
    if fluxo_completo:
        _etapa("Fluxo completo (LD)", fluxo_completo_ld.executar, dir_dados, progresso=not reduzido, **p["fluxo"])


def rodar_figuras(dir_dados=None, dir_figuras=None):
    print("Figuras:")
    for nome, mod in (("funções de pertinência", fig_pertinencia), ("S1", fig_s1), ("S2", fig_s2),
                      ("E1/E2", fig_e), ("Fluxo completo", fig_fluxo)):
        _etapa(nome, mod.gerar, dir_dados, dir_figuras)


def rodar_tabelas(dir_dados=None, dir_tabelas=None):
    print("Tabelas:")
    _etapa("todas", gerar_tabelas.gerar, dir_dados, dir_tabelas)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--somente-simulacoes", action="store_true")
    g.add_argument("--somente-figuras", action="store_true")
    g.add_argument("--somente-tabelas", action="store_true")
    ap.add_argument("--sem-figuras", action="store_true")
    ap.add_argument("--sem-fluxo-completo", action="store_true",
                    help="não roda a simulação do fluxo completo (usa os dados já gravados)")
    ap.add_argument("--reduzido", action="store_true", help="execução rápida com parâmetros reduzidos")
    ap.add_argument("--dir-resultados", type=Path, default=None,
                    help=f"pasta de saída (padrão: {config.DIR_RESULTADOS})")
    a = ap.parse_args(argv)

    base = a.dir_resultados or config.DIR_RESULTADOS
    dados, figuras, tabelas = base / "dados", base / "figuras", base / "tabelas"
    t0 = time.perf_counter()
    so = a.somente_simulacoes or a.somente_figuras or a.somente_tabelas
    if a.somente_simulacoes or not so:
        rodar_simulacoes(dados, a.reduzido, not a.sem_fluxo_completo)
    if a.somente_figuras or (not so and not a.sem_figuras):
        rodar_figuras(dados, figuras)
    if a.somente_tabelas or not so:
        rodar_tabelas(dados, tabelas)
    print(f"Concluído em {time.perf_counter() - t0:.1f} s. Resultados em {base}")


if __name__ == "__main__":
    main()
