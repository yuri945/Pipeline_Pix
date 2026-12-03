# Checagens de qualidade feitas em cada etapa do pipeline.
# Fica separado para que as regras do que é "dado ruim" fiquem num lugar só
# e possam ser testadas sozinhas. Problema grave (erro) para a carga;
# problema leve (aviso) só vai para o log e deixa a carga seguir.

import logging
from dataclasses import dataclass, field

import pandas as pd

from pipeline.config import MIN_LINHAS_POR_MES, TICKET_MEDIO_MAX
from pipeline.transform import COLUNAS

log = logging.getLogger("pipeline")

CHAVE = ["mes_referencia", "municipio_ibge"]
PARES = [("vl_pagador_pf", "qt_pagador_pf"), ("vl_pagador_pj", "qt_pagador_pj"),
         ("vl_recebedor_pf", "qt_recebedor_pf"), ("vl_recebedor_pj", "qt_recebedor_pj")]


class ErroQualidade(Exception):
    pass


@dataclass
class Resultado:
    etapa: str
    erros: list = field(default_factory=list)
    avisos: list = field(default_factory=list)

    def validar(self) -> None:
        for aviso in self.avisos:
            log.warning("[qualidade:%s] %s", self.etapa, aviso)
        if self.erros:
            msg = "; ".join(self.erros)
            log.error("[qualidade:%s] %s", self.etapa, msg)
            raise ErroQualidade(f"Falha na checagem '{self.etapa}': {msg}")
        log.info("[qualidade:%s] OK", self.etapa)


def checar_extracao(df: pd.DataFrame) -> Resultado:
    r = Resultado("extracao")
    faltando = [c for c in COLUNAS if c not in df.columns]
    if faltando:
        r.erros.append(f"colunas ausentes na resposta da API: {faltando}")
    if len(df) < MIN_LINHAS_POR_MES:
        r.erros.append(f"só {len(df)} linhas extraídas (mínimo {MIN_LINHAS_POR_MES})")
    return r


def checar_tratamento(df: pd.DataFrame) -> Resultado:
    r = Resultado("tratamento")

    # Nulos
    nulos_chave = df[CHAVE + ["estado_ibge"]].isna().sum()
    for col, n in nulos_chave[nulos_chave > 0].items():
        r.erros.append(f"{n} nulos em '{col}'")
    nulos_valor = df[[c for c in df.columns if c.startswith(("vl_", "qt_"))]].isna().sum()
    for col, n in nulos_valor[nulos_valor > 0].items():
        r.avisos.append(f"{n} nulos em '{col}'")

    # Duplicados na chave (mesmo município no mesmo mês)
    dup = df.duplicated(subset=CHAVE, keep=False).sum()
    if dup:
        r.erros.append(f"{dup} linhas duplicadas para (mês, município)")

    # Valores fora do esperado
    metricas = df[[c for c in df.columns if c.startswith(("vl_", "qt_"))]]
    negativos = (metricas < 0).sum()
    for col, n in negativos[negativos > 0].items():
        r.erros.append(f"{n} valores negativos em '{col}'")

    for vl, qt in PARES:
        sem_qtd = ((df[qt] == 0) & (df[vl] > 0)).sum()
        if sem_qtd:
            r.erros.append(f"{sem_qtd} linhas com '{vl}' > 0 mas '{qt}' = 0")
        ticket = df[vl] / df[qt].where(df[qt] > 0)
        alto = (ticket > TICKET_MEDIO_MAX).sum()
        if alto:
            r.avisos.append(f"{alto} municípios com ticket médio acima de R$ {TICKET_MEDIO_MAX:,.0f} em '{vl}'")

    return r


def checar_carga(linhas_no_banco: int, linhas_esperadas: int) -> Resultado:
    r = Resultado("carga")
    if linhas_no_banco != linhas_esperadas:
        r.erros.append(f"banco tem {linhas_no_banco} linhas, esperado {linhas_esperadas}")
    return r
