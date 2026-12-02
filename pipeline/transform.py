# Etapa de tratamento: deixa os dados da API no formato das tabelas do banco.
# Fica separado porque é aqui que mora a regra de negócio (nomes de colunas,
# tipos, limpeza de texto), e isso dá para testar sem internet nem banco.
# Se o BCB mudar o nome de um campo, só este arquivo precisa mudar.

import pandas as pd

# Nome na API -> nome no banco
COLUNAS = {
    "AnoMes": "anomes",
    "Municipio_Ibge": "municipio_ibge",
    "Municipio": "municipio",
    "Estado_Ibge": "estado_ibge",
    "Estado": "estado",
    "Sigla_Regiao": "sigla_regiao",
    "Regiao": "regiao",
    "VL_PagadorPF": "vl_pagador_pf",
    "QT_PagadorPF": "qt_pagador_pf",
    "VL_PagadorPJ": "vl_pagador_pj",
    "QT_PagadorPJ": "qt_pagador_pj",
    "VL_RecebedorPF": "vl_recebedor_pf",
    "QT_RecebedorPF": "qt_recebedor_pf",
    "VL_RecebedorPJ": "vl_recebedor_pj",
    "QT_RecebedorPJ": "qt_recebedor_pj",
}

COLUNAS_TEXTO = ["municipio", "estado", "sigla_regiao", "regiao"]
COLUNAS_INTEIRAS = ["municipio_ibge", "estado_ibge"] + [c for c in COLUNAS.values() if c.startswith("qt_")]
COLUNAS_VALOR = [c for c in COLUNAS.values() if c.startswith("vl_")]


def tratar(df: pd.DataFrame) -> pd.DataFrame:
    df = df[[c for c in COLUNAS if c in df.columns]].rename(columns=COLUNAS)

    for col in COLUNAS_TEXTO:
        df[col] = df[col].astype("string").str.strip().str.upper()

    # AAAAMM -> primeiro dia do mês (vira DATE no Postgres)
    df["mes_referencia"] = pd.to_datetime(df["anomes"].astype(str), format="%Y%m", errors="coerce").dt.date
    df = df.drop(columns=["anomes"])

    for col in COLUNAS_INTEIRAS:
        df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")
    for col in COLUNAS_VALOR:
        df[col] = pd.to_numeric(df[col], errors="coerce").round(2)

    return df
