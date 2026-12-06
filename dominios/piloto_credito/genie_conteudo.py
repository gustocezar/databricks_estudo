"""Espaços Genie do piloto C08 (T6.1, D-012): negócio (carteira, atraso e recebimentos) e qualidade (regras e donos).

Lido por `governanca/genie.py --dominio piloto_credito` (gerar, validar, criar, avaliar), que grava em
`specs/piloto_credito/genie/` com apelidos (R10): o SQL daqui usa `{catalogo_piloto}`, e o nome real entra só na
hora de rodar. As fontes são só a ontologia do piloto (D-012): as 4 metric views e as entidades sem dado pessoal.
A `linha_barrada` fica de fora: a chave da origem_a é o identificador do cliente (pergunta aberta ao dono).
Meta de acerto da avaliação: 90% por espaço (D-004). Mesmo formato do conteúdo do pos_venda em governanca/genie.py.
"""
O = "{catalogo_piloto}.ontologia"
MV_C, MV_A, MV_R, MV_Q = f"{O}.mv_carteira_em_aberto", f"{O}.mv_atraso", f"{O}.mv_recebimentos", f"{O}.mv_qualidade"

# ------------------------------------------------------------------------------------------------ instruções (texto)
_DADOS = """## DATA QUALITY NOTES
- Base fictícia de crédito do piloto C08. Fotos diárias da carteira de 01/11/2026 a 30/11/2026; pagamentos de 04/06/2026 a 30/11/2026.
- "hoje" é a data da foto mais recente (30/11/2026), não a do sistema.
- Produto ou canal NAO_IDENTIFICADO: contrato fora do cadastro (aviso contrato_inexistente)."""

INSTR_NEGOCIO = """## PURPOSE
- Área de crédito do piloto C08: saldo devedor da carteira, atraso (aging) e recebimentos.

## DISAMBIGUATION
- "hoje", "atual" ou sem data: `Foto mais recente` = true (mv_carteira_em_aberto ou mv_atraso).
- "fechamento", "abertura" ou "variação no mês": `Saldo de fechamento do mês`, `Saldo de abertura do mês`, `Variação do saldo no mês` por `Mês da foto`.
- "atraso", "inadimplência", "acima de 90 dias": mv_atraso.
- "recebido", "pago", "estorno": mv_recebimentos, pela data do pagamento; "recebido" sem mais detalhe é `Recebimento líquido`.
- Outros períodos ("em outubro", "segunda quinzena"): filtre pela data do dia (`Data da foto`, `Data do pagamento`), não pelo mês truncado.
- Só quebre por dia ou mês se pedido; senão, um total do período.

""" + _DADOS + """

## CONSTRAINTS
- Saldo é semiaditivo: nunca some datas diferentes; para um período use `Saldo de fechamento do mês` ou `Saldo médio diário`.
- Clientes só por cliente_sk e faixas; nunca CPF, nome, nascimento ou renda.

## Instructions you must follow when providing summaries
- R$ e percentuais com 2 casas decimais.
- Sempre diga a data da foto ou o período usado."""

INSTR_QUALIDADE = """## PURPOSE
- Donos das regras de qualidade do piloto C08 e quem faz a triagem: quanto do dado atende cada regra, em que base e
  dimensão estão as reprovações e que regras passam do limite que o negócio aceita.

## DISAMBIGUATION
- Números de qualidade: mv_qualidade (última execução do DQX, por dia do dado). "Dia" é o dia do dado, não o da execução.
- "regra", "dono", "versão", "vigência", "limite": regra_qualidade. A versão atual tem `vigente_ate` nula.
- "erro" barra a linha (quarentena); "aviso" deixa entrar e marca.
- "acima do limite" ou "precisa de ação": `Taxa de reprovação` maior que o `limite_taxa` da versão atual.
- Base é o apelido da origem (origem_a a origem_d).

""" + _DADOS + """
- Nas regras de unicidade o DQX conta todas as linhas do grupo repetido (2 linhas por duplicata).

## CONSTRAINTS
- Nunca mostre o conteúdo das linhas barradas nem dado pessoal.

## Instructions you must follow when providing summaries
- Percentuais com 2 casas decimais; diga a base e o período usados."""

INSTR = {"negocio": INSTR_NEGOCIO, "qualidade": INSTR_QUALIDADE}

FUNCOES = []   # o piloto não tem função de regra de cálculo certificada

# ------------------------------------------------------------------------------------------------ SQL de exemplo
_ATUAL = "(SELECT regra_id, max_by(limite_taxa, versao) AS limite_taxa FROM " + O + ".regra_qualidade WHERE vigente_ate IS NULL GROUP BY regra_id)"
EXEMPLOS = {
    # negócio
    "carteira_hoje_produto": ("Qual o saldo devedor atual por produto?",
        f"SELECT mv_carteira_em_aberto.`Data da foto`, mv_carteira_em_aberto.`Produto`, MEASURE(mv_carteira_em_aberto.`Saldo devedor`) AS saldo, "
        f"MEASURE(mv_carteira_em_aberto.`Parcelas em aberto`) AS parcelas FROM {MV_C} "
        f"WHERE mv_carteira_em_aberto.`Foto mais recente` = true GROUP BY ALL ORDER BY saldo DESC"),
    "abertura_fechamento_mes": ("Qual o saldo de abertura e de fechamento de cada mês e a variação?",
        f"SELECT mv_carteira_em_aberto.`Mês da foto`, MEASURE(mv_carteira_em_aberto.`Saldo de abertura do mês`) AS abertura, "
        f"MEASURE(mv_carteira_em_aberto.`Saldo de fechamento do mês`) AS fechamento, "
        f"MEASURE(mv_carteira_em_aberto.`Variação do saldo no mês`) AS variacao FROM {MV_C} GROUP BY ALL ORDER BY ALL"),
    "comparar_duas_datas": ("Compare o saldo devedor em 15/11/2026 e 30/11/2026 por canal de venda.",
        f"SELECT mv_carteira_em_aberto.`Canal de venda`, mv_carteira_em_aberto.`Data da foto`, "
        f"MEASURE(mv_carteira_em_aberto.`Saldo devedor`) AS saldo FROM {MV_C} "
        f"WHERE mv_carteira_em_aberto.`Data da foto` IN (DATE'2026-11-15', DATE'2026-11-30') GROUP BY ALL ORDER BY ALL"),
    "evolucao_diaria": ("Como evoluiu o saldo devedor dia a dia na segunda quinzena de novembro de 2026?",
        f"SELECT mv_carteira_em_aberto.`Data da foto`, MEASURE(mv_carteira_em_aberto.`Saldo devedor`) AS saldo FROM {MV_C} "
        f"WHERE mv_carteira_em_aberto.`Data da foto` BETWEEN DATE'2026-11-16' AND DATE'2026-11-30' GROUP BY ALL ORDER BY ALL"),
    "aging_hoje": ("Qual o saldo devedor por faixa de atraso hoje?",
        f"SELECT mv_carteira_em_aberto.`Faixa de atraso`, MEASURE(mv_carteira_em_aberto.`Saldo devedor`) AS saldo FROM {MV_C} "
        f"WHERE mv_carteira_em_aberto.`Foto mais recente` = true GROUP BY ALL ORDER BY ALL"),
    "pct90_produto_hoje": ("Qual o percentual do saldo acima de 90 dias por produto hoje?",
        f"SELECT mv_atraso.`Produto`, MEASURE(mv_atraso.`Percentual do saldo acima de 90 dias`) AS pct_acima_90 FROM {MV_A} "
        f"WHERE mv_atraso.`Foto mais recente` = true GROUP BY ALL ORDER BY pct_acima_90 DESC"),
    "top_canais_atraso": ("Quais os 2 canais com maior saldo em atraso hoje?",
        f"SELECT mv_atraso.`Canal de venda`, MEASURE(mv_atraso.`Saldo em atraso`) AS saldo_atraso FROM {MV_A} "
        f"WHERE mv_atraso.`Foto mais recente` = true GROUP BY ALL ORDER BY saldo_atraso DESC LIMIT 2"),
    "atraso_medio_status": ("Qual o atraso médio das parcelas atrasadas por status hoje?",
        f"SELECT mv_atraso.`Status da parcela`, MEASURE(mv_atraso.`Atraso médio das parcelas atrasadas`) AS atraso_medio FROM {MV_A} "
        f"WHERE mv_atraso.`Foto mais recente` = true GROUP BY ALL ORDER BY atraso_medio DESC"),
    "recebimento_mensal": ("Quanto recebemos por mês, líquido de estornos?",
        f"SELECT mv_recebimentos.`Mês do pagamento`, MEASURE(mv_recebimentos.`Recebimento líquido`) AS recebido FROM {MV_R} "
        f"GROUP BY ALL ORDER BY ALL"),
    "pagamentos_forma_periodo": ("Quanto foi pago e qual o ticket médio por forma de pagamento em outubro de 2026?",
        f"SELECT mv_recebimentos.`Forma de pagamento`, MEASURE(mv_recebimentos.`Valor pago`) AS pago, "
        f"MEASURE(mv_recebimentos.`Ticket médio do pagamento`) AS ticket FROM {MV_R} "
        f"WHERE mv_recebimentos.`Data do pagamento` BETWEEN DATE'2026-10-01' AND DATE'2026-10-31' "
        f"AND mv_recebimentos.`Tipo de movimento` = 'PAGAMENTO' GROUP BY ALL ORDER BY pago DESC"),
    "taxa_estorno_mes": ("Qual a taxa de estorno por mês?",
        f"SELECT mv_recebimentos.`Mês do pagamento`, MEASURE(mv_recebimentos.`Valor estornado`) AS estornado, "
        f"MEASURE(mv_recebimentos.`Taxa de estorno`) AS taxa FROM {MV_R} GROUP BY ALL ORDER BY ALL"),
    "contratos_produto_canal": ("Quantos contratos e qual o valor contratado por produto e canal?",
        f"SELECT contrato.produto, contrato.canal, count(1) AS contratos, sum(contrato.valor_contratado) AS valor_contratado "
        f"FROM {O}.contrato WHERE contrato.contrato_sk <> -1 GROUP BY ALL ORDER BY ALL"),
    "clientes_segmento": ("Quantos clientes há hoje por segmento e faixa de renda?",
        f"SELECT cliente.segmento, cliente.faixa_renda, count(1) AS clientes FROM {O}.cliente "
        f"WHERE cliente.atual AND cliente.cliente_sk <> -1 GROUP BY ALL ORDER BY ALL"),
    # qualidade
    "atende_por_base": ("Qual o percentual que atende as regras em cada base?",
        f"SELECT mv_qualidade.`Base`, MEASURE(mv_qualidade.`Checagens avaliadas`) AS checagens, "
        f"MEASURE(mv_qualidade.`Percentual que atende`) AS pct_atende FROM {MV_Q} GROUP BY ALL ORDER BY ALL"),
    "regras_que_mais_reprovam": ("Quais regras mais reprovam e de que tipo são?",
        f"SELECT mv_qualidade.`Regra`, mv_qualidade.`Tipo da regra`, MEASURE(mv_qualidade.`Reprovações`) AS reprovacoes "
        f"FROM {MV_Q} GROUP BY ALL ORDER BY reprovacoes DESC"),
    "taxa_por_dimensao": ("Qual a taxa de reprovação por dimensão de qualidade?",
        f"SELECT mv_qualidade.`Dimensão de qualidade`, MEASURE(mv_qualidade.`Taxa de reprovação`) AS taxa FROM {MV_Q} "
        f"GROUP BY ALL ORDER BY taxa DESC"),
    "regras_por_dono": ("Quantas regras com reprovação cada dono tem?",
        f"SELECT mv_qualidade.`Dono da regra`, MEASURE(mv_qualidade.`Regras com reprovação`) AS regras FROM {MV_Q} "
        f"GROUP BY ALL ORDER BY regras DESC"),
    "erro_aviso_por_base": ("Quantas reprovações de erro e de aviso há em cada base?",
        f"SELECT mv_qualidade.`Base`, MEASURE(mv_qualidade.`Reprovações de erro`) AS erros, "
        f"MEASURE(mv_qualidade.`Reprovações de aviso`) AS avisos FROM {MV_Q} GROUP BY ALL ORDER BY ALL"),
    "qualidade_mensal_base": ("Como variou a taxa de reprovação mês a mês na origem_d?",
        f"SELECT mv_qualidade.`Mês do dado`, MEASURE(mv_qualidade.`Taxa de reprovação`) AS taxa FROM {MV_Q} "
        f"WHERE mv_qualidade.`Base` = 'origem_d' GROUP BY ALL ORDER BY ALL"),
    "qualidade_dias_periodo": ("Qual a taxa de reprovação em cada dia de 24/11/2026 a 30/11/2026 na origem_c?",
        f"SELECT mv_qualidade.`Dia do dado`, MEASURE(mv_qualidade.`Taxa de reprovação`) AS taxa FROM {MV_Q} "
        f"WHERE mv_qualidade.`Base` = 'origem_c' AND mv_qualidade.`Dia do dado` BETWEEN DATE'2026-11-24' AND DATE'2026-11-30' "
        f"GROUP BY ALL ORDER BY ALL"),
    "regras_acima_limite": ("Quais regras estão acima do limite de taxa que o negócio aceita?",
        f"WITH t AS (SELECT mv_qualidade.`Regra` AS regra, MEASURE(mv_qualidade.`Taxa de reprovação`) AS taxa FROM {MV_Q} GROUP BY ALL) "
        f"SELECT t.regra, t.taxa, r.limite_taxa FROM t JOIN {_ATUAL} r ON r.regra_id = t.regra "
        f"WHERE t.taxa > r.limite_taxa ORDER BY t.taxa DESC"),
    "regras_sem_reprovacao": ("Quais regras não reprovaram nenhuma linha?",
        f"SELECT regra FROM (SELECT mv_qualidade.`Regra` AS regra, MEASURE(mv_qualidade.`Reprovações`) AS reprovacoes "
        f"FROM {MV_Q} GROUP BY ALL) WHERE reprovacoes = 0 ORDER BY regra"),
    "catalogo_versao_atual": ("Quais regras de erro estão no catálogo, com dono e limite da versão atual?",
        f"SELECT regra_qualidade.base, regra_qualidade.regra_id, regra_qualidade.versao, regra_qualidade.dono, "
        f"regra_qualidade.limite_taxa FROM {O}.regra_qualidade "
        f"WHERE regra_qualidade.tipo = 'erro' AND regra_qualidade.vigente_ate IS NULL ORDER BY ALL"),
    "versoes_e_vigencia": ("Quais regras têm mais de uma versão e desde quando vale cada uma?",
        f"SELECT regra_qualidade.regra_id, regra_qualidade.versao, regra_qualidade.vigente_de, regra_qualidade.vigente_ate, "
        f"regra_qualidade.limite_taxa FROM {O}.regra_qualidade WHERE regra_qualidade.regra_id IN "
        f"(SELECT regra_id FROM {O}.regra_qualidade GROUP BY regra_id HAVING count(1) > 1) ORDER BY ALL"),
}

USO = {
    "carteira_hoje_produto": "Use para o saldo e as parcelas de hoje por uma dimensão: filtre a foto mais recente e diga a data.",
    "abertura_fechamento_mes": "Use para abertura, fechamento e variação do mês: medidas do mês por Mês da foto, nunca a soma dos dias.",
    "comparar_duas_datas": "Use para comparar a carteira em datas exatas: filtre as datas em Data da foto, sem somar entre elas.",
    "evolucao_diaria": "Use para a série diária do saldo num período: filtre Data da foto e agrupe por ela.",
    "aging_hoje": "Use para o aging de hoje: saldo devedor por Faixa de atraso na foto mais recente.",
    "pct90_produto_hoje": "Use para percentuais de atraso por uma dimensão na posição atual (mv_atraso).",
    "top_canais_atraso": "Use para os N maiores de uma medida de atraso hoje: foto mais recente, ordenação e LIMIT.",
    "atraso_medio_status": "Use para dias médios de atraso das parcelas atrasadas, por uma dimensão, hoje.",
    "recebimento_mensal": "Use para o recebido por mês: Recebimento líquido (pagamentos menos estornos) por Mês do pagamento.",
    "pagamentos_forma_periodo": "Use para pagamentos de um período por forma: filtre Data do pagamento e o tipo PAGAMENTO.",
    "taxa_estorno_mes": "Use para estornos em valor e em taxa por mês.",
    "contratos_produto_canal": "Use para contar contratos e somar valor contratado na entidade contrato, sem o contrato -1.",
    "clientes_segmento": "Use para contar clientes de hoje (atual = true) por segmento, UF ou faixa, sem o cliente -1.",
    "atende_por_base": "Use para o percentual que atende as regras por base ou por outra dimensão da mv_qualidade.",
    "regras_que_mais_reprovam": "Use para ranking de regras por reprovações, com o tipo (erro ou aviso).",
    "taxa_por_dimensao": "Use para a taxa de reprovação por dimensão de qualidade.",
    "regras_por_dono": "Use para quantas regras de cada dono reprovaram alguma linha.",
    "erro_aviso_por_base": "Use para separar reprovações de erro (quarentena) e de aviso (marcadas) por base.",
    "qualidade_mensal_base": "Use para a tendência mensal da qualidade de uma base: filtre a Base e agrupe por Mês do dado.",
    "qualidade_dias_periodo": "Use para a qualidade dia a dia num período: filtre Dia do dado e a Base.",
    "regras_acima_limite": "Use para a triagem: regras com taxa acima do limite_taxa da versão atual (vigente_ate nula).",
    "regras_sem_reprovacao": "Use para listar regras com zero reprovações (zero também é medido).",
    "catalogo_versao_atual": "Use para o catálogo de regras na versão atual (vigente_ate nula): base, dono e limite.",
    "versoes_e_vigencia": "Use para versões e vigência das regras: a regra vale pela data do dado (P41).",
}

# trechos de filtro (entram no espaço só depois de validados)
TRECHOS = {
    "foto_mais_recente": {
        "display_name": "Foto mais recente",
        "sql": "mv_carteira_em_aberto.`Foto mais recente` = true",
        "synonyms": ["hoje", "atual", "posição atual", "situação atual"],
        "validar": (f"SELECT mv_carteira_em_aberto.`Data da foto`, MEASURE(mv_carteira_em_aberto.`Parcelas em aberto`) AS parcelas "
                    f"FROM {MV_C} WHERE mv_carteira_em_aberto.`Foto mais recente` = true GROUP BY ALL"),
    },
    "versao_atual_regra": {
        "display_name": "Versão atual da regra",
        "sql": "regra_qualidade.vigente_ate IS NULL",
        "synonyms": ["versão vigente", "regra atual", "versão em vigor"],
        "validar": f"SELECT regra_qualidade.regra_id, regra_qualidade.versao FROM {O}.regra_qualidade WHERE regra_qualidade.vigente_ate IS NULL",
    },
}

# ------------------------------------------------------------------------------------------------ avaliação (benchmarks)
B = {
    # negócio
    "saldo_hoje": ("Qual o saldo devedor hoje?",
        f"SELECT MEASURE(`Saldo devedor`) AS saldo FROM {MV_C} WHERE `Foto mais recente` = true"),
    "saldo_produto_hoje": ("Qual o saldo devedor por produto na posição atual?",
        f"SELECT `Produto`, MEASURE(`Saldo devedor`) AS saldo FROM {MV_C} WHERE `Foto mais recente` = true GROUP BY ALL ORDER BY saldo DESC"),
    "saldo_canal_1511": ("Qual era o saldo devedor em 15/11/2026 por canal de venda?",
        f"SELECT `Canal de venda`, MEASURE(`Saldo devedor`) AS saldo FROM {MV_C} WHERE `Data da foto` = DATE'2026-11-15' "
        f"GROUP BY ALL ORDER BY saldo DESC"),
    "fechamento_nov": ("Qual o saldo de fechamento de novembro de 2026?",
        f"SELECT MEASURE(`Saldo de fechamento do mês`) AS fechamento FROM {MV_C} WHERE `Mês da foto` = DATE'2026-11-01'"),
    "variacao_nov": ("Quanto a carteira variou em novembro de 2026, do saldo de abertura ao de fechamento?",
        f"SELECT MEASURE(`Variação do saldo no mês`) AS variacao FROM {MV_C} WHERE `Mês da foto` = DATE'2026-11-01'"),
    "saldo_medio_nov": ("Qual foi o saldo devedor médio diário em novembro de 2026?",
        f"SELECT MEASURE(`Saldo médio diário`) AS saldo_medio FROM {MV_C} WHERE `Mês da foto` = DATE'2026-11-01'"),
    "aging_hoje": ("Qual o saldo devedor por faixa de atraso hoje?",
        f"SELECT `Faixa de atraso`, MEASURE(`Saldo devedor`) AS saldo FROM {MV_C} WHERE `Foto mais recente` = true GROUP BY ALL ORDER BY ALL"),
    "pct_atraso_hoje": ("Qual o percentual do saldo em atraso hoje?",
        f"SELECT MEASURE(`Percentual do saldo em atraso`) AS pct FROM {MV_A} WHERE `Foto mais recente` = true"),
    "pct90_produto_hoje": ("Qual o percentual do saldo acima de 90 dias de cada produto hoje?",
        f"SELECT `Produto`, MEASURE(`Percentual do saldo acima de 90 dias`) AS pct FROM {MV_A} WHERE `Foto mais recente` = true "
        f"GROUP BY ALL ORDER BY pct DESC"),
    "contratos_atraso_hoje": ("Quantos contratos estão em atraso hoje?",
        f"SELECT MEASURE(`Contratos em atraso`) AS contratos FROM {MV_A} WHERE `Foto mais recente` = true"),
    "recebido_mes": ("Quanto recebemos por mês em 2026, líquido de estornos?",
        f"SELECT `Mês do pagamento`, MEASURE(`Recebimento líquido`) AS recebido FROM {MV_R} WHERE year(`Data do pagamento`) = 2026 "
        f"GROUP BY ALL ORDER BY ALL"),
    "pagamentos_forma_out": ("Quantos pagamentos foram feitos em outubro de 2026 por forma de pagamento, sem contar estornos?",
        f"SELECT `Forma de pagamento`, MEASURE(`Pagamentos`) AS pagamentos FROM {MV_R} "
        f"WHERE `Data do pagamento` BETWEEN DATE'2026-10-01' AND DATE'2026-10-31' AND `Tipo de movimento` = 'PAGAMENTO' "
        f"GROUP BY ALL ORDER BY pagamentos DESC"),
    "estorno_nov": ("Quanto foi estornado em novembro de 2026?",
        f"SELECT MEASURE(`Valor estornado`) AS estornado FROM {MV_R} WHERE `Mês do pagamento` = DATE'2026-11-01'"),
    "ticket_set": ("Qual foi o ticket médio dos pagamentos em setembro de 2026?",
        f"SELECT MEASURE(`Ticket médio do pagamento`) AS ticket FROM {MV_R} WHERE `Mês do pagamento` = DATE'2026-09-01'"),
    "valor_contratado_produto": ("Qual o valor contratado total por produto?",
        f"SELECT produto, sum(valor_contratado) AS valor_contratado FROM {O}.contrato WHERE contrato_sk <> -1 GROUP BY ALL ORDER BY ALL"),
    # qualidade
    "atende_base": ("Qual o percentual que atende as regras em cada base?",
        f"SELECT `Base`, MEASURE(`Percentual que atende`) AS pct FROM {MV_Q} GROUP BY ALL ORDER BY ALL"),
    "top5_regras": ("Quais as 5 regras com mais reprovações?",
        f"SELECT `Regra`, MEASURE(`Reprovações`) AS reprovacoes FROM {MV_Q} GROUP BY ALL ORDER BY reprovacoes DESC LIMIT 5"),
    "taxa_dimensao": ("Qual a taxa de reprovação de cada dimensão de qualidade?",
        f"SELECT `Dimensão de qualidade`, MEASURE(`Taxa de reprovação`) AS taxa FROM {MV_Q} GROUP BY ALL ORDER BY taxa DESC"),
    "regras_com_reprovacao": ("Quantas regras reprovaram pelo menos uma linha?",
        f"SELECT MEASURE(`Regras com reprovação`) AS regras FROM {MV_Q}"),
    "erros_origem_c": ("Quantas reprovações de erro teve a origem_c?",
        f"SELECT MEASURE(`Reprovações de erro`) AS erros FROM {MV_Q} WHERE `Base` = 'origem_c'"),
    "avisos_base": ("Quantas reprovações de aviso há por base?",
        f"SELECT `Base`, MEASURE(`Reprovações de aviso`) AS avisos FROM {MV_Q} GROUP BY ALL ORDER BY ALL"),
    "regras_dono": ("Quantas regras com reprovação tem cada dono de regra?",
        f"SELECT `Dono da regra`, MEASURE(`Regras com reprovação`) AS regras FROM {MV_Q} GROUP BY ALL ORDER BY ALL"),
    "taxa_mes_origem_d": ("Qual a taxa de reprovação da origem_d em cada mês do dado?",
        f"SELECT `Mês do dado`, MEASURE(`Taxa de reprovação`) AS taxa FROM {MV_Q} WHERE `Base` = 'origem_d' GROUP BY ALL ORDER BY ALL"),
    "pior_dia_origem_c": ("Qual dia de novembro de 2026 teve mais reprovações na origem_c?",
        f"SELECT `Dia do dado`, MEASURE(`Reprovações`) AS reprovacoes FROM {MV_Q} WHERE `Base` = 'origem_c' "
        f"AND `Dia do dado` BETWEEN DATE'2026-11-01' AND DATE'2026-11-30' GROUP BY ALL ORDER BY reprovacoes DESC LIMIT 1"),
    "regras_erro_catalogo": ("Quantas regras de erro há no catálogo do piloto?",
        f"SELECT count(DISTINCT regra_id) AS regras FROM {O}.regra_qualidade WHERE tipo = 'erro'"),
    "regras_duas_versoes": ("Quais regras têm mais de uma versão no catálogo?",
        f"SELECT regra_id, count(1) AS versoes FROM {O}.regra_qualidade GROUP BY regra_id HAVING count(1) > 1 ORDER BY regra_id"),
    "acima_limite": ("Quais regras têm taxa de reprovação acima do limite aceito na versão atual?",
        f"WITH t AS (SELECT `Regra` AS regra, MEASURE(`Taxa de reprovação`) AS taxa FROM {MV_Q} GROUP BY ALL) "
        f"SELECT t.regra, t.taxa FROM t JOIN {_ATUAL} r ON r.regra_id = t.regra WHERE t.taxa > r.limite_taxa ORDER BY t.regra"),
    "zero_reprovacao": ("Quais regras não reprovaram nenhuma linha?",
        f"SELECT regra FROM (SELECT `Regra` AS regra, MEASURE(`Reprovações`) AS r FROM {MV_Q} GROUP BY ALL) WHERE r = 0 ORDER BY regra"),
}

# dimensões categóricas (assistência de formato e correspondência de valores)
DIM_MV = {
    MV_C: ["Canal de venda", "Faixa de atraso", "Produto", "Status da parcela"],
    MV_A: ["Canal de venda", "Faixa de atraso", "Produto", "Status da parcela"],
    MV_R: ["Canal de venda", "Forma de pagamento", "Produto", "Tipo de movimento"],
    MV_Q: ["Base", "Dimensão de qualidade", "Dono da regra", "Regra", "Tipo da regra"],
}
# colunas de tabela com correspondência de valores
COLUNAS_TABELA = {
    "contrato": ["canal", "produto"],
    "cliente": ["faixa_etaria", "faixa_renda", "segmento", "uf"],
    "regra_qualidade": ["area", "base", "dimensao", "dono", "regra_id", "status", "tipo"],
}

ESPACOS = {
    "negocio": {
        "titulo": "Piloto C08 · Crédito (carteira, atraso e recebimentos)",
        "descricao": ("Para a área de crédito do piloto C08: saldo devedor da carteira por dia e por mês (abertura, fechamento e "
                      "variação), atraso por faixa, produto e canal, e recebimentos com estornos. Clientes só por faixas, sem "
                      "dado pessoal. Base fictícia."),
        "mvs": [MV_C, MV_A, MV_R],
        "tabelas": [f"{O}.contrato", f"{O}.cliente"],
        "amostras": ["Qual o saldo devedor hoje por produto?",
                     "Qual o percentual do saldo acima de 90 dias por canal?",
                     "Quanto a carteira variou em novembro?",
                     "Quanto recebemos por mês e qual a taxa de estorno?",
                     "Quantos contratos em atraso há hoje?"],
        "exemplos": ["carteira_hoje_produto", "abertura_fechamento_mes", "comparar_duas_datas", "evolucao_diaria", "aging_hoje",
                     "pct90_produto_hoje", "top_canais_atraso", "atraso_medio_status", "recebimento_mensal",
                     "pagamentos_forma_periodo", "taxa_estorno_mes", "contratos_produto_canal", "clientes_segmento"],
        "avaliacao": ["saldo_hoje", "saldo_produto_hoje", "saldo_canal_1511", "fechamento_nov", "variacao_nov", "saldo_medio_nov",
                      "aging_hoje", "pct_atraso_hoje", "pct90_produto_hoje", "contratos_atraso_hoje", "recebido_mes",
                      "pagamentos_forma_out", "estorno_nov", "ticket_set", "valor_contratado_produto"],
        "funcoes": FUNCOES,
    },
    "qualidade": {
        "titulo": "Piloto C08 · Qualidade do dado (regras e donos)",
        "descricao": ("Para os donos das regras de qualidade do piloto C08 e quem faz a triagem: quanto do dado de cada base "
                      "atende as 15 regras do catálogo, reprovações de erro e de aviso por regra, dimensão e dia do dado, "
                      "versões e vigência das regras e as que passam do limite aceito. Base fictícia."),
        "mvs": [MV_Q],
        "tabelas": [f"{O}.regra_qualidade"],
        "amostras": ["Qual o percentual que atende as regras em cada base?",
                     "Quais regras mais reprovam?",
                     "Quais regras estão acima do limite aceito?",
                     "Como variou a qualidade da origem_d mês a mês?",
                     "Quais regras mudaram de versão?"],
        "exemplos": ["atende_por_base", "regras_que_mais_reprovam", "taxa_por_dimensao", "regras_por_dono", "erro_aviso_por_base",
                     "qualidade_mensal_base", "qualidade_dias_periodo", "regras_acima_limite", "regras_sem_reprovacao",
                     "catalogo_versao_atual", "versoes_e_vigencia"],
        "avaliacao": ["atende_base", "top5_regras", "taxa_dimensao", "regras_com_reprovacao", "erros_origem_c", "avisos_base",
                      "regras_dono", "taxa_mes_origem_d", "pior_dia_origem_c", "regras_erro_catalogo", "regras_duas_versoes",
                      "acima_limite", "zero_reprovacao"],
        "funcoes": FUNCOES,
    },
}
