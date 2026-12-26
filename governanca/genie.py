#!/usr/bin/env python3
"""Espaços Genie do domínio Pós-venda: analista financeiro, diretor financeiro e, fora do grupo da C01, a descoberta.

  python3 genie.py gerar     monta as configurações (genie/<espaco>.json) e a lista de SQL a validar
  python3 genie.py validar   roda no warehouse todo SQL de exemplo e de avaliação (precisa da cota) -> genie/validacao.json
  python3 genie.py criar [espaco...]  cria ou atualiza os espaços (padrão: todos), só com o SQL que passou na validação
  python3 genie.py avaliar   faz cada pergunta de avaliação à Genie (Conversation API) e compara com o resultado esperado
  python3 genie.py reavaliar [arquivo]  compara de novo, sem cota, as respostas gravadas (padrão: genie/avaliacao.json)
  python3 genie.py testar    testes do comparador, sem workspace

Fontes: metric views de pos_venda.ontologia (definição única das métricas), mais detalhe sem dados pessoais para o analista.

O espaço `descoberta` (C29, opção A, 12/12/2026) é outro: confere a descoberta da base (governanca/descobrir_base.py
`--genie`, N28) e lê a bronze e o cadastro de apólices, que têm dado pessoal. Por isso ele fica FORA do grupo
`genie_pos_venda_leitores` da C01: governanca/acesso_genie.py só repassa as fontes dos espaços analista e diretor, e
o espaço da descoberta fica só com quem o criou. As instruções pedem só agregados, sem identificador de pessoa.

Com `--dominio <nome>` (D-011), o conteúdo vem do módulo do domínio (no piloto C08, dominios/piloto_credito/
genie_conteudo.py) e os arquivos vão para a pasta dele, com apelidos (R10): o SQL guarda `{catalogo_piloto}`, o nome
real entra só na hora de rodar no warehouse ou de criar o espaço, e o que volta é gravado com apelidos.
"""
import functools
import json
from collections import Counter
import pathlib
import re
import subprocess
import sys
import time
import unicodedata
import uuid

import dominios as _D
import sql_util

AQUI = pathlib.Path(__file__).resolve().parent
PASTA = AQUI / "genie"
PERFIL, WAREHOUSE = "dbx-workshop", "5f010b8396e591fb"
NS = uuid.UUID("6f1c2a3e-0000-4000-8000-0000000000aa")
O = "pos_venda.ontologia"
MV_C, MV_R, MV_S, MV_Q = f"{O}.mv_carteira_em_aberto", f"{O}.mv_recuperacao", f"{O}.mv_safra_recuperacao", f"{O}.mv_qualidade_dados"


def hid(*partes):
    return uuid.uuid5(NS, "|".join(partes)).hex


# ------------------------------------------------------------------------------------------------ instruções (texto)
INSTR_COMUM = """## DISAMBIGUATION
- "hoje", "atual" ou sem data: `Foto mais recente` = true na mv_carteira_em_aberto.
- "fechamento" ou "fim do mês": `Saldo de fechamento` por `Mês de referência`.
- "mês a mês", "MoM" ou variação entre fins de mês: `Variação mensal do saldo` ou `Variação mensal do valor recuperado`, com o mês (`Mês de referência`, `Mês da baixa`), não a data do dia.
- Variação entre duas datas: `Saldo em aberto` em cada data; `Variação do saldo no período` só por mês.
- "acumulado no ano" ou "YTD": `Valor recuperado acumulado no ano` com o mês da baixa.
- "ranking" ou "posição": `Posição no ranking...`, sem medidas de fechamento, início, mês anterior ou acumulado na mesma consulta.
- "recuperado", "pago", "baixas": mv_recuperacao (data da baixa).
- "taxa de recuperação": mv_safra_recuperacao por `Safra de entrada`.
- Outros períodos ("em outubro", "semanas de dezembro"): filtre pela data do dia (`Dia`, `Data de referência`, `Data da baixa`, `Data de entrada`), nunca pela dimensão truncada (`Semana`, `Mês`, `Safra de entrada`).
- Só quebre por dia, semana ou mês se pedido; senão, um total do período.

## DATA QUALITY NOTES
- Dados sintéticos desde 19/05/2026, uma foto por dia; "hoje" é a data da foto mais recente, não a do sistema.
- Forma de pagamento NAO_CADASTRADA (dez/2026) vazou da barreira de qualidade.
- Safras recentes tiveram menos tempo para pagar (taxa menor).

## CONSTRAINTS
- Saldo é semiaditivo: nunca some datas diferentes; para um período use `Saldo de fechamento`, `Saldo no início do período` ou `Saldo médio diário`.
- Nunca mostre nome, CPF, RG, e-mail, telefone ou endereço de clientes ou corretores.

## Instructions you must follow when providing summaries
- R$ e percentuais com 2 casas decimais.
- Sempre diga a data de referência ou o período usado."""

# C29 (opção A): o espaço da descoberta lê a bronze e o cadastro; responde só com agregado (contagem, soma, grupos)
INSTR_DESCOBERTA = """## PURPOSE
- Conferir a descoberta da base bruta (grão, chave, valores negativos, combinações de status e identidades entre
  valores) da bronze de eventos de pendências e do cadastro de apólices do Pós-venda (seguro de vida).
- Quem pergunta é o script de descoberta: a resposta é conferida rodando de novo o SQL que você gerar.

## CONSTRAINTS
- Responda só com agregados: contagens, somas e grupos por colunas de domínio pequeno. Nunca liste linhas.
- Nunca mostre nome, CPF, RG, e-mail, telefone, endereço, data de nascimento nem identificador de pessoa.
- Use a tabela que a pergunta nomeia, inteira, sem filtro de data, salvo se a pergunta pedir.
- Conte linhas com count(*). Valor nulo numa soma de colunas conta como zero só quando a pergunta disser.
- Compare valores monetários com a tolerância que a pergunta der (ex.: 0,01).
- Uma consulta por pergunta, sem LIMIT, a não ser que a pergunta peça os N maiores.

## DATA QUALITY NOTES
- A bronze é append-only: uma linha por evento de pendência em cada data_extracao; há duplicatas de propósito.
- Dados sintéticos."""

INSTR = {
    "descoberta": INSTR_DESCOBERTA,
    "analista": "## PURPOSE\n- Analistas financeiros do Pós-venda (seguro de vida): saldo, aging, cobrança, recuperação e dados não aptos.\n"
                "- Detalhe por pendência na view pendencia (sem dados pessoais).\n\n" + INSTR_COMUM,
    "diretor": "## PURPOSE\n- Diretoria financeira do Pós-venda (seguro de vida): visão executiva de risco da carteira, recuperação e "
               "confiabilidade dos dados. Respostas curtas, com tendência e comparação.\n\n" + INSTR_COMUM,
}

# ------------------------------------------------------------------------------------------------ funções de regra (ativos confiáveis)
# Regras de cálculo do pós-venda (pos_venda/regras): a Genie usa a função para simular valores em vez de refazer a conta.
# cpf_valido fica de fora: os espaços não têm dado pessoal.
FUNCOES = [f"pos_venda.regras.{f}" for f in ("faixa_atraso", "valor_multa", "valor_juros", "valor_total_pendente")]
# curva ABC de corretores (N22): função de tabela da ontologia, porque a classe depende da seleção. Data como texto: a Genie
# recusa parâmetro DATE em função certificada e o espaço inteiro para de responder (L118)
FUNCOES = FUNCOES + ["pos_venda.ontologia.curva_abc_corretores"]

# ------------------------------------------------------------------------------------------------ SQL de exemplo (formas de consulta)
EXEMPLOS = {
    "simulacao_valor_pendente": ("Quanto fica uma parcela de R$ 250,00 com 45 dias de atraso: faixa, multa, juros e total pendente?",
        "SELECT pos_venda.regras.faixa_atraso(45) AS faixa_atraso, pos_venda.regras.valor_multa(CAST(250.00 AS DECIMAL(14,2))) AS multa, "
        "pos_venda.regras.valor_juros(CAST(250.00 AS DECIMAL(14,2)), 45) AS juros, "
        "pos_venda.regras.valor_total_pendente(CAST(250.00 AS DECIMAL(14,2)), 45) AS total_pendente"),
    "carteira_atual_por_dimensao": ("Qual o saldo em aberto atual por fase da cobrança?",
        f"SELECT mv_carteira_em_aberto.`Data de referência`, mv_carteira_em_aberto.`Fase da cobrança`, "
        f"MEASURE(mv_carteira_em_aberto.`Saldo em aberto`) AS saldo, MEASURE(mv_carteira_em_aberto.`Pendências em aberto`) AS pendencias "
        f"FROM {MV_C} WHERE mv_carteira_em_aberto.`Foto mais recente` = true GROUP BY ALL ORDER BY saldo DESC"),
    "evolucao_fim_de_mes": ("Mostre o saldo em aberto de fechamento de cada mês por grupo do motivo.",
        f"SELECT mv_carteira_em_aberto.`Mês de referência`, mv_carteira_em_aberto.`Grupo do motivo`, "
        f"MEASURE(mv_carteira_em_aberto.`Saldo de fechamento`) AS saldo_fechamento FROM {MV_C} "
        f"GROUP BY ALL ORDER BY ALL"),
    "variacao_mensal_saldo": ("Qual a variação mensal do saldo de fechamento?",
        f"SELECT mv_carteira_em_aberto.`Mês de referência`, MEASURE(mv_carteira_em_aberto.`Saldo de fechamento`) AS saldo_fechamento, "
        f"MEASURE(mv_carteira_em_aberto.`Saldo de fechamento do mês anterior`) AS mes_anterior, "
        f"MEASURE(mv_carteira_em_aberto.`Variação mensal do saldo`) AS variacao FROM {MV_C} GROUP BY ALL ORDER BY ALL"),
    "variacao_entre_fechamentos": ("Qual a variação do saldo entre o fim de agosto e o fim de setembro de 2026?",
        f"SELECT mv_carteira_em_aberto.`Mês de referência`, MEASURE(mv_carteira_em_aberto.`Saldo de fechamento do mês anterior`) AS fechamento_anterior, "
        f"MEASURE(mv_carteira_em_aberto.`Saldo de fechamento`) AS fechamento, MEASURE(mv_carteira_em_aberto.`Variação mensal do saldo`) AS variacao "
        f"FROM {MV_C} WHERE mv_carteira_em_aberto.`Mês de referência` = DATE'2026-09-01' GROUP BY ALL"),
    "recuperado_acumulado_ano": ("Quanto recuperamos por mês e no acumulado do ano?",
        f"SELECT mv_recuperacao.`Mês da baixa`, MEASURE(mv_recuperacao.`Valor recuperado`) AS recuperado, "
        f"MEASURE(mv_recuperacao.`Valor recuperado acumulado no ano`) AS acumulado_ano FROM {MV_R} GROUP BY ALL ORDER BY ALL"),
    "ranking_recuperacao": ("Qual a posição de cada produto no ranking de valor recuperado em dezembro de 2026?",
        f"SELECT mv_recuperacao.`Produto`, MEASURE(mv_recuperacao.`Valor recuperado`) AS recuperado, "
        f"MEASURE(mv_recuperacao.`Posição no ranking de recuperação`) AS posicao FROM {MV_R} "
        f"WHERE mv_recuperacao.`Mês da baixa` = DATE'2026-12-01' GROUP BY ALL ORDER BY posicao"),
    "comparar_duas_datas": ("Compare a quantidade de pendências em aberto em 31/10/2026 e 30/11/2026 por canal de venda.",
        f"SELECT mv_carteira_em_aberto.`Canal de venda`, mv_carteira_em_aberto.`Data de referência`, "
        f"MEASURE(mv_carteira_em_aberto.`Pendências em aberto`) AS pendencias FROM {MV_C} "
        f"WHERE mv_carteira_em_aberto.`Data de referência` IN (DATE'2026-10-31', DATE'2026-11-30') GROUP BY ALL ORDER BY ALL"),
    "ranking_top_n": ("Quais 5 regionais têm o maior percentual do saldo acima de 60 dias na posição atual?",
        f"SELECT mv_carteira_em_aberto.`Regional`, MEASURE(mv_carteira_em_aberto.`Percentual do saldo acima de 60 dias`) AS pct_acima_60 "
        f"FROM {MV_C} WHERE mv_carteira_em_aberto.`Foto mais recente` = true GROUP BY ALL ORDER BY pct_acima_60 DESC LIMIT 5"),
    "recuperacao_mensal": ("Quanto foi recuperado por mês e por categoria do produto?",
        f"SELECT mv_recuperacao.`Mês da baixa`, mv_recuperacao.`Categoria do produto`, MEASURE(mv_recuperacao.`Valor recuperado`) AS recuperado, "
        f"MEASURE(mv_recuperacao.`Pendências pagas`) AS pagas FROM {MV_R} GROUP BY ALL ORDER BY ALL"),
    "taxa_por_safra": ("Qual a taxa de recuperação por safra de entrada e periodicidade?",
        f"SELECT mv_safra_recuperacao.`Safra de entrada`, mv_safra_recuperacao.`Periodicidade`, "
        f"MEASURE(mv_safra_recuperacao.`Taxa de recuperação`) AS taxa FROM {MV_S} GROUP BY ALL ORDER BY ALL"),
    "qualidade_semanal": ("Como variou a taxa de e-mail ausente em cada semana de novembro de 2026?",
        f"SELECT mv_qualidade_dados.`Semana`, MEASURE(mv_qualidade_dados.`Taxa de e-mail ausente`) AS taxa FROM {MV_Q} "
        f"WHERE mv_qualidade_dados.`Dia` BETWEEN DATE'2026-11-01' AND DATE'2026-11-30' GROUP BY ALL ORDER BY ALL"),
    "detalhe_pendencias": ("Liste as pendências da apólice VID000289125 com status e valores.",
        f"SELECT pendencia.pendencia_id, pendencia.numero_parcela, pendencia.status_cobranca, pendencia.data_vencimento, "
        f"pendencia.data_baixa, pendencia.valor_parcela, pendencia.valor_pago FROM {O}.pendencia "
        f"WHERE pendencia.numero_apolice = 'VID000289125' ORDER BY pendencia.numero_parcela"),
}

# orientação de uso de cada exemplo (item 7 do scanner): quando a Genie deve seguir esta forma de consulta
USO = {
    "simulacao_valor_pendente": "Use para simular faixa, multa, juros e total de um valor e atraso hipotéticos, com as funções de regra; não consulta a carteira.",
    "carteira_atual_por_dimensao": "Use para o saldo e as pendências de hoje por uma dimensão: filtre a foto mais recente e diga a data.",
    "evolucao_fim_de_mes": "Use para a evolução mês a mês do saldo: Saldo de fechamento por Mês de referência, nunca a soma dos dias.",
    "variacao_mensal_saldo": "Use para variação ou MoM do saldo entre fins de mês consecutivos.",
    "variacao_entre_fechamentos": "Use para a variação entre o fim de um mês e o fim do anterior: filtre o mês final em Mês de referência.",
    # L132: "por mês" sem o caso de uma linha só fez a Genie devolver a série para "acumulado até novembro"
    "recuperado_acumulado_ano": ("Use só para a série mês a mês do recuperado com o acumulado do ano (YTD). Para o "
                                 "acumulado até um mês, devolva uma linha: filtre esse mês em Mês da baixa."),
    "ranking_recuperacao": "Use para ranking ou posição pelo valor recuperado num mês, sem medidas de fechamento ou acumuladas na mesma consulta.",
    "comparar_duas_datas": "Use para comparar a carteira em datas específicas: filtre as datas exatas em Data de referência, sem somar entre elas.",
    "ranking_top_n": "Use para os N maiores de uma medida na posição atual: foto mais recente, ordenação e LIMIT.",
    "recuperacao_mensal": "Use para o valor recuperado e as pendências pagas por mês da baixa e uma dimensão.",
    "taxa_por_safra": "Use para a taxa de recuperação por safra de entrada; safras recentes tiveram menos tempo para pagar.",
    "qualidade_semanal": "Use para indicadores de qualidade dos dados num período: filtre pelo Dia e agrupe pela Semana.",
    "detalhe_pendencias": "Use para listar as pendências de uma apólice, sem nenhum dado pessoal.",
}

# trechos de SQL (item 8 do scanner): filtro reutilizável. Entra no espaço só depois de passar no validar ("sn:<chave>")
TRECHOS = {
    "foto_mais_recente": {
        "display_name": "Foto mais recente",
        "sql": "mv_carteira_em_aberto.`Foto mais recente` = true",
        "synonyms": ["hoje", "atual", "posição atual", "situação atual"],
        "validar": (f"SELECT mv_carteira_em_aberto.`Data de referência`, MEASURE(mv_carteira_em_aberto.`Pendências em aberto`) "
                    f"AS pendencias FROM {MV_C} WHERE mv_carteira_em_aberto.`Foto mais recente` = true GROUP BY ALL"),
    },
}

# ------------------------------------------------------------------------------------------------ avaliação (benchmarks)
B = {  # chave -> (pergunta, SQL esperado)
    "saldo_hoje": ("Qual o saldo em aberto hoje?",
        f"SELECT MEASURE(`Saldo em aberto`) AS saldo FROM {MV_C} WHERE `Foto mais recente` = true"),
    "aging_hoje": ("Qual o saldo em aberto por faixa de atraso na posição atual?",
        f"SELECT `Faixa de atraso`, MEASURE(`Saldo em aberto`) AS saldo FROM {MV_C} WHERE `Foto mais recente` = true GROUP BY ALL ORDER BY ALL"),
    "top3_produtos_60d": ("Quais os 3 produtos com maior saldo acima de 60 dias hoje?",
        f"SELECT `Produto`, MEASURE(`Saldo acima de 60 dias`) AS saldo FROM {MV_C} WHERE `Foto mais recente` = true "
        f"GROUP BY ALL ORDER BY saldo DESC LIMIT 3"),
    "saldo_canal_3011": ("Qual era o saldo em aberto em 30/11/2026 por canal de venda?",
        f"SELECT `Canal de venda`, MEASURE(`Saldo em aberto`) AS saldo FROM {MV_C} WHERE `Data de referência` = DATE'2026-11-30' "
        f"GROUP BY ALL ORDER BY saldo DESC"),
    "recuperado_dez_forma": ("Quanto foi recuperado em dezembro de 2026 por forma de pagamento?",
        f"SELECT `Forma de pagamento`, MEASURE(`Valor recuperado`) AS recuperado FROM {MV_R} WHERE `Mês da baixa` = DATE'2026-12-01' "
        f"GROUP BY ALL ORDER BY recuperado DESC"),
    "ticket_recuperado_nov": ("Qual foi o ticket médio recuperado em novembro de 2026?",
        f"SELECT MEASURE(`Ticket médio recuperado`) AS ticket FROM {MV_R} WHERE `Mês da baixa` = DATE'2026-11-01'"),
    "taxa_safras_set_nov": ("Qual a taxa de recuperação das safras de setembro, outubro e novembro de 2026?",
        f"SELECT `Safra de entrada`, MEASURE(`Taxa de recuperação`) AS taxa FROM {MV_S} "
        f"WHERE `Safra de entrada` BETWEEN DATE'2026-09-01' AND DATE'2026-11-01' GROUP BY ALL ORDER BY ALL"),
    "entradas_out": ("Quantas pendências entraram em outubro de 2026?",
        f"SELECT MEASURE(`Pendências que entraram`) AS entradas FROM {MV_S} WHERE `Safra de entrada` = DATE'2026-10-01'"),
    "grupo_motivo_hoje": ("Qual grupo de motivo concentra o maior saldo em aberto hoje?",
        f"SELECT `Grupo do motivo`, MEASURE(`Saldo em aberto`) AS saldo FROM {MV_C} WHERE `Foto mais recente` = true "
        f"GROUP BY ALL ORDER BY saldo DESC LIMIT 1"),
    "atraso_medio_status": ("Qual o atraso médio em dias das pendências em aberto hoje por status de cobrança?",
        f"SELECT `Status de cobrança`, MEASURE(`Atraso médio em dias`) AS atraso FROM {MV_C} WHERE `Foto mais recente` = true "
        f"GROUP BY ALL ORDER BY atraso DESC"),
    "barrados_dez_motivo": ("Quantos eventos foram barrados em dezembro de 2026 por motivo da rejeição?",
        "SELECT motivo_rejeicao, sum(eventos) AS eventos FROM pos_venda.gold.dq_barrados_por_motivo_dia "
        "WHERE dia BETWEEN DATE'2026-12-01' AND DATE'2026-12-31' GROUP BY motivo_rejeicao ORDER BY eventos DESC"),
    "top10_pagas_dez": ("Quais as 10 pendências pagas em dezembro de 2026 com maior valor pago?",
        f"SELECT pendencia_id, numero_apolice, data_baixa, valor_pago FROM {O}.pendencia "
        f"WHERE data_baixa BETWEEN DATE'2026-12-01' AND DATE'2026-12-31' ORDER BY valor_pago DESC LIMIT 10"),
    "saldo_fim_mes": ("Como evoluiu o saldo em aberto no fim de cada mês?",
        f"SELECT `Mês de referência`, MEASURE(`Saldo de fechamento`) AS saldo_fechamento FROM {MV_C} GROUP BY ALL ORDER BY ALL"),
    "pct60_hoje": ("Qual o percentual do saldo acima de 60 dias hoje?",
        f"SELECT MEASURE(`Percentual do saldo acima de 60 dias`) AS pct FROM {MV_C} WHERE `Foto mais recente` = true"),
    "pct60_2411": ("Qual era o percentual do saldo acima de 60 dias em 24/11/2026?",
        f"SELECT MEASURE(`Percentual do saldo acima de 60 dias`) AS pct FROM {MV_C} WHERE `Data de referência` = DATE'2026-11-24'"),
    "recuperado_mes": ("Quanto recuperamos por mês em 2026?",
        f"SELECT `Mês da baixa`, MEASURE(`Valor recuperado`) AS recuperado FROM {MV_R} WHERE year(`Mês da baixa`) = 2026 "
        f"GROUP BY ALL ORDER BY ALL"),
    "taxa_safra": ("Qual a taxa de recuperação por safra de entrada?",
        f"SELECT `Safra de entrada`, MEASURE(`Taxa de recuperação`) AS taxa FROM {MV_S} GROUP BY ALL ORDER BY ALL"),
    "cobranca_externa_produto": ("Qual o saldo em cobrança externa por produto hoje?",
        f"SELECT `Produto`, MEASURE(`Saldo em cobrança externa`) AS saldo FROM {MV_C} WHERE `Foto mais recente` = true "
        f"GROUP BY ALL ORDER BY saldo DESC"),
    "saldo_medio_dez": ("Qual foi o saldo médio diário em dezembro de 2026?",
        f"SELECT MEASURE(`Saldo médio diário`) AS saldo_medio FROM {MV_C} WHERE `Mês de referência` = DATE'2026-12-01'"),
    "barrados_semana_dez": ("Qual foi a taxa de eventos barrados em cada semana de dezembro de 2026?",
        f"SELECT `Semana`, MEASURE(`Taxa de barrados`) AS taxa FROM {MV_Q} WHERE `Dia` BETWEEN DATE'2026-12-01' AND DATE'2026-12-31' "
        f"GROUP BY ALL ORDER BY ALL"),
    "pendencias_clientes_hoje": ("Quantas pendências e quantos clientes estão em aberto hoje?",
        f"SELECT MEASURE(`Pendências em aberto`) AS pendencias, MEASURE(`Clientes com pendência`) AS clientes FROM {MV_C} "
        f"WHERE `Foto mais recente` = true"),
    "variacao_out_nov": ("Qual a variação do saldo em aberto entre o fim de outubro e o fim de novembro de 2026?",
        f"SELECT `Mês de referência`, MEASURE(`Saldo de fechamento do mês anterior`) AS fechamento_outubro, "
        f"MEASURE(`Saldo de fechamento`) AS fechamento_novembro, MEASURE(`Variação mensal do saldo`) AS variacao "
        f"FROM {MV_C} WHERE `Mês de referência` = DATE'2026-11-01' GROUP BY ALL"),
    "vazamento_dez": ("Quantos eventos com forma de pagamento não cadastrada entraram em dezembro de 2026?",
        f"SELECT MEASURE(`Forma de pagamento não cadastrada`) AS eventos FROM {MV_Q} WHERE `Mês` = DATE'2026-12-01'"),
    # padrões de uc-semantics-patterns (fechamento, MoM, acumulado e ranking)
    "mom_saldo_nov": ("Quanto o saldo de fechamento de novembro de 2026 variou em relação ao fechamento de outubro, em percentual?",
        f"SELECT MEASURE(`Variação mensal do saldo`) AS variacao FROM {MV_C} WHERE `Mês de referência` = DATE'2026-11-01'"),
    "recuperado_ytd_nov": ("Quanto recuperamos no acumulado do ano até novembro de 2026?",
        f"SELECT MEASURE(`Valor recuperado`) AS acumulado FROM {MV_R} WHERE `Data da baixa` BETWEEN DATE'2026-01-01' AND DATE'2026-11-30'"),
    # média móvel (N24): medida de janela trailing da mv_recuperacao; gabarito igual ao SQL direto na Pagamento
    # (soma das baixas de 02/01 a 08/01/2027 dividida por 7 = R$ 202.212,90, conferido em 01/12/2026)
    "media_movel_7d_0901": ("Qual foi a média diária de valor recuperado nos 7 dias anteriores a 09/01/2027?",
        f"SELECT MEASURE(`Média diária dos 7 dias anteriores`) AS media FROM {MV_R} WHERE `Data da baixa` = DATE'2027-01-09'"),
    "ranking_recuperacao_canal": ("Qual a posição de cada canal de venda no ranking de valor recuperado em novembro de 2026?",
        f"SELECT `Canal de venda`, MEASURE(`Posição no ranking de recuperação`) AS posicao FROM {MV_R} "
        f"WHERE `Mês da baixa` = DATE'2026-11-01' GROUP BY ALL ORDER BY posicao"),
    "simulacao_faixa_total_120d": ("Em que faixa de atraso fica uma parcela de R$ 1.000,00 com 120 dias de atraso e qual o total pendente dela?",
        "SELECT pos_venda.regras.faixa_atraso(120) AS faixa_atraso, "
        "pos_venda.regras.valor_total_pendente(CAST(1000.00 AS DECIMAL(14,2)), 120) AS total_pendente"),
    "simulacao_juros_90d": ("Quanto de juros uma parcela de R$ 500,00 acumula com 90 dias de atraso?",
        "SELECT pos_venda.regras.valor_juros(CAST(500.00 AS DECIMAL(14,2)), 90) AS juros"),
}

DIM_MV = {  # dimensões categóricas para assistência de formato e correspondência de valores
    MV_C: ["Canal de venda", "Categoria do produto", "Fase da cobrança", "Faixa de atraso", "Forma de pagamento",
           "Grupo da forma de pagamento", "Grupo do motivo", "Motivo da pendência", "Periodicidade", "Produto", "Regional",
           "Status da apólice", "Status de cobrança", "UF do ponto de venda"],
    MV_R: ["Canal de venda", "Categoria do produto", "Faixa de atraso na baixa", "Forma de pagamento", "Motivo da pendência", "Produto"],
    MV_S: ["Canal de venda", "Forma de pagamento", "Motivo da pendência", "Periodicidade", "Produto", "Status atual"],
    MV_Q: [],
}

ESPACOS = {
    "analista": {
        "titulo": "Pós-venda · Analista financeiro (cobrança e recuperação)",
        "descricao": ("Para analistas financeiros do Pós-venda (seguro de vida): saldo em aberto e aging da carteira, pendências por "
                      "produto, canal, forma de pagamento e motivo, valor recuperado nas baixas, taxa de recuperação por safra, detalhe "
                      "por pendência (sem dados pessoais) e eventos barrados pela qualidade. Dados sintéticos."),
        "mvs": [MV_C, MV_R, MV_S, MV_Q],
        "tabelas": [f"{O}.pendencia", "pos_venda.gold.dq_barrados_por_motivo_dia"],
        "amostras": ["Qual o saldo em aberto hoje por faixa de atraso?",
                     "Quais produtos e canais concentram o saldo acima de 60 dias?",
                     "Quanto recuperamos em dezembro por forma de pagamento e qual o ticket médio?",
                     "Qual a taxa de recuperação das safras de setembro a novembro?",
                     "Quais motivos de pendência mais cresceram no último mês?"],
        "exemplos": ["carteira_atual_por_dimensao", "comparar_duas_datas", "ranking_top_n", "recuperacao_mensal", "taxa_por_safra",
                     "detalhe_pendencias", "ranking_recuperacao", "simulacao_valor_pendente", "evolucao_fim_de_mes",
                     "qualidade_semanal"],
        "avaliacao": ["saldo_hoje", "aging_hoje", "top3_produtos_60d", "saldo_canal_3011", "recuperado_dez_forma", "ticket_recuperado_nov",
                      "taxa_safras_set_nov", "entradas_out", "grupo_motivo_hoje", "atraso_medio_status", "barrados_dez_motivo",
                      "top10_pagas_dez", "ranking_recuperacao_canal", "simulacao_faixa_total_120d"],
        "funcoes": FUNCOES,
    },
    "diretor": {
        "titulo": "Pós-venda · Diretor financeiro (visão executiva)",
        "descricao": ("Para a diretoria financeira do Pós-venda (seguro de vida): evolução do saldo em aberto, risco da carteira "
                      "(atraso acima de 60 dias e cobrança externa), recuperação por mês e por safra, e confiabilidade dos dados que "
                      "alimentam os números. Dados sintéticos."),
        "mvs": [MV_C, MV_R, MV_S, MV_Q],
        "tabelas": [],
        "amostras": ["Como evoluiu o saldo de fechamento mês a mês e qual a variação mensal?",
                     "Qual o percentual do saldo acima de 60 dias hoje e como estava há 30 dias?",
                     "Quanto recuperamos por mês e qual a taxa de recuperação por safra?",
                     "Qual o risco em cobrança externa por produto?",
                     "A qualidade dos dados afetou os números de dezembro?"],
        "exemplos": ["evolucao_fim_de_mes", "comparar_duas_datas", "recuperacao_mensal", "taxa_por_safra", "qualidade_semanal",
                     "variacao_mensal_saldo", "variacao_entre_fechamentos", "recuperado_acumulado_ano", "simulacao_valor_pendente",
                     "ranking_top_n"],
        "avaliacao": ["saldo_fim_mes", "pct60_hoje", "pct60_2411", "recuperado_mes", "taxa_safra", "cobranca_externa_produto",
                      "saldo_medio_dez", "barrados_semana_dez", "pendencias_clientes_hoje", "variacao_out_nov", "vazamento_dez",
                      "saldo_hoje", "mom_saldo_nov", "recuperado_ytd_nov", "simulacao_juros_90d", "media_movel_7d_0901"],
        "funcoes": FUNCOES,
    },
    # C29, opção A (12/12/2026): só para a descoberta (N28), com a bronze e o cadastro; fora do grupo da C01
    "descoberta": {
        "tipo": "descoberta",
        "titulo": "Pós-venda · Descoberta da base (conferência)",
        "descricao": ("Confere a descoberta da base bruta do Pós-venda (seguro de vida): a bronze de eventos de pendências e o "
                      "cadastro de apólices. Só agregados, sem dado pessoal. Fora do grupo de leitores da Genie (C01). Dados "
                      "sintéticos."),
        "mvs": [],
        "tabelas": ["pos_venda.bronze.pagamentos_pendentes_eventos", "pos_venda.fonte.apolices"],
        "amostras": ["Quantas linhas da bronze têm valor_parcela negativo?",
                     "Quantas linhas há por combinação de tipo_evento e status_cobranca na bronze?",
                     "Em quantas linhas da bronze o valor_total_pendente difere da soma de parcela, multa e juros?"],
        "exemplos": [],
        "avaliacao": [],
        "funcoes": [],
    },
}
# espaços que nunca vão para o grupo da C01 (governanca/acesso_genie.py lê esta lista e a testa)
FORA_DO_GRUPO = ("descoberta",)


# colunas de tabela com correspondência de valores (cliente_id saiu da view ontologia.pendencia em 21/11/2026)
COLUNAS_TABELA = {"pendencia": ["canal_venda", "forma_pagamento", "motivo_pendencia", "periodicidade_pagamento", "produto_nome",
                                "status_cobranca"]}
PASTA_WS = "pos_venda/genie"

# ------------------------------------------------------------------------------------------------ domínio (D-011)
DOMINIO = _D.escolher()
if "--dominio" in sys.argv:          # os comandos leem sys.argv[2:] (avaliar, reavaliar)
    _i = sys.argv.index("--dominio")
    del sys.argv[_i:_i + 2]
if DOMINIO["nome"] != "pos_venda":
    import importlib.util
    _spec = importlib.util.spec_from_file_location(f"genie_{DOMINIO['nome']}", DOMINIO["genie"])
    _M = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_M)
    (O, INSTR, FUNCOES, EXEMPLOS, USO, TRECHOS, B, DIM_MV, ESPACOS, COLUNAS_TABELA) = (
        _M.O, _M.INSTR, _M.FUNCOES, _M.EXEMPLOS, _M.USO, _M.TRECHOS, _M.B, _M.DIM_MV, _M.ESPACOS, _M.COLUNAS_TABELA)
    PASTA, PASTA_WS = DOMINIO["genie_saida"], f"{DOMINIO['nome']}/genie"


def real(texto):
    """SQL ou espaço com o catálogo real, só para rodar (o arquivo gravado fica com `{apelido}`)."""
    return texto.replace("{" + DOMINIO["apelido"] + "}", DOMINIO["catalogo"]) if DOMINIO["apelido"] else texto


def gravar(arquivo, dados):
    """Grava o JSON com apelidos (R10): no pos_venda, igual a antes."""
    arquivo.write_text(DOMINIO["anon"](json.dumps(dados, indent=1, ensure_ascii=False, default=str)), encoding="utf-8")


def montar(chave, validos=None):
    e = ESPACOS[chave]
    ok = (lambda k: True) if validos is None else (lambda k: validos.get(k) is True)
    mvs = []
    for m in sorted(e["mvs"]):
        item = {"identifier": m}
        if DIM_MV[m]:
            item["column_configs"] = [{"column_name": d, "enable_format_assistance": True, "enable_entity_matching": True}
                                      for d in sorted(DIM_MV[m])]
        mvs.append(item)
    tabelas = []
    for t in sorted(e["tabelas"]):
        item = {"identifier": t}
        if COLUNAS_TABELA.get(t.split(".")[-1]):
            item["column_configs"] = sorted(
                [{"column_name": c, "enable_format_assistance": True, "enable_entity_matching": True}
                 for c in COLUNAS_TABELA[t.split(".")[-1]]],
                key=lambda c: c["column_name"])
        tabelas.append(item)
    espaco = {
        "version": 2,
        "config": {"sample_questions": sorted([{"id": hid(chave, "amostra", q), "question": [q]} for q in e["amostras"]],
                                              key=lambda x: x["id"])},
        "data_sources": {**({"metric_views": mvs} if mvs else {}), **({"tables": tabelas} if tabelas else {})},
        "instructions": {
            "text_instructions": [{"id": hid(chave, "instr"), "content": [INSTR[chave]]}],
            "example_question_sqls": sorted([{"id": hid(chave, "ex", k), "question": [EXEMPLOS[k][0]], "sql": [EXEMPLOS[k][1]],
                                              "usage_guidance": [USO[k]]}
                                             for k in e["exemplos"] if ok("ex:" + k)], key=lambda x: x["id"]),
            "sql_functions": sorted([{"id": hid(chave, "fn", f), "identifier": f} for f in e.get("funcoes", [])],
                                    key=lambda x: x["id"]),
        },
        "benchmarks": {"questions": sorted([{"id": hid(chave, "bm", k), "question": [B[k][0]],
                                             "answer": [{"format": "SQL", "content": [B[k][1]]}]}
                                            for k in e["avaliacao"] if ok("bm:" + k)], key=lambda x: x["id"])},
    }
    fontes = {m.split(".")[-1] for m in e["mvs"] + e["tabelas"]}
    filtros = sorted([{"id": hid(chave, "sn", k), "display_name": v["display_name"], "sql": [v["sql"]], "synonyms": v["synonyms"]}
                      for k, v in TRECHOS.items() if ok("sn:" + k) and v["sql"].split(".")[0] in fontes],
                     key=lambda x: x["id"])
    if filtros:
        espaco["instructions"]["sql_snippets"] = {"filters": filtros}
    return espaco


def gerar():
    PASTA.mkdir(exist_ok=True)
    for k in ESPACOS:
        gravar(PASTA / f"{k}.json", montar(k))
        e = ESPACOS[k]
        print(f"{k}: {len(e['mvs'])} metric views + {len(e['tabelas'])} tabelas | {len(e['amostras'])} perguntas de exemplo | "
              f"{len(e['exemplos'])} SQL de exemplo | {len(TRECHOS)} trecho(s) | {len(e['avaliacao'])} perguntas de avaliação | "
              f"instruções {len(INSTR[k])} caracteres")


def validar():
    res = {}
    for k, (_, s) in EXEMPLOS.items():
        res["ex:" + k] = s
    for k, (_, s) in B.items():
        res["bm:" + k] = s
    for k, v in TRECHOS.items():
        res["sn:" + k] = v["validar"]
    saida = {}
    for k, s in res.items():
        try:
            estado, erro, linhas = sql_util.executar(real(s))
        except sql_util.CotaEsgotada as e:
            sys.exit(f"warehouse indisponível (cota diária do Free Edition): {e}")
        ok = estado == "SUCCEEDED" and len(linhas) > 0
        saida[k] = {"ok": ok, "erro": erro[:300], "linhas": len(linhas), "amostra": linhas[:3]}
        print(f"{'OK ' if ok else 'ERRO'} {k:<32} linhas={len(linhas)}" + (f"  {erro[:160]}" if erro else ""), flush=True)
    gravar(PASTA / "validacao.json", saida)
    print(f"RESULTADO: {sum(v['ok'] for v in saida.values())}/{len(saida)} consultas válidas")


def cli(args, corpo=None):
    cmd = ["databricks"] + args + ["--profile", PERFIL, "-o", "json"]
    if corpo is not None:
        cmd += ["--json", json.dumps(corpo)]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip()[:600])
    return json.loads(r.stdout or "{}", strict=False)   # o SQL gerado pela Genie vem com quebras de linha cruas


def criar():
    """Cria ou atualiza os espaços nomeados em sys.argv[2:] (padrão: todos); espacos.json guarda os ids de todos."""
    escolhidos = [a for a in sys.argv[2:] if not a.startswith("-")] or list(ESPACOS)
    desconhecidos = [k for k in escolhidos if k not in ESPACOS]
    if desconhecidos:
        sys.exit(f"espaço desconhecido: {', '.join(desconhecidos)} (conhecidos: {', '.join(ESPACOS)})")
    validacao = json.loads((PASTA / "validacao.json").read_text(encoding="utf-8"))
    validos = {k: v["ok"] for k, v in validacao.items()}
    me = cli(["current-user", "me"])["userName"]
    pasta_ws = f"/Workspace/Users/{me}/{PASTA_WS}"
    subprocess.run(["databricks", "workspace", "mkdirs", pasta_ws, "--profile", PERFIL], check=True)
    existentes = {s.get("title"): s["space_id"] for s in cli(["genie", "list-spaces"]).get("spaces", [])}
    arq_ids = PASTA / "espacos.json"
    ids = json.loads(arq_ids.read_text(encoding="utf-8")) if arq_ids.exists() else {}
    for k in escolhidos:
        e = ESPACOS[k]
        espaco = montar(k, validos)
        corpo = {"warehouse_id": WAREHOUSE, "title": e["titulo"], "description": e["descricao"],
                 "serialized_space": real(json.dumps(espaco, ensure_ascii=False))}
        if e["titulo"] in existentes:
            sid = existentes[e["titulo"]]
            cli(["genie", "update-space", sid], {k2: v for k2, v in corpo.items() if k2 != "title"} | {"title": e["titulo"]})
            acao = "atualizado"
        else:
            sid = cli(["genie", "create-space"], corpo | {"parent_path": pasta_ws})["space_id"]
            acao = "criado"
        ids[k] = sid
        n_ex = len(espaco["instructions"]["example_question_sqls"])
        n_bm = len(espaco["benchmarks"]["questions"])
        print(f"{k}: {acao} {sid} | {n_ex} SQL de exemplo e {n_bm} perguntas de avaliação válidas")
        subprocess.run(["databricks", "workspace-entity-tag-assignments", "create-tag-assignment", "geniespaces", sid, "aidevkit_project",
                        "--tag-value", "ai-dev-kit", "--profile", PERFIL], capture_output=True)
    gravar(arq_ids, ids)


def perguntar(sid, pergunta, espera=300):
    """Faz uma pergunta à Genie (Conversation API) e devolve (status, SQL gerado ou None). Erro da API sobe como
    RuntimeError. Usada por avaliar() e pela conferência da descoberta (governanca/descobrir_base.py --genie, N28)."""
    conv = cli(["genie", "start-conversation", sid, pergunta, "--no-wait"])
    cid, mid = conv["conversation_id"], conv["message_id"]
    msg, t0 = {}, time.time()
    while time.time() - t0 < espera:
        msg = cli(["genie", "get-message", sid, cid, mid])
        if msg.get("status") in ("COMPLETED", "FAILED", "CANCELLED", "QUERY_RESULT_EXPIRED"):
            break
        time.sleep(5)
    sql_genie = next((a.get("query", {}).get("query") for a in msg.get("attachments", []) or [] if a.get("query")), None)
    return msg.get("status"), sql_genie


def avaliar():
    """Pergunta cada item de avaliação à Genie e compara a 1a coluna numérica do resultado com o SQL esperado."""
    ids = json.loads((PASTA / "espacos.json").read_text(encoding="utf-8"))
    validacao = json.loads((PASTA / "validacao.json").read_text(encoding="utf-8"))
    relatorio = []
    so = set(sys.argv[2:])          # opcional: só estas perguntas (chaves de B)
    for k, sid in ids.items():
        for b in ESPACOS.get(k, {}).get("avaliacao", []):
            if not validacao.get("bm:" + b, {}).get("ok") or (so and b not in so):
                continue
            pergunta = B[b][0]
            try:
                status, sql_genie = perguntar(sid, pergunta)
            except RuntimeError as e:
                relatorio.append({"espaco": k, "pergunta": pergunta, "status": f"erro: {e}"[:200]})
                continue
            obtido = []
            try:   # compara o resultado INTEIRO (sem depender da ordem das linhas)
                _, _, esperado = sql_util.executar(real(B[b][1]))
                if sql_genie:
                    _, _, obtido = sql_util.executar(sql_genie)
            except sql_util.CotaEsgotada:
                sys.exit("cota esgotada durante a avaliação")
            igual, motivo, nulas = comparar_linhas(esperado, obtido)
            relatorio.append({"espaco": k, "pergunta": pergunta, "status": status, "acertou": igual,
                              "motivo": motivo, "linhas_nulas_ignoradas": nulas, "sql_genie": sql_genie,
                              "linhas_esperadas": len(esperado), "linhas_obtidas": len(obtido),
                              "esperado": esperado[:LINHAS_GRAVADAS], "obtido": obtido[:LINHAS_GRAVADAS]})
            print(f"{'ACERTOU' if igual else 'REVISAR'} [{k}] {pergunta}", flush=True)
    gravar(PASTA / "avaliacao.json", relatorio)
    ok = sum(1 for r in relatorio if r.get("acertou"))
    print(f"RESULTADO: {ok}/{len(relatorio)} respostas iguais ao esperado")


LINHAS_GRAVADAS = 200   # o avaliacao.json guarda as respostas inteiras até aqui, e sempre o total de linhas


def _valor(v):
    if v is None:
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return str(v).strip().casefold()
    # N63: fração (taxa, percentual em 0 a 1) com 4 algarismos significativos; com 2 casas fixas, 0,0149 e 0,0082
    # viravam 0,01 e passavam por iguais. Valor de 1 para cima segue com 2 casas (dinheiro, contagem).
    return float(f"{f:.4g}") if abs(f) < 1 else round(f, 2)


PALAVRAS_VAZIAS = {"de", "da", "do", "das", "dos", "com", "em", "e", "a", "o", "no", "na", "por", "para"}


def _palavras(nome):
    """Palavras de um nome de coluna, sem acento, caixa, plural simples nem palavra vazia: 'clientes_com_pendencia'
    vira {cliente, pendencia}."""
    s = unicodedata.normalize("NFKD", str(nome)).encode("ascii", "ignore").decode().casefold()
    return {p[:-1] if len(p) > 3 and p.endswith("s") else p for p in re.findall(r"[a-z0-9]+", s)
            if p not in PALAVRAS_VAZIAS}


def _afinidade(esperada, obtida):
    return len(_palavras(esperada) & _palavras(obtida))


def _melhor_afinidade(ce, co):
    """A maior afinidade total de nomes entre as colunas esperadas e colunas obtidas distintas (atribuição exata)."""
    @functools.lru_cache(maxsize=None)
    def melhor(i, usadas):
        if i == len(ce):
            return 0
        return max((_afinidade(ce[i], x) + melhor(i + 1, usadas | {j}) for j, x in enumerate(co) if j not in usadas),
                   default=-10 ** 6)
    return melhor(0, frozenset())


def comparar_linhas(esperado, obtido):
    """(igual, motivo, linhas nulas ignoradas) comparando linhas inteiras, não números soltos (reavaliação de 02/12,
    achado 3), com as colunas alinhadas (reavaliação de 03/12, N40). Regras:
      - cada coluna esperada vai para uma coluna obtida diferente, e as linhas projetadas nesse alinhamento têm de ser
        as mesmas, com repetição: a dimensão continua presa à sua medida, e linha a mais ou a menos reprova;
      - a ordem das linhas não conta; a linha obtida pode ter colunas a mais (a Genie acrescenta a data ou a contagem);
      - o nome das colunas desempata e vigia: a Genie dá outros apelidos ('saldo' vira 'saldo_em_aberto'), então o
        alinhamento vem dos valores, mas ele tem de ter a maior afinidade de nomes possível (palavras em comum). Se
        os valores só casam com as medidas trocadas ('pendencias' na coluna 'clientes_com_pendencia'), reprova.
        Quando os nomes não têm palavra em comum (ex.: 'pct' e 'percentual'), a troca não se vê: limite conhecido;
      - linha sem valor nas colunas comparadas é ignorada nos dois lados e contada (política explícita: ela não carrega
        informação). As colunas comparadas são as esperadas e, na resposta, as que se alinham a elas: uma coluna que a
        Genie acrescenta (a data da foto, uma contagem) não transforma a linha sem faixa e sem saldo numa linha a mais
        (04/12, L132). A linha com valor numa coluna comparada continua contando, nula ou não nas outras;
      - número com 2 casas, texto sem caixa e sem espaço nas pontas."""
    def cheia(linha, colunas=None):
        return any(_valor(linha.get(c)) is not None for c in (linha if colunas is None else colunas))
    e = [l for l in esperado if cheia(l)]
    ne = len(esperado) - len(e)
    o_cheias = sum(cheia(l) for l in obtido)
    nulas = ne + len(obtido) - o_cheias
    if not e:
        return False, "nenhuma linha esperada com valor", nulas
    contagem = f"{o_cheias} linha(s) obtida(s), {len(e)} esperada(s)"
    ce = list(dict.fromkeys(k for l in e for k in l))
    co = list(dict.fromkeys(k for l in obtido for k in l))
    coluna = {}

    def valores(linhas, c, lado):
        # só os valores não nulos: a linha nula nas colunas comparadas sai dos dois lados, então os nulos não provam nada
        if (lado, c) not in coluna:
            coluna[(lado, c)] = Counter(v for v in (_valor(l.get(c)) for l in linhas) if v is not None)
        return coluna[(lado, c)]

    def projetar(linhas, colunas):
        return Counter(t for t in (tuple(_valor(l.get(c)) for c in colunas) for l in linhas) if any(v is not None for v in t))
    candidatas = {c: [x for x in co if valores(obtido, x, "o") == valores(e, c, "e")] for c in ce}
    sem = [c for c in ce if not candidatas[c]]
    if sem:
        return False, contagem if o_cheias != len(e) else f"nenhuma coluna obtida tem os valores de {sem}", nulas
    achados = []

    def alinhar(i, escolha):
        # poda: as linhas projetadas nas colunas já escolhidas têm de bater antes de seguir
        if escolha and projetar(obtido, escolha) != projetar(e, ce[:i]):
            return
        if i == len(ce):
            achados.append(tuple(escolha))
            return
        for x in candidatas[ce[i]]:
            if x not in escolha:
                alinhar(i + 1, escolha + [x])
    alinhar(0, [])
    if not achados:
        return False, (contagem if o_cheias != len(e) else
                       "nenhum alinhamento de colunas reproduz as linhas esperadas: a medida saiu de outra linha"), nulas
    nota, melhor = max((sum(_afinidade(c, x) for c, x in zip(ce, m)), m) for m in achados)
    nulas = ne + len(obtido) - sum(projetar(obtido, melhor).values())
    teto = _melhor_afinidade(tuple(ce), tuple(co))
    if nota < teto:
        trocas = [f"{c} -> {x}" for c, x in zip(ce, melhor)]
        return False, f"os valores só casam com colunas que os nomes apontam para outra medida: {', '.join(trocas)}", nulas
    return True, "", nulas


def reavaliar():
    """Compara de novo as respostas gravadas, sem cota. Resposta gravada cortada (mais linhas que as gravadas) não se
    reavalia por inteiro e aparece como tal. Sem argumento, lê genie/avaliacao.json; com um, o arquivo indicado (ex.:
    genie/avaliacao_v12_0412.json, a rodada da v1.2)."""
    arquivo = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else PASTA / "avaliacao.json"
    relatorio = json.loads(arquivo.read_text(encoding="utf-8"))
    iguais = cortadas = 0
    for r in relatorio:
        n_e = r.get("linhas_esperadas", len(r["esperado"]))
        n_o = r.get("linhas_obtidas", len(r["obtido"]))
        cortada = n_e > len(r["esperado"]) or n_o > len(r["obtido"]) or (
            "linhas_esperadas" not in r and max(len(r["esperado"]), len(r["obtido"])) >= 10)
        igual, motivo, nulas = comparar_linhas(r["esperado"], r["obtido"])
        iguais += igual
        cortadas += cortada
        if not igual or cortada or nulas:
            print(f"{'IGUAL  ' if igual else 'REVISAR'} [{r['espaco']}] {r['pergunta'][:70]}"
                  f"{' · ' + motivo if motivo else ''}{f' · {nulas} linha(s) nula(s) ignorada(s)' if nulas else ''}"
                  f"{' · gravada cortada: só as primeiras linhas' if cortada else ''}")
    print(f"RESULTADO: {iguais}/{len(relatorio)} respostas iguais pela comparação de linhas; {cortadas} gravada(s) cortada(s)")


def testar():
    esperado = [{"canal": "A", "saldo": 100}, {"canal": "B", "saldo": 200}]
    medidas = [{"pendencias": 265252, "clientes": 91805}]
    faixas = [{"faixa": "01", "saldo": 100}, {"faixa": "02", "saldo": 200}]
    casos = [
        ("reordenar as linhas passa", comparar_linhas(esperado, esperado[::-1])[0]),
        ("trocar os saldos entre canais reprova",
         not comparar_linhas(esperado, [{"canal": "A", "saldo": 200}, {"canal": "B", "saldo": 100}])[0]),
        ("linha a mais reprova", not comparar_linhas(esperado, esperado + [{"canal": "C", "saldo": 999}])[0]),
        ("linha a menos reprova", not comparar_linhas(esperado, esperado[:1])[0]),
        ("coluna a mais e outro apelido passam",
         comparar_linhas(esperado, [{"Canal": "a", "Saldo total": "100.0", "data": "2026-12-01"},
                                    {"Canal": "b", "Saldo total": "200.004", "data": "2026-12-01"}])[0]),
        ("repetição conta", not comparar_linhas(esperado + esperado[:1], esperado + esperado[1:])[0]),
        ("linha toda nula é ignorada e contada",
         comparar_linhas(esperado + [{"canal": None, "saldo": None}], esperado) == (True, "", 1)),
        ("sem linha esperada não passa", not comparar_linhas([], [])[0]),
        ("taxa trocada: 0,0149 no lugar de 0,008177 reprova (N63)",
         not comparar_linhas([{"taxa": "0.008177095098260673"}], [{"taxa": "0.0149"}])[0]),
        ("a mesma taxa com outra precisão de ponto flutuante passa (N63)",
         comparar_linhas([{"taxa": "0.008177095098260673"}], [{"taxa": 0.0081770951}])[0]),
        ("dinheiro segue com 2 casas (N63)", comparar_linhas([{"saldo": "1234.561"}], [{"saldo": 1234.559}])[0]),
        ("o emparelhamento não se prende à primeira linha que cabe",
         comparar_linhas([{"a": 1}, {"a": 1, "b": 2}], [{"a": 1, "b": 2}, {"a": 1, "c": 3}])[0]),
        # reavaliação de 03/12 (N40): duas medidas trocadas na mesma linha
        ("apelidos da Genie com as medidas no lugar passam",
         comparar_linhas(medidas, [{"Data de referência": "2027-01-09", "pendencias_em_aberto": 265252,
                                    "clientes_com_pendencia": 91805}])[0]),
        ("duas medidas trocadas na mesma linha reprovam",
         not comparar_linhas(medidas, [{"Data de referência": "2027-01-09", "pendencias_em_aberto": 91805,
                                        "clientes_com_pendencia": 265252}])[0]),
        ("medidas com o mesmo valor não viram troca",
         comparar_linhas([{"pendencias": 5, "clientes": 5}], [{"clientes_com_pendencia": 5, "pendencias_em_aberto": 5}])[0]),
        ("nomes sem palavra em comum: alinha só pelos valores",
         comparar_linhas([{"pct": 12.5}], [{"Data de referência": "2027-01-09", "percentual": 12.5}])[0]),
        ("medida que saiu de outra linha reprova, mesmo com os valores na coluna",
         not comparar_linhas(esperado, [{"canal": "A", "saldo": 200}, {"canal": "B", "saldo": 100}])[0]),
        # 04/12 (L132): a Genie acrescenta colunas, e a linha sem faixa e sem saldo continua sem informação
        ("data acrescentada não faz a linha sem faixa e sem saldo contar",
         comparar_linhas(faixas + [{"faixa": None, "saldo": None}],
                         [{"data": "2027-01-09", **l} for l in faixas + [{"faixa": None, "saldo": None}]]) == (True, "", 2)),
        ("contagem acrescentada também não, mesmo com valor na linha sem faixa",
         comparar_linhas(faixas + [{"faixa": None, "saldo": None}],
                         [{"data": "2027-01-09", "faixa": "01", "saldo": 100, "pendencias": 30},
                          {"data": "2027-01-09", "faixa": "02", "saldo": 200, "pendencias": 28},
                          {"data": "2027-01-09", "faixa": None, "saldo": None, "pendencias": 21}])[0]),
        ("linha sem faixa e com saldo continua contando",
         not comparar_linhas(faixas, faixas + [{"data": "2027-01-09", "faixa": None, "saldo": 779.34}])[0]),
        ("linha sem faixa e com saldo que falta na resposta reprova",
         not comparar_linhas(faixas + [{"faixa": None, "saldo": 779.34}], faixas)[0]),
        ("a mesma faixa em duas datas reprova",
         not comparar_linhas(faixas[:1], [{"data": "2027-01-08", "faixa": "01", "saldo": 90},
                                          {"data": "2027-01-09", "faixa": "01", "saldo": 100}])[0]),
    ]
    # itens 4, 7 e 8 do scanner (v1.2): a configuração dos espaços, sem workspace
    validados = {**{"ex:" + k: True for k in EXEMPLOS}, **{"bm:" + k: True for k in B}}
    for chave, e in ESPACOS.items():
        if e.get("tipo") == "descoberta":
            esp = montar(chave, validados)
            texto = json.dumps(esp, ensure_ascii=False) + INSTR[chave]
            fontes = [t["identifier"] for t in esp["data_sources"].get("tables", [])]
            casos += [
                (f"{chave}: lê a bronze e o cadastro, sem metric view (C29, opção A)",
                 any(".bronze." in f for f in fontes) and any(".fonte." in f for f in fontes)
                 and "metric_views" not in esp["data_sources"]),
                (f"{chave}: sem cliente_id nem correspondência de valores (nenhum valor de coluna indexado)",
                 "cliente_id" not in texto and "column_configs" not in json.dumps(esp)),
                (f"{chave}: instruções pedem só agregados e proíbem dado pessoal, abaixo de 2.000 caracteres",
                 "só com agregados" in INSTR[chave] and "CPF" in INSTR[chave] and len(INSTR[chave]) < 2000),
                (f"{chave}: fica fora do grupo da C01", chave in FORA_DO_GRUPO),
            ]
            continue
        sem_trecho, com_trecho = montar(chave, validados), montar(chave, validados | {"sn:" + k: True for k in TRECHOS})
        ins = com_trecho["instructions"]
        ids = ([x["id"] for x in ins["text_instructions"]] + [x["id"] for x in ins["example_question_sqls"]]
               + [x["id"] for x in ins.get("sql_snippets", {}).get("filters", [])])
        fontes = {m.split(".")[-1] for m in e["mvs"] + e["tabelas"]}
        n_trechos = sum(v["sql"].split(".")[0] in fontes for v in TRECHOS.values())
        casos += [
            (f"{chave}: instruções abaixo de 2.000 caracteres (item 4)", len(INSTR[chave]) < 2000),
            (f"{chave}: de 10 a 15 exemplos de SQL, todos com orientação de uso (item 7)",
             10 <= len(ins["example_question_sqls"]) <= 15
             and all(x.get("usage_guidance") and x["usage_guidance"][0].strip() for x in ins["example_question_sqls"])),
            (f"{chave}: trecho de filtro só entra depois de validado (item 8)",
             "sql_snippets" not in sem_trecho["instructions"] and n_trechos >= 1
             and len(ins["sql_snippets"]["filters"]) == n_trechos),
            (f"{chave}: trecho com a coluna qualificada por uma fonte do espaço",
             all(f["sql"][0].split(".")[0] in fontes for f in ins["sql_snippets"]["filters"])),
            (f"{chave}: ids de 32 hex, sem repetição e listas ordenadas por id",
             len(ids) == len(set(ids)) and all(re.fullmatch(r"[0-9a-f]{32}", i) for i in ids)
             and all(lista == sorted(lista, key=lambda x: x["id"])
                     for lista in (ins["example_question_sqls"], ins["sql_snippets"]["filters"]))),
        ]
    casos.append(("todo exemplo tem orientação de uso e todo exemplo de espaço existe",
                  set(USO) == set(EXEMPLOS) and all(k in EXEMPLOS for e in ESPACOS.values() for k in e["exemplos"])))
    casos.append(("toda pergunta de avaliação de espaço existe e não se repete no espaço",
                  all(k in B for e in ESPACOS.values() for k in e["avaliacao"])
                  and all(len(e["avaliacao"]) == len(set(e["avaliacao"])) for e in ESPACOS.values())))
    if DOMINIO["apelido"]:   # R10: nada com o nome real no conteúdo do domínio
        texto = json.dumps([montar(k, validados) for k in ESPACOS], ensure_ascii=False)
        casos.append(("conteúdo do domínio só com apelidos (R10)", DOMINIO["anon"](texto) == texto
                      and "{" + DOMINIO["apelido"] + "}" in texto))
    for n, ok in casos:
        print(f"{'ok  ' if ok else 'ERRO'}  {n}")
    falhas = sum(not ok for _, ok in casos)
    print("todos os testes passaram" if not falhas else f"{falhas} teste(s) falharam")
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    {"gerar": gerar, "validar": validar, "criar": criar, "avaliar": avaliar, "reavaliar": reavaliar,
     "testar": testar}[sys.argv[1] if len(sys.argv) > 1 else "gerar"]()
