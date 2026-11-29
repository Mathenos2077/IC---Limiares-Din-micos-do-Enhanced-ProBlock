"""
Inferência de Mamdani para sistemas de 2 entradas (SIFC e SIFLC).

- E (antecedentes): mínimo
- Implicação: mínimo (corte do conjunto de saída na força da regra)
- Agregação: máximo
- Defuzzificação: centroide (ver ``config.METODO_CENTROIDE``)

O método "skfuzzy" reproduz exatamente o algoritmo do scikit-fuzzy 0.5.0
(``ControlSystemSimulation``), conferido em ``tests/test_mamdani.py``:

1. pertinência das entradas por interpolação linear das curvas amostradas no
   universo (``skfuzzy.interp_membership``), com as entradas limitadas a [0, 1];
2. força de cada conjunto de saída = máximo das forças das regras que o usam;
3. universo de saída reamostrado com os pontos em que cada conjunto cruza o seu
   nível de corte (``_interp_universe_fast``);
4. centroide por integração com trapézios (``skfuzzy.defuzzify.centroid``).

O método "discreto" usa a pertinência exata das gaussianas nas entradas e a
soma discreta z* = Σ z·μ(z) / Σ μ(z) nos pontos do universo.
"""
import numpy as np

from ic_data_models import config
from ic_data_models.modelo.pertinencia import pertinencias, universo

METODOS = ("skfuzzy", "discreto")
_EPS = np.finfo(float).eps


def centroide_trapezios(x, mfx):
    """Centroide do scikit-fuzzy (``skfuzzy.defuzzify.centroid``), vetorizado."""
    x = np.asarray(x, dtype=float)
    mfx = np.asarray(mfx, dtype=float)
    if len(x) == 1:
        return x[0] * mfx[0] / max(mfx[0], _EPS)
    x1, x2, y1, y2 = x[:-1], x[1:], mfx[:-1], mfx[1:]
    dx = x2 - x1
    valido = ~(((y1 == 0.0) & (y2 == 0.0)) | (x1 == x2))
    retangulo = y1 == y2
    sobe = (y1 == 0.0) & (y2 != 0.0)
    desce = (y2 == 0.0) & (y1 != 0.0)
    with np.errstate(divide="ignore", invalid="ignore"):
        geral_m = (2.0 / 3.0 * dx * (y2 + 0.5 * y1)) / (y1 + y2) + x1
    momento = np.where(retangulo, 0.5 * (x1 + x2),
                       np.where(sobe, 2.0 / 3.0 * dx + x1,
                                np.where(desce, 1.0 / 3.0 * dx + x1, geral_m)))
    area = np.where(retangulo, dx * y1,
                    np.where(sobe, 0.5 * dx * y2,
                             np.where(desce, 0.5 * dx * y1, 0.5 * dx * (y1 + y2))))
    momento = np.where(valido, momento, 0.0)
    area = np.where(valido, area, 0.0)
    return float(np.sum(momento * area) / max(np.sum(area), _EPS))


def _pontos_de_corte(x, xmf, y):
    """``skfuzzy.fuzzymath.fuzzy_ops._interp_universe_fast``."""
    if y == 0.0:
        idx = np.where(np.diff(xmf > y))[0]
    else:
        idx = np.where(np.diff(xmf >= y))[0]
    return x[idx] + (y - xmf[idx]) * (x[idx + 1] - x[idx]) / (xmf[idx + 1] - xmf[idx])


class SistemaMamdani:
    """
    Sistema fuzzy de 2 entradas com base de regras completa.

    :param entrada1, entrada2, saida: nomes das variáveis (chaves de ``pertinencia.CONJUNTOS``)
    :param regras: matriz (n1, n2) com o índice do conjunto de saída de cada regra;
        regras[i][j] = saída da regra "entrada1 é conjunto i E entrada2 é conjunto j".
    """

    def __init__(self, entrada1, entrada2, saida, regras, n_pontos=None, metodo=None):
        self.metodo = metodo or config.METODO_CENTROIDE
        if self.metodo not in METODOS:
            raise ValueError(f"Método de centroide '{self.metodo}' desconhecido. Use {METODOS}.")
        self.entrada1, self.entrada2, self.saida = entrada1, entrada2, saida
        self.n_pontos = n_pontos or config.N_PONTOS_UNIVERSO
        self.U = universo(self.n_pontos)
        self.mf1 = pertinencias(entrada1, self.U)
        self.mf2 = pertinencias(entrada2, self.U)
        self.mfz = pertinencias(saida, self.U)
        self.regras = np.asarray(regras, dtype=int)
        if self.regras.shape != (len(self.mf1), len(self.mf2)):
            raise ValueError("A matriz de regras deve ter forma (n1, n2).")
        # Conjuntos de saída sem nenhuma regra são ignorados (como no skfuzzy).
        self.saidas_usadas = np.unique(self.regras)

    # ------------------------------------------------------------------
    def _fuzzificar(self, variavel, mf_amostrada, x):
        if self.metodo == "skfuzzy":
            x = np.clip(x, self.U[0], self.U[-1])
            return np.stack([np.interp(x, self.U, m, left=0.0, right=0.0) for m in mf_amostrada])
        return pertinencias(variavel, x)

    def forcas(self, x1, x2):
        """Força (nível de corte) de cada conjunto de saída usado. Forma (n_saidas_usadas, S)."""
        m1 = self._fuzzificar(self.entrada1, self.mf1, x1)
        m2 = self._fuzzificar(self.entrada2, self.mf2, x2)
        w = np.fmin(m1[:, None, :], m2[None, :, :])            # (n1, n2, S)
        return np.stack([w[self.regras == k].max(axis=0) for k in self.saidas_usadas])

    def _defuzz_skfuzzy(self, cortes):
        U = self.U
        mfz = self.mfz[self.saidas_usadas]
        saida = np.empty(cortes.shape[1])
        for s in range(cortes.shape[1]):
            c = cortes[:, s]
            novos = [_pontos_de_corte(U, mfz[k], c[k]) for k in range(len(c))]
            U2 = np.union1d(U, np.concatenate(novos))
            agregado = np.zeros_like(U2)
            for k in range(len(c)):
                np.maximum(agregado, np.minimum(c[k], np.interp(U2, U, mfz[k], left=0.0, right=0.0)), out=agregado)
            saida[s] = centroide_trapezios(U2, agregado)
        return saida

    def _defuzz_discreto(self, cortes, bloco=2048):
        mfz = self.mfz[self.saidas_usadas]
        saida = np.empty(cortes.shape[1])
        for i in range(0, cortes.shape[1], bloco):
            c = cortes[:, i:i + bloco]                                     # (K, B)
            agregado = np.fmin(c[:, :, None], mfz[:, None, :]).max(axis=0)  # (B, nU)
            saida[i:i + bloco] = (agregado @ self.U) / np.maximum(agregado.sum(axis=1), _EPS)
        return saida

    def inferir(self, x1, x2):
        """Saída defuzzificada (bruta). Aceita escalares ou arrays (com broadcasting)."""
        x1, x2 = np.broadcast_arrays(np.asarray(x1, dtype=float), np.asarray(x2, dtype=float))
        forma = x1.shape
        cortes = self.forcas(x1.ravel(), x2.ravel())
        if self.metodo == "skfuzzy":
            z = self._defuzz_skfuzzy(cortes)
        else:
            z = self._defuzz_discreto(cortes)
        z = z.reshape(forma)
        return float(z) if z.ndim == 0 else z
