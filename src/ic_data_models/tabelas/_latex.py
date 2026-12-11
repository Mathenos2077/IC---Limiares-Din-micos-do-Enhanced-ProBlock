"""
Exportação de tabelas: CSV (separador ';' e vírgula decimal) e LaTeX (booktabs).

O .tex contém apenas o ambiente ``tabular`` (sem ``table``/``caption``), para ser
usado com ``\\input{}`` dentro de um ``table`` do relatório. Requer
``\\usepackage{booktabs}``.
"""
import math
from pathlib import Path

import pandas as pd

from ic_data_models import config

_ESCAPE = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_",
           "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}


RS = "$R_s$"   # parâmetro do IC V4 nos rótulos (mathtext no matplotlib, math no LaTeX)


def escapar(s):
    """Escapa texto para LaTeX, preservando o símbolo $R_s$ dos rótulos dos modelos."""
    partes = str(s).split(RS)
    return RS.join("".join(_ESCAPE.get(c, c) for c in p) for p in partes)


def num(v, casas=4, pct=False):
    """Número com vírgula decimal (e sinal de menos tipográfico no LaTeX)."""
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "--"
    s = f"{v:.{casas}f}".replace(".", ",")
    if s.startswith("-"):
        s = "$-$" + s[1:]
    return s + (r"\%" if pct else "")


def inteiro(v):
    return f"{int(v):,}".replace(",", ".")


_SIMBOLOS = {"→": r"$\to$", "×": r"$\times$", "↔": r"$\leftrightarrow$", "−": "$-$"}


def _simbolos(s):
    for k, v in _SIMBOLOS.items():
        s = s.replace(k, v)
    return s


def tabular(linhas, cabecalho, alinhamento, notas=None, cmidrules=None):
    """
    :param linhas: lista de listas de strings já formatadas (em LaTeX)
    :param cabecalho: lista de strings (em LaTeX) ou lista de listas (várias linhas de cabeçalho)
    :param cmidrules: lista de (coluna_inicial, coluna_final), inseridos após a 1ª linha do cabeçalho
    """
    cab = cabecalho if isinstance(cabecalho[0], list) else [cabecalho]
    out = []
    if notas:
        out += [f"% {n}" for n in notas]
    out.append(rf"\begin{{tabular}}{{{alinhamento}}}")
    out.append(r"\toprule")
    for i, c in enumerate(cab):
        out.append(_simbolos(" & ".join(c)) + r" \\")
        if i == 0 and cmidrules:
            out.append(" ".join(rf"\cmidrule(lr){{{a}-{b}}}" for a, b in cmidrules))
    out.append(r"\midrule")
    for lin in linhas:
        out.append(_simbolos(" & ".join(lin)) + r" \\")
    out.append(r"\bottomrule")
    out.append(r"\end{tabular}")
    return "\n".join(out) + "\n"


def salvar(df_csv, tex, nome, dir_saida=None):
    d = Path(dir_saida or config.DIR_TABELAS)
    d.mkdir(parents=True, exist_ok=True)
    df_csv.to_csv(d / f"{nome}.csv", sep=";", decimal=",", index=False, encoding="utf-8",
                  lineterminator="\n", float_format="%.6g")
    with open(d / f"{nome}.tex", "w", encoding="utf-8", newline="\n") as f:
        f.write(tex)
    return d / f"{nome}.tex"


def para_df(linhas_brutas, colunas):
    return pd.DataFrame(linhas_brutas, columns=colunas)
