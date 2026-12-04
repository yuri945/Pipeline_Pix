# Backlog para o quadro Kanban no Jira

Crie um projeto **Kanban** no Jira (chave sugerida: `PIX`) com as colunas
**A fazer → Em andamento → Em revisão → Concluído** e cadastre os cards abaixo.
Use a chave do card no nome da branch e no commit, assim o Jira liga o card ao código do Bitbucket
(ex.: branch `PIX-3-checagens-qualidade`, commit `PIX-3 adiciona checagem de duplicados`).

| Card | Título | Critério de pronto |
|---|---|---|
| PIX-1 | Configurar repositório e ambiente | Repo no Bitbucket, `.gitignore`, `requirements.txt`, `docker-compose.yml` com Postgres |
| PIX-2 | Modelar banco de dados | `schema.sql` com região, estado, município, transações e carga |
| PIX-3 | Extrair dados da API do BCB | Paginação, novas tentativas, JSON cru salvo |
| PIX-4 | Tratar dados com Pandas | Colunas renomeadas, tipos convertidos, texto limpo |
| PIX-5 | Checagens de qualidade | Nulos, duplicados, negativos, valor sem quantidade, contagem pós-carga |
| PIX-6 | Carga no PostgreSQL | Upsert das dimensões, transação única, reprocessável |
| PIX-7 | Logs e histórico de cargas | Log em arquivo + tabela `carga` com status |
| PIX-8 | Alerta de falha | Webhook Discord/Slack quando a carga falha |
| PIX-9 | Relatório mensal em SQL | JOINs, agregações, variação mês a mês, CSV |
| PIX-10 | Testes automatizados | pytest cobrindo extração, tratamento e qualidade |
| PIX-11 | Documentação | README com arquitetura, como rodar e decisões |

## Passos no Bitbucket

```bash
git init
git add .
git commit -m "PIX-1 estrutura inicial do projeto"
git branch -M main
git remote add origin https://bitbucket.org/SEU_USUARIO/pipeline-pix.git
git push -u origin main
```

Depois, no Jira: **Configurações do projeto → Integrações → Bitbucket** (ou instale o app
"Bitbucket Cloud for Jira") para os commits aparecerem dentro de cada card.
