"""Visão central da qualidade (N50): o score e as falhas de todos os domínios num lugar só, com os campos padrão.

Lacuna 3 do direcionamento da diretoria de dados (06/12/2026): hoje cada domínio tem o seu schema de regras
(pos_venda.regras, regras e sinistros_regras do catálogo do piloto). Este gerador junta as visões de cada um,
sem copiar dado, em `pos_venda.qualidade_central`, com os campos que o material pede para toda medição: domínio,
produto de dados, ambiente, fonte, dia, regra, versão, dimensão e severidade.

    python3 governanca/qualidade_central.py gerar      # sem rede: escreve governanca/qualidade_central.sql (com apelidos)
    python3 governanca/qualidade_central.py testar     # sem rede
    python3 governanca/qualidade_central.py aplicar    # cota: cria o schema e as visões (nomes reais só na execução, R10)
    python3 governanca/qualidade_central.py conferir   # cota: cada visão central = soma das fontes, domínio a domínio

O identificador da execução (job_run_id) não está nas visões de falhas dos domínios; ele fica para quando as fontes o
gravarem (Não verificado da P51).
"""
from __future__ import annotations

import pathlib
import re
import sys

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))

SQL = AQUI / "qualidade_central.sql"
S = "pos_venda.qualidade_central"
AMBIENTE = "dev"   # o target dos bundles deste workspace
PARAMETROS = ["catalogo_piloto"]

# domínio → schema de regras e o produto de dados (a base). Sem coluna base, o produto é fixo.
DOMINIOS = [
    {"dominio": "pos_venda", "schema": "pos_venda.regras", "base": None, "produto": "eventos_pendencias"},
    {"dominio": "piloto_credito", "schema": "{catalogo_piloto}.regras", "base": "base", "produto": None},
    {"dominio": "piloto_sinistros", "schema": "{catalogo_piloto}.sinistros_regras", "base": "base", "produto": None},
]


def _produto(d, alias):
    return f"{alias}.{d['base']}" if d["base"] else f"'{d['produto']}'"


def sql_falhas():
    partes = []
    for d in DOMINIOS:
        on_base = f" AND c.base = f.{d['base']}" if d["base"] else ""
        partes.append(
            f"SELECT '{d['dominio']}' AS dominio, {_produto(d, 'f')} AS produto_dados, '{AMBIENTE}' AS ambiente, f.dia, f.fonte,\n"
            f"       f.regra_id, f.versao, f.dimensao, c.severidade, f.dono, f.avaliados, f.reprovados, f.taxa, f.acima_do_limite\n"
            f"FROM {d['schema']}.v_falhas_regras f\n"
            f"JOIN (SELECT DISTINCT {d['base'] + ', ' if d['base'] else ''}regra_id, severidade FROM {d['schema']}.catalogo_regras) c\n"
            f"  ON c.regra_id = f.regra_id{on_base}")
    return f"""CREATE OR REPLACE VIEW {S}.v_falhas (
  dominio COMMENT 'Domínio dono do produto de dados (pos_venda, piloto_credito, piloto_sinistros).',
  produto_dados COMMENT 'Produto de dados medido: a base de origem, por apelido nos pilotos (R10).',
  ambiente COMMENT 'Ambiente da medição (target dos bundles).',
  dia COMMENT 'Dia do dado: decide a versão vigente da regra (P41).',
  fonte COMMENT 'Quem mediu: barreira, dqx ou dqx_codigo, conforme o domínio.',
  regra_id COMMENT 'Nome estável da regra.',
  versao COMMENT 'Versão vigente no dia do dado.',
  dimensao COMMENT 'Dimensão de qualidade da regra.',
  severidade COMMENT 'P0 a P3 (P51); derivada do tipo enquanto o dono não classifica.',
  dono COMMENT 'Área dona da regra.',
  avaliados COMMENT 'Registros do dia avaliados pela fonte.',
  reprovados COMMENT 'Registros do dia reprovados pela regra; zero aparece.',
  taxa COMMENT 'Reprovados dividido por avaliados.',
  acima_do_limite COMMENT 'Verdadeiro quando a taxa passa do limite aceito pelo negócio.'
)
COMMENT 'Visão central das falhas de regra de todos os domínios (N50, lacuna 3 da diretoria de dados): a união das v_falhas_regras de cada domínio, com domínio, produto de dados, ambiente e severidade. Não copia dado. Gerado por governanca/qualidade_central.py.'
AS """ + "\nUNION ALL\n".join(partes)


def sql_score():
    partes = []
    for d in DOMINIOS:
        partes.append(
            f"SELECT '{d['dominio']}' AS dominio, {_produto(d, 's')} AS produto_dados, '{AMBIENTE}' AS ambiente, s.dia, s.fonte,\n"
            f"       s.score, s.regras_avaliadas, s.cobertura, s.dimensoes_sem_regra, s.regras_criticas_violadas, s.meta_score, s.status\n"
            f"FROM {d['schema']}.v_score_qualidade s")
    return f"""CREATE OR REPLACE VIEW {S}.v_score (
  dominio COMMENT 'Domínio dono do produto de dados.',
  produto_dados COMMENT 'Produto de dados medido (a base, por apelido nos pilotos).',
  ambiente COMMENT 'Ambiente da medição.',
  dia COMMENT 'Dia do dado.',
  fonte COMMENT 'Quem mediu.',
  score COMMENT 'Data Quality Score de 0 a 100, ponderado pela severidade (P51).',
  regras_avaliadas COMMENT 'Regras avaliadas no dia e na fonte.',
  cobertura COMMENT 'Fração das dimensões esperadas medidas (0 a 1).',
  dimensoes_sem_regra COMMENT 'Dimensões esperadas sem regra: desconhecidas, não saudáveis.',
  regras_criticas_violadas COMMENT 'Regras P0 acima do limite: vetam a certificação.',
  meta_score COMMENT 'Meta aprovada pelo dono; nula enquanto não houver.',
  status COMMENT 'vetado, parcial, sem_meta, certificavel ou abaixo_da_meta.'
)
COMMENT 'Visão central do Data Quality Score de todos os domínios (N50): a união das v_score_qualidade, com domínio, produto de dados e ambiente. Gerado por governanca/qualidade_central.py.'
AS """ + "\nUNION ALL\n".join(partes)


def sql_resumo():
    return f"""CREATE OR REPLACE VIEW {S}.v_resumo (
  dominio COMMENT 'Domínio dono do produto de dados.',
  produto_dados COMMENT 'Produto de dados medido.',
  fonte COMMENT 'Quem mediu.',
  ultimo_dia COMMENT 'Último dia do dado com medição.',
  score COMMENT 'Score do último dia.',
  cobertura COMMENT 'Cobertura do último dia.',
  status COMMENT 'Status do último dia.',
  dias_medidos COMMENT 'Dias com medição.',
  dias_vetados COMMENT 'Dias com regra crítica violada.',
  score_medio_30d COMMENT 'Média do score nos 30 últimos dias medidos do produto e da fonte.'
)
COMMENT 'Uma linha por domínio, produto de dados e fonte: a foto do último dia e o histórico curto (N50). É a entrada para quem decide.'
AS WITH r AS (SELECT *, row_number() OVER (PARTITION BY dominio, produto_dados, fonte ORDER BY dia DESC) AS n FROM {S}.v_score)
SELECT dominio, produto_dados, fonte, max_by(dia, -n) AS ultimo_dia, max_by(score, -n) AS score, max_by(cobertura, -n) AS cobertura,
       max_by(status, -n) AS status, count(*) AS dias_medidos, count_if(status = 'vetado') AS dias_vetados,
       round(avg(CASE WHEN n <= 30 THEN score END), 2) AS score_medio_30d
FROM r GROUP BY dominio, produto_dados, fonte"""


# reconciliação recorrente (N51, lacuna 4): origem = aceitos + barrados, por dia do dado, em linhas e em valor.
# Cada entrada é um ponto de passagem de um domínio; o pos_venda é o primeiro (bronze → silver + quarentena).
RECONCILIACOES = [
    {"dominio": "pos_venda", "produto": "eventos_pendencias", "etapa": "bronze → silver + quarentena", "dia": "data_extracao",
     "valor": "valor_total_pendente", "origem": "pos_venda.bronze.pagamentos_pendentes_eventos",
     "aceitos": "pos_venda.silver.pendencia_evento", "barrados": "pos_venda.silver.pendencia_evento_quarentena"},
]


def sql_reconciliacao():
    partes = []
    for r in RECONCILIACOES:
        c = lambda t: f"SELECT {r['dia']} AS dia, count(*) AS n, sum({r['valor']}) AS v FROM {t} GROUP BY 1"  # noqa: E731
        # N70: os dias vêm dos três lados; um dia que só existe no destino (aceito ou barrado sem origem) aparece
        partes.append(f"""SELECT '{r['dominio']}' AS dominio, '{r['produto']}' AS produto_dados, '{r['etapa']}' AS etapa, d.dia,
       coalesce(o.n, 0) AS linhas_origem, coalesce(a.n, 0) AS linhas_aceitas, coalesce(b.n, 0) AS linhas_barradas,
       coalesce(o.n, 0) - coalesce(a.n, 0) - coalesce(b.n, 0) AS diferenca_linhas,
       coalesce(o.v, 0) AS valor_origem, coalesce(a.v, 0) + coalesce(b.v, 0) AS valor_destino,
       round(coalesce(o.v, 0) - coalesce(a.v, 0) - coalesce(b.v, 0), 2) AS diferenca_valor
FROM (SELECT {r['dia']} AS dia FROM {r['origem']} UNION SELECT {r['dia']} FROM {r['aceitos']}
      UNION SELECT {r['dia']} FROM {r['barrados']}) d
LEFT JOIN ({c(r['origem'])}) o ON o.dia = d.dia
LEFT JOIN ({c(r['aceitos'])}) a ON a.dia = d.dia
LEFT JOIN ({c(r['barrados'])}) b ON b.dia = d.dia""")
    return f"""CREATE OR REPLACE VIEW {S}.v_reconciliacao (
  dominio COMMENT 'Domínio dono do produto de dados.',
  produto_dados COMMENT 'Produto de dados reconciliado.',
  etapa COMMENT 'Passagem reconciliada: de onde para onde o dado vai.',
  dia COMMENT 'Dia do dado.',
  linhas_origem COMMENT 'Linhas do dia na origem da etapa.',
  linhas_aceitas COMMENT 'Linhas do dia que passaram.',
  linhas_barradas COMMENT 'Linhas do dia barradas (quarentena).',
  diferenca_linhas COMMENT 'Origem menos aceitas menos barradas: zero quando nada se perdeu nem duplicou.',
  valor_origem COMMENT 'Soma do valor do dia na origem.',
  valor_destino COMMENT 'Soma do valor das aceitas e das barradas.',
  diferenca_valor COMMENT 'Valor da origem menos o do destino, arredondado a centavos: zero quando a conta fecha.',
  fecha COMMENT 'Verdadeiro quando as duas diferenças são zero.'
)
COMMENT 'Reconciliação recorrente por dia do dado (N51, lacuna 4 da diretoria de dados): origem = aceitas + barradas, em linhas e em valor. Atualiza a cada consulta, sobre as tabelas de cada etapa; o histórico é o de todos os dias da origem e do destino: o dia que só aparece no destino não fecha (N70).'
AS SELECT *, diferenca_linhas = 0 AND diferenca_valor = 0 AS fecha FROM (
""" + "\nUNION ALL\n".join(partes) + ")"


# ciclo de incidente (N52, lacuna 6): cada semana em que uma regra passou do limite aceito é um incidente. O estado sai
# da triagem que já existe (P41), sem gravar nada: detectado (sem triagem) → em_acao (dado_ruim ou regra_errada, e a
# semana seguinte ainda acima do limite) → encerrado (falha aceita ou fora da vigência; ou corrigida: a semana
# seguinte voltou ao limite). As etapas notificar, conter e validar do material ficam com os ritos do manual (P48).
def sql_incidentes():
    triagens = "\nUNION ALL\n".join(
        f"SELECT '{d['dominio']}' AS dominio, regra_id, periodo_de, periodo_ate, classificacao, registrado_em "
        f"FROM {d['schema']}.triagem_regras" for d in DOMINIOS)
    return f"""CREATE OR REPLACE VIEW {S}.v_incidentes (
  dominio COMMENT 'Domínio dono do produto de dados.',
  produto_dados COMMENT 'Produto de dados em que a regra falhou.',
  fonte COMMENT 'Quem mediu.',
  regra_id COMMENT 'Regra que passou do limite aceito.',
  severidade COMMENT 'P0 a P3 da regra (P51).',
  semana COMMENT 'Segunda-feira da semana do dado com a falha: o incidente.',
  dias_acima COMMENT 'Dias da semana acima do limite aceito.',
  reprovados COMMENT 'Registros reprovados na semana.',
  classificacao COMMENT 'Classificação da triagem que cobre a semana; nula quando ninguém triou.',
  estado COMMENT 'detectado (sem triagem), em_acao (triado como dado_ruim ou regra_errada e ainda acima do limite na semana seguinte) ou encerrado (aceito, fora da vigência ou corrigido).',
  incidentes_anteriores COMMENT 'Quantas semanas anteriores a mesma regra, produto e fonte passaram do limite.',
  reincidente COMMENT 'Verdadeiro quando o incidente anterior da mesma regra, produto e fonte foi há até 4 semanas.'
)
COMMENT 'Ciclo de incidente de qualidade (N52, lacuna 6 da diretoria de dados): uma linha por semana em que a regra passou do limite, com o estado tirado da triagem (P41) e a recorrência. Só lê: a triagem continua sendo gravada pelo dono em triagem_regras.'
AS WITH sem AS (
  SELECT dominio, produto_dados, fonte, regra_id, max(severidade) AS severidade, date_trunc('WEEK', dia)::DATE AS semana,
         count_if(acima_do_limite) AS dias_acima, sum(reprovados) AS reprovados
  FROM {S}.v_falhas GROUP BY dominio, produto_dados, fonte, regra_id, date_trunc('WEEK', dia)::DATE),
seq AS (
  SELECT *, lead(dias_acima) OVER w AS dias_acima_seguinte, lead(semana) OVER w AS semana_seguinte FROM sem
  WINDOW w AS (PARTITION BY dominio, produto_dados, fonte, regra_id ORDER BY semana)),
tri AS ({triagens}),
inc AS (
  SELECT s.*, (SELECT max_by(t.classificacao, t.registrado_em) FROM tri t
               WHERE t.dominio = s.dominio AND t.regra_id = s.regra_id
                 AND t.periodo_de <= date_add(s.semana, 6) AND t.periodo_ate >= s.semana) AS classificacao
  FROM seq s WHERE s.dias_acima > 0)
SELECT dominio, produto_dados, fonte, regra_id, severidade, semana, dias_acima, reprovados, classificacao,
       CASE WHEN classificacao IS NULL THEN 'detectado'
            WHEN classificacao IN ('esperado', 'fora_da_vigencia') THEN 'encerrado'
            WHEN semana_seguinte = date_add(semana, 7) AND dias_acima_seguinte = 0 THEN 'encerrado'
            ELSE 'em_acao' END AS estado,
       row_number() OVER w - 1 AS incidentes_anteriores,
       coalesce(datediff(semana, lag(semana) OVER w) <= 28, false) AS reincidente
FROM inc
WINDOW w AS (PARTITION BY dominio, produto_dados, fonte, regra_id ORDER BY semana)"""


# qualidade por dimensão de negócio (N53, lacuna 8): a taxa de barrados por atributo de negócio, para quem não conhece
# a tabela. Só atributos sem dado pessoal (ontologia sem identificador pessoal): produto, canal, regionais e sistema.
NEGOCIO = {"dominio": "pos_venda", "produto": "eventos_pendencias", "dia": "data_extracao",
           "origem": "pos_venda.bronze.pagamentos_pendentes_eventos", "barrados": "pos_venda.silver.pendencia_evento_quarentena",
           "motivo": "motivo_rejeicao",
           "atributos": ["produto_nome", "canal_venda", "ponto_venda_regional", "corretor_regional", "sistema_origem"]}


# jobs de qualidade de cada domínio (lacunas 9 e 3): o padrão do nome do job em pos_venda.finops.uso_jobs_diario e a
# fonte da v_falhas que ele mede. inclui_carga: o job faz carga e qualidade juntas, então o custo é um teto, não o da
# qualidade. Fonte None: o job não grava na v_falhas_regras do domínio (o DQX Studio grava nas tabelas do app).
CUSTO = [
    {"dominio": "pos_venda", "job": "%dqx-studio-task-runner%", "fonte": "dqx_studio", "inclui_carga": False,
     "obs": "DQX Studio (trilha B): os resultados ficam nas tabelas do app, fora da v_falhas_regras; as linhas são a média "
            "de total_rows por validação com sucesso em main.dqx_studio.dq_validation_runs"},
    {"dominio": "pos_venda", "job": "%pos_venda_dqx_codigo%", "fonte": "dqx_codigo", "inclui_carga": False,
     "obs": "DQX como código (trilha A): cada execução relê a bronze inteira"},
    {"dominio": "piloto_credito", "job": "%piloto_credito_medalhao%", "fonte": "dqx", "inclui_carga": True,
     "obs": "medalhão do piloto: carga, barreira e DQX no mesmo job; o custo é um teto"},
    {"dominio": "piloto_sinistros", "job": "%piloto_sinistros_qualidade%", "fonte": "dqx", "inclui_carga": False,
     "obs": "DQX como código do piloto de sinistros: cada execução relê a base inteira"},
]
JANELA_CUSTO = 30   # dias de execução somados no indicador
# O DQX Studio grava cada validação (com total_rows e job_run_id) nas tabelas do app, não na v_falhas: as linhas dele
# vêm daqui. Quem lê a v_custo precisa ler essa tabela de main (o app genie-ontology-readiness não lê a v_custo).
STUDIO_RUNS = "main.dqx_studio.dq_validation_runs"


def sql_custo():
    def lit(v):
        return "NULL" if v is None else ("true" if v is True else "false" if v is False else "'" + str(v).replace("'", "\\'") + "'")
    mapa = ",\n    ".join(f"({lit(c['dominio'])}, {lit(c['job'])}, {lit(c['fonte'])}, {lit(c['inclui_carga'])}, {lit(c['obs'])})"
                          for c in CUSTO)
    return f"""CREATE OR REPLACE VIEW {S}.v_custo (
  dominio COMMENT 'Domínio dono do job de qualidade.',
  job COMMENT 'Job de qualidade, sem o prefixo do target.',
  fonte COMMENT 'Fonte da v_falhas que o job mede; nula quando o job não grava lá.',
  execucoes COMMENT 'Execuções nos últimos {JANELA_CUSTO} dias.',
  custo_usd COMMENT 'Custo a preço de lista nos últimos {JANELA_CUSTO} dias, em USD (FOCUS ListCost; no Free Edition não há fatura).',
  custo_por_execucao_usd COMMENT 'Custo médio de uma execução, em USD.',
  linhas_medidas COMMENT 'Linhas que uma execução mede: na v_falhas, a soma dos avaliados por dia e produto (cada execução relê a base inteira); no DQX Studio, a média de total_rows por validação com sucesso.',
  custo_por_mil_linhas_usd COMMENT 'Custo de uma execução por mil linhas medidas, em USD; nulo sem linhas medidas.',
  inclui_carga COMMENT 'Verdadeiro quando o job também faz a carga: o custo é um teto, não o da qualidade sozinha.',
  observacao COMMENT 'Como ler a linha.'
)
COMMENT 'Custo da qualidade por domínio e job nos últimos {JANELA_CUSTO} dias (lacunas 9 e 3 da diretoria de dados): execuções, custo a preço de lista e custo por mil linhas medidas. Lê pos_venda.finops.uso_jobs_diario e a v_falhas; não copia dado. Gerado por governanca/qualidade_central.py.'
AS WITH m AS (
  SELECT * FROM VALUES
    {mapa}
  AS t(dominio, padrao, fonte, inclui_carga, observacao)
), u AS (
  SELECT m.dominio, regexp_replace(u.job, '^\\\\[[^]]*\\\\] ', '') AS job, m.fonte, m.inclui_carga, m.observacao,
         sum(u.execucoes) AS execucoes, sum(u.custo_lista_usd) AS custo_usd
  FROM m LEFT JOIN pos_venda.finops.uso_jobs_diario u ON u.job LIKE m.padrao AND u.dia >= date_sub(current_date(), {JANELA_CUSTO})
  GROUP BY ALL
), l AS (
  SELECT dominio, fonte, sum(av) AS linhas
  FROM (SELECT dominio, produto_dados, fonte, dia, max(avaliados) AS av FROM {S}.v_falhas GROUP BY ALL)
  GROUP BY ALL
  UNION ALL
  SELECT 'pos_venda', 'dqx_studio', round(avg(total_rows)) FROM {STUDIO_RUNS}
  WHERE status = 'SUCCESS' AND created_at >= date_sub(current_date(), {JANELA_CUSTO})
)
SELECT u.dominio, u.job, u.fonte, coalesce(u.execucoes, 0), round(coalesce(u.custo_usd, 0), 4),
       round(u.custo_usd / nullif(u.execucoes, 0), 4), l.linhas,
       round(u.custo_usd / nullif(u.execucoes, 0) / nullif(l.linhas, 0) * 1000, 6), u.inclui_carga, u.observacao
FROM u LEFT JOIN l ON l.dominio = u.dominio AND l.fonte = u.fonte"""


def sql_negocio():
    n = NEGOCIO
    pares = ", ".join(f"'{a}', coalesce(cast({a} AS STRING), '(vazio)')" for a in n["atributos"])
    expl = f"stack({len(n['atributos'])}, {pares}) t AS atributo, valor"
    return f"""CREATE OR REPLACE VIEW {S}.v_qualidade_negocio (
  dominio COMMENT 'Domínio dono do produto de dados.',
  produto_dados COMMENT 'Produto de dados medido.',
  dia COMMENT 'Dia do dado.',
  atributo COMMENT 'Atributo de negócio: {", ".join(n["atributos"])}. Sem dado pessoal.',
  valor COMMENT 'Valor do atributo; (vazio) quando nulo.',
  avaliados COMMENT 'Registros do dia com esse valor na origem.',
  barrados COMMENT 'Registros do dia com esse valor barrados pela qualidade (quarentena).',
  taxa_barrados COMMENT 'Barrados dividido por avaliados.',
  regra_mais_frequente COMMENT 'A regra que mais barrou registros com esse valor no dia; nula sem barrados.'
)
COMMENT 'Qualidade por dimensão de negócio (N53, lacuna 8 da diretoria de dados): a taxa de barrados por produto, canal, regional e sistema de origem, por dia. Em cada atributo, os avaliados somam o total do dia.'
AS WITH o AS (SELECT {n['dia']} AS dia, atributo, valor, count(*) AS avaliados
              FROM {n['origem']} LATERAL VIEW {expl} GROUP BY 1, 2, 3),
b AS (SELECT {n['dia']} AS dia, atributo, valor, count(*) AS barrados, mode({n['motivo']}) AS regra_mais_frequente
      FROM {n['barrados']} LATERAL VIEW {expl} GROUP BY 1, 2, 3)
SELECT '{n['dominio']}' AS dominio, '{n['produto']}' AS produto_dados, o.dia, o.atributo, o.valor, o.avaliados,
       coalesce(b.barrados, 0) AS barrados, coalesce(b.barrados, 0) / o.avaliados AS taxa_barrados, b.regra_mais_frequente
FROM o LEFT JOIN b ON b.dia = o.dia AND b.atributo = o.atributo AND b.valor = o.valor"""


# Completude por coluna (N56, pedido do dono no fechamento da v1.3.0): a taxa de preenchimento das colunas críticas, por
# tabela e dia. A dimensão completude do score mede poucas regras; esta visão mede a coluna. Crítica = chave, medida ou
# atributo que regra, KPI, painel ou Genie leem. "condicao": a coluna só conta nas linhas em que deveria existir.
# Sem dia na tabela (dimensão), o dia é o da consulta. Só contagens: nenhum valor sai daqui.
COMPLETUDE = [
    {"produto": "eventos_pendencias", "camada": "bronze", "tabela": "pos_venda.bronze.pagamentos_pendentes_eventos",
     "dia": "data_extracao",
     "colunas": ["pendencia_id", "tipo_evento", "numero_apolice", "numero_parcela", "cliente_id", "produto_codigo",
                 "data_vencimento", "valor_parcela", "valor_total_pendente", "status_cobranca", "forma_pagamento",
                 "canal_venda", "cliente_cpf", "cliente_data_nascimento", "cliente_email",
                 # 08/12, triagem das candidatas do DQProfiler (dqx_codigo/poc/TRIAGEM_COMPLETUDE.md): chaves da fato por
                 # xxhash64, em que o vazio só aparece aqui (I38), o eixo do dia, o KPI de multa e juros e o sistema
                 "ponto_venda_codigo", "motivo_pendencia", "periodicidade_pagamento", "valor_multa", "valor_juros",
                 "sistema_origem", "data_extracao"],
     "condicao": {"data_baixa": "tipo_evento = 'BAIXA'", "valor_pago": "tipo_evento = 'BAIXA'"}},
    {"produto": "carteira_em_aberto", "camada": "gold", "tabela": "pos_venda.gold.fact_pagamento_pendente_snapshot",
     "dia": "to_date(CAST(data_referencia_sk AS STRING), 'yyyyMMdd')",
     "colunas": ["cliente_sk", "apolice_sk", "produto_sk", "corretor_sk", "ponto_venda_sk", "forma_pagamento_sk",
                 "status_cobranca_sk", "motivo_pendencia_sk", "faixa_atraso_sk", "data_vencimento_sk", "numero_apolice",
                 "valor_parcela", "valor_total_pendente", "dias_atraso", "canal_ultimo_contato"]},
    {"produto": "recuperacao", "camada": "gold", "tabela": "pos_venda.gold.fact_baixa",
     "dia": "to_date(CAST(data_baixa_sk AS STRING), 'yyyyMMdd')",
     "colunas": ["cliente_sk", "apolice_sk", "produto_sk", "forma_pagamento_sk", "data_vencimento_sk", "valor_pago",
                 "dias_atraso_na_baixa"]},
    {"produto": "cadastro_cliente", "camada": "gold", "tabela": "pos_venda.gold.dim_cliente", "dia": None,
     "colunas": ["cliente_cpf", "cliente_data_nascimento", "cliente_faixa_etaria", "cliente_sexo", "cliente_uf",
                 "cliente_email", "cliente_celular"]},
    {"produto": "cadastro_apolice", "camada": "gold", "tabela": "pos_venda.gold.dim_apolice", "dia": None,
     "colunas": ["status_apolice", "data_emissao", "data_inicio_vigencia", "valor_premio_periodico", "capital_segurado_total"]},
    {"produto": "cadastro_produto", "camada": "gold", "tabela": "pos_venda.gold.dim_produto", "dia": None,
     "colunas": ["produto_nome", "categoria_produto", "ramo", "cobertura_principal_codigo"]},
]


def _preenchida(c):
    return f"coalesce(trim(CAST({c} AS STRING)), '') <> ''"


def _sql_completude_tabela(t):
    cols = [(c, None) for c in t["colunas"]] + list(t.get("condicao", {}).items())
    dia = t["dia"] or "current_date()"
    aggs = []
    for i, (c, cond) in enumerate(cols):
        base = cond or "true"
        aggs.append(f"count_if({base}) AS l{i}, count_if({base} AND {_preenchida(c)}) AS p{i}")
    def lit(v):
        return "CAST(NULL AS STRING)" if v is None else "'" + v.replace("'", "\\'") + "'"
    pares = ", ".join(f"'{c}', {lit(cond)}, l{i}, p{i}" for i, (c, cond) in enumerate(cols))
    return (f"SELECT 'pos_venda' AS dominio, '{t['produto']}' AS produto_dados, '{t['camada']}' AS camada, "
            f"'{t['tabela']}' AS tabela, dia, coluna, condicao, linhas, preenchidas\n"
            f"FROM (SELECT {dia} AS dia, {', '.join(aggs)} FROM {t['tabela']} GROUP BY 1)\n"
            f"LATERAL VIEW stack({len(cols)}, {pares}) s AS coluna, condicao, linhas, preenchidas")


def sql_completude():
    corpo = "\nUNION ALL\n".join(_sql_completude_tabela(t) for t in COMPLETUDE)
    return f"""CREATE OR REPLACE VIEW {S}.v_completude (
  dominio COMMENT 'Domínio dono da tabela.',
  produto_dados COMMENT 'Produto de dados medido.',
  camada COMMENT 'Camada da tabela (bronze ou gold).',
  tabela COMMENT 'Tabela medida (catálogo.schema.tabela).',
  dia COMMENT 'Dia do dado (extração na bronze, foto ou baixa na gold); nas dimensões, o dia da consulta.',
  coluna COMMENT 'Coluna crítica: chave, medida ou atributo que regra, KPI, painel ou Genie leem.',
  condicao COMMENT 'Quando a coluna só existe em parte das linhas (por exemplo, só nas baixas), a condição; nula quando vale para todas.',
  linhas COMMENT 'Linhas do dia em que a coluna deveria estar preenchida.',
  preenchidas COMMENT 'Linhas com a coluna preenchida (não nula e não vazia).',
  taxa_preenchimento COMMENT 'Preenchidas divididas por linhas; nula sem linhas.'
)
COMMENT 'Completude por coluna crítica (N56): a taxa de preenchimento por tabela, coluna e dia, na bronze e na gold do pos_venda. Só contagens, sem valor de coluna. Gerado por governanca/qualidade_central.py.'
AS SELECT *, preenchidas / nullif(linhas, 0) AS taxa_preenchimento FROM (
{corpo}
)"""


# Nota de preenchimento (N56, conta escolhida pelo dono em 08/12, "Média das colunas"): por produto de dados e dia, a
# média simples das taxas de preenchimento das colunas críticas da v_completude, cada coluna com o mesmo peso. A
# condicional já conta só nas linhas em que deveria existir; coluna sem linha no dia (taxa nula) fica fora da média. A
# nota das regras de completude (v_score_qualidade) não muda: esta é outra medida, ao lado dela (P51).
CONTA_PREENCHIMENTO = "v1: média simples das colunas críticas (dono, 08/12/2026)"


def nota_preenchimento(taxas):
    """Mesma conta da v_nota_preenchimento, em Python (testada sem rede): 100 × média das taxas não nulas, 2 casas."""
    medidas = [t for t in taxas if t is not None]
    return round(100 * sum(medidas) / len(medidas), 2) if medidas else None


def _sql_nota_corpo(fonte):
    return (f"SELECT dominio, produto_dados, camada, dia, count(*) AS colunas, count(taxa_preenchimento) AS colunas_medidas,\n"
            f"  round(100 * avg(taxa_preenchimento), 2) AS nota_preenchimento, min(taxa_preenchimento) AS menor_taxa,\n"
            f"  '{CONTA_PREENCHIMENTO}' AS versao_conta\n"
            f"FROM {fonte}\nGROUP BY dominio, produto_dados, camada, dia")


def sql_nota_preenchimento():
    return f"""CREATE OR REPLACE VIEW {S}.v_nota_preenchimento (
  dominio COMMENT 'Domínio dono do produto de dados.',
  produto_dados COMMENT 'Produto de dados medido.',
  camada COMMENT 'Camada da tabela (bronze ou gold).',
  dia COMMENT 'Dia do dado, como na v_completude.',
  colunas COMMENT 'Colunas críticas do produto na v_completude.',
  colunas_medidas COMMENT 'Colunas com linhas no dia; as outras ficam fora da média.',
  nota_preenchimento COMMENT 'Nota de 0 a 100: média simples das taxas de preenchimento das colunas medidas, cada coluna com o mesmo peso.',
  menor_taxa COMMENT 'A menor taxa de preenchimento entre as colunas medidas, para achar a coluna que puxa a nota.',
  versao_conta COMMENT 'Versão da conta da nota (P51); muda se a conta mudar.'
)
COMMENT 'Nota de preenchimento por produto de dados e dia (N56): a média simples das taxas das colunas críticas da v_completude. Não substitui a nota das regras de completude do score. Gerado por governanca/qualidade_central.py.'
AS {_sql_nota_corpo(S + ".v_completude")}"""


def comandos():
    return [f"CREATE SCHEMA IF NOT EXISTS {S} COMMENT 'Visão central da qualidade de todos os domínios (N50): score e falhas "
            "com os campos padrão, lidos das visões de regras de cada domínio, sem copiar dado.'",
            sql_falhas(), sql_score(), sql_resumo(), sql_reconciliacao(), sql_incidentes(), sql_negocio(), sql_custo(), sql_completude(), sql_nota_preenchimento()]


def nomes_reais():
    import apelidos
    mapa = apelidos.carregar_mapa()
    if not (mapa.get("catalogo_piloto") or [None])[0]:
        sys.exit("o mapa local não tem catalogo_piloto (SPEC § 11)")
    return {p: mapa[p][0] for p in PARAMETROS}


def substituir(cmd, nomes):
    for p, v in nomes.items():
        cmd = cmd.replace("{" + p + "}", v)
    return cmd


def cmd_gerar():
    SQL.write_text("-- Gerado por governanca/qualidade_central.py. Não edite. {catalogo_piloto} vem do mapa local (R10).\n\n"
                   + ";\n\n".join(comandos()) + ";\n", encoding="utf-8")
    print("escrito", SQL.relative_to(RAIZ))


def cmd_testar():
    falhas = 0

    def caso(nome, cond):
        nonlocal falhas
        falhas += not cond
        print(f"{'ok   ' if cond else 'FALHA'} {nome}")

    f, s, r = sql_falhas(), sql_score(), sql_resumo()
    import sqlite3
    with sqlite3.connect(":memory:") as db:   # N70: dia só no destino aparece e não fecha
        rc = RECONCILIACOES[0]
        nomes = {rc[k]: k for k in ("origem", "aceitos", "barrados")}
        for t in nomes.values():
            db.execute(f"CREATE TABLE {t} ({rc['dia']} TEXT, {rc['valor']} REAL)")
        db.executemany("INSERT INTO origem VALUES (?, ?)", [("2026-12-06", 100)])
        db.executemany("INSERT INTO aceitos VALUES (?, ?)", [("2026-12-06", 100), ("2026-12-07", 10)])
        corpo = sql_reconciliacao().split("\nAS ", 1)[1]
        for real, t in sorted(nomes.items(), key=lambda kv: -len(kv[0])):   # o nome mais longo primeiro
            corpo = corpo.replace(real, t)
        lin = db.execute(f"SELECT dia, diferenca_linhas, diferenca_valor, fecha FROM ({corpo}) ORDER BY dia").fetchall()
    caso("reconciliação: dia só no destino aparece com -1 linha, -10 de valor e sem fechar (N70)",
         lin == [("2026-12-06", 0, 0, 1), ("2026-12-07", -1, -10, 0)])
    caso("falhas: um SELECT por domínio", f.count("UNION ALL") == len(DOMINIOS) - 1)
    caso("score: um SELECT por domínio", s.count("UNION ALL") == len(DOMINIOS) - 1)
    caso("cada domínio lê o próprio schema", all(d["schema"] + ".v_falhas_regras" in f and d["schema"] + ".v_score_qualidade" in s
                                                  for d in DOMINIOS))
    caso("severidade junta pela base nos domínios multibase", f.count("AND c.base = f.base") == 2)
    caso("pos_venda tem produto fixo, sem coluna base", "'eventos_pendencias' AS produto_dados" in f)
    caso("campos padrão nas três visões", all(x in f for x in ("dominio", "produto_dados", "ambiente", "severidade"))
         and all(x in s for x in ("dominio", "produto_dados", "ambiente", "status")))
    caso("resumo pega o último dia por produto e fonte", "PARTITION BY dominio, produto_dados, fonte ORDER BY dia DESC" in r)
    import apelidos
    mapa = apelidos.carregar_mapa()   # no CI, sem o mapa local, vale só o apelido no texto
    tudo = f + s + r
    caso("só apelido no SQL (R10)", "{catalogo_piloto}" in f and (apelidos.anonimizar(tudo, mapa) == tudo if mapa else True))
    caso("nada apaga dado", not any(x in (f + s + r).upper() for x in ("DROP ", "DELETE ", "TRUNCATE ")))
    rc = sql_reconciliacao()
    caso("reconciliação: linhas e valor, com origem = aceitas + barradas", "diferenca_linhas = 0 AND diferenca_valor = 0" in rc
         and all(x["origem"] in rc and x["aceitos"] in rc and x["barrados"] in rc for x in RECONCILIACOES))
    caso("reconciliação: dia sem aceitas nem barradas conta como zero, não some",
         "FROM (SELECT" in rc and "LEFT JOIN (SELECT" in rc and "coalesce(a.n, 0)" in rc)
    inc = sql_incidentes()
    caso("incidentes: triagem dos 3 domínios, sem gravar", all(d["schema"] + ".triagem_regras" in inc for d in DOMINIOS)
         and not any(x in inc.upper() for x in ("INSERT ", "MERGE ", "UPDATE ")))
    caso("incidentes: os 3 estados e a recorrência", all(f"'{e}'" in inc for e in ("detectado", "em_acao", "encerrado"))
         and "incidentes_anteriores" in inc and "<= 28" in inc)
    caso("incidentes: encerrado por correção só com a semana seguinte de fato seguinte",
         "semana_seguinte = date_add(semana, 7) AND dias_acima_seguinte = 0" in inc)
    ng = sql_negocio()
    caso("negócio: nenhum atributo com dado pessoal (cliente_, corretor_nome, documento)",
         not any(a.startswith("cliente_") or a in ("corretor_nome", "corretor_documento", "corretor_id") for a in NEGOCIO["atributos"]))
    caso("negócio: nulo vira (vazio), para os avaliados somarem o total do dia", "'(vazio)'" in ng and f"stack({len(NEGOCIO['atributos'])}," in ng)
    caso("arquivo gerado em dia", SQL.exists() and SQL.read_text(encoding="utf-8").count("CREATE OR REPLACE VIEW")
         == sum(c.count("CREATE OR REPLACE VIEW") for c in comandos())
         and sql_resumo() in SQL.read_text(encoding="utf-8"))
    cu = sql_custo()
    caso("custo: um job por linha do mapa, lido do FinOps, sem copiar", cu.count("', '%") == len(CUSTO)
         and "pos_venda.finops.uso_jobs_diario" in cu and not any(x in cu.upper() for x in ("INSERT ", "MERGE ")))
    caso("custo: sem linhas medidas, sem custo por mil (não divide por zero)", "nullif(l.linhas, 0)" in cu)
    caso("custo: as linhas do DQX Studio vêm das validações com sucesso do app", STUDIO_RUNS in cu
         and "status = 'SUCCESS'" in cu and any(c["fonte"] == "dqx_studio" for c in CUSTO))
    caso("custo: job que também carrega é marcado como teto", any(c["inclui_carga"] for c in CUSTO) and "inclui_carga" in cu)
    caso("custo: só nomes de job sem usuário (o prefixo do target sai)", "regexp_replace(u.job" in cu)
    co = sql_completude()
    ncols = sum(len(t["colunas"]) + len(t.get("condicao", {})) for t in COMPLETUDE)
    caso("completude: uma passada por tabela, uma linha por coluna crítica", co.count("UNION ALL") == len(COMPLETUDE) - 1
         and sum(int(x) for x in re.findall(r"stack\((\d+),", co)) == ncols)
    import ontologia   # a Wiki escrita à mão diz quantos pares a visão tem; não pode ficar para trás (v1.4.0)
    grao = ontologia.W["pos_venda.qualidade_central.v_completude"]["grao"]
    nfixas = sum(len(t["colunas"]) for t in COMPLETUDE)
    caso("completude: a Wiki da visão diz o número atual de tabelas, pares e colunas",
         f"{len(COMPLETUDE)} tabelas e {ncols} pares" in grao and f"({nfixas} colunas" in grao)
    caso("completude: vazio conta como não preenchido", "trim(CAST(" in co and "<> ''" in co)
    caso("completude: coluna condicional só conta nas linhas em que deveria existir",
         "count_if(tipo_evento = 'BAIXA') AS" in co and "'tipo_evento = \\'BAIXA\\''" in co)
    caso("completude: só nomes de coluna e contagens, sem valor", "SELECT *, preenchidas / nullif(linhas, 0)" in co
         and not re.search(r"collect_|first\(|max\(|min\(", co))
    caso("nota de preenchimento: uma coluna vazia e uma cheia dão 50 (N56)", nota_preenchimento([0.0, 1.0]) == 50.0)
    caso("nota de preenchimento: coluna sem linha no dia fica fora; sem coluna medida, sem nota",
         nota_preenchimento([1.0, None, 0.5]) == 75.0 and nota_preenchimento([None]) is None)
    import sqlite3
    db = sqlite3.connect(":memory:")
    db.executescript("""CREATE TABLE vc(dominio, produto_dados, camada, dia, coluna, taxa_preenchimento);
        INSERT INTO vc VALUES ('d','p','gold','2026-12-08','a',0.0), ('d','p','gold','2026-12-08','b',1.0),
          ('d','p','gold','2026-12-08','c',NULL), ('d','q','bronze','2026-12-08','a',0.9), ('d','q','bronze','2026-12-08','b',0.6);""")
    linhas = {r[1]: r for r in db.execute(_sql_nota_corpo("vc"))}
    db.close()
    caso("nota de preenchimento: a visão dá a mesma conta do Python, por produto e dia, com a versão da conta",
         linhas["p"][4:7] == (3, 2, nota_preenchimento([0.0, 1.0, None])) and linhas["q"][6] == nota_preenchimento([0.9, 0.6])
         and linhas["p"][8] == CONTA_PREENCHIMENTO and set(linhas) == {"p", "q"})
    np_sql = sql_nota_preenchimento()
    caso("nota de preenchimento: lê só a v_completude, sem valor de coluna e sem mexer na nota das regras",
         f"FROM {S}.v_completude" in np_sql and "v_score" not in np_sql and not re.search(r"collect_|first\(", np_sql))
    if falhas:
        sys.exit(f"{falhas} teste(s) falharam")
    print("todos os testes passaram")


def cmd_aplicar():
    import sql_util
    nomes = nomes_reais()
    cmds = [substituir(c, nomes) for c in comandos()]
    sys.exit(1 if sql_util.executar_lista(cmds, rotulo=lambda x: " ".join(x.split()[:5])[:70].replace(nomes["catalogo_piloto"], "{catalogo_piloto}")) else 0)


def cmd_conferir():
    import sql_util
    nomes = nomes_reais()
    ok = True
    for visao, fonte in (("v_falhas", "v_falhas_regras"), ("v_score", "v_score_qualidade")):
        for d in DOMINIOS:
            q = (f"SELECT (SELECT count(*) FROM {S}.{visao} WHERE dominio = '{d['dominio']}') AS central, "
                 f"(SELECT count(*) FROM {substituir(d['schema'], nomes)}.{fonte}) AS fonte")
            st, er, linhas = sql_util.executar(q)
            if st != "SUCCEEDED":
                print(f"FALHA {visao} {d['dominio']}: {er[:200]}")
                ok = False
                continue
            c, n = linhas[0]["central"], linhas[0]["fonte"]
            print(f"{'ok   ' if c == n else 'FALHA'} {visao} {d['dominio']}: central {c} = fonte {n}")
            ok &= c == n
    st, er, linhas = sql_util.executar(f"SELECT count(*) AS dias, count_if(fecha) AS fecham, min(dia) AS de, max(dia) AS ate "
                                       f"FROM {S}.v_reconciliacao")
    if st == "SUCCEEDED":
        x = linhas[0]
        print(f"{'ok   ' if x['dias'] == x['fecham'] else 'AVISO'} v_reconciliacao: {x['fecham']} de {x['dias']} dias fecham "
              f"({x['de']} a {x['ate']})")
    else:
        print("FALHA v_reconciliacao:", er[:200])
        ok = False
    st, er, linhas = sql_util.executar(f"SELECT dominio, estado, count(*) AS n, count_if(reincidente) AS reinc FROM {S}.v_incidentes "
                                       "GROUP BY ALL ORDER BY 1, 2")
    print(f"{'ok   ' if st == 'SUCCEEDED' else 'FALHA'} v_incidentes: "
          + ("; ".join(f"{x['dominio']} {x['estado']} {x['n']} (reincidentes {x['reinc']})" for x in linhas) if linhas else er[:200]))
    ok &= st == "SUCCEEDED"
    st, er, linhas = sql_util.executar(
        f"WITH a AS (SELECT dia, atributo, sum(avaliados) AS av, sum(barrados) AS ba FROM {S}.v_qualidade_negocio GROUP BY 1, 2), "
        f"r AS (SELECT dia, sum(linhas_origem) AS o, sum(linhas_barradas) AS q FROM {S}.v_reconciliacao WHERE dominio = 'pos_venda' GROUP BY 1) "
        "SELECT count(*) AS n, count_if(a.av = r.o AND a.ba = r.q) AS batem FROM a JOIN r USING (dia)")
    if st == "SUCCEEDED":
        x = linhas[0]
        print(f"{'ok   ' if x['n'] == x['batem'] else 'FALHA'} v_qualidade_negocio: {x['batem']} de {x['n']} dia×atributo somam a origem e a quarentena")
        ok &= x["n"] == x["batem"]
    else:
        print("FALHA v_qualidade_negocio:", er[:200])
        ok = False
    filtro = " OR ".join(f"job LIKE '{c['job']}'" for c in CUSTO)
    st, er, linhas = sql_util.executar(
        f"SELECT (SELECT round(sum(custo_usd), 4) FROM {S}.v_custo) AS central, (SELECT sum(execucoes) FROM {S}.v_custo) AS ex_c, "
        f"(SELECT round(sum(custo_lista_usd), 4) FROM pos_venda.finops.uso_jobs_diario WHERE dia >= date_sub(current_date(), {JANELA_CUSTO}) "
        f"AND ({filtro})) AS finops, (SELECT sum(execucoes) FROM pos_venda.finops.uso_jobs_diario WHERE dia >= "
        f"date_sub(current_date(), {JANELA_CUSTO}) AND ({filtro})) AS ex_f")
    if st == "SUCCEEDED":
        x = linhas[0]
        igual = abs(float(x["central"] or 0) - float(x["finops"] or 0)) < 0.001 and x["ex_c"] == x["ex_f"]
        print(f"{'ok   ' if igual else 'FALHA'} v_custo: {x['central']} USD em {x['ex_c']} execuções = FinOps {x['finops']} em {x['ex_f']}")
        ok &= igual
    else:
        print("FALHA v_custo:", er[:200])
        ok = False
    st, er, linhas = sql_util.executar(
        f"WITH v AS (SELECT linhas, preenchidas FROM {S}.v_completude WHERE tabela = 'pos_venda.gold.fact_pagamento_pendente_snapshot' "
        "AND coluna = 'canal_ultimo_contato' AND dia = (SELECT max(dia) FROM " + S + ".v_completude WHERE camada = 'gold' "
        "AND produto_dados = 'carteira_em_aberto')), d AS (SELECT count(*) AS linhas, count_if(coalesce(trim(canal_ultimo_contato), '') <> '') "
        "AS preenchidas FROM pos_venda.gold.fact_pagamento_pendente_snapshot WHERE data_referencia_sk = (SELECT max(data_referencia_sk) "
        "FROM pos_venda.gold.fact_pagamento_pendente_snapshot)) SELECT v.linhas AS vl, v.preenchidas AS vp, d.linhas AS dl, "
        "d.preenchidas AS dp FROM v, d")
    if st == "SUCCEEDED" and linhas:
        x = linhas[0]
        igual = (x["vl"], x["vp"]) == (x["dl"], x["dp"])
        print(f"{'ok   ' if igual else 'FALHA'} v_completude: canal_ultimo_contato na última foto {x['vp']}/{x['vl']} = contagem direta {x['dp']}/{x['dl']}")
        ok &= igual
    else:
        print("FALHA v_completude:", er[:200])
        ok = False
    # N56: a nota do último dia de cada produto = a média das taxas lidas na v_completude, calculada aqui
    st, er, linhas = sql_util.executar(
        f"SELECT c.produto_dados, c.taxa_preenchimento, n.nota_preenchimento FROM {S}.v_completude c "
        f"JOIN {S}.v_nota_preenchimento n ON n.dominio = c.dominio AND n.produto_dados = c.produto_dados "
        f"AND n.camada = c.camada AND n.dia = c.dia "
        f"WHERE c.dia = (SELECT max(dia) FROM {S}.v_completude x WHERE x.produto_dados = c.produto_dados)")
    if st == "SUCCEEDED" and linhas:
        por = {}
        for x in linhas:
            por.setdefault(x["produto_dados"], ([], float(x["nota_preenchimento"]) if x["nota_preenchimento"] is not None else None))[0].append(
                float(x["taxa_preenchimento"]) if x["taxa_preenchimento"] is not None else None)
        for prod, (taxas, nota) in sorted(por.items()):
            igual = nota == nota_preenchimento(taxas)
            print(f"{'ok   ' if igual else 'FALHA'} v_nota_preenchimento: {prod} no último dia {nota} = média de {len(taxas)} taxas {nota_preenchimento(taxas)}")
            ok &= igual
    else:
        print("FALHA v_nota_preenchimento:", er[:200])
        ok = False
    st, er, linhas = sql_util.executar(f"SELECT count(*) AS n FROM {S}.v_resumo")
    print(f"{'ok   ' if st == 'SUCCEEDED' else 'FALHA'} v_resumo responde: {linhas[0]['n'] if linhas else er[:200]} linhas")
    sys.exit(0 if ok and st == "SUCCEEDED" else 1)


if __name__ == "__main__":
    {"gerar": cmd_gerar, "testar": cmd_testar, "aplicar": cmd_aplicar, "conferir": cmd_conferir}[
        sys.argv[1] if len(sys.argv) > 1 else "testar"]()
