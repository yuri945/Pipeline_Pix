-- Estrutura do banco do pipeline de Pix.
-- Fica separado do código Python para que o modelo de dados possa ser lido
-- (e revisado) sem abrir o pipeline. Região, estado e município viram tabelas
-- próprias, e as transações apontam para elas: por isso o relatório usa JOINs.

CREATE TABLE IF NOT EXISTS regiao (
    sigla   VARCHAR(2)  PRIMARY KEY,
    nome    VARCHAR(20) NOT NULL
);

CREATE TABLE IF NOT EXISTS estado (
    estado_ibge   INTEGER     PRIMARY KEY,
    nome          VARCHAR(40) NOT NULL,
    sigla_regiao  VARCHAR(2)  NOT NULL REFERENCES regiao (sigla)
);

CREATE TABLE IF NOT EXISTS municipio (
    municipio_ibge  INTEGER     PRIMARY KEY,
    nome            VARCHAR(80) NOT NULL,
    estado_ibge     INTEGER     NOT NULL REFERENCES estado (estado_ibge)
);

-- Histórico de execuções: toda carga fica registrada, com sucesso ou falha
CREATE TABLE IF NOT EXISTS carga (
    id             SERIAL      PRIMARY KEY,
    iniciada_em    TIMESTAMP   NOT NULL DEFAULT now(),
    finalizada_em  TIMESTAMP,
    status         VARCHAR(10) NOT NULL DEFAULT 'rodando'
                   CHECK (status IN ('rodando', 'sucesso', 'falha')),
    meses          TEXT,
    linhas         INTEGER,
    mensagem       TEXT
);

CREATE TABLE IF NOT EXISTS transacao_pix_municipio (
    mes_referencia   DATE           NOT NULL,
    municipio_ibge   INTEGER        NOT NULL REFERENCES municipio (municipio_ibge),
    vl_pagador_pf    NUMERIC(18, 2) CHECK (vl_pagador_pf >= 0),
    qt_pagador_pf    BIGINT         CHECK (qt_pagador_pf >= 0),
    vl_pagador_pj    NUMERIC(18, 2) CHECK (vl_pagador_pj >= 0),
    qt_pagador_pj    BIGINT         CHECK (qt_pagador_pj >= 0),
    vl_recebedor_pf  NUMERIC(18, 2) CHECK (vl_recebedor_pf >= 0),
    qt_recebedor_pf  BIGINT         CHECK (qt_recebedor_pf >= 0),
    vl_recebedor_pj  NUMERIC(18, 2) CHECK (vl_recebedor_pj >= 0),
    qt_recebedor_pj  BIGINT         CHECK (qt_recebedor_pj >= 0),
    carga_id         INTEGER        NOT NULL REFERENCES carga (id),
    PRIMARY KEY (mes_referencia, municipio_ibge)
);

CREATE INDEX IF NOT EXISTS idx_transacao_mes ON transacao_pix_municipio (mes_referencia);
