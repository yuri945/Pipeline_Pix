# Testes das checagens de qualidade (quality.py).
# Ficam separados para provar que cada regra pega o problema que deveria:
# nulos, duplicados, valores negativos e colunas faltando na API.
# Rodam com "pytest", sem internet nem banco.

import pandas as pd
import pytest

from pipeline.quality import ErroQualidade, checar_carga, checar_extracao, checar_tratamento
from pipeline.transform import tratar
from tests.test_transform import registro


def tratado(*registros):
    return tratar(pd.DataFrame(list(registros)))


def test_dados_bons_passam():
    df = tratado(registro(), registro(Municipio_Ibge=3304557))
    checar_tratamento(df).validar()  # não levanta erro


def test_pega_duplicados():
    r = checar_tratamento(tratado(registro(), registro()))
    assert any("duplicadas" in e for e in r.erros)


def test_pega_negativos():
    r = checar_tratamento(tratado(registro(VL_PagadorPF=-10)))
    assert any("negativos" in e for e in r.erros)


def test_pega_nulo_na_chave():
    r = checar_tratamento(tratado(registro(Municipio_Ibge=None)))
    assert any("municipio_ibge" in e for e in r.erros)


def test_valor_sem_quantidade_e_erro():
    r = checar_tratamento(tratado(registro(VL_PagadorPJ=100, QT_PagadorPJ=0)))
    assert any("qt_pagador_pj" in e for e in r.erros)


def test_ticket_alto_e_so_aviso():
    r = checar_tratamento(tratado(registro(VL_PagadorPF=10_000_000, QT_PagadorPF=1)))
    assert not r.erros and r.avisos


def test_coluna_faltando_na_api():
    df = pd.DataFrame([registro()]).drop(columns=["VL_PagadorPF"])
    with pytest.raises(ErroQualidade):
        checar_extracao(df).validar()


def test_carga_com_contagem_errada():
    with pytest.raises(ErroQualidade):
        checar_carga(linhas_no_banco=9, linhas_esperadas=10).validar()
