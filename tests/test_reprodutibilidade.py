"""Rodar tudo duas vezes (execução reduzida) deve produzir dados idênticos."""
import importlib.util
from pathlib import Path

import numpy as np

from ic_data_models import config

RAIZ = Path(__file__).resolve().parents[1]


def _carregar_rodar_tudo():
    spec = importlib.util.spec_from_file_location("rodar_tudo", RAIZ / "scripts" / "rodar_tudo.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _arquivos(d):
    return {p.relative_to(d).as_posix(): p.read_bytes() for p in sorted(Path(d).rglob("*")) if p.is_file()}


def test_rodar_tudo_duas_vezes_identico(tmp_path):
    rt = _carregar_rodar_tudo()
    a, b = tmp_path / "a", tmp_path / "b"
    rt.main(["--reduzido", "--dir-resultados", str(a)])                       # simulações + figuras + tabelas
    rt.main(["--reduzido", "--sem-figuras", "--dir-resultados", str(b)])
    fa, fb = _arquivos(a / "dados"), _arquivos(b / "dados")
    assert fa.keys() == fb.keys() and len(fa) > 0
    diferentes = [k for k in fa if fa[k] != fb[k]]
    assert not diferentes, f"arquivos diferentes entre execuções: {diferentes}"
    ta, tb = _arquivos(a / "tabelas"), _arquivos(b / "tabelas")
    assert ta == tb
    # todas as figuras foram geradas em PNG e PDF
    figs = {p.stem for p in (a / "figuras").glob("*.png")}
    assert figs == {p.stem for p in (a / "figuras").glob("*.pdf")}
    assert len(figs) == 23


def test_geradores_independentes():
    """Cada simulação tem seu próprio fluxo: mudar uma não altera as outras."""
    x1 = config.gerador("e2").random(5)
    _ = config.gerador("s1", 0).random(1000)
    x2 = config.gerador("e2").random(5)
    np.testing.assert_array_equal(x1, x2)
    assert not np.array_equal(config.gerador("e2").random(5), config.gerador("s1", 0).random(5))
