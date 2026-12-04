# Gera o relatório mensal a partir do banco e salva em CSV.
# Fica separado da carga porque o relatório pode rodar sozinho, quando quiser,
# sem baixar nada de novo. A consulta em si está em sql/relatorio_mensal.sql,
# aqui o Python só executa, mostra no terminal e salva o arquivo.

import logging

import pandas as pd

from pipeline.config import PASTA_RELATORIOS, RAIZ

log = logging.getLogger("pipeline")


def gerar_relatorio(conn) -> pd.DataFrame:
    sql = (RAIZ / "sql" / "relatorio_mensal.sql").read_text(encoding="utf-8")
    with conn.cursor() as cur:
        cur.execute(sql)
        colunas = [d[0] for d in cur.description]
        df = pd.DataFrame(cur.fetchall(), columns=colunas)

    PASTA_RELATORIOS.mkdir(parents=True, exist_ok=True)
    destino = PASTA_RELATORIOS / "relatorio_mensal.csv"
    df.to_csv(destino, index=False, sep=";", decimal=",", encoding="utf-8-sig")  # abre certo no Excel BR
    log.info("Relatório salvo em %s (%d linhas)", destino.relative_to(RAIZ), len(df))
    return df
