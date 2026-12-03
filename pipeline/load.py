# Etapa de carga: grava os dados tratados no PostgreSQL.
# Fica separado para que todo o SQL de escrita esteja num lugar só.
# A carga roda numa transação: se a conferência final falhar, nada é gravado.
# Rodar o mesmo mês de novo substitui os dados (dá para reprocessar sem duplicar).

import logging
from pathlib import Path

import pandas as pd
import psycopg2
from psycopg2.extras import execute_values

from pipeline.config import DATABASE_URL, RAIZ
from pipeline.quality import checar_carga

log = logging.getLogger("pipeline")

COLUNAS_FATO = [
    "mes_referencia", "municipio_ibge",
    "vl_pagador_pf", "qt_pagador_pf", "vl_pagador_pj", "qt_pagador_pj",
    "vl_recebedor_pf", "qt_recebedor_pf", "vl_recebedor_pj", "qt_recebedor_pj",
]


def conectar():
    return psycopg2.connect(DATABASE_URL)


def criar_tabelas(conn) -> None:
    sql = Path(RAIZ / "sql" / "schema.sql").read_text(encoding="utf-8")
    with conn, conn.cursor() as cur:
        cur.execute(sql)


def _linhas(df: pd.DataFrame, colunas: list) -> list:
    # pandas usa NA/NaN; o psycopg2 precisa de None
    sub = df[colunas].astype(object).where(df[colunas].notna(), None)
    return [tuple(x) for x in sub.itertuples(index=False)]


def iniciar_carga(conn, meses: list) -> int:
    with conn, conn.cursor() as cur:
        cur.execute("INSERT INTO carga (meses) VALUES (%s) RETURNING id", (",".join(meses),))
        return cur.fetchone()[0]


def finalizar_carga(conn, carga_id: int, status: str, linhas: int | None = None, mensagem: str = "") -> None:
    with conn, conn.cursor() as cur:
        cur.execute(
            "UPDATE carga SET status = %s, linhas = %s, mensagem = %s, finalizada_em = now() WHERE id = %s",
            (status, linhas, mensagem[:2000], carga_id),
        )


def carregar(conn, df: pd.DataFrame, carga_id: int) -> int:
    regioes = df[["sigla_regiao", "regiao"]].drop_duplicates()
    estados = df[["estado_ibge", "estado", "sigla_regiao"]].drop_duplicates()
    municipios = df[["municipio_ibge", "municipio", "estado_ibge"]].drop_duplicates()
    meses = sorted(df["mes_referencia"].unique())

    fato = df[COLUNAS_FATO].copy()
    fato["carga_id"] = carga_id

    with conn, conn.cursor() as cur:  # uma transação só: ou grava tudo, ou nada
        execute_values(cur, """
            INSERT INTO regiao (sigla, nome) VALUES %s
            ON CONFLICT (sigla) DO UPDATE SET nome = EXCLUDED.nome""",
            _linhas(regioes, ["sigla_regiao", "regiao"]))

        execute_values(cur, """
            INSERT INTO estado (estado_ibge, nome, sigla_regiao) VALUES %s
            ON CONFLICT (estado_ibge) DO UPDATE SET nome = EXCLUDED.nome, sigla_regiao = EXCLUDED.sigla_regiao""",
            _linhas(estados, ["estado_ibge", "estado", "sigla_regiao"]))

        execute_values(cur, """
            INSERT INTO municipio (municipio_ibge, nome, estado_ibge) VALUES %s
            ON CONFLICT (municipio_ibge) DO UPDATE SET nome = EXCLUDED.nome, estado_ibge = EXCLUDED.estado_ibge""",
            _linhas(municipios, ["municipio_ibge", "municipio", "estado_ibge"]))

        # Reprocessar um mês substitui o que já existia
        cur.execute("DELETE FROM transacao_pix_municipio WHERE mes_referencia = ANY(%s)", (meses,))
        execute_values(cur,
            f"INSERT INTO transacao_pix_municipio ({', '.join(COLUNAS_FATO)}, carga_id) VALUES %s",
            _linhas(fato, COLUNAS_FATO + ["carga_id"]))

        # Conferência final, ainda dentro da transação
        cur.execute("SELECT COUNT(*) FROM transacao_pix_municipio WHERE mes_referencia = ANY(%s)", (meses,))
        checar_carga(cur.fetchone()[0], len(df)).validar()

    log.info("Carregadas %d linhas (%d municípios, %d meses)", len(df), len(municipios), len(meses))
    return len(df)
