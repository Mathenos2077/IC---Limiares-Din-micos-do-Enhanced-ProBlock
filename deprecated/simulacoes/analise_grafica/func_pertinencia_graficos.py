import numpy as np
import skfuzzy as fuzz
import matplotlib.pyplot as plt

def plotar_pertinencia(nomes, xlabel, arquivo):
    n = len(nomes)
    universo = np.linspace(0, 1, 1001)
    passo = 1 / (n - 1)                                  # distância entre centros
    sigma = passo / (2 * np.sqrt(2 * np.log(2)))         # cruzamento em 0,5
    cores = plt.cm.tab10(np.arange(n))

    plt.figure(figsize=(10, 5))
    for k, nome in enumerate(nomes):
        plt.plot(universo, fuzz.gaussmf(universo, k * passo, sigma),
                 color=cores[k], linewidth=2, label=nome)
    plt.xlabel(xlabel)
    plt.ylabel("Grau de Pertinência")
    plt.grid(True, alpha=0.4)
    plt.xticks(np.arange(0, 1.001, passo))
    plt.yticks(np.arange(0, 1.1, 0.1))
    plt.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15),
               ncol=min(n, 3), frameon=False)
    plt.tight_layout()
    plt.savefig(arquivo, dpi=300, bbox_inches="tight")
    plt.close()

# SIFC
plotar_pertinencia(["Erro Gravíssimo", "Erro Grave", "Erro Razoável", "Acerto Razoável", "Acerto Completo"],
                   "accuracyLevel", "accuracyLevel_plot.png")
plotar_pertinencia(["Não Confiante", "Confiante", "Altamente Confiante"],
                   "confidenceScore", "confidenceScore_plot.png")
plotar_pertinencia(["Muito Incoerente", "Incoerente", "Neutro", "Coerente", "Muito Coerente"],
                   "coScoreAv", "coScoreAv_plot.png")

# SIFLC
plotar_pertinencia(["Inconvicto", "Intermediário", "Convicto"],
                   "IC", "ic_plot.png")
plotar_pertinencia(["Muito Incoerente", "Incoerente", "Neutro", "Coerente", "Muito Coerente"],
                   "coScoreMedio", "coScoreMedio_plot.png")
plotar_pertinencia(["Extremamente Baixo", "Muito Baixo", "Baixo", "Levemente Baixo", "Intermediário",
                    "Levemente Alto", "Alto", "Muito Alto", "Extremamente Alto"],
                   "limiarScore", "limiarScore_plot.png")