"""Modelo de dados do piloto C08 (T5.5, P42): bases, chaves e relacionamentos lógicos das tabelas sem constraint.

Lido por `governanca/modelo_dados.py --dominio piloto_credito` (gerar e conferir), que grava
`specs/piloto_credito/modelo_dados/` e `specs/piloto_credito/modelo_dados.json` com apelidos (R10). A origem só se lê
(R1): as tabelas dela não entram no modelo e aparecem na linhagem pelo apelido (`origem.origem_a` a `origem_d`).
A PK e as FKs da gold vêm do Unity Catalog (`src/sql/40_chaves.sql`); o resto está declarado aqui. Coluna com nome
errado para o gerador.
"""
NOME = "piloto_credito"

# base -> (schemas, papel, o que é)
BASES = {
    "silver": (["silver"], "principal", "As 4 bases de origem limpas pela barreira: uma linha por chave natural, sem as "
               "linhas reprovadas por regra de erro, que vão para a quarentena (P09)."),
    "gold": (["gold"], "principal", "Star schema do crédito: a fato snapshot da posição das parcelas, a fato dos pagamentos "
             "e as dimensões cliente (SCD2), contrato e data, com PK e FK declaradas no Unity Catalog (P05, P07)."),
    "dq": (["dq"], "principal", "Quarentena da barreira e o DQX como código (trilha A): quarentena por base, métricas por "
           "regra e versão e reprovações por dia do dado (P11, P38)."),
    "regras": (["regras"], "principal", "Catálogo das 15 regras do piloto com versão e vigência pela data do dado, triagem "
               "e as visões de falhas, mudanças e retroalimentação (P41)."),
    "ontologia": (["ontologia"], "principal", "Entidades de negócio sem identificador pessoal, catálogo de conceitos e as 4 "
                  "metric views (P17, P18)."),
}

# chave lógica (tabela sem PK no UC): tabela -> (colunas, nota quando não é única)
CHAVES = {
    "silver.cliente": (["cliente_id"], None),
    "silver.contrato": (["contrato_id"], None),
    "silver.posicao": (["data_base", "contrato_id"], None),
    "silver.pagamento": (["pagamento_id"], None),
    "dq.quarentena": (["origem", "chave"], "não única: uma linha por linha de origem barrada; o contrato nulo da origem_c "
                      "(contrato_nulo) deixa a chave só com a data, e a origem_d repete um pagamento barrado"),
    "dq.dq_metricas_regras": (["execucao_id", "regra", "versao"], None),
    "dq.dqx_falhas_dia": (["execucao_id", "base", "dia", "regra"], None),
    "regras.triagem_regras": (["triagem_id"], None),
    "regras.v_falhas_regras": (["dia", "fonte", "base", "regra_id", "versao"], None),
    "regras.v_triagem_pendente": (["semana", "fonte", "regra_id", "versao"], None),
    "regras.v_mudancas_regras": (["regra_id", "versao"], None),
    "regras.v_retroalimentacao": (["regra_id"], None),
    "regras.v_score_dimensao": (["base", "dia", "fonte", "dimensao"], None),
    "regras.v_score_qualidade": (["base", "dia", "fonte"], None),
    "ontologia.entidades": (["entidade"], None),
    "ontologia.glossario": (["termo"], None),
}

# tabelas sem tabela de origem: geradas no código a partir de valores fixos
GERADA_NO_CODIGO = {
    "regras.catalogo_regras": "dominios/piloto_credito/gerar_medalhao.py (regras de specs/piloto_credito/regras/*.yml)",
    "regras.triagem_regras": "dominios/piloto_credito/gerar_medalhao.py (triagem inicial, T4.9)",
    **{f"ontologia.{t}": "governanca/gerar_ontologia_sql.py --dominio piloto_credito (dominios/piloto_credito/ontologia_sql.py)"
       for t in ("entidades", "glossario", "relacoes")},
}

# relacionamentos lógicos: (de, colunas, para, colunas, cardinalidade de -> para, frase)
RELACOES = [
    ("silver.contrato", ["cliente_id"], "silver.cliente", ["cliente_id"], "N:0..1",
     "o contrato é de um cliente do cadastro; sem cliente é aviso (contrato_sem_cliente)"),
    ("silver.posicao", ["contrato_id"], "silver.contrato", ["contrato_id"], "N:0..1",
     "a posição é de um contrato; contrato fora do cadastro é aviso (contrato_inexistente)"),
    ("silver.pagamento", ["contrato_id"], "silver.contrato", ["contrato_id"], "N:0..1", "o pagamento é de um contrato"),
    ("gold.dim_contrato", ["cliente_id"], "gold.dim_cliente", ["cliente_id"], "N:0..1",
     "o contrato liga ao cliente pela chave natural; os fatos usam a versão do dia (cliente_sk)"),
    ("dq.dq_metricas_regras", ["regra"], "regras.catalogo_regras", ["regra_id"], "N:1", "métrica de uma regra do catálogo"),
    ("dq.dqx_falhas_dia", ["regra"], "regras.catalogo_regras", ["regra_id"], "N:1", "reprovações de uma regra do catálogo"),
    ("regras.triagem_regras", ["regra_id", "versao"], "regras.catalogo_regras", ["regra_id", "versao"], "N:1",
     "triagem de uma versão de regra"),
    ("ontologia.cliente", ["cliente_sk"], "gold.dim_cliente", ["cliente_sk"], "1:1", "a entidade é a dimensão sem dado pessoal"),
    ("ontologia.contrato", ["contrato_sk"], "gold.dim_contrato", ["contrato_sk"], "1:1", "a entidade é a dimensão do contrato"),
    ("ontologia.contrato", ["cliente_sk"], "ontologia.cliente", ["cliente_sk"], "N:1", "versão atual do cliente do contrato"),
    ("ontologia.posicao_parcela", ["contrato_sk"], "ontologia.contrato", ["contrato_sk"], "N:1", "posição de um contrato"),
    ("ontologia.pagamento", ["contrato_sk"], "ontologia.contrato", ["contrato_sk"], "N:1", "pagamento de um contrato"),
    ("ontologia.regra_qualidade", ["regra_id", "versao"], "regras.catalogo_regras", ["regra_id", "versao"], "1:1",
     "a entidade é o catálogo de regras"),
]
