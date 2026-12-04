-- Relatório mensal: evolução das transações Pix por região.
-- Fica num arquivo .sql próprio para que a consulta possa ser rodada direto
-- no psql/DBeaver, sem passar pelo Python. Junta transações -> município ->
-- estado -> região, soma por mês e compara cada mês com o anterior (LAG).

WITH mensal AS (
    SELECT
        t.mes_referencia,
        r.nome                                           AS regiao,
        COUNT(DISTINCT t.municipio_ibge)                 AS municipios,
        SUM(t.qt_pagador_pf + t.qt_pagador_pj)           AS qtd_transacoes,
        SUM(t.vl_pagador_pf + t.vl_pagador_pj)           AS valor_total
    FROM transacao_pix_municipio t
    JOIN municipio m ON m.municipio_ibge = t.municipio_ibge
    JOIN estado    e ON e.estado_ibge    = m.estado_ibge
    JOIN regiao    r ON r.sigla          = e.sigla_regiao
    GROUP BY t.mes_referencia, r.nome
)
SELECT
    TO_CHAR(mes_referencia, 'YYYY-MM')                                   AS mes,
    regiao,
    municipios,
    qtd_transacoes,
    ROUND(valor_total, 2)                                                AS valor_total,
    ROUND(valor_total / NULLIF(qtd_transacoes, 0), 2)                    AS ticket_medio,
    ROUND(100.0 * (valor_total - LAG(valor_total) OVER w)
          / NULLIF(LAG(valor_total) OVER w, 0), 2)                       AS variacao_valor_pct,
    ROUND(100.0 * (qtd_transacoes - LAG(qtd_transacoes) OVER w)
          / NULLIF(LAG(qtd_transacoes) OVER w, 0), 2)                    AS variacao_qtd_pct
FROM mensal
WINDOW w AS (PARTITION BY regiao ORDER BY mes_referencia)
ORDER BY mes_referencia, regiao;
