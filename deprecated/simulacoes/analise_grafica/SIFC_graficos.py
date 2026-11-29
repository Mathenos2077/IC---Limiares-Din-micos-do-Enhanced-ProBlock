import numpy as np
import matplotlib.pyplot as plt

def gauss(x, mu, sigma):
    return np.exp(-((x - mu)**2) / (2 * sigma**2))

x = np.linspace(0, 1, 1000)

plt.rcParams.update({'font.size': 12, 'axes.grid': True, 'grid.alpha': 0.5})

# 1. Gráfico para accuracyLevel
plt.figure(figsize=(8, 4))
sigma_acc = 0.1062

plt.plot(x, gauss(x, 0.00, sigma_acc), label='Erro Gravíssimo', color='tab:red')
plt.plot(x, gauss(x, 0.25, sigma_acc), label='Erro Grave', color='tab:orange')
plt.plot(x, gauss(x, 0.50, sigma_acc), label='Erro Razoável', color='tab:gray')
plt.plot(x, gauss(x, 0.75, sigma_acc), label='Acerto Razoável', color='tab:blue')
plt.plot(x, gauss(x, 1.00, sigma_acc), label='Acerto Completo', color='tab:green')

plt.title('Funções de Pertinência: accuracyLevel')
plt.xlabel('accuracyLevel')
plt.ylabel('Grau de Pertinência')
plt.xlim(0, 1)
plt.ylim(0, 1.05)
plt.legend(loc='upper right', bbox_to_anchor=(1.35, 1))
plt.tight_layout()
plt.savefig('accuracyLevel_plot.png', dpi=300, bbox_inches='tight')
plt.close()

# 2. Gráfico para confidenceScore
plt.figure(figsize=(8, 4))
sigma_conf = 0.2012

plt.plot(x, gauss(x, 0.00, sigma_conf), label='Não Confiante', color='tab:red')
plt.plot(x, gauss(x, 0.50, sigma_conf), label='Confiante', color='tab:gray')
plt.plot(x, gauss(x, 1.00, sigma_conf), label='Muito Confiante', color='tab:green')

plt.title('Funções de Pertinência: confidenceScore')
plt.xlabel('confidenceScore')
plt.ylabel('Grau de Pertinência')
plt.xlim(0, 1)
plt.ylim(0, 1.05)
plt.legend(loc='upper right', bbox_to_anchor=(1.35, 1))
plt.tight_layout()
plt.savefig('confidenceScore_plot.png', dpi=300, bbox_inches='tight')
plt.close()

# 3. Gráfico para coScoreAv
plt.figure(figsize=(8, 4))
sigma_co = 0.1062

plt.plot(x, gauss(x, 0.00, sigma_co), label='Muito Incoerente', color='tab:red')
plt.plot(x, gauss(x, 0.25, sigma_co), label='Incoerente', color='tab:orange')
plt.plot(x, gauss(x, 0.50, sigma_co), label='Neutro', color='tab:gray')
plt.plot(x, gauss(x, 0.75, sigma_co), label='Coerente', color='tab:blue')
plt.plot(x, gauss(x, 1.00, sigma_co), label='Muito Coerente', color='tab:green')

plt.title('Funções de Pertinência: coScoreAv')
plt.xlabel('coScoreAv')
plt.ylabel('Grau de Pertinência')
plt.xlim(0, 1)
plt.ylim(0, 1.05)
plt.legend(loc='upper right', bbox_to_anchor=(1.35, 1))
plt.tight_layout()
plt.savefig('coScoreAv_plot.png', dpi=300, bbox_inches='tight')
plt.close()

print("Gráficos gerados com sucesso!")