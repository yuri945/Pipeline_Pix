# Ponto de entrada: roda o pipeline inteiro (extrair -> tratar -> carregar -> relatório).
# Fica separado para que a ordem das etapas e o tratamento de falha estejam
# visíveis num lugar só. Se qualquer etapa falhar, a carga é marcada como
# "falha" no banco, um alerta é enviado e o programa sai com código 1.

import argparse
import sys
from pathlib import Path

import pandas as pd

from pipeline.alerta import enviar_alerta
from pipeline.extract import extrair_arquivo, extrair_mes
from pipeline.load import carregar, conectar, criar_tabelas, finalizar_carga, iniciar_carga
from pipeline.log import configurar_log
from pipeline.quality import checar_extracao, checar_tratamento
from pipeline.relatorio import gerar_relatorio
from pipeline.transform import tratar

log = configurar_log()


def meses_entre(inicio: str, fim: str) -> list:
    periodo = pd.period_range(pd.Period(inicio, "M"), pd.Period(fim, "M"), freq="M")
    return [p.strftime("%Y%m") for p in periodo]


def ler_argumentos():
    p = argparse.ArgumentParser(description="Pipeline de dados de transações Pix (BCB -> PostgreSQL)")
    p.add_argument("--inicio", help="primeiro mês, ex: 2025-01")
    p.add_argument("--fim", help="último mês, ex: 2025-06 (padrão: igual ao início)")
    p.add_argument("--arquivos", nargs="+", type=Path, help="JSONs já baixados, em vez da API")
    p.add_argument("--so-relatorio", action="store_true", help="só gera o relatório")
    return p.parse_args()


def rotulos_da_carga(args) -> list:
    if args.arquivos:
        return [a.stem for a in args.arquivos]
    return meses_entre(args.inicio, args.fim or args.inicio)


def extrair(args, rotulos: list) -> pd.DataFrame:
    if args.arquivos:
        partes = [extrair_arquivo(a) for a in args.arquivos]
    else:
        partes = [extrair_mes(m) for m in rotulos]

    for rotulo, parte in zip(rotulos, partes):
        log.info("Checando extração de %s", rotulo)
        checar_extracao(parte).validar()
    return pd.concat(partes, ignore_index=True)


def main() -> int:
    args = ler_argumentos()
    if not (args.so_relatorio or args.inicio or args.arquivos):
        log.error("Informe --inicio, --arquivos ou --so-relatorio")
        return 2

    conn = conectar()
    criar_tabelas(conn)

    if args.so_relatorio:
        print(gerar_relatorio(conn).to_string(index=False))
        return 0

    carga_id = None
    try:
        rotulos = rotulos_da_carga(args)
        carga_id = iniciar_carga(conn, rotulos)
        log.info("Carga #%d iniciada: %s", carga_id, ", ".join(rotulos))

        bruto = extrair(args, rotulos)
        tratado = tratar(bruto)
        checar_tratamento(tratado).validar()
        linhas = carregar(conn, tratado, carga_id)

        finalizar_carga(conn, carga_id, "sucesso", linhas)
        log.info("Carga #%d concluída com sucesso", carga_id)
        print(gerar_relatorio(conn).to_string(index=False))
        return 0

    except Exception as erro:
        conn.rollback()
        if carga_id:
            finalizar_carga(conn, carga_id, "falha", mensagem=str(erro))
        enviar_alerta(f"carga #{carga_id} falhou", f"{type(erro).__name__}: {erro}")
        return 1
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
