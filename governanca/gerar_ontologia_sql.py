#!/usr/bin/env python3
"""Gera ontologia.sql: a camada de ontologia (pos_venda.ontologia) e as metric views financeiras.

  python3 gerar_ontologia_sql.py     -> grava ontologia.sql (rodar com aplicar_sql.py ontologia.sql)

Conteúdo:
  - entidades de negócio como views com descrição em cada coluna (sem identificadores pessoais);
  - tabelas `entidades`, `relacoes` e `glossario` (o glossário vem das Pages de ontologia.py);
  - 4 metric views (carteira em aberto, recuperação, safra de entrada e qualidade) com sinônimos para a Genie.
"""
import json
import pathlib
import re
import sys

import descricoes_colunas as DC
import ontologia as O

AQUI = pathlib.Path(__file__).resolve().parent
C = O.CAT
S = f"{C}.ontologia"


def q(t):
    return "'" + str(t).replace("\\", "\\\\").replace("'", "\\'") + "'"


def view(nome, comentario, colunas, select, s=S):
    """colunas: lista de (nome, descrição|None). A descrição vem do dicionário quando None."""
    cols = ",\n  ".join(f"{c} COMMENT {q(d or DC.D.get(c) or c)}" for c, d in colunas)
    return f"CREATE OR REPLACE VIEW {s}.{nome} (\n  {cols}\n)\nCOMMENT {q(comentario)}\nAS\n{select.strip()}"


SQL = [f"CREATE SCHEMA IF NOT EXISTS {S} COMMENT {q('Pós-venda: camada de ontologia — entidades de negócio, relações, glossário e métricas governadas (metric views). Sem identificadores pessoais.')}"]

# ------------------------------------------------------------------------------------------------ entidades
SQL.append(view("cliente", "Entidade Cliente (segurado pagador), sem identificadores pessoais: use cliente_sk para ligar.",
                [("cliente_sk", None), ("faixa_etaria", "Faixa etária do cliente."),
                 ("uf", "UF (estado) de residência do cliente."), ("cpf_valido", "Verdadeiro se o dígito verificador do CPF confere."),
                 ("data_cadastro", "Data de cadastro do cliente.")],
                f"SELECT cliente_sk, cliente_faixa_etaria, cliente_uf, cliente_cpf_valido, cliente_data_cadastro FROM {C}.gold.dim_cliente"))
SQL.append(view("apolice", "Entidade Apólice de seguro de vida (contrato): status, vigência, capital, prêmio, coberturas e endossos.",
                [(c, None) for c in ["apolice_sk", "numero_apolice", "status_apolice", "data_emissao", "data_inicio_vigencia",
                                      "data_fim_vigencia_atual", "dia_vencimento", "capital_segurado_principal", "capital_segurado_total",
                                      "valor_premio_periodico", "qtd_coberturas", "qtd_endossos", "tipo_ultimo_endosso",
                                      "data_ultimo_endosso", "qtd_beneficiarios"]],
                f"SELECT apolice_sk, numero_apolice, status_apolice, data_emissao, data_inicio_vigencia, data_fim_vigencia_atual, dia_vencimento, "
                f"capital_segurado_principal, capital_segurado_total, valor_premio_periodico, qtd_coberturas, qtd_endossos, tipo_ultimo_endosso, "
                f"data_ultimo_endosso, qtd_beneficiarios FROM {C}.gold.dim_apolice"))
SQL.append(view("produto", "Entidade Produto de seguro de vida (8 produtos) e cobertura principal.",
                [(c, None) for c in ["produto_sk", "produto_codigo", "produto_nome", "categoria_produto", "cobertura_principal_nome"]],
                f"SELECT produto_sk, produto_codigo, produto_nome, categoria_produto, cobertura_principal_nome FROM {C}.gold.dim_produto"))
SQL.append(view("apolice_cobertura", "Relação Apólice tem Cobertura (N:N), com papel PRINCIPAL/ADICIONAL e capital.",
                [("apolice_sk", None), ("cobertura_sk", None), ("cobertura_nome", None), ("grupo_cobertura", None),
                 ("papel_cobertura", None), ("capital_segurado_cobertura", None)],
                f"SELECT b.apolice_sk, b.cobertura_sk, c.cobertura_nome, c.grupo_cobertura, b.papel_cobertura, b.capital_segurado_cobertura "
                f"FROM {C}.gold.bridge_apolice_cobertura b JOIN {C}.gold.dim_cobertura c ON c.cobertura_sk = b.cobertura_sk"))
SQL.append(view("corretor", "Entidade Corretor (sem nome e documento): SUSEP, regional, comissão e status. NAO_INFORMADO = venda sem corretor.",
                [(c, None) for c in ["corretor_sk", "corretor_id", "corretor_tipo_pessoa", "corretor_registro_susep", "corretor_regional",
                                      "corretor_comissao_pct", "corretor_status"]],
                f"SELECT corretor_sk, corretor_id, corretor_tipo_pessoa, corretor_registro_susep, corretor_regional, corretor_comissao_pct, "
                f"corretor_status FROM {C}.gold.dim_corretor"))
SQL.append(view("ponto_venda", "Entidade Ponto de venda e canal de venda.",
                [(c, None) for c in ["ponto_venda_sk", "ponto_venda_codigo", "ponto_venda_nome", "ponto_venda_tipo", "canal_venda",
                                      "ponto_venda_cidade", "ponto_venda_uf", "ponto_venda_regional"]],
                f"SELECT ponto_venda_sk, ponto_venda_codigo, ponto_venda_nome, ponto_venda_tipo, canal_venda, ponto_venda_cidade, "
                f"ponto_venda_uf, ponto_venda_regional FROM {C}.gold.dim_ponto_venda"))
SQL.append(view("pendencia",
                "Entidade Pendência (1 linha por pendência, estado atual): entrada, status, baixa e safra. Base da taxa de recuperação.",
                [("pendencia_id", None), ("numero_apolice", None), ("numero_parcela", None),
                 ("produto_codigo", None), ("produto_nome", None), ("canal_venda", None), ("corretor_id", None),
                 ("forma_pagamento", None), ("periodicidade_pagamento", None), ("motivo_pendencia", None),
                 ("data_vencimento", None), ("data_entrada", "Dia em que a pendência entrou (dia seguinte ao vencimento)."),
                 ("safra_entrada", "Mês de entrada da pendência (safra), para a taxa de recuperação."),
                 ("status_cobranca", "Status atual da cobrança."), ("paga", "Verdadeiro se a pendência já foi paga (status PAGA)."),
                 ("data_baixa", None), ("valor_pago", None), ("dias_ate_baixa", "Dias entre o vencimento e a baixa (só pagas)."),
                 ("valor_parcela", None), ("data_ultimo_evento", "Dia do último evento recebido da pendência.")],
                f"""SELECT pendencia_id, numero_apolice, numero_parcela, produto_codigo, produto_nome, canal_venda, corretor_id,
       forma_pagamento, periodicidade_pagamento, motivo_pendencia, data_vencimento,
       date_add(data_vencimento, 1) AS data_entrada, CAST(date_trunc('MONTH', date_add(data_vencimento, 1)) AS DATE) AS safra_entrada,
       status_cobranca, status_cobranca = 'PAGA' AS paga, data_baixa, valor_pago,
       CASE WHEN status_cobranca = 'PAGA' THEN datediff(data_baixa, data_vencimento) END AS dias_ate_baixa,
       valor_parcela, data_extracao AS data_ultimo_evento
FROM {C}.silver.pendencia_atual"""))
SQL.append(view("pagamento", "Entidade Pagamento (baixa): 1 linha por pendência paga, da fato gold.fact_baixa com as dimensões conformadas. Base do valor recuperado.",
                [("pendencia_id", None), ("numero_apolice", None), ("produto_codigo", None), ("produto_nome", None),
                 ("categoria_produto", None), ("canal_venda", None), ("forma_pagamento", None), ("motivo_pendencia", None),
                 ("data_vencimento", None), ("data_baixa", None), ("dias_atraso_na_baixa", "Dias de atraso no dia do pagamento."),
                 ("faixa_atraso_na_baixa", "Faixa de atraso no dia do pagamento."), ("valor_parcela", None), ("valor_multa", None),
                 ("valor_juros", None), ("valor_pago", None)],
                # rótulos das dimensões conformadas, como na posicao_carteira: forma e motivo fora do cadastro viram NAO_CADASTRADA
                # e NAO_CADASTRADO, e a faixa sai da função de regra (28/11: antes lia os eventos BAIXA da silver direto)
                f"""SELECT b.pendencia_id, b.numero_apolice, p.produto_codigo, p.produto_nome, p.categoria_produto, pv.canal_venda,
       coalesce(fp.forma_pagamento, 'NAO_CADASTRADA') AS forma_pagamento, coalesce(m.motivo_pendencia, 'NAO_CADASTRADO') AS motivo_pendencia,
       to_date(CAST(b.data_vencimento_sk AS STRING), 'yyyyMMdd') AS data_vencimento, to_date(CAST(b.data_baixa_sk AS STRING), 'yyyyMMdd') AS data_baixa,
       b.dias_atraso_na_baixa, fa.faixa_atraso, b.valor_parcela, b.valor_multa, b.valor_juros, b.valor_pago
FROM {C}.gold.fact_baixa b
LEFT JOIN {C}.gold.dim_produto p ON p.produto_sk = b.produto_sk
LEFT JOIN {C}.gold.dim_ponto_venda pv ON pv.ponto_venda_sk = b.ponto_venda_sk
LEFT JOIN {C}.gold.dim_forma_pagamento fp ON fp.forma_pagamento_sk = b.forma_pagamento_sk
LEFT JOIN {C}.gold.dim_motivo_pendencia m ON m.motivo_pendencia_sk = b.motivo_pendencia_sk
LEFT JOIN {C}.gold.dim_faixa_atraso fa ON fa.faixa_atraso_sk = b.faixa_atraso_sk"""))
SQL.append(view("evento_cobranca", "Entidade Evento de cobrança (NOVA, ATUALIZACAO, BAIXA) apto, deduplicado por pendência, dia e tipo.",
                [(c, None) for c in ["pendencia_id", "data_extracao", "tipo_evento", "status_cobranca", "dias_atraso", "faixa_atraso",
                                      "valor_total_pendente", "canal_ultimo_contato", "tentativas_cobranca"]],
                f"""SELECT pendencia_id, data_extracao, tipo_evento, status_cobranca, dias_atraso, faixa_atraso, valor_total_pendente,
       canal_ultimo_contato, tentativas_cobranca
FROM {C}.silver.pendencia_evento
QUALIFY row_number() OVER (PARTITION BY pendencia_id, data_extracao, tipo_evento ORDER BY _silver_ts) = 1"""))
SQL.append(view("posicao_carteira",
                "Posição diária da carteira em aberto (fato snapshot com rótulos legíveis). SALDO É SEMIADITIVO: some só dentro de um mesmo dia.",
                [("data_referencia", "Dia da foto da carteira."), ("data_referencia_sk", None),
                 ("foto_mais_recente", "Verdadeiro na foto mais recente disponível."),
                 ("fim_de_mes", "Verdadeiro se o dia da foto é o último dia do mês."),
                 ("pendencia_id", None), ("cliente_sk", None), ("apolice_sk", None), ("status_cobranca", None), ("fase_cobranca", None),
                 ("faixa_atraso", "Faixa de atraso no dia da foto."), ("ordem_faixa", None), ("produto_nome", None), ("categoria_produto", None),
                 ("canal_venda", None), ("ponto_venda_regional", None), ("ponto_venda_uf", None),
                 ("forma_pagamento", "Forma de pagamento (NAO_CADASTRADA quando a forma não existe no catálogo)."),
                 ("grupo_forma_pagamento", None), ("motivo_pendencia", None), ("grupo_motivo", None), ("periodicidade_pagamento", None),
                 ("status_apolice", "Status atual da apólice (dim_apolice, SCD1)."), ("canal_ultimo_contato", None), ("dias_atraso", DC.descricao("gold.fact_pagamento_pendente_snapshot", "dias_atraso")),
                 ("tentativas_cobranca", None), ("valor_parcela", None), ("valor_multa", None), ("valor_juros", None),
                 ("valor_total_pendente", None),
                 ("status_apolice_no_dia", "Status da apólice no dia da foto (versão vigente da dim_apolice_versao, SCD2).")],
                f"""SELECT to_date(CAST(f.data_referencia_sk AS STRING), 'yyyyMMdd') AS data_referencia, f.data_referencia_sk,
       f.data_referencia_sk = (SELECT max(data_referencia_sk) FROM {C}.gold.fact_pagamento_pendente_snapshot) AS foto_mais_recente,
       coalesce(d.ultimo_dia_mes, false) AS fim_de_mes,
       f.pendencia_id, f.cliente_sk, f.apolice_sk, s.status_cobranca, s.fase_cobranca, fa.faixa_atraso, fa.ordem_faixa,
       p.produto_nome, p.categoria_produto, pv.canal_venda, pv.ponto_venda_regional, pv.ponto_venda_uf,
       coalesce(fp.forma_pagamento, 'NAO_CADASTRADA') AS forma_pagamento, coalesce(fp.grupo_forma_pagamento, 'NAO_CADASTRADA') AS grupo_forma_pagamento,
       coalesce(m.motivo_pendencia, 'NAO_CADASTRADO') AS motivo_pendencia, coalesce(m.grupo_motivo, 'NAO_CADASTRADO') AS grupo_motivo,
       pe.periodicidade_pagamento, a.status_apolice, f.canal_ultimo_contato,
       f.dias_atraso, f.tentativas_cobranca, f.valor_parcela, f.valor_multa, f.valor_juros, f.valor_total_pendente,
       av.status_apolice AS status_apolice_no_dia
FROM {C}.gold.fact_pagamento_pendente_snapshot f
LEFT JOIN {C}.gold.dim_data d ON d.data_sk = f.data_referencia_sk
LEFT JOIN {C}.gold.dim_status_cobranca s ON s.status_cobranca_sk = f.status_cobranca_sk
LEFT JOIN {C}.gold.dim_faixa_atraso fa ON fa.faixa_atraso_sk = f.faixa_atraso_sk
LEFT JOIN {C}.gold.dim_produto p ON p.produto_sk = f.produto_sk
LEFT JOIN {C}.gold.dim_ponto_venda pv ON pv.ponto_venda_sk = f.ponto_venda_sk
LEFT JOIN {C}.gold.dim_forma_pagamento fp ON fp.forma_pagamento_sk = f.forma_pagamento_sk
LEFT JOIN {C}.gold.dim_motivo_pendencia m ON m.motivo_pendencia_sk = f.motivo_pendencia_sk
LEFT JOIN {C}.gold.dim_periodicidade pe ON pe.periodicidade_sk = f.periodicidade_sk
LEFT JOIN {C}.gold.dim_apolice a ON a.apolice_sk = f.apolice_sk
LEFT JOIN {C}.gold.dim_apolice_versao av ON av.apolice_versao_sk = f.apolice_versao_sk"""))

# ------------------------------------------------------------------------------------------------ entidades, relações, glossário
ENTIDADES = [
    ("Cliente", "cliente", "cliente_sk", "Segurado pagador (sem identificadores pessoais).", "gold.dim_cliente"),
    ("Apólice", "apolice", "apolice_sk", "Contrato de seguro de vida.", "gold.dim_apolice"),
    ("Produto", "produto", "produto_sk", "Produto de seguro de vida.", "gold.dim_produto"),
    ("Cobertura", "apolice_cobertura", "apolice_sk, cobertura_sk", "Coberturas de cada apólice.", "gold.bridge_apolice_cobertura"),
    ("Corretor", "corretor", "corretor_sk", "Corretor que vendeu a apólice.", "gold.dim_corretor"),
    ("Ponto de venda", "ponto_venda", "ponto_venda_sk", "Ponto e canal de venda.", "gold.dim_ponto_venda"),
    ("Pendência", "pendencia", "pendencia_id", "Parcela não paga no vencimento (estado atual).", "silver.pendencia_atual"),
    ("Evento de cobrança", "evento_cobranca", "pendencia_id, data_extracao, tipo_evento", "NOVA, ATUALIZACAO ou BAIXA.", "silver.pendencia_evento"),
    ("Pagamento", "pagamento", "pendencia_id", "Baixa da pendência.", "gold.fact_baixa"),
    ("Posição da carteira", "posicao_carteira", "data_referencia_sk, pendencia_id", "Foto diária das pendências em aberto.",
     "gold.fact_pagamento_pendente_snapshot"),
]
RELACOES = [
    ("Cliente", "possui", "Apólice", "1:N", "cliente_sk", "Um cliente pode ter várias apólices."),
    ("Apólice", "é do produto", "Produto", "N:1", "produto_codigo / produto_sk", "Cada apólice é de um produto."),
    ("Apólice", "tem cobertura", "Cobertura", "N:N", "apolice_sk + cobertura_sk", "Coberturas principal e adicionais da apólice."),
    ("Apólice", "foi vendida por", "Corretor", "N:0..1", "corretor_id / corretor_sk", "Vendas DIGITAL e TELEVENDAS não têm corretor."),
    ("Apólice", "foi vendida em", "Ponto de venda", "N:1", "ponto_venda_codigo / ponto_venda_sk", "Ponto e canal de venda."),
    ("Apólice", "gera", "Pendência", "1:N", "numero_apolice", "Cada parcela não paga no vencimento vira uma pendência."),
    ("Pendência", "tem", "Evento de cobrança", "1:N", "pendencia_id", "NOVA na entrada, ATUALIZACAO nas mudanças de fase, BAIXA no pagamento."),
    ("Pendência", "é quitada por", "Pagamento", "1:0..1", "pendencia_id", "Nem toda pendência é paga."),
    ("Pendência", "aparece na", "Posição da carteira", "1:N", "pendencia_id", "Uma linha por dia enquanto a pendência está em aberto."),
    ("Evento barrado", "é versão não apta de", "Evento de cobrança", "N:1", "pendencia_id", "Eventos da quarentena não entram na silver."),
]
SQL.append(f"CREATE OR REPLACE TABLE {S}.entidades (entidade STRING COMMENT 'Nome da entidade de negócio', "
           f"objeto STRING COMMENT 'View da entidade em pos_venda.ontologia', chave STRING COMMENT 'Chave da entidade', "
           f"descricao STRING COMMENT 'Definição curta', origem STRING COMMENT 'Tabela de origem') "
           f"COMMENT 'Catálogo das entidades da ontologia do Pós-venda.'")
SQL.append(f"INSERT INTO {S}.entidades VALUES " + ", ".join(f"({q(a)}, {q(S + '.' + b)}, {q(c)}, {q(d)}, {q(C + '.' + e)})"
                                                            for a, b, c, d, e in ENTIDADES))
SQL.append(f"CREATE OR REPLACE TABLE {S}.relacoes (sujeito STRING COMMENT 'Entidade de origem', predicado STRING COMMENT 'Nome da relação entre as duas entidades (predicado)', "
           f"objeto STRING COMMENT 'Entidade de destino', cardinalidade STRING COMMENT 'Cardinalidade da relação (1:N, N:1 ou 1:1)', chave STRING COMMENT 'Chave da ligação', "
           f"descricao STRING COMMENT 'Explicação da relação em linguagem de negócio') COMMENT 'Relações entre as entidades do Pós-venda (triplas sujeito-predicado-objeto).'")
SQL.append(f"INSERT INTO {S}.relacoes VALUES " + ", ".join("(" + ", ".join(q(x) for x in r) + ")" for r in RELACOES))
SQL.append(f"CREATE OR REPLACE TABLE {S}.glossario (termo STRING COMMENT 'Termo de negócio (título da Page)', "
           f"subdominio STRING COMMENT 'Subdomínio do Discover', definicao STRING COMMENT 'Definição curta', "
           f"sinonimos ARRAY<STRING> COMMENT 'Sinônimos usados pelas pessoas') "
           f"COMMENT 'Glossário do Pós-venda: mesmo conteúdo das Pages do Discover (domínio Pós-venda).'")
SQL.append(f"INSERT INTO {S}.glossario VALUES " + ", ".join(
    f"({q(p['titulo'])}, {q(O.SUB[p['sub']]['nome'])}, {q(p['descricao'])}, array({', '.join(q(s) for s in p['sinonimos'])}))"
    for p in O.PAGES))


# ------------------------------------------------------------------------------------------------ metric views
DESCR_COMUM = {
    "Produto": "Nome do produto de seguro de vida (8 produtos, ex.: Vida Completo, Vida Essencial); \"Produto não identificado\" quando a chave de produto da fato é órfã (L87).",
    "Categoria do produto": "Categoria do produto: DOENCAS_GRAVES, FAMILIAR, PREMIUM, RENDA, RESGATAVEL, TEMPORARIO ou VITALICIO.",
    "Canal de venda": "Canal em que a apólice foi vendida: BANCASSURANCE, CORRETOR, DIGITAL ou TELEVENDAS.",
    "Forma de pagamento": "Forma de pagamento da parcela: BOLETO, CARTAO_CREDITO, DEBITO_CONTA ou PIX_AUTOMATICO. "
                          "NAO_CADASTRADA é dado que vazou da barreira de qualidade (dez/2026).",
    "Motivo da pendência": "Motivo pelo qual a parcela não foi paga no vencimento (10 motivos, agrupados em Grupo do motivo).",
    "Periodicidade": "Periodicidade de pagamento da apólice: MENSAL, TRIMESTRAL, SEMESTRAL ou ANUAL.",
}
# descrição dos campos sem comment no YAML (achado da avaliação com o genie-best-practices-agent, 20/11/2026)
DESCR = {
    "mv_carteira_em_aberto": {
        "Mês de referência": "Primeiro dia do mês da foto. Use com Saldo de fechamento e Variação mensal do saldo.",
        "Status de cobrança": "Status da cobrança no dia da foto: PENDENTE, EM_COBRANCA, PROMESSA_PAGAMENTO, NEGOCIADO ou COBRANCA_EXTERNA.",
        "Fase da cobrança": "Fase da régua de cobrança: INICIAL, INTERNA, NEGOCIACAO ou EXTERNA.",
        "Regional": "Regional comercial do ponto de venda: NORTE, NORDESTE, CENTRO-OESTE, SUDESTE ou SUL.",
        "UF do ponto de venda": "Sigla da UF do ponto de venda (23 UFs com pendências).",
        "Grupo da forma de pagamento": "Agrupamento da forma de pagamento: AUTOMATICO, BOLETO, CARTAO ou NAO_CADASTRADA.",
        "Grupo do motivo": "Agrupamento do motivo: AUTORIZACAO, CADASTRAL, FINANCEIRO ou OPERACIONAL. "
                           "Cadastral pede atualização de dados; financeiro pede negociação.",
        "Status da apólice": "Situação da apólice no dia: ATIVA, SUSPENSA, REDUZIDA ou CANCELADA_INADIMPLENCIA.",
        "Canal do último contato": "Último canal usado na cobrança: CARTA, EMAIL, SMS, TELEFONE, WHATSAPP ou NENHUM.",
        "Valor das parcelas em aberto": "Soma do valor original das parcelas em aberto, sem multa e juros. Semiaditivo: use com uma data.",
        "Multa e juros em aberto": "Multa e juros acumulados nas pendências em aberto. Semiaditivo: use com uma data.",
        "Ticket médio da pendência": "Saldo em aberto dividido pela quantidade de pendências em aberto.",
        "Atraso médio em dias": "Média de dias de atraso das pendências em aberto no dia da foto.",
        "Saldo acima de 60 dias": "Saldo em aberto das pendências com mais de 60 dias de atraso. Semiaditivo: use com uma data.",
        "Percentual do saldo acima de 60 dias": "Saldo acima de 60 dias dividido pelo saldo em aberto: indicador de risco da carteira.",
        "Saldo em cobrança externa": "Saldo em aberto das pendências em cobrança externa (status COBRANCA_EXTERNA). Semiaditivo: use com uma data.",
        "Clientes com pendência": "Quantidade de clientes distintos com pendência em aberto (contagem, sem dados pessoais).",
        "Apólices com pendência": "Quantidade de apólices distintas com pendência em aberto.",
    },
    "mv_recuperacao": {
        "Data da baixa": "Dia em que a pendência foi paga (baixa).",
        "Mês da baixa": "Primeiro dia do mês da baixa. Use com Variação mensal do valor recuperado e Valor recuperado acumulado no ano.",
        "Ano da baixa": "Primeiro dia do ano da baixa; base do acumulado no ano.",
        "Faixa de atraso na baixa": "Faixa de atraso no dia do pagamento (ex.: 01_1_A_15, 02_16_A_30, 03_31_A_60).",
        "Pendências pagas": "Quantidade de pendências pagas (baixas) no período.",
        "Multa e juros recebidos": "Multa e juros pagos nas baixas do período.",
        "Ticket médio recuperado": "Valor recuperado dividido pela quantidade de pendências pagas.",
    },
    "mv_safra_recuperacao": {
        "Data de entrada": "Dia em que a pendência entrou na carteira (dia seguinte ao vencimento).",
        "Status atual": "Status de cobrança atual da pendência, incluindo PAGA.",
        "Pendências que entraram": "Quantidade de pendências que entraram na safra.",
        "Pendências pagas da safra": "Quantidade de pendências da safra que já foram pagas.",
        "Valor das parcelas que entraram": "Soma do valor original das parcelas que entraram na safra.",
        "Valor recuperado da safra": "Soma do valor pago pelas pendências da safra.",
        "Dias até a baixa da safra": "Média de dias entre o vencimento e o pagamento das pendências pagas da safra.",
    },
    "mv_qualidade_dados": {
        "Dia": "Dia de extração dos eventos vindos do sistema de origem.",
        "Semana": "Primeiro dia (segunda-feira) da semana de extração. Para um período (ex.: semanas de dezembro), "
                  "filtre por Dia e agrupe por Semana: a semana de 30/11/2026 contém de 1º a 6/12.",
        "Mês": "Primeiro dia do mês de extração.",
        "Eventos recebidos": "Eventos de cobrança recebidos no bronze no período.",
        "Eventos aptos": "Eventos que passaram na barreira de qualidade e entraram na silver.",
        "Eventos barrados": "Eventos reprovados por regra de erro e mandados para a quarentena; não entram nos números.",
        "Taxa de barrados": "Eventos barrados divididos pelos eventos recebidos.",
        "Eventos duplicados": "Eventos repetidos (mesma pendência, dia e tipo) recebidos no período.",
        "Taxa de duplicatas": "Eventos duplicados divididos pelos eventos recebidos.",
        "E-mail ausente": "Eventos aptos com cliente sem e-mail (regra de aviso).",
        "Taxa de e-mail ausente": "E-mail ausente dividido pelos eventos aptos.",
        "CPF inválido": "Quantidade de eventos aptos cujo CPF não passa na validação (regra de aviso). É uma contagem: não contém CPF.",
        "Taxa de CPF inválido": "CPF inválido dividido pelos eventos aptos.",
        "CEP malformado": "Eventos aptos com CEP sem 8 dígitos (regra de aviso).",
        "Forma de pagamento não cadastrada": "Eventos aptos com forma de pagamento fora do catálogo que vazaram para a silver (incidente de dez/2026).",
    },
}


def com_descricoes(nome, yaml):
    """Insere `comment:` logo após `- name:` em todo campo do YAML que ainda não tem descrição."""
    import re
    linhas, saida = yaml.strip("\n").split("\n"), []
    for i, ln in enumerate(linhas):
        saida.append(ln)
        m = re.match(r"^  - name: (.+)$", ln)
        if not m:
            continue
        campo = m.group(1).strip()
        bloco = []
        for nxt in linhas[i + 1:]:
            if not nxt.startswith("    "):
                break
            bloco.append(nxt)
        if any(b.startswith("    comment:") for b in bloco):
            continue
        texto = DESCR.get(nome, {}).get(campo) or DESCR_COMUM.get(campo)
        if texto:
            saida.append(f'    comment: "{texto}"')
    return "\n".join(saida)


def mv(nome, yaml):
    return f"CREATE OR REPLACE VIEW {S}.{nome}\nWITH METRICS\nLANGUAGE YAML\nAS $$\n{com_descricoes(nome, yaml)}\n$$"


BRL = "format:\n      type: currency\n      currency_code: BRL\n      decimal_places:\n        type: exact\n        places: 2"
PCT = "format:\n      type: percentage\n      decimal_places:\n        type: max\n        places: 2"

# todas as dimensões da carteira que não são de tempo (o gerador confere a lista contra o YAML)
CORTES = ", ".join(["Status de cobrança", "Fase da cobrança", "Faixa de atraso", "Produto", "Categoria do produto", "Canal de venda",
                    "Regional", "UF do ponto de venda", "Forma de pagamento", "Grupo da forma de pagamento", "Motivo da pendência",
                    "Grupo do motivo", "Periodicidade", "Status da apólice", "Status da apólice no dia", "Canal do último contato"])
TEMPO = {"Data de referência", "Mês de referência", "Foto mais recente", "Fim de mês"}
CORTES_RECUPERACAO = "Produto, Categoria do produto, Canal de venda, Forma de pagamento, Motivo da pendência, Faixa de atraso na baixa"
TEMPO_RECUPERACAO = {"Data da baixa", "Mês da baixa", "Ano da baixa"}
ULTIMA_BAIXA = f"(SELECT MAX(data_baixa) FROM {S}.pagamento)"      # a última de todas, sem filtro: fecha a janela de 7 e 30 dias


def conferir_cortes(sql, cortes, tempo):
    """Dimensão nova fora das duas listas traria de volta o valor de grupo que já parou (L153): para a geração."""
    dims = set(re.findall(r"^  - name: (.+)$", sql.split("\nmeasures:")[0], re.M))
    if dims - tempo != set(cortes.split(", ")):
        raise SystemExit(f"{re.search(r'mv_[a-z_]+', sql)[0]}: ajuste os cortes ou o tempo: {sorted((dims - tempo) ^ set(cortes.split(', ')))}")


SQL.append(mv("mv_carteira_em_aberto", f"""
version: 1.1
source: {S}.posicao_carteira
comment: "Carteira de pendências em aberto por dia (foto diária). O saldo é SEMIADITIVO: filtre UMA data de referência (ou a foto mais recente / fim de mês) ou agrupe por data; nunca some saldos de dias diferentes."
dimensions:
  - name: Data de referência
    expr: data_referencia
    comment: "Dia da foto da carteira."
    synonyms: [data, dia da foto, posição em, data da posição]
  - name: Mês de referência
    expr: "CAST(DATE_TRUNC('MONTH', data_referencia) AS DATE)"
    synonyms: [mês, competência da foto]
  - name: Foto mais recente
    expr: foto_mais_recente
    comment: "Verdadeiro na última foto disponível: use para 'hoje' ou 'atual'."
    synonyms: [hoje, atual, posição atual, último dia]
  - name: Fim de mês
    expr: fim_de_mes
    comment: "Verdadeiro no último dia do mês: use para saldos de fechamento."
    synonyms: [fechamento do mês, último dia do mês]
  - name: Status de cobrança
    expr: status_cobranca
    synonyms: [status, situação da cobrança]
  - name: Fase da cobrança
    expr: fase_cobranca
    synonyms: [fase]
  - name: Faixa de atraso
    expr: faixa_atraso
    comment: "Aging no dia da foto (00_VENCE_HOJE a 06_ACIMA_120)."
    synonyms: [aging, bucket de atraso, faixa de dias]
  - name: Produto
    expr: "COALESCE(produto_nome, 'Produto não identificado')"
    comment: "Produto não identificado = linha da fato com chave de produto órfã, que não acha a dimensão (L87)."
    synonyms: [plano, produto de vida]
  - name: Categoria do produto
    expr: "COALESCE(categoria_produto, 'Categoria não identificada')"
    comment: "Categoria não identificada = linha da fato com chave de produto órfã, que não acha a dimensão (L87)."
  - name: Canal de venda
    expr: "COALESCE(canal_venda, 'Canal não identificado')"
    comment: "Canal não identificado = linha da fato com chave de ponto de venda órfã, que não acha a dimensão (L87)."
    synonyms: [canal]
  - name: Regional
    expr: "COALESCE(ponto_venda_regional, 'Regional não identificada')"
    comment: "Regional não identificada = linha da fato com chave de ponto de venda órfã, que não acha a dimensão (L87)."
    synonyms: [regional comercial]
  - name: UF do ponto de venda
    expr: "COALESCE(ponto_venda_uf, 'UF não identificada')"
    comment: "UF não identificada = linha da fato com chave de ponto de venda órfã, que não acha a dimensão (L87)."
  - name: Forma de pagamento
    expr: forma_pagamento
    synonyms: [meio de pagamento]
  - name: Grupo da forma de pagamento
    expr: grupo_forma_pagamento
  - name: Motivo da pendência
    expr: motivo_pendencia
    synonyms: [motivo, causa]
  - name: Grupo do motivo
    expr: grupo_motivo
  - name: Periodicidade
    expr: periodicidade_pagamento
  - name: Status da apólice
    expr: status_apolice
    comment: "Status atual da apólice (o de hoje, mesmo nas fotos antigas). Para o status de cada dia, use Status da apólice no dia."
  - name: Status da apólice no dia
    expr: "COALESCE(status_apolice_no_dia, 'Status não informado')"
    comment: "Status que a apólice tinha no dia da foto (versão SCD2 da dim_apolice_versao). Status não informado = pendência sem número de apólice ou evento com status nulo (incidentes de propósito)."
    synonyms: [status histórico da apólice, status da apólice na data]
  - name: Canal do último contato
    expr: canal_ultimo_contato
measures:
  - name: Saldo em aberto
    expr: SUM(valor_total_pendente)
    comment: "Soma do valor atualizado (parcela + multa + juros) das pendências em aberto. Semiaditivo: use com uma data."
    synonyms: [valor em aberto, carteira em atraso, exposição, saldo pendente, inadimplência em reais]
    {BRL}
  - name: Pendências em aberto
    expr: COUNT(1)
    comment: "Quantidade de pendências em aberto (semiaditivo: use com uma data)."
    synonyms: [quantidade de pendências, parcelas em atraso]
  - name: Valor das parcelas em aberto
    expr: SUM(valor_parcela)
    {BRL}
  - name: Multa e juros em aberto
    expr: SUM(valor_multa + valor_juros)
    synonyms: [encargos, acréscimos]
    {BRL}
  - name: Saldo médio diário
    expr: SUM(valor_total_pendente) / COUNT(DISTINCT data_referencia)
    comment: "Média dos saldos diários no período: forma correta de resumir o saldo de vários dias."
    synonyms: [saldo médio, média do saldo]
    {BRL}
  - name: Ticket médio da pendência
    expr: "MEASURE(`Saldo em aberto`) / MEASURE(`Pendências em aberto`)"
    synonyms: [valor médio por pendência]
    {BRL}
  - name: Atraso médio em dias
    expr: AVG(dias_atraso)
    synonyms: [dias de atraso médio, prazo médio de atraso]
  - name: Saldo acima de 60 dias
    expr: SUM(valor_total_pendente) FILTER (WHERE dias_atraso > 60)
    synonyms: [atraso longo, saldo crítico]
    {BRL}
  - name: Percentual do saldo acima de 60 dias
    expr: "MEASURE(`Saldo acima de 60 dias`) / MEASURE(`Saldo em aberto`)"
    {PCT}
  - name: Saldo em cobrança externa
    expr: SUM(valor_total_pendente) FILTER (WHERE status_cobranca = 'COBRANCA_EXTERNA')
    {BRL}
  - name: Clientes com pendência
    expr: COUNT(DISTINCT cliente_sk)
  - name: Apólices com pendência
    expr: COUNT(DISTINCT apolice_sk)
  # --- padrões semiaditivos e de comparação de períodos (databricks-solutions/uc-semantics-patterns)
  # `semiadditive` pega o último (ou o primeiro) dia de CADA grupo da consulta. O dia certo é o da carteira, que ignora os
  # cortes e os filtros que não são de tempo: um grupo que zerou no meio do mês fecha em 0 (L153)
  - name: Último dia da carteira
    expr: MAX(data_referencia)
    partition:
      exclude: [{CORTES}]
    comment: "Último dia com foto da carteira no período da consulta, igual para todos os cortes."
  - name: Primeiro dia da carteira
    expr: MIN(data_referencia)
    partition:
      exclude: [{CORTES}]
    comment: "Primeiro dia com foto da carteira no período da consulta, igual para todos os cortes."
  - name: Auxiliar saldo no último dia do corte
    expr: SUM(valor_total_pendente)
    window:
      - order: Data de referência
        range: current
        semiadditive: last
    comment: "Parte do cálculo de Saldo de fechamento. Não use em consultas: um corte que já zerou ainda aparece aqui."
    {BRL}
  - name: Auxiliar pendências no último dia do corte
    expr: COUNT(1)
    window:
      - order: Data de referência
        range: current
        semiadditive: last
    comment: "Parte do cálculo de Pendências em aberto no fechamento. Não use em consultas."
  - name: Auxiliar saldo no primeiro dia do corte
    expr: SUM(valor_total_pendente)
    window:
      - order: Data de referência
        range: current
        semiadditive: first
    comment: "Parte do cálculo de Saldo no início do período. Não use em consultas."
    {BRL}
  - name: Saldo de fechamento
    expr: "CASE WHEN MAX(data_referencia) = MEASURE(`Último dia da carteira`) THEN MEASURE(`Auxiliar saldo no último dia do corte`) ELSE 0 END"
    comment: "Saldo no último dia de cada período da consulta (por mês: o fim do mês; mês corrente: a foto mais recente). Sem data na consulta, é o saldo da foto mais recente. Corte sem saldo nesse dia vale 0. Nunca soma dias diferentes."
    synonyms: [saldo final, saldo no fim do período, saldo de encerramento, posição de fechamento]
    {BRL}
  - name: Pendências em aberto no fechamento
    expr: "CASE WHEN MAX(data_referencia) = MEASURE(`Último dia da carteira`) THEN MEASURE(`Auxiliar pendências no último dia do corte`) ELSE 0 END"
    comment: "Quantidade de pendências em aberto no último dia de cada período da consulta. Corte sem pendência nesse dia vale 0."
    synonyms: [pendências no fechamento, quantidade no fim do período]
  - name: Saldo no início do período
    expr: "CASE WHEN MIN(data_referencia) = MEASURE(`Primeiro dia da carteira`) THEN MEASURE(`Auxiliar saldo no primeiro dia do corte`) ELSE 0 END"
    comment: "Saldo no primeiro dia de cada período da consulta (por mês: dia 1; maio/2026 começa em 19/05). Corte sem saldo nesse dia vale 0."
    synonyms: [saldo inicial, saldo no começo do período, saldo de abertura]
    {BRL}
  - name: Variação do saldo no período
    expr: "MEASURE(`Saldo de fechamento`) - MEASURE(`Saldo no início do período`)"
    comment: "Fechamento menos início DENTRO de um período de vários dias (ex.: agrupado por mês). Agrupado por data é sempre zero. Para comparar duas datas ou dois fins de mês, use Saldo em aberto em cada data ou Variação mensal do saldo."
    synonyms: [variação dentro do mês, crescimento da carteira dentro do período]
    {BRL}
  - name: Saldo de fechamento do mês anterior
    expr: SUM(valor_total_pendente) FILTER (WHERE fim_de_mes)
    window:
      - order: Mês de referência
        range: current
        semiadditive: last
        offset: -1 month
    comment: "Saldo no último dia do mês anterior ao mês de referência. Use agrupado por Mês de referência."
    synonyms: [fechamento do mês anterior, saldo do mês passado]
    {BRL}
  - name: Variação mensal do saldo
    expr: "(MEASURE(`Saldo de fechamento`) - MEASURE(`Saldo de fechamento do mês anterior`)) / MEASURE(`Saldo de fechamento do mês anterior`)"
    comment: "Variação percentual do saldo de fechamento sobre o fechamento do mês anterior (MoM). Use agrupado por Mês de referência."
    synonyms: [MoM, variação mês a mês, crescimento mensal do saldo]
    {PCT}
  - name: Posição no ranking do saldo
    expr: RANK() OVER (ORDER BY SUM(valor_total_pendente) / COUNT(DISTINCT data_referencia) DESC)
    comment: "Posição (1 = maior) pelo saldo médio diário do período filtrado; com uma única data é o ranking do saldo daquele dia. Não combine na mesma consulta com as medidas de fechamento, início ou mês anterior."
    synonyms: [ranking do saldo, posição no ranking, colocação]
"""))
conferir_cortes(SQL[-1], CORTES, TEMPO)

SQL.append(mv("mv_recuperacao", f"""
version: 1.1
source: {S}.pagamento
comment: "Pagamentos (baixas) das pendências: valor recuperado por data da baixa. Aditivo no tempo."
dimensions:
  - name: Data da baixa
    expr: data_baixa
    synonyms: [data do pagamento, dia do pagamento]
  - name: Mês da baixa
    expr: "CAST(DATE_TRUNC('MONTH', data_baixa) AS DATE)"
    synonyms: [mês do pagamento]
  - name: Ano da baixa
    expr: "CAST(DATE_TRUNC('YEAR', data_baixa) AS DATE)"
    synonyms: [ano do pagamento]
  - name: Produto
    expr: "COALESCE(produto_nome, 'Produto não identificado')"
    comment: "Produto não identificado = linha da fato com chave de produto órfã, que não acha a dimensão (L87)."
  - name: Categoria do produto
    expr: "COALESCE(categoria_produto, 'Categoria não identificada')"
    comment: "Categoria não identificada = linha da fato com chave de produto órfã, que não acha a dimensão (L87)."
  - name: Canal de venda
    expr: "COALESCE(canal_venda, 'Canal não identificado')"
    comment: "Canal não identificado = linha da fato com chave de ponto de venda órfã, que não acha a dimensão (L87)."
  - name: Forma de pagamento
    expr: forma_pagamento
  - name: Motivo da pendência
    expr: motivo_pendencia
  - name: Faixa de atraso na baixa
    expr: faixa_atraso_na_baixa
measures:
  - name: Valor recuperado
    expr: SUM(valor_pago)
    comment: "Soma dos valores pagos nas baixas (parcela + multa + juros no dia do pagamento)."
    synonyms: [recebido, valor recebido, recuperação, arrecadação de atrasados]
    {BRL}
  - name: Pendências pagas
    expr: COUNT(1)
    synonyms: [baixas, quitações]
  - name: Multa e juros recebidos
    expr: SUM(valor_multa + valor_juros)
    {BRL}
  - name: Dias até a baixa
    expr: AVG(dias_atraso_na_baixa)
    comment: "Média de dias de atraso no momento do pagamento."
    synonyms: [tempo médio de recuperação, prazo de recuperação]
  - name: Ticket médio recuperado
    expr: "MEASURE(`Valor recuperado`) / MEASURE(`Pendências pagas`)"
    {BRL}
  # --- comparação de períodos, acumulados e ranking (databricks-solutions/uc-semantics-patterns)
  # `semiadditive` pega o último dia, mês ou ano de CADA grupo da consulta. O período certo é o da carteira, que ignora os
  # cortes e os filtros que não são de tempo (L153)
  - name: Último dia de baixa da carteira
    expr: MAX(data_baixa)
    partition:
      exclude: [{CORTES_RECUPERACAO}]
    comment: "Último dia com baixa da carteira no período da consulta, igual para todos os cortes."
  - name: Auxiliar recuperado no mês do corte
    expr: SUM(valor_pago)
    window:
      - order: Mês da baixa
        range: current
        semiadditive: last
    comment: "Parte do cálculo de Valor recuperado no mês. Não use em consultas."
    {BRL}
  - name: Auxiliar recuperado no mês anterior do corte
    expr: SUM(valor_pago)
    window:
      - order: Mês da baixa
        range: current
        semiadditive: last
        offset: -1 month
    comment: "Parte do cálculo de Valor recuperado no mês anterior. Não use em consultas."
    {BRL}
  - name: Auxiliar acumulado no mês do corte
    expr: SUM(valor_pago)
    window:
      - order: Data da baixa
        range: cumulative
        semiadditive: last
      - order: Mês da baixa
        range: current
        semiadditive: last
    comment: "Parte do cálculo de Valor recuperado acumulado no mês. Não use em consultas."
    {BRL}
  - name: Auxiliar acumulado no ano do corte
    expr: SUM(valor_pago)
    window:
      - order: Mês da baixa
        range: cumulative
        semiadditive: last
      - order: Ano da baixa
        range: current
        semiadditive: last
    comment: "Parte do cálculo de Valor recuperado acumulado no ano. Não use em consultas."
    {BRL}
  - name: Auxiliar 7 dias antes do último dia do corte
    expr: SUM(valor_pago)
    window:
      - order: Data da baixa
        range: trailing 7 day
        semiadditive: last
    comment: "Parte do cálculo de Valor recuperado nos 7 dias anteriores. Não use em consultas."
    {BRL}
  - name: Auxiliar 30 dias antes do último dia do corte
    expr: SUM(valor_pago)
    window:
      - order: Data da baixa
        range: trailing 30 day
        semiadditive: last
    comment: "Parte do cálculo de Valor recuperado nos 30 dias anteriores. Não use em consultas."
    {BRL}
  - name: Auxiliar 7 dias antes da última baixa
    expr: "SUM(valor_pago) FILTER (WHERE data_baixa >= date_sub({ULTIMA_BAIXA}, 7) AND data_baixa < {ULTIMA_BAIXA})"
    window:
      - order: Data da baixa
        range: cumulative
        semiadditive: last
    comment: "Parte do cálculo de Valor recuperado nos 7 dias anteriores. Não use em consultas."
    {BRL}
  - name: Auxiliar 30 dias antes da última baixa
    expr: "SUM(valor_pago) FILTER (WHERE data_baixa >= date_sub({ULTIMA_BAIXA}, 30) AND data_baixa < {ULTIMA_BAIXA})"
    window:
      - order: Data da baixa
        range: cumulative
        semiadditive: last
    comment: "Parte do cálculo de Valor recuperado nos 30 dias anteriores. Não use em consultas."
    {BRL}
  - name: Valor recuperado no mês
    expr: "CASE WHEN date_trunc('MONTH', MAX(data_baixa)) = date_trunc('MONTH', MEASURE(`Último dia de baixa da carteira`)) THEN MEASURE(`Auxiliar recuperado no mês do corte`) ELSE 0 END"
    comment: "Valor recuperado no último mês do período da consulta; base da variação mensal. Corte sem baixa nesse mês vale 0."
    synonyms: [recuperado no mês corrente]
    {BRL}
  - name: Valor recuperado no mês anterior
    expr: "CASE WHEN date_trunc('MONTH', MAX(data_baixa)) = date_trunc('MONTH', MEASURE(`Último dia de baixa da carteira`)) THEN MEASURE(`Auxiliar recuperado no mês anterior do corte`) WHEN add_months(date_trunc('MONTH', MAX(data_baixa)), 1) = date_trunc('MONTH', MEASURE(`Último dia de baixa da carteira`)) THEN MEASURE(`Auxiliar recuperado no mês do corte`) ELSE 0 END"
    comment: "Valor recuperado no mês anterior ao mês da baixa. Use agrupado por Mês da baixa."
    synonyms: [recuperado no mês passado]
    {BRL}
  - name: Variação mensal do valor recuperado
    expr: "(MEASURE(`Valor recuperado no mês`) - MEASURE(`Valor recuperado no mês anterior`)) / NULLIF(MEASURE(`Valor recuperado no mês anterior`), 0)"
    comment: "Variação percentual do valor recuperado sobre o mês anterior (MoM). Use agrupado por Mês da baixa."
    synonyms: [MoM da recuperação, variação mês a mês do recuperado]
    {PCT}
  - name: Valor recuperado acumulado no mês
    expr: "CASE WHEN date_trunc('MONTH', MAX(data_baixa)) = date_trunc('MONTH', MEASURE(`Último dia de baixa da carteira`)) THEN MEASURE(`Auxiliar acumulado no mês do corte`) ELSE 0 END"
    comment: "Recuperado do dia 1 do mês até a data (MTD). Use agrupado por Data da baixa."
    synonyms: [MTD, acumulado do mês]
    {BRL}
  - name: Valor recuperado acumulado no ano
    expr: "CASE WHEN date_trunc('YEAR', MAX(data_baixa)) = date_trunc('YEAR', MEASURE(`Último dia de baixa da carteira`)) THEN MEASURE(`Auxiliar acumulado no ano do corte`) ELSE 0 END"
    comment: "Recuperado de 1º de janeiro até o fim do mês (YTD, grão mensal). Funciona agrupado por Mês da baixa ou filtrando um mês: o filtro de mês não corta os meses anteriores."
    synonyms: [YTD, acumulado do ano, recuperado no ano até agora]
    {BRL}
  # --- médias móveis (proposta 5 da revisão de 22/11; trailing não conta a própria data)
  - name: Valor recuperado nos 7 dias anteriores
    expr: "CASE WHEN MAX(data_baixa) = MEASURE(`Último dia de baixa da carteira`) THEN MEASURE(`Auxiliar 7 dias antes do último dia do corte`) WHEN MEASURE(`Último dia de baixa da carteira`) = MAX({ULTIMA_BAIXA}) THEN COALESCE(MEASURE(`Auxiliar 7 dias antes da última baixa`), 0) WHEN MAX(data_baixa) < date_sub(MEASURE(`Último dia de baixa da carteira`), 7) THEN 0 END"
    comment: "Soma do valor recuperado nos 7 dias antes da data, sem contar a própria data. Use agrupado por Data da baixa. Sem data na consulta, conta até o último dia de baixa da carteira. Fica vazio quando o corte não teve baixa no último dia de um período passado. Filtrar por Mês da baixa corta os dias do mês anterior: filtre por Data da baixa."
    {BRL}
  - name: Média diária dos 7 dias anteriores
    expr: "MEASURE(`Valor recuperado nos 7 dias anteriores`) / 7"
    comment: "Média móvel de 7 dias do valor recuperado: os 7 dias de calendário antes da data, sem ela; dia sem baixa conta como zero. Tira o ruído do dia a dia. Use agrupado por Data da baixa."
    synonyms: [média móvel de 7 dias, média semanal da recuperação]
    {BRL}
  - name: Valor recuperado nos 30 dias anteriores
    expr: "CASE WHEN MAX(data_baixa) = MEASURE(`Último dia de baixa da carteira`) THEN MEASURE(`Auxiliar 30 dias antes do último dia do corte`) WHEN MEASURE(`Último dia de baixa da carteira`) = MAX({ULTIMA_BAIXA}) THEN COALESCE(MEASURE(`Auxiliar 30 dias antes da última baixa`), 0) WHEN MAX(data_baixa) < date_sub(MEASURE(`Último dia de baixa da carteira`), 30) THEN 0 END"
    comment: "Soma do valor recuperado nos 30 dias antes da data, sem contar a própria data. Use agrupado por Data da baixa. Sem data na consulta, conta até o último dia de baixa da carteira. Fica vazio quando o corte não teve baixa no último dia de um período passado. Filtrar por Mês da baixa corta os dias do mês anterior: filtre por Data da baixa."
    {BRL}
  - name: Média diária dos 30 dias anteriores
    expr: "MEASURE(`Valor recuperado nos 30 dias anteriores`) / 30"
    comment: "Média móvel de 30 dias do valor recuperado: os 30 dias de calendário antes da data, sem ela; dia sem baixa conta como zero. Mostra a tendência. Use agrupado por Data da baixa."
    synonyms: [média móvel de 30 dias, média mensal da recuperação]
    {BRL}
  - name: Posição no ranking de recuperação
    expr: RANK() OVER (ORDER BY SUM(valor_pago) DESC)
    comment: "Posição (1 = maior) pelo valor recuperado no período filtrado. Não combine na mesma consulta com as medidas de mês anterior ou acumuladas."
    synonyms: [ranking de recuperação, ranking do recuperado]
"""))
conferir_cortes(SQL[-1], CORTES_RECUPERACAO, TEMPO_RECUPERACAO)

SQL.append(mv("mv_safra_recuperacao", f"""
version: 1.1
source: {S}.pendencia
comment: "Safras de entrada das pendências e quanto delas já foi pago. Compare safras de mesma idade (safras recentes tiveram menos tempo)."
dimensions:
  - name: Safra de entrada
    expr: safra_entrada
    comment: "Mês em que a pendência entrou (dia seguinte ao vencimento)."
    synonyms: [safra, mês de entrada, coorte]
  - name: Data de entrada
    expr: data_entrada
  - name: Produto
    expr: "COALESCE(produto_nome, 'Produto não identificado')"
    comment: "Produto não identificado = linha da fato com chave de produto órfã, que não acha a dimensão (L87)."
  - name: Canal de venda
    expr: "COALESCE(canal_venda, 'Canal não identificado')"
    comment: "Canal não identificado = linha da fato com chave de ponto de venda órfã, que não acha a dimensão (L87)."
  - name: Forma de pagamento
    expr: forma_pagamento
  - name: Motivo da pendência
    expr: motivo_pendencia
  - name: Periodicidade
    expr: periodicidade_pagamento
  - name: Status atual
    expr: status_cobranca
measures:
  - name: Pendências que entraram
    expr: COUNT(1)
    synonyms: [entradas, novas pendências]
  - name: Pendências pagas da safra
    expr: COUNT(1) FILTER (WHERE paga)
  - name: Taxa de recuperação
    expr: "MEASURE(`Pendências pagas da safra`) / MEASURE(`Pendências que entraram`)"
    comment: "Pendências pagas / pendências que entraram na safra."
    synonyms: [recovery rate, percentual recuperado, taxa de pagamento]
    {PCT}
  - name: Valor das parcelas que entraram
    expr: SUM(valor_parcela)
    {BRL}
  - name: Valor recuperado da safra
    expr: SUM(valor_pago)
    {BRL}
  - name: Dias até a baixa da safra
    expr: AVG(dias_ate_baixa)
"""))
SQL.append(mv("mv_qualidade_dados", f"""
version: 1.1
source: {C}.gold.dq_qualidade_diaria
comment: "Qualidade diária dos dados que chegam do sistema de origem: recebidos, barrados e avisos."
dimensions:
  - name: Dia
    expr: dia
    synonyms: [data, dia de extração]
  - name: Semana
    expr: "CAST(DATE_TRUNC('WEEK', dia) AS DATE)"
  - name: Mês
    expr: "CAST(DATE_TRUNC('MONTH', dia) AS DATE)"
measures:
  - name: Eventos recebidos
    expr: SUM(eventos_recebidos)
  - name: Eventos aptos
    expr: SUM(eventos_aptos)
  - name: Eventos barrados
    expr: SUM(eventos_barrados)
    synonyms: [quarentena, rejeitados, não aptos]
  - name: Taxa de barrados
    expr: "MEASURE(`Eventos barrados`) / MEASURE(`Eventos recebidos`)"
    synonyms: [percentual barrado, taxa de rejeição]
    {PCT}
  - name: Eventos duplicados
    expr: SUM(eventos_duplicados)
  - name: Taxa de duplicatas
    expr: "MEASURE(`Eventos duplicados`) / MEASURE(`Eventos recebidos`)"
    {PCT}
  - name: E-mail ausente
    expr: SUM(email_ausente)
  - name: Taxa de e-mail ausente
    expr: "MEASURE(`E-mail ausente`) / MEASURE(`Eventos aptos`)"
    {PCT}
  - name: CPF inválido
    expr: SUM(cpf_invalido)
  - name: Taxa de CPF inválido
    expr: "MEASURE(`CPF inválido`) / MEASURE(`Eventos aptos`)"
    {PCT}
  - name: CEP malformado
    expr: SUM(cep_malformado)
  - name: Forma de pagamento não cadastrada
    expr: SUM(forma_pagamento_nao_cadastrada)
    synonyms: [vazamento, forma inválida]
"""))

# Curva ABC de corretores (N22). A classe depende da seleção (foto, regional, produto), então é função governada e não
# medida de metric view (skill metric-views: medida que depende da seleção vira função). Classes pela participação
# acumulada no saldo, do maior para o menor: A até 80%, B até 95%, C o resto; o corretor que cruza o limite fica na
# classe de baixo do limite (a soma antes dele decide). Vendas sem corretor (NAO_INFORMADO) ficam fora do ranking.
# A data vai como texto AAAA-MM-DD: a Genie não aceita parâmetro DATE em função certificada, e uma função assim derruba o
# espaço inteiro (L118).
FUNCAO_ABC = f"""CREATE OR REPLACE FUNCTION {S}.curva_abc_corretores(
  data_foto STRING DEFAULT NULL COMMENT 'Dia no formato AAAA-MM-DD; usa a última foto até esse dia. Para hoje ou a posição atual, deixe vazio: vale a foto mais recente da carga, não a data do relógio.',
  regional STRING DEFAULT NULL COMMENT 'Regional do corretor; NULL ou vazio = todas.',
  produto STRING DEFAULT NULL COMMENT 'Nome do produto (como em mv_carteira_em_aberto); NULL ou vazio = todos.')
RETURNS TABLE (
  posicao INT COMMENT 'Posição do corretor no ranking do saldo em aberto (1 = maior).',
  corretor_sk BIGINT COMMENT 'Chave do corretor (entidade Corretor da ontologia).',
  corretor_registro_susep STRING COMMENT 'Registro SUSEP do corretor.',
  corretor_regional STRING COMMENT 'Regional do corretor.',
  saldo_em_aberto DECIMAL(38, 2) COMMENT 'Saldo em aberto do corretor na foto (parcela + multa + juros).',
  participacao DOUBLE COMMENT 'Participação do corretor no saldo da seleção.',
  participacao_acumulada DOUBLE COMMENT 'Participação acumulada até este corretor, do maior para o menor.',
  classe STRING COMMENT 'A (até 80% do saldo), B (até 95%) ou C (o resto).')
COMMENT 'Curva ABC dos corretores pelo saldo em aberto de uma foto da carteira, com filtro opcional de regional e produto. Use só para ranking, participação ou classe A/B/C por corretor. Não serve para o saldo total nem para o saldo por outra dimensão: esse vem de mv_carteira_em_aberto (e a função deixa de fora as vendas sem corretor). Saldo é semiaditivo: a função usa uma foto só. Vendas sem corretor (NAO_INFORMADO) ficam fora.'
RETURN
  WITH p AS (
    -- a Genie manda o texto 'NULL' nos opcionais: vazio e 'NULL' valem como sem filtro
    SELECT CASE WHEN upper(trim(curva_abc_corretores.data_foto)) NOT IN ('', 'NULL') THEN to_date(curva_abc_corretores.data_foto) END AS dia,
           CASE WHEN upper(trim(curva_abc_corretores.regional)) NOT IN ('', 'NULL') THEN curva_abc_corretores.regional END AS regional,
           CASE WHEN upper(trim(curva_abc_corretores.produto)) NOT IN ('', 'NULL') THEN curva_abc_corretores.produto END AS produto),
  foto AS (
    -- a última foto até o dia pedido ("hoje" depois da última carga = a foto mais recente)
    SELECT max(f.data_referencia_sk) AS sk FROM {C}.gold.fact_pagamento_pendente_snapshot f, p
    WHERE f.data_referencia_sk <= coalesce(CAST(date_format(p.dia, 'yyyyMMdd') AS INT), 99991231)),
  s AS (
    SELECT f.corretor_sk, c.corretor_registro_susep, c.corretor_regional, CAST(sum(f.valor_total_pendente) AS DECIMAL(38, 2)) AS saldo
    FROM {C}.gold.fact_pagamento_pendente_snapshot f
    JOIN foto ON f.data_referencia_sk = foto.sk
    JOIN {C}.gold.dim_corretor c ON c.corretor_sk = f.corretor_sk
    LEFT JOIN {C}.gold.dim_produto pr ON pr.produto_sk = f.produto_sk
    CROSS JOIN p
    WHERE c.corretor_id <> 'NAO_INFORMADO'
      AND (p.regional IS NULL OR c.corretor_regional = p.regional)
      AND (p.produto IS NULL OR pr.produto_nome = p.produto)
    GROUP BY f.corretor_sk, c.corretor_registro_susep, c.corretor_regional),
  a AS (
    SELECT s.*, CAST(saldo / sum(saldo) OVER () AS DOUBLE) AS participacao,
           CAST(sum(saldo) OVER (ORDER BY saldo DESC, corretor_sk ROWS UNBOUNDED PRECEDING) / sum(saldo) OVER () AS DOUBLE) AS acumulada,
           CAST(row_number() OVER (ORDER BY saldo DESC, corretor_sk) AS INT) AS posicao
    FROM s)
  SELECT posicao, corretor_sk, corretor_registro_susep, corretor_regional, saldo, participacao, acumulada,
         CASE WHEN acumulada - participacao < 0.80 THEN 'A' WHEN acumulada - participacao < 0.95 THEN 'B' ELSE 'C' END
  FROM a"""
SQL.append(FUNCAO_ABC)

def gerar_dominio(d):
    """`--dominio <nome>` fora do pos_venda (D-011): entidades, relações e glossário do domínio, com o catálogo como
    apelido (R10). O conteúdo vem do módulo `ontologia_sql` do domínio; o glossário, das Pages da semântica dele."""
    import importlib.util
    import dominios
    spec = importlib.util.spec_from_file_location(f"ontologia_{d['nome']}", d["ontologia_sql"])
    M = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(M)
    sem = dominios.conteudo(d)
    proibidas = sorted({c for _, _, cols, _ in M.VIEWS for c, _ in cols} & M.PROIBIDAS)
    if proibidas:   # P17: nenhuma coluna de saída com dado pessoal ou chave natural do cliente
        sys.exit(f"ontologia com coluna proibida: {proibidas}")
    sql = [f"CREATE SCHEMA IF NOT EXISTS {M.S} COMMENT {q(f'{M.NOME}: camada de ontologia, com entidades de negócio, relações e glossário. Sem identificadores pessoais.')}"]
    sql += [view(n, com, cols, sel, s=M.S) for n, com, cols, sel in M.VIEWS]
    sql.append(f"CREATE OR REPLACE TABLE {M.S}.entidades (entidade STRING COMMENT 'Nome da entidade de negócio', "
               f"objeto STRING COMMENT 'View da entidade na ontologia', chave STRING COMMENT 'Chave da entidade', "
               f"descricao STRING COMMENT 'Definição curta', origem STRING COMMENT 'Tabela de origem') "
               f"COMMENT {q(f'Catálogo das entidades da ontologia do {M.NOME}.')}")
    sql.append(f"INSERT INTO {M.S}.entidades VALUES " + ", ".join(
        f"({q(a)}, {q(M.S + '.' + b)}, {q(c)}, {q(e)}, {q(M.C + '.' + o)})" for a, b, c, e, o in M.ENTIDADES))
    sql.append(f"CREATE OR REPLACE TABLE {M.S}.relacoes (sujeito STRING COMMENT 'Entidade de origem', predicado STRING COMMENT 'Nome da relação entre as duas entidades (predicado)', "
               f"objeto STRING COMMENT 'Entidade de destino', cardinalidade STRING COMMENT 'Cardinalidade da relação (1:N, N:1, N:N)', chave STRING COMMENT 'Chave da ligação', "
               f"descricao STRING COMMENT 'Explicação da relação em linguagem de negócio') COMMENT {q(f'Relações entre as entidades do {M.NOME} (triplas sujeito-predicado-objeto).')}")
    sql.append(f"INSERT INTO {M.S}.relacoes VALUES " + ", ".join("(" + ", ".join(q(x) for x in r) + ")" for r in M.RELACOES))
    sql.append(f"CREATE OR REPLACE TABLE {M.S}.glossario (termo STRING COMMENT 'Termo de negócio (título da Page)', "
               f"subdominio STRING COMMENT 'Subdomínio do Discover', definicao STRING COMMENT 'Definição curta', "
               f"sinonimos ARRAY<STRING> COMMENT 'Sinônimos usados pelas pessoas') "
               f"COMMENT {q(f'Glossário do {M.NOME}: mesmo conteúdo das Pages do Discover.')}")
    sql.append(f"INSERT INTO {M.S}.glossario VALUES " + ", ".join(
        f"({q(p['titulo'])}, {q(sem.SUB[p['sub']]['nome'])}, {q(p['descricao'])}, array({', '.join(q(s) for s in p['sinonimos'])}))"
        for p in sem.PAGES))
    for nome, yaml in getattr(M, "MVS", []):   # T5.4: todo campo com `comment` (a Genie lê a descrição)
        import re
        campos = re.findall(r"^  - name: (.+)$", yaml, re.M)
        blocos = re.split(r"^  - name: .+$", yaml, flags=re.M)[1:]
        sem = [c for c, b in zip(campos, blocos) if "\n    comment:" not in b]
        if sem:
            sys.exit(f"{nome}: campo sem comment: {sem}")
        sql.append(f"CREATE OR REPLACE VIEW {M.S}.{nome}\nWITH METRICS\nLANGUAGE YAML\nAS $$\n{yaml.strip()}\n$$")
    if any(";\n\n" in c for c in sql):
        sys.exit("comando com ';' seguido de linha em branco: o separador dos arquivos .sql quebraria")
    saida = d["ontologia_saida"]
    saida.parent.mkdir(parents=True, exist_ok=True)
    cabecalho = (f"-- GERADO por governanca/gerar_ontologia_sql.py --dominio {d['nome']}: não edite, mude "
                 f"{d['ontologia_sql'].relative_to(dominios.RAIZ)} e gere de novo.\n"
                 f"-- {M.C} é apelido (R10): o nome real entra só na execução.\n\n")
    saida.write_text(cabecalho + ";\n\n".join(sql) + ";\n", encoding="utf-8")
    print(f"{saida.relative_to(dominios.RAIZ)}: {len(sql)} comandos, {len(M.VIEWS)} entidades, "
          f"{len(getattr(M, 'MVS', []))} metric views, 0 coluna proibida")


def conferir_dominio(d):
    """`--dominio <nome> --conferir`: roda cada par (metric view, SQL de referência) de CONFERENCIAS no warehouse e
    compara linha a linha (P19). Grava o resultado com apelidos em specs/<domínio>/CONFERENCIA_METRICAS.md."""
    import importlib.util
    from decimal import Decimal
    import dominios
    import sql_util
    spec = importlib.util.spec_from_file_location(f"ontologia_{d['nome']}", d["ontologia_sql"])
    M = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(M)
    real = lambda s: s.replace("{" + d["apelido"] + "}", d["catalogo"])

    def linhas(sql):
        estado, erro, r = sql_util.executar(real(sql))
        if estado != "SUCCEEDED":
            return None, d["anon"](erro or estado)
        return {str(x["k"]): [None if x[c] is None else round(Decimal(str(x[c])), 4) for c in "abc"] for x in r}, None

    saida, falhas = [f"# Conferência das metric views · {d['nome']}", "",
                     f"Gerado por `governanca/gerar_ontologia_sql.py --dominio {d['nome']} --conferir`: cada metric view "
                     "contra um SQL de referência na gold, linha a linha (T5.4, P19).", "",
                     "| Conferência | Linhas | Iguais | Resultado |", "|---|---|---|---|"], 0
    for nome, sql_mv, sql_ref in M.CONFERENCIAS:
        a, ea = linhas(sql_mv)
        b, eb = linhas(sql_ref)
        if ea or eb:
            falhas += 1
            saida.append(f"| {nome} | - | - | erro: {(ea or eb)[:120]} |")
            continue
        iguais = sum(1 for k in set(a) | set(b) if a.get(k) == b.get(k))
        total = len(set(a) | set(b))
        ok = iguais == total and total > 0
        falhas += not ok
        saida.append(f"| {nome} | {total} | {iguais} | {'ok' if ok else 'DIFERENTE'} |")
        if not ok:
            for k in sorted(set(a) | set(b)):
                if a.get(k) != b.get(k):
                    print(f"   {nome} | {k}: metric view {a.get(k)} x referência {b.get(k)}")
    saida += ["", f"**{len(M.CONFERENCIAS) - falhas} de {len(M.CONFERENCIAS)} conferências iguais.**", ""]
    arq = dominios.RAIZ / "specs" / d["nome"] / "CONFERENCIA_METRICAS.md"
    arq.write_text(d["anon"]("\n".join(saida)), encoding="utf-8")
    print("\n".join(saida[4:]))
    sys.exit(1 if falhas else 0)


if __name__ == "__main__" and "--dominio" in sys.argv and sys.argv[sys.argv.index("--dominio") + 1] != "pos_venda":
    import dominios as _D
    (conferir_dominio if "--conferir" in sys.argv else gerar_dominio)(_D.escolher())
elif __name__ == "__main__":
    (AQUI / "ontologia.sql").write_text(";\n\n".join(SQL) + ";\n", encoding="utf-8")          # para leitura
    (AQUI / "ontologia_sql.json").write_text(json.dumps(SQL, indent=1, ensure_ascii=False), encoding="utf-8")  # para executar
    print(f"ontologia.sql: {len(SQL)} comandos")
