"""
Extrai os cenários manuais #1001–#1006 do banco antigo (somente leitura) para CSVs
versionados em ``simulacoes/dados_entrada/``. O E1 lê esses CSVs, e não o banco.

Só precisa ser rodado de novo se o banco antigo mudar (o que não deve acontecer:
ele está em ``deprecated/resultados_antigos/``).

Uso: ``python -m ic_data_models.simulacoes.extrair_cenarios_e1``
"""
import duckdb

from ic_data_models import config
from ic_data_models.simulacoes._io import salvar_csv

CENARIOS = (1001, 1002, 1003, 1004, 1005, 1006)


def extrair(db=None, destino=None):
    destino = destino or config.DIR_ENTRADAS
    destino.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db or config.DB_ANTIGO), read_only=True)
    lista = ",".join(str(c) for c in CENARIOS)
    checadores = con.execute(f"""
        SELECT f.avaliacao_numero AS cenario, fc.ID AS id_banco,
               fc.yrsScore, fc.orgScore, fc.freqScore, fc.totalVote, fc.correctVote,
               fc.correctVote / fc.totalVote * 8 AS accScore,
               fc.subjectScore, CAST(f.newsVote AS INTEGER) AS newsVote,
               f.confidenceScore, fc.coScoreMedio AS coScore, f.weightedVote AS weightedVote_banco
        FROM FAZ f JOIN FACT_CHECKER fc ON f.fact_checker_id = fc.ID
        WHERE f.avaliacao_numero IN ({lista})
        ORDER BY cenario, id_banco""").df()
    checadores.insert(1, "checador", checadores.groupby("cenario").cumcount() + 1)
    avaliacoes = con.execute(f"""
        SELECT numero AS cenario, CDF AS cdf_banco, IC AS IC_banco,
               coScoreTotal AS coScoreMedio_banco, subjectScoreTotal AS subjectScoreTotal_banco
        FROM AVALIACAO WHERE numero IN ({lista}) ORDER BY numero""").df()
    interpreta = con.execute(f"""
        SELECT avaliacao_numero AS cenario, modelo_nome AS modelo_banco, conclusao AS conclusao_banco,
               limiarScore AS limiarScore_banco
        FROM INTERPRETA WHERE avaliacao_numero IN ({lista}) ORDER BY cenario, modelo_banco""").df()
    con.close()
    salvar_csv(checadores, destino, "e1_checadores")
    salvar_csv(avaliacoes, destino, "e1_avaliacoes_banco")
    salvar_csv(interpreta, destino, "e1_interpreta_banco")
    return destino


if __name__ == "__main__":
    print(f"Cenários extraídos para {extrair()}")
