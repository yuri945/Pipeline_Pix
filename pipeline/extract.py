# Etapa de extração: busca as transações Pix por município na API do Banco Central.
# Fica separado para que a parte que fala com a internet (tentativas, paginação,
# timeout) não se misture com o tratamento dos dados. Cada mês baixado também é
# salvo cru em dados/raw, para dar para reprocessar sem chamar a API de novo.

import json
import logging
import time
from pathlib import Path

import pandas as pd
import requests

from pipeline.config import API_BASE, API_PAGINA, API_TENTATIVAS, API_TIMEOUT, PASTA_RAW

log = logging.getLogger("pipeline")

RECURSO = "TransacoesPixPorMunicipio"


class ErroExtracao(Exception):
    pass


def _get_com_tentativas(url: str, params: dict) -> dict:
    for tentativa in range(1, API_TENTATIVAS + 1):
        try:
            resp = requests.get(url, params=params, timeout=API_TIMEOUT)
            resp.raise_for_status()
            return resp.json()
        except (requests.RequestException, ValueError) as erro:
            log.warning("Tentativa %d/%d falhou: %s", tentativa, API_TENTATIVAS, erro)
            if tentativa == API_TENTATIVAS:
                raise ErroExtracao(f"API do BCB não respondeu: {erro}") from erro
            time.sleep(2 ** tentativa)  # espera 2s, 4s, 8s...


def extrair_mes(anomes: str) -> pd.DataFrame:
    """Baixa um mês (formato AAAAMM), página por página."""
    url = f"{API_BASE}/{RECURSO}(DataBase=@DataBase)"
    registros, pular = [], 0

    while True:
        params = {
            "@DataBase": f"'{anomes}'",
            "$format": "json",
            "$top": API_PAGINA,
            "$skip": pular,
        }
        pagina = _get_com_tentativas(url, params).get("value", [])
        registros.extend(pagina)
        if len(pagina) < API_PAGINA:
            break
        pular += API_PAGINA

    log.info("Extraídos %d registros de %s", len(registros), anomes)
    _salvar_raw(anomes, registros)

    # A API pode devolver mais de um mês de referência por consulta;
    # fica só o mês pedido, para não duplicar quando rodamos vários meses.
    df = pd.DataFrame(registros)
    if "AnoMes" in df.columns:
        df = df[df["AnoMes"].astype(str) == anomes]
    return df


def extrair_arquivo(caminho: Path) -> pd.DataFrame:
    """Lê um JSON já baixado (útil para reprocessar ou rodar sem internet)."""
    with open(caminho, encoding="utf-8") as f:
        dados = json.load(f)
    registros = dados.get("value", dados) if isinstance(dados, dict) else dados
    log.info("Lidos %d registros de %s", len(registros), caminho.name)
    return pd.DataFrame(registros)


def _salvar_raw(anomes: str, registros: list) -> None:
    PASTA_RAW.mkdir(parents=True, exist_ok=True)
    with open(PASTA_RAW / f"pix_municipio_{anomes}.json", "w", encoding="utf-8") as f:
        json.dump({"value": registros}, f, ensure_ascii=False)
