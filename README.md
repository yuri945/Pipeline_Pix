# Pipeline de Dados de Pagamentos (Pix)

Pipeline em Python que extrai dados públicos de transações Pix da API do Banco Central, trata e valida com Pandas e carrega no PostgreSQL. Cada etapa tem checagens de qualidade (nulos, duplicados, valores fora do esperado), com logs e alerta quando uma carga falha. Um relatório mensal em SQL (JOINs, agregações e funções de janela) mostra a evolução das transações por região.

**Stack:** Python · Pandas · SQL · PostgreSQL · pytest · Docker · Bitbucket · Jira

## Arquitetura

```
API do BCB (Olinda/OData)
      │  extract.py   paginação, 3 tentativas, JSON cru salvo em dados/raw
      ▼
  checagem: extração   colunas esperadas, mínimo de linhas
      │  transform.py  renomeia, converte tipos, limpa texto
      ▼
  checagem: tratamento nulos, duplicados, negativos, valor sem quantidade, ticket médio
      │  load.py       upsert de região/estado/município + fatos, numa transação só
      ▼
  checagem: carga      linhas no banco = linhas tratadas (senão faz rollback)
      │
      ▼
PostgreSQL ──► relatorio_mensal.sql ──► relatorios/relatorio_mensal.csv

Falha em qualquer ponto → carga marcada como "falha" + alerta (log e webhook Discord/Slack)
```

## Modelo de dados

| Tabela | O que guarda |
|---|---|
| `regiao`, `estado`, `municipio` | Dimensões geográficas (código IBGE) |
| `transacao_pix_municipio` | Valor e quantidade de Pix por mês e município, separado em pagador/recebedor e PF/PJ |
| `carga` | Histórico de execuções: início, fim, status, linhas, mensagem de erro |

## Como rodar

```bash
# 1. Banco
docker compose up -d

# 2. Ambiente
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env

# 3. Testes
pytest

# 4. Carga pela API do BCB (um mês ou um intervalo)
python -m pipeline.main --inicio 2025-07 --fim 2025-09

# Sem internet: usa a amostra incluída no projeto
python -m pipeline.main --arquivos dados/amostra/pix_municipio_2025*.json

# Ver uma falha de qualidade acontecendo (e o alerta)
python -m pipeline.main --arquivos dados/amostra/pix_municipio_com_erro.json

# Só o relatório
python -m pipeline.main --so-relatorio
```

> Os arquivos em `dados/amostra/` são **sintéticos** (números inventados no formato da API), servem só para testar sem internet.

## Decisões

- **Reprocessável:** rodar o mesmo mês de novo substitui os dados dele, sem duplicar.
- **Tudo ou nada:** a carga roda numa transação; se a conferência final falhar, nada é gravado.
- **Erro x aviso:** problema grave (chave nula, duplicado, negativo) para a carga; ticket médio muito alto só gera aviso no log.
- **Alerta desacoplado:** sem webhook configurado o alerta vai só para o log, e o pipeline nunca quebra por causa do alerta.
- **Mudança na API:** se o BCB renomear um campo, a checagem de extração falha e avisa qual coluna sumiu. O mapeamento fica todo em `transform.py`.

## Estrutura

```
pipeline/
  config.py      configurações (.env) e limites de qualidade
  log.py         log no terminal e em logs/pipeline.log
  extract.py     API do BCB
  transform.py   tratamento com Pandas
  quality.py     checagens de qualidade
  load.py        carga no PostgreSQL
  alerta.py      alerta de falha
  relatorio.py   relatório mensal em CSV
  main.py        orquestra as etapas
sql/
  schema.sql
  relatorio_mensal.sql
tests/           pytest (sem internet e sem banco)
```

Fonte dos dados: [Estatísticas do Pix — Dados Abertos do Banco Central](https://dadosabertos.bcb.gov.br/dataset/pix) (licença ODbL).
