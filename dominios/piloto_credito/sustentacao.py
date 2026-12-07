"""Sustentação do piloto C08 (T8.1, P40): o que muda em `sustentacao/gerar_sustentacao.py --dominio piloto_credito`.

O gerador é o mesmo do pos_venda; daqui vêm o job, a hora meta, a matriz por tarefa, o volume por execução e os textos
do painel. As visões ficam no schema `sustentacao` do catálogo do piloto (D-014). O SQL, o painel e o bundle que vão
para o Git saem com o catálogo como apelido (`catalogo_piloto`, R10). O piloto não tem pipeline Lakeflow: a visão
`atualizacoes_pipeline` existe, mas fica vazia.
"""
NOME = "piloto_credito"
PROJETO = "piloto_credito"
CARGA = "piloto_credito_medalhao"
JOBS_COM_VOLUME = [CARGA]

# a FinOps do pos_venda atribui o piloto pela tag `project` do job, não pelo nome; aqui, a regra pelo nome
ATRIBUICAO = [("job", "piloto_credito%", 10)]

# D-014: agenda às 07:00 (liga só no T7.4) e meta provisória às 07:30
SLA = [
    (CARGA, "07:30", "Meta provisória (D-014): a foto do dia pronta para o painel de crédito e a Genie antes do expediente "
     "das 08:00. A linha de base começou com 5 execuções manuais em 06/12/2026; revisar com 20 execuções da agenda."),
]
ALERTA_CRON = "0 35 7 * * ?"          # 1 disparo por dia, 5 min depois da meta (PLT06: até 4)
ALERTA_HORA = "07:35"
ALERTA_NOME = "Piloto C08 · Sustentação: SLA ou desvio do medalhão"
ALERTA_RESUMO = "Sustentação do piloto C08: SLA estourado ou desvio de duração"
PAINEL_NOME = "Piloto C08 · Sustentação"
ESQUEMA_COMENTARIO = ("Piloto C08: sustentação do job do medalhão, com execuções por job e tarefa, linha de base, "
                      "desvios, SLA, volume e matriz de resiliência (P40). Gerado por "
                      "sustentacao/gerar_sustentacao.py --dominio piloto_credito.")
CAMADA = "sustentacao"

# matriz de resiliência por tarefa (P28), a partir de specs/piloto_credito/RESILIENCIA.md
_M = "specs/piloto_credito/RESILIENCIA.md"
TAREFAS = [
    (CARGA, 1, "schemas",
     "Cria os schemas silver, gold e dq do piloto, se faltarem, e valida os parâmetros do job (nomes reais vindos do deploy).",
     "Falha com \"parâmetros vazios ou inválidos\": o deploy foi feito sem os nomes reais (--var).",
     "Refazer o deploy com $(python3 dominios/piloto_credito/gerar_medalhao.py vars) e rodar o job de novo.",
     "Quase todo o tempo é a subida da computação serverless (setup); o SQL leva segundos.",
     "Comparar setup_s e execucao_s em execucoes_tarefa: setup alto é espera por computação, não o código.",
     f"{_M}, linhas 1 e 2"),
    (CARGA, 2, "silver",
     "Aplica a barreira das regras de erro às 4 origens (só leitura, R1), grava a quarentena e deduplica a silver (INSERT OVERWRITE).",
     "Falha com coluna não resolvida (a origem mudou de layout) ou erro de SQL; as tarefas seguintes são puladas.",
     "Se a origem mudou, rodar analisar_origens.py e descobrir_base.py e levar ao dono; senão, corrigir e reparar a partir desta tarefa.",
     "Cresce com as linhas das origens: o job reprocessa tudo a cada execução.",
     "Ver eventos_gravados (linhas das origens lidas pelo DQX) em volume_execucao: com mais linhas, é volume e não lentidão.",
     f"{_M}, linhas 6 e 10"),
    (CARGA, 3, "gold_dimensoes",
     "Monta as dimensões cliente (SCD2, por MERGE), contrato e data a partir da silver.",
     "A tarefa falha e as fatos não são gravadas.",
     "Ler o erro no log, conferir a silver e reparar a execução a partir desta tarefa: o MERGE e o OVERWRITE não duplicam.",
     "Estável: as dimensões são pequenas; a maior parte é setup.",
     "Execução acima do p95 com o mesmo volume: ver o plano da consulta do MERGE do cliente.",
     f"{_M}, linha 6"),
    (CARGA, 4, "gold_fatos",
     "Regrava as fatos de posição das parcelas e de pagamento, ligando contrato fora do cadastro ao membro -1.",
     "A tarefa falha; a gold fica com as fatos da execução anterior.",
     "Reparar a execução a partir desta tarefa: INSERT OVERWRITE regrava tudo, então rodar de novo não duplica.",
     "Cresce com as linhas da posição (origem_c) e dos pagamentos (origem_d).",
     "Comparar com volume_diario (linhas da fato por data_base): com mais dias na origem, é volume.",
     f"{_M}, linhas 6 e 12"),
    (CARGA, 5, "chaves",
     "Declara PK e FK da gold no Unity Catalog (informativas; o teste diário da unicidade é a tarefa chaves da sonda, T7.5).",
     "A tarefa falha ao declarar a constraint (coluna renomeada ou tabela recriada sem a coluna).",
     "Corrigir src/sql/40_chaves.sql pelo gerador (gerar_medalhao.py gerar) e reparar a partir desta tarefa.",
     "Segundos de SQL; o resto é setup.",
     "Nada a fazer se só o setup subiu.",
     f"{_M}, linha 13"),
    (CARGA, 6, "dqx",
     "Instala o DQX (versão fixa), avalia as 4 origens com as checagens do catálogo de regras e grava quarentena, métricas e falhas por dia.",
     "Falha na primeira célula (pip, rede) ou com \"checagens inválidas\" depois de mudar uma regra; a gold já está pronta.",
     "Reparar só esta tarefa; se a checagem é inválida, corrigir a regra no YAML, gerar, testar e fazer o deploy (nunca editar src/dqx/).",
     "A tarefa mais longa: a instalação do DQX e a leitura das 4 origens inteiras.",
     "Ver eventos_gravados em volume_execucao e o tempo da célula do pip no log; depois, auditar as descrições das dqx_quarentena_<base> (linha 16 da matriz).",
     f"{_M}, linhas 7, 8, 9 e 16"),
]


def painel_textos(n_base, min_base, fator_mediana, hm):
    return {
        "titulo": "## Piloto C08 · Sustentação do medalhão",
        "subtitulo": (
            f"Execuções e tarefas do job `{CARGA}` a partir de `system.lakeflow`. Linha de base: mediana e p95 das últimas "
            f"{n_base} execuções com sucesso (mínimo {min_base}). Desvio: acima do p95 ou de {fator_mediana} vez a mediana. "
            f"Meta provisória: o job termina até {hm} (horário de Brasília), antes do expediente. **Histórico curto:** a agenda "
            f"das 07:00 só liga no T7.4, e a base começou com execuções manuais; trate os números como indicativos."),
        "k_alerta": f"SLA estourado hoje ou desvio do job nas últimas 24 h que passou do limite e não é volume. É o que o alerta das {ALERTA_HORA} avisa.",
        "volume_x": "Linhas das origens lidas na execução",
        "volume_desc": "Cada ponto é uma execução com sucesso. O job reprocessa as origens inteiras; se a duração não sobe com as linhas, o tempo é fixo (setup e a instalação do DQX).",
    }


# volume: o job relê as 4 origens inteiras a cada execução; o DQX grava as linhas avaliadas por execução, base e dia
# do dado (dq.dqx_falhas_dia, uma linha por regra). As fatos são regravadas inteiras e não guardam o momento da carga.
def visoes_volume(S, cat, cols, jobs_vol):
    falhas = f"{cat}.dq.dqx_falhas_dia"
    fato = f"{cat}.gold.fact_posicao_parcela"
    por_exec = f"""SELECT execucao_id, base, dia, min(executado_em) AS ts, max(avaliadas) AS linhas
  FROM {falhas} GROUP BY execucao_id, base, dia"""
    diario = ("volume_diario",
              "Volume por dia do dado: linhas das 4 origens no dia, na avaliação mais recente do DQX, e linhas da fato de "
              "posição das parcelas por data_base.",
              cols("dia", "eventos_bronze", "linhas_fato", extra={
                  "dia": "Dia do dado: data_base da posição, data de cadastro, de contratação ou de pagamento, conforme a origem.",
                  "eventos_bronze": "Linhas das 4 origens com este dia do dado, na execução mais recente do DQX (a origem é a bronze, R1).",
                  "linhas_fato": "Linhas da fato de posição das parcelas (gold.fact_posicao_parcela) com esta data_base."}),
              f"""WITH x AS ({por_exec}),
u AS (SELECT execucao_id FROM x ORDER BY ts DESC LIMIT 1),
b AS (SELECT dia, sum(linhas) AS eventos_bronze FROM x WHERE execucao_id = (SELECT execucao_id FROM u) GROUP BY dia),
f AS (SELECT data_base AS dia, count(*) AS linhas_fato FROM {fato} GROUP BY data_base)
SELECT coalesce(b.dia, f.dia) AS dia, coalesce(b.eventos_bronze, 0) AS eventos_bronze, coalesce(f.linhas_fato, 0) AS linhas_fato
FROM b FULL OUTER JOIN f ON f.dia = b.dia""")
    sem_ts = ("Não se aplica ao piloto: as fatos são regravadas inteiras (INSERT OVERWRITE) e não guardam o momento da carga; "
              "fica nulo. O volume do job está em eventos_gravados.")
    execucao = ("volume_execucao",
                "Volume de cada execução do medalhão do piloto: linhas das 4 origens lidas pelo DQX na execução e dias do dado, "
                "com a duração. Separa lentidão de aumento de volume.",
                cols("job_id", "job", "job_run_id", "inicio_local", "dia_local", "resultado", "sucesso", "duracao_s", "duracao_min",
                     "setup_s", "execucao_s", "data_inicio_param", "data_fim_param", "dias_processados", "eventos_gravados",
                     "dias_com_eventos", "linhas_fato_gravadas", "fotos_gravadas", "segundos_por_dia_processado",
                     "segundos_por_mil_eventos", extra={
                         "data_inicio_param": "Não se aplica ao piloto: o job não tem intervalo de datas e reprocessa tudo; nulo.",
                         "data_fim_param": "Não se aplica ao piloto: o job não tem intervalo de datas e reprocessa tudo; nulo.",
                         "dias_processados": "Não se aplica ao piloto: o job reprocessa tudo, sem intervalo; nulo.",
                         "eventos_gravados": "Linhas das 4 origens avaliadas pelo DQX na execução (dq.dqx_falhas_dia, executado_em entre o início e o fim).",
                         "dias_com_eventos": "Dias distintos do dado nas 4 origens avaliadas na execução.",
                         "linhas_fato_gravadas": sem_ts, "fotos_gravadas": sem_ts,
                         "segundos_por_dia_processado": "Não se aplica ao piloto (sem intervalo de datas); nulo.",
                         "segundos_por_mil_eventos": "Duração dividida pelas linhas das origens lidas, em segundos por mil linhas."}),
                f"""WITH x AS ({por_exec}),
v AS (SELECT execucao_id, min(ts) AS ts, sum(linhas) AS linhas, count(DISTINCT dia) AS dias FROM x GROUP BY execucao_id),
e AS (SELECT * FROM {S}.execucoes_job WHERE job IN ({jobs_vol})),
ev AS (SELECT e.job_run_id, sum(v.linhas) AS linhas, sum(v.dias) AS dias FROM e JOIN v ON v.ts BETWEEN e.inicio AND e.fim GROUP BY e.job_run_id)
SELECT e.job_id, e.job, e.job_run_id, e.inicio_local, e.dia_local, e.resultado, e.sucesso, e.duracao_s, e.duracao_min, e.setup_s, e.execucao_s,
  e.data_inicio_param, e.data_fim_param, e.dias_processados, coalesce(ev.linhas, 0) AS eventos_gravados, coalesce(ev.dias, 0) AS dias_com_eventos,
  CAST(NULL AS BIGINT) AS linhas_fato_gravadas, CAST(NULL AS BIGINT) AS fotos_gravadas,
  CAST(NULL AS DOUBLE) AS segundos_por_dia_processado,
  round(1000 * e.duracao_s / nullif(ev.linhas, 0), 3) AS segundos_por_mil_eventos
FROM e LEFT JOIN ev ON ev.job_run_id = e.job_run_id""")
    return diario, execucao


def conferir_volume(S, cat, origens):
    """Contagens do volume contra as tabelas: a fato por data_base e as origens lidas na execução mais recente."""
    soma_origens = " + ".join(f"(SELECT count(*) FROM {o})" for o in origens)
    return [
        ("fato de posição: volume por dia = tabela",
         f"SELECT (SELECT count(*) FROM {cat}.gold.fact_posicao_parcela) AS a, (SELECT sum(linhas_fato) FROM {S}.volume_diario) AS b"),
        ("origens: linhas da última execução com volume = soma das 4 origens",
         f"""SELECT ({soma_origens}) AS a,
  (SELECT eventos_gravados FROM {S}.volume_execucao WHERE sucesso AND eventos_gravados > 0 ORDER BY inicio_local DESC LIMIT 1) AS b"""),
        ("origens: volume por dia (última avaliação) = soma das 4 origens",
         f"SELECT ({soma_origens}) AS a, (SELECT sum(eventos_bronze) FROM {S}.volume_diario) AS b"),
    ]
