import numpy as np
import skfuzzy as fuzz
import matplotlib.pyplot as plt


limiarScore = np.linspace(0, 1, 1001)

'''
# Funções de pertinência abrangentes
MuitoBaixo = fuzz.trimf(limiarScore, [0, 0, 25])
Baixo = fuzz.trimf(limiarScore, [0, 25, 50])
Intermediario = fuzz.trimf(limiarScore, [25, 50, 75])
Alto = fuzz.trimf(limiarScore, [50, 75, 100])
MuitoAlto = fuzz.trimf(limiarScore, [75, 100, 100])
'''

'''
# Funções de pertinência equilibradas
MuitoBaixo = fuzz.trimf(limiarScore, [0, 0, 18.75])
Baixo = fuzz.trimf(limiarScore, [6.25, 25, 44])
Intermediario = fuzz.trimf(limiarScore, [31.5, 50, 68.75])
Alto = fuzz.trimf(limiarScore, [56.25, 75, 93.75])
MuitoAlto = fuzz.trimf(limiarScore, [81.25, 100, 100])
'''
limiarScoreC = ["extr. baixo", "muito baixo", "baixo", "levemente baixo", "intermediario", "levemente alto", "alto", "muito alto", "extr. alto"]


# Funções de pertinência restritas
g = 0.0625
sigma = np.abs(2*g) / (2 * np.sqrt(2 * np.log(2)))
print(sigma)
extrBaixo = fuzz.gaussmf(limiarScore, 0*g, sigma)
muitoBaixo = fuzz.gaussmf(limiarScore, 2*g, sigma)
baixo = fuzz.gaussmf(limiarScore, 4*g, sigma)
levBaixo = fuzz.gaussmf(limiarScore, 6*g, sigma)
inter = fuzz.gaussmf(limiarScore, 8*g, sigma)
leveAlto = fuzz.gaussmf(limiarScore, 10*g, sigma)
alto = fuzz.gaussmf(limiarScore, 12*g, sigma)
muitoAlto = fuzz.gaussmf(limiarScore, 14*g, sigma)
extrAlto = fuzz.gaussmf(limiarScore, 16*g, sigma)

# Uma cor diferente para cada conjunto (paleta tab10, sem repetição)
cores = plt.cm.tab10(np.arange(9))

plt.figure(figsize=(10, 5))
plt.plot(limiarScore, extrBaixo, color=cores[0], linewidth=2, label="Extremamente Baixo")
plt.plot(limiarScore, muitoBaixo, color=cores[1], linewidth=2, label="Muito Baixo")
plt.plot(limiarScore, baixo, color=cores[2], linewidth=2, label="Baixo")
plt.plot(limiarScore, levBaixo, color=cores[3], linewidth=2, label="Levemente Baixo")
plt.plot(limiarScore, inter, color=cores[4], linewidth=2, label="Intermediário")
plt.plot(limiarScore, leveAlto, color=cores[5], linewidth=2, label="Levemente Alto")
plt.plot(limiarScore, alto, color=cores[6], linewidth=2, label="Alto")
plt.plot(limiarScore, muitoAlto, color=cores[7], linewidth=2, label="Muito Alto")
plt.plot(limiarScore, extrAlto, color=cores[8], linewidth=2, label="Extremamente Alto")
# plt.title("Funções de pertinência do limiarScore (saída)")  # o título já vai no \caption do LaTeX
plt.xlabel("limiarScore")
plt.ylabel("Grau de Pertinência")
plt.grid(True, alpha=0.4)
plt.xticks(np.arange(0, 1.001, 0.125))  # marcações nos centros dos conjuntos
plt.yticks(np.arange(0, 1.1, 0.1))
plt.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=3, frameon=False)  # legenda fora do gráfico
plt.tight_layout()
plt.savefig("limiarScore_plot.png", dpi=300, bbox_inches="tight")
plt.show()