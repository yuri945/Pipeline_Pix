# Envia um alerta quando uma carga falha.
# Fica separado para que trocar o canal (Discord, Slack, e-mail) não mexa
# no resto do pipeline. Se não houver webhook configurado no .env, o alerta
# vai só para o log, e o pipeline nunca quebra por causa do alerta.

import logging

import requests

from pipeline.config import ALERTA_WEBHOOK_URL

log = logging.getLogger("pipeline")


def enviar_alerta(titulo: str, detalhe: str) -> None:
    texto = f"🚨 Pipeline Pix — {titulo}\n{detalhe}"
    log.error("ALERTA: %s | %s", titulo, detalhe)

    if not ALERTA_WEBHOOK_URL:
        return
    try:
        # "content" é o campo do Discord; "text" é o do Slack
        requests.post(ALERTA_WEBHOOK_URL, json={"content": texto, "text": texto}, timeout=10)
    except requests.RequestException as erro:
        log.warning("Não foi possível enviar o alerta pelo webhook: %s", erro)
