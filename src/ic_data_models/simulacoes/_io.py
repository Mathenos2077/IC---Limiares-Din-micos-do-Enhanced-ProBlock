"""
Gravação dos resultados das simulações.

Cada simulação grava, em ``resultados/dados/<simulacao>/``, arquivos CSV e um
``metadados.json`` com a seed, os parâmetros e as versões das bibliotecas.
Não há carimbo de data/hora: duas execuções com os mesmos parâmetros produzem
arquivos idênticos byte a byte.
"""
import json
import platform
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

import numpy as np
import pandas as pd

from ic_data_models import config

FORMATO_FLOAT = "%.12g"


def dir_simulacao(nome, dir_base=None):
    d = Path(dir_base or config.DIR_DADOS) / nome
    d.mkdir(parents=True, exist_ok=True)
    return d


def salvar_csv(df, diretorio, nome):
    caminho = Path(diretorio) / f"{nome}.csv"
    df.to_csv(caminho, index=False, float_format=FORMATO_FLOAT, lineterminator="\n", encoding="utf-8")
    return caminho


def ler_csv(simulacao, nome, dir_base=None):
    return pd.read_csv(Path(dir_base or config.DIR_DADOS) / simulacao / f"{nome}.csv", encoding="utf-8")


def ler_metadados(simulacao, dir_base=None):
    with open(Path(dir_base or config.DIR_DADOS) / simulacao / "metadados.json", encoding="utf-8") as f:
        return json.load(f)


def _versao(pacote):
    try:
        return version(pacote)
    except PackageNotFoundError:
        return None


def _serializavel(obj):
    if isinstance(obj, dict):
        return {str(k): _serializavel(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_serializavel(v) for v in obj]
    if isinstance(obj, np.generic):
        return obj.item()
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, Path):
        return obj.as_posix()
    return obj


def metadados_modelo():
    """Configuração do modelo vigente (para registro junto aos resultados)."""
    return {
        "METODO_CENTROIDE": config.METODO_CENTROIDE,
        "N_PONTOS_UNIVERSO": config.N_PONTOS_UNIVERSO,
        "NORMALIZAR_COSCOREAV": config.NORMALIZAR_COSCOREAV,
        "NORMALIZAR_LIMIARSCORE": config.NORMALIZAR_LIMIARSCORE,
        "COSCORE_INICIAL": config.COSCORE_INICIAL,
    }


def salvar_metadados(diretorio, simulacao, parametros, resumo=None, seed=None):
    meta = {
        "simulacao": simulacao,
        "seed": seed,
        "parametros": parametros,
        "modelo": metadados_modelo(),
        "resumo": resumo or {},
        "ambiente": {
            "python": platform.python_version(),
            **{p: _versao(p) for p in ("numpy", "scipy", "pandas", "scikit-fuzzy", "matplotlib")},
        },
    }
    caminho = Path(diretorio) / "metadados.json"
    with open(caminho, "w", encoding="utf-8", newline="\n") as f:
        json.dump(_serializavel(meta), f, ensure_ascii=False, indent=2, sort_keys=False)
        f.write("\n")
    return caminho
