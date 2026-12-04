# Testes da etapa de tratamento (transform.py).
# Ficam separados do código para rodar com "pytest" sem internet nem banco.
# Garantem que nomes, tipos e textos saem no formato que o banco espera,
# então se alguém mexer no tratamento e quebrar algo, o teste avisa.

import datetime

import pandas as pd

from pipeline.transform import tratar


def registro(**mudancas):
    base = {
        "AnoMes": 202509, "Municipio_Ibge": 3305505, "Municipio": " saquarema ",
        "Estado_Ibge": 33, "Estado": "Rio de Janeiro", "Sigla_Regiao": "se", "Regiao": "Sudeste",
        "VL_PagadorPF": 1500.555, "QT_PagadorPF": 10, "VL_PagadorPJ": 0, "QT_PagadorPJ": 0,
        "VL_RecebedorPF": 800, "QT_RecebedorPF": 5, "VL_RecebedorPJ": 200, "QT_RecebedorPJ": 1,
    }
    base.update(mudancas)
    return base


def test_renomeia_e_converte_tipos():
    df = tratar(pd.DataFrame([registro()]))
    linha = df.iloc[0]
    assert linha["mes_referencia"] == datetime.date(2025, 9, 1)
    assert linha["municipio"] == "SAQUAREMA"
    assert linha["sigla_regiao"] == "SE"
    assert linha["vl_pagador_pf"] == 1500.56
    assert "anomes" not in df.columns


def test_valor_invalido_vira_nulo():
    df = tratar(pd.DataFrame([registro(QT_PagadorPF="abc")]))
    assert pd.isna(df.iloc[0]["qt_pagador_pf"])


def test_ignora_colunas_extras():
    df = tratar(pd.DataFrame([registro(CampoNovo="x")]))
    assert "CampoNovo" not in df.columns
