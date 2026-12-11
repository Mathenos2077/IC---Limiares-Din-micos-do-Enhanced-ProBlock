"""
Estilo comum das figuras do relatório.

- PNG 300 dpi + PDF vetorial; largura padrão de 16 cm (\\textwidth de A4 com margens
  de 2,5 cm), fonte de 11 pt.
- Sem título dentro da figura (o título vai no \\caption).
- Decimais com vírgula nos eixos.
- Paletas amigáveis a daltônicos (validadas com o validador da skill de dataviz):
  * categórica: ordem fixa, nunca reciclada;
  * sequencial/ordinal: um só tom (azul), do claro ao escuro;
  * divergente (conclusões e diferenças): vermelho ↔ azul com meio cinza.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

from ic_data_models import config  # noqa: E402

LARGURA = 6.3          # polegadas (16 cm)
FONTE = 11

# Tinta e moldura
TINTA = "#191919"
TINTA_2 = "#666666"
GRADE = "#e7e7e7"
EIXO = "#c2c2c2"
FUNDO = "#ffffff"

# Categórica (ordem fixa)
CATEGORICA = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]

# Sequencial azul (degraus 100 → 700)
AZUL = ["#cce3fd", "#b6d5f8", "#9dc8f7", "#84b9f3", "#6aabf1", "#519ced", "#338ced", "#257de0",
        "#2370cd", "#1b64be", "#1757ac", "#0f4a96", "#0e3d7e"]
CMAP_SEQ = LinearSegmentedColormap.from_list("azul_seq", AZUL)

# Divergente vermelho ↔ cinza ↔ azul
VERMELHO = ["#7a1214", "#a51d1f", "#ec6a6b", "#f6b3b3"]
CINZA_MEIO = "#efefef"
CMAP_DIV = LinearSegmentedColormap.from_list(
    "verm_azul", ["#7a1214", "#a51d1f", "#ec6a6b", "#f6b3b3", CINZA_MEIO, "#9dc8f7", "#519ced", "#1757ac", "#0e3d7e"])

# Conclusões (−2 … 2): divergente, inconclusivo em cinza
CORES_CONCLUSAO = {-2: "#a51d1f", -1: "#ec6a6b", 0: "#e6e6e6", 1: "#519ced", 2: "#0e3d7e"}
TEXTO_SOBRE_CONCLUSAO = {-2: "#ffffff", -1: TINTA, 0: TINTA, 1: TINTA, 2: "#ffffff"}


def ordinal(n):
    """n cores ordinais do azul (do degrau 250 ao 700; o mais claro ainda contrasta 2:1)."""
    idx = np.linspace(3, len(AZUL) - 1, n).round().astype(int)
    return [AZUL[i] for i in idx]


def tracejados(n):
    """Alterna sólido/tracejado entre conjuntos vizinhos (codificação secundária)."""
    return ["-" if i % 2 == 0 else (0, (5, 2)) for i in range(n)]


def aplicar():
    plt.rcParams.update({
        "font.size": FONTE, "axes.labelsize": FONTE, "xtick.labelsize": FONTE - 1, "ytick.labelsize": FONTE - 1,
        "legend.fontsize": FONTE - 1, "font.family": "DejaVu Sans",
        "text.color": TINTA, "axes.labelcolor": TINTA, "xtick.color": TINTA_2, "ytick.color": TINTA_2,
        "axes.edgecolor": EIXO, "axes.linewidth": 0.8, "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRADE, "grid.linewidth": 0.6, "axes.axisbelow": True,
        "axes.facecolor": FUNDO, "figure.facecolor": FUNDO,
        "lines.linewidth": 2.0, "lines.markersize": 6,
        "legend.frameon": False,
        "savefig.dpi": 300, "savefig.bbox": "tight", "savefig.pad_inches": 0.03,
        "pdf.fonttype": 42, "ps.fonttype": 42, "svg.hashsalt": "ic", "pdf.compression": 6,
        "axes.formatter.use_mathtext": False,
    })


def num(v, casas=None):
    """Número com vírgula decimal."""
    s = f"{v:g}" if casas is None else f"{v:.{casas}f}"
    return s.replace("-", "−").replace(".", ",")


_FMT = FuncFormatter(lambda v, _p: num(round(v, 10)))


def virgula(ax, x=True, y=True):
    if x:
        ax.xaxis.set_major_formatter(_FMT)
    if y:
        ax.yaxis.set_major_formatter(_FMT)


def virgula_colorbar(cb):
    cb.ax.yaxis.set_major_formatter(_FMT)


def cor_texto(rgba):
    """Tinta legível sobre uma cor de fundo."""
    r, g, b = rgba[:3]
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return TINTA if lum > 0.55 else "#ffffff"


def salvar(fig, nome, dir_saida=None):
    d = Path(dir_saida or config.DIR_FIGURAS)
    d.mkdir(parents=True, exist_ok=True)
    meta_pdf = {"Creator": "ic_data_models", "Producer": "matplotlib", "CreationDate": None, "ModDate": None}
    fig.savefig(d / f"{nome}.png", metadata={"Software": "ic_data_models"})
    fig.savefig(d / f"{nome}.pdf", metadata=meta_pdf)
    plt.close(fig)
    return d / f"{nome}.png"
