# Configura o log do pipeline, no terminal e no arquivo logs/pipeline.log.
# Fica separado para que todas as etapas usem o mesmo formato de log,
# sem cada arquivo configurar o seu. Assim dá para ler uma execução
# inteira em ordem e achar rápido onde uma carga falhou.

import logging

from pipeline.config import PASTA_LOGS


def configurar_log() -> logging.Logger:
    PASTA_LOGS.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("pipeline")
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    formato = logging.Formatter("%(asctime)s | %(levelname)-7s | %(module)s | %(message)s")

    terminal = logging.StreamHandler()
    terminal.setFormatter(formato)
    arquivo = logging.FileHandler(PASTA_LOGS / "pipeline.log", encoding="utf-8")
    arquivo.setFormatter(formato)

    logger.addHandler(terminal)
    logger.addHandler(arquivo)
    return logger
