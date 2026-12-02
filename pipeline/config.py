# Configurações do pipeline, lidas do arquivo .env.
# Fica separado para que nenhuma senha ou URL apareça espalhada no código:
# quem roda o projeto só mexe no .env e o resto continua igual.
# Também guarda os limites usados nas checagens de qualidade.

import os
from pathlib import Path

from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parent.parent
load_dotenv(RAIZ / ".env")

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://pix:pix@localhost:5432/pix")

API_BASE = os.getenv(
    "PIX_API_BASE",
    "https://olinda.bcb.gov.br/olinda/servico/Pix_DadosAbertos/versao/v1/odata",
)
API_TIMEOUT = int(os.getenv("PIX_API_TIMEOUT", "60"))
API_TENTATIVAS = int(os.getenv("PIX_API_TENTATIVAS", "3"))
API_PAGINA = int(os.getenv("PIX_API_PAGINA", "10000"))

ALERTA_WEBHOOK_URL = os.getenv("ALERTA_WEBHOOK_URL", "")

PASTA_RAW = RAIZ / "dados" / "raw"
PASTA_LOGS = RAIZ / "logs"
PASTA_RELATORIOS = RAIZ / "relatorios"

# Limites das checagens de qualidade
MIN_LINHAS_POR_MES = int(os.getenv("MIN_LINHAS_POR_MES", "1"))
TICKET_MEDIO_MAX = float(os.getenv("TICKET_MEDIO_MAX", "100000"))  # R$ por transação
