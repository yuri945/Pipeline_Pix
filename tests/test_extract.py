# Testes da extração (extract.py), simulando a API do Banco Central.
# Ficam separados para testar paginação, filtro de mês e novas tentativas
# sem depender da internet: a resposta da API é "fingida" com monkeypatch.
# Assim o teste roda igual em qualquer máquina e não depende do BCB estar no ar.

import pytest
import requests

from pipeline import extract


class RespostaFalsa:
    def __init__(self, valor):
        self.valor = valor

    def raise_for_status(self):
        pass

    def json(self):
        return {"value": self.valor}


@pytest.fixture(autouse=True)
def sem_esperas(monkeypatch, tmp_path):
    monkeypatch.setattr(extract.time, "sleep", lambda s: None)
    monkeypatch.setattr(extract, "PASTA_RAW", tmp_path)


def test_pagina_ate_acabar_e_filtra_o_mes(monkeypatch):
    monkeypatch.setattr(extract, "API_PAGINA", 2)
    paginas = [
        [{"AnoMes": 202509, "Municipio_Ibge": 1}, {"AnoMes": 202509, "Municipio_Ibge": 2}],
        [{"AnoMes": 202508, "Municipio_Ibge": 3}],  # outro mês: deve ser descartado
    ]
    chamadas = []

    def get_falso(url, params, timeout):
        chamadas.append(params["$skip"])
        return RespostaFalsa(paginas[len(chamadas) - 1])

    monkeypatch.setattr(extract.requests, "get", get_falso)
    df = extract.extrair_mes("202509")

    assert chamadas == [0, 2]
    assert len(df) == 2


def test_tenta_de_novo_e_depois_desiste(monkeypatch):
    tentativas = []

    def get_quebrado(url, params, timeout):
        tentativas.append(1)
        raise requests.ConnectionError("fora do ar")

    monkeypatch.setattr(extract.requests, "get", get_quebrado)
    with pytest.raises(extract.ErroExtracao):
        extract.extrair_mes("202509")
    assert len(tentativas) == extract.API_TENTATIVAS
