"""Medalhão do piloto C08 (carteira de crédito fictícia), etapa E3 do spec /aplicar-base-bruta.

Uma fonte só gera o SQL das camadas, que roda igual pelo warehouse (`aplicar`) e pelo job do bundle (`src/rodar_sql.py`):

- bronze: as próprias bases de origem, só lidas (R1, D-001). Nada é copiado para fora delas;
- silver: a barreira aplica as regras de **erro** do catálogo (specs/piloto_credito/regras/*.yml, P41). A linha que
  reprova vai para `dq.quarentena`, com o nome de cada regra. As regras de **aviso** de unicidade viram a deduplicação
  da silver; as de relação (cliente ou contrato que não existe) viram o membro não identificado na gold (L87);
- gold: desenho 3 (D-000): `fact_posicao_parcela` (foto diária) e `fact_pagamento` (evento), com as dimensões
  conformadas `dim_cliente` (SCD2), `dim_contrato` (SCD1) e `dim_data`.

O Git só vê apelidos (R10): o SQL usa `{catalogo_piloto}` e `{origem_a}` a `{origem_d}`, e o nome real entra só em
tempo de execução, lido de `specs/.local/origens.yml` (aqui) ou dos parâmetros do job (no workspace).

Comandos:
  gerar      grava src/sql/*.sql, src/rodar_sql.py e resources/piloto_credito.job.yml
  testar     confere o gerador sem rede (toda regra de erro na barreira, só apelidos no texto, SQL estável)
  aplicar    roda o SQL no warehouse, na ordem (G5; gasta cota)
  conferir   roda as conferências da E3 e grava specs/piloto_credito/CONFERENCIA_E3.md, com apelidos
  qualidade  grava specs/piloto_credito/qualidade_conferencia.json (última execução do DQX, prova do E9), com apelidos
  vars       imprime os --var do deploy, lidos do mapa local (não grave a saída no Git)
"""
import json
import pathlib
import re
import sys

import yaml

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
sys.path.insert(0, str(RAIZ / "governanca"))

REGRAS = RAIZ / "specs" / "piloto_credito" / "regras"
SAIDA_SQL = AQUI / "src" / "sql"
CONFERENCIA = RAIZ / "specs" / "piloto_credito" / "CONFERENCIA_E3.md"
REGRAS_SQL = AQUI / "src" / "regras" / "catalogo_regras.sql"   # T4.8: fora do job, aplicado com `aplicar regras`
TRIAGEM_SQL = AQUI / "src" / "regras" / "triagem_inicial.sql"  # T4.9: aplicado com `aplicar triagem`
ONTOLOGIA_SQL = AQUI / "src" / "ontologia" / "ontologia.sql"  # T5.3: gerado por governanca/gerar_ontologia_sql.py --dominio piloto_credito; `aplicar ontologia`
PARAMETROS = ["catalogo_piloto", "origem_a", "origem_b", "origem_c", "origem_d"]
SEP = ";\n\n"   # separador de comandos nos arquivos .sql (nenhum comando tem ";" seguido de linha em branco)

# colunas de cada base, lidas na T1.1 (FICHA § Colunas), e o que a silver faz com elas
BASES = {
    "origem_a": {"tabela": "cliente", "data": "data_cadastro", "chave": ["cliente_id"],
                 "ordem": "data_cadastro DESC, cpf IS NULL, nome, data_nascimento",
                 "colunas": ["cliente_id", "cpf", "nome", "data_nascimento", "uf", "renda_mensal", "data_cadastro", "segmento"]},
    "origem_b": {"tabela": "contrato", "data": "data_contratacao", "chave": ["contrato_id"], "ordem": None,
                 "colunas": ["contrato_id", "cliente_id", "produto", "data_contratacao", "valor_contratado", "taxa_mensal",
                             "prazo_meses", "valor_parcela", "canal", "moeda"]},
    "origem_c": {"tabela": "posicao", "data": "data_base", "chave": ["data_base", "contrato_id"],
                 "ordem": "numero_parcela, valor_saldo_devedor DESC, data_vencimento",
                 "colunas": ["data_base", "contrato_id", "numero_parcela", "data_vencimento", "valor_principal", "valor_juros",
                             "valor_multa", "valor_saldo_devedor", "dias_atraso", "status"]},
    "origem_d": {"tabela": "pagamento", "data": "data_pagamento", "chave": ["pagamento_id"],
                 "ordem": "data_pagamento, valor_pago DESC, forma_pagamento",
                 "colunas": ["pagamento_id", "contrato_id", "numero_parcela", "data_pagamento", "valor_pago", "forma_pagamento"]},
}
DATA_PAGAMENTO = "coalesce(try_to_date(data_pagamento, 'dd/MM/yyyy'), try_to_date(data_pagamento, 'yyyy-MM-dd'))"
NAO_IDENTIFICADO = "NAO_IDENTIFICADO"
# Tags de computação do job (G10, D-006): o perfil sai de governanca/tags_obrigatorias.yml. Enquanto o dono não
# decide, o job não é gravado: o CI (tags_obrigatorias.py checar) barraria um job sem as tags de um perfil.
TAGS_JOB = {"project": "piloto_credito", "team": "squad-credito-piloto", "cost_center": "cc-piloto-credito"}  # G10 aceito em 06/12/2026


# ---------------------------------------------------------------------------------------------------------------- regras

def carregar_regras():
    """{apelido: [regra com a versão vigente]} dos catálogos do piloto (uma versão aprovada por regra hoje)."""
    regras = {}
    for apelido in BASES:
        cat = yaml.safe_load((REGRAS / f"{apelido}.yml").read_text(encoding="utf-8"))
        lista = []
        for r in cat["regras"]:
            vigentes = [v for v in r["versoes"] if v["status"] == "aprovada" and not v.get("vigente_ate")]
            if len(vigentes) != 1:
                sys.exit(f"{apelido}.{r['regra_id']}: esperava 1 versão aprovada e vigente, achei {len(vigentes)}")
            lista.append(dict(r, versao=vigentes[0]["versao"], check=vigentes[0]["check"]))
        regras[apelido] = lista
    return regras


def expressao_ok(check):
    """Expressão SQL que é TRUE quando a linha passa na regra (o mesmo sentido do DQX)."""
    f, a = check["function"], check.get("arguments") or {}
    if f == "is_not_null":
        return f"{a['column']} IS NOT NULL"
    if f == "sql_expression":
        return f"({a['expression']})"
    raise ValueError(f"a barreira só traduz is_not_null e sql_expression; {f} fica com o DQX (E4A)")


def barreira(regras):
    """(regras de erro → expressão, chaves de unicidade dos avisos) de uma base."""
    erros = [(r["regra_id"], expressao_ok(r["check"])) for r in regras if r["tipo"] == "erro"]
    for rid, e in erros:
        if "SELECT" in e.upper():
            sys.exit(f"{rid}: regra de erro com subconsulta não cabe na barreira linha a linha")
    unicas = [r["check"]["arguments"]["columns"] for r in regras
              if r["tipo"] == "aviso" and r["check"]["function"] == "is_unique"]
    return erros, unicas


# ------------------------------------------------------------------------------------------------------------------- SQL

def comentario(texto):
    return texto.replace("'", "''")


def sql_schemas():
    return [
        f"CREATE SCHEMA IF NOT EXISTS {{catalogo_piloto}}.{s} COMMENT '{comentario(c)}'"
        for s, c in [("silver", "Piloto C08: dados limpos pela barreira das regras de erro, deduplicados (E3)"),
                     ("gold", "Piloto C08: estrela do desenho 3, fatos de posição e de pagamento com dimensões conformadas (E3)"),
                     ("dq", "Piloto C08: quarentena da barreira e métricas de qualidade das regras (E3, E4A)")]
    ]


def motivos(erros):
    itens = ", ".join(f"IF(coalesce({e}, false), NULL, '{rid}')" for rid, e in erros)
    return f"filter(array({itens}), x -> x IS NOT NULL)"


# tabelas da silver: nome, descrição e colunas (tipo e descrição); as descrições também servem às quarentenas do DQX
SILVER = {
    "origem_a": ("cliente", "Clientes aptos (sem regra de erro), uma linha por cliente_id: a duplicata do cadastro sai pela ordem da data de cadastro mais recente",
                 [("cliente_id", "STRING", "Identificador do cliente na origem"), ("cpf", "STRING", "CPF (dado pessoal); nulo é aviso cpf_nulo"),
                  ("nome", "STRING", "Nome (dado pessoal)"), ("data_nascimento", "DATE", "Data de nascimento (dado pessoal)"),
                  ("uf", "STRING", "UF do cliente"), ("renda_mensal", "DECIMAL(18,2)", "Renda mensal declarada, em BRL"),
                  ("data_cadastro", "DATE", "Data do cadastro"), ("segmento", "STRING", "Segmento do cliente")]),
    "origem_b": ("contrato", "Contratos aptos (moeda BRL e valor contratado positivo), um por contrato_id",
                 [("contrato_id", "STRING", "Identificador do contrato"), ("cliente_id", "STRING", "Cliente do contrato; sem cadastro vira o membro não identificado na gold"),
                  ("produto", "STRING", "Produto de crédito"), ("data_contratacao", "DATE", "Data da contratação"),
                  ("valor_contratado", "DECIMAL(18,2)", "Valor contratado, em BRL"), ("taxa_mensal", "DECIMAL(10,6)", "Taxa de juros ao mês"),
                  ("prazo_meses", "INT", "Prazo em meses"), ("valor_parcela", "DECIMAL(18,2)", "Valor da parcela, em BRL"),
                  ("canal", "STRING", "Canal de venda"), ("moeda", "STRING", "Moeda (só BRL passa na barreira)")]),
    "origem_c": ("posicao", "Posição diária das parcelas em aberto, apta, uma linha por (data_base, contrato_id)",
                 [("data_base", "DATE", "Data da foto"), ("contrato_id", "STRING", "Contrato da parcela"),
                  ("numero_parcela", "INT", "Número da parcela em aberto"), ("data_vencimento", "DATE", "Vencimento da parcela"),
                  ("valor_principal", "DECIMAL(18,2)", "Principal em aberto, em BRL"), ("valor_juros", "DECIMAL(18,2)", "Juros, em BRL"),
                  ("valor_multa", "DECIMAL(18,2)", "Multa, em BRL"), ("valor_saldo_devedor", "DECIMAL(18,2)", "Saldo devedor = principal + juros + multa (semiaditivo: não some entre dias)"),
                  ("dias_atraso", "INT", "Dias de atraso na data da foto"), ("status", "STRING", "EM_DIA, ATRASADO ou RENEGOCIADO")]),
    "origem_d": ("pagamento", "Pagamentos e estornos aptos, um por pagamento_id, com a data convertida e o tipo do movimento",
                 [("pagamento_id", "STRING", "Identificador do pagamento"), ("contrato_id", "STRING", "Contrato pago"),
                  ("numero_parcela", "INT", "Parcela paga"), ("data_pagamento", "DATE", "Data do pagamento (dd/MM/yyyy ou yyyy-MM-dd na origem)"),
                  ("tipo_movimento", "STRING", "PAGAMENTO ou ESTORNO (a origem marca o estorno na forma de pagamento)"),
                  ("forma_pagamento", "STRING", "Forma de pagamento; nula no estorno"), ("valor_pago", "DECIMAL(18,2)", "Valor pago, em BRL; negativo só no estorno")]),
}

# a origem traz a data e a forma de pagamento como texto, antes da conversão da silver
ORIGEM_DIFERENTE = {
    "origem_d": {"data_pagamento": "Data do pagamento como texto da origem (dd/MM/yyyy ou yyyy-MM-dd)",
                 "forma_pagamento": "Forma de pagamento como vem da origem; ESTORNO marca o estorno",
                 "valor_pago": "Valor pago como vem da origem, em BRL; negativo no estorno"},
}


def tags_quarentena_dqx():
    """{base: {coluna: {tag: valor}}} de dado pessoal nas colunas de dq.dqx_quarentena_<base> (T5.2), pela classificação
    de semantica.py. A tabela é recriada a cada execução e perde as tags, então o notebook as devolve."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("semantica_piloto", AQUI / "semantica.py")
    sem = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sem)
    out = {}
    for apelido, b in BASES.items():
        cols = {}
        for c in b["colunas"]:
            cat = sem.categoria_dado_pessoal(c)
            if cat:
                cols[c] = {**{k: "" for k in sem.CLASSIFICACAO[c]}, "dado_pessoal": cat}
        if cols:
            out[apelido] = cols
    return out


def descricoes_quarentena_dqx():
    """{base: {coluna: descrição}} das colunas de dq.dqx_quarentena_<base> (origem + _errors + _warnings), T5.1."""
    out = {}
    for apelido, b in BASES.items():
        silver = {c: d for c, _, d in SILVER[apelido][2]}
        cols = {c: ORIGEM_DIFERENTE.get(apelido, {}).get(c) or silver[c] for c in b["colunas"]}
        cols["_errors"] = "Regras de erro que a linha violou no DQX (nome, mensagem, versão no user_metadata)"
        cols["_warnings"] = "Regras de aviso que a linha violou no DQX"
        out[apelido] = cols
    return out


def sql_silver(regras):
    cmds = [
        "CREATE TABLE IF NOT EXISTS {catalogo_piloto}.dq.quarentena (\n"
        "  origem STRING COMMENT 'Apelido da base de origem (origem_a a origem_d)',\n"
        "  regras ARRAY<STRING> COMMENT 'Regras de erro do catálogo que a linha reprovou (nome estável, P09)',\n"
        "  data_ref DATE COMMENT 'Data de referência da linha (coluna_data do catálogo da base)',\n"
        "  chave STRING COMMENT 'Chave natural da linha, como texto',\n"
        "  registro STRING COMMENT 'A linha inteira da origem, em JSON',\n"
        "  processado_em TIMESTAMP COMMENT 'Quando a barreira rodou'\n"
        ") CLUSTER BY (origem, data_ref)\n"
        "COMMENT 'Piloto C08: linhas barradas pelas regras de erro, uma por linha de origem, com todos os motivos'",
    ]
    partes = []
    for apelido, b in BASES.items():
        erros, _ = barreira(regras[apelido])
        data_ref = DATA_PAGAMENTO if apelido == "origem_d" else b["data"]
        chave = " || '|' || ".join(f"coalesce(cast({c} AS STRING), '')" for c in b["chave"])
        cols = ", ".join(b["colunas"])
        partes.append(
            f"SELECT '{apelido}' AS origem, regras, {data_ref} AS data_ref, {chave} AS chave,\n"
            f"         to_json(struct({cols})) AS registro, current_timestamp() AS processado_em\n"
            f"  FROM (SELECT *, {motivos(erros)} AS regras FROM {{{apelido}}})\n"
            f"  WHERE size(regras) > 0")
    cmds.append("INSERT OVERWRITE {catalogo_piloto}.dq.quarentena\n" + "\nUNION ALL\n".join(partes))

    ddl = SILVER
    selecao = {
        "origem_a": "cliente_id, cpf, nome, data_nascimento, uf, cast(renda_mensal AS DECIMAL(18,2)), data_cadastro, segmento",
        "origem_b": ("contrato_id, cliente_id, produto, data_contratacao, cast(valor_contratado AS DECIMAL(18,2)), "
                     "cast(taxa_mensal AS DECIMAL(10,6)), prazo_meses, cast(valor_parcela AS DECIMAL(18,2)), canal, moeda"),
        "origem_c": ("data_base, contrato_id, numero_parcela, data_vencimento, cast(valor_principal AS DECIMAL(18,2)), "
                     "cast(valor_juros AS DECIMAL(18,2)), cast(valor_multa AS DECIMAL(18,2)), "
                     "cast(valor_saldo_devedor AS DECIMAL(18,2)), dias_atraso, status"),
        "origem_d": (f"pagamento_id, contrato_id, numero_parcela, {DATA_PAGAMENTO}, "
                     "CASE WHEN forma_pagamento = 'ESTORNO' THEN 'ESTORNO' ELSE 'PAGAMENTO' END, "
                     "CASE WHEN forma_pagamento = 'ESTORNO' THEN NULL ELSE forma_pagamento END, "
                     "cast(round(valor_pago, 2) AS DECIMAL(18,2))"),
    }
    for apelido, b in BASES.items():
        tabela, desc, cols = ddl[apelido]
        erros, unicas = barreira(regras[apelido])
        cluster = "data_base, contrato_id" if apelido == "origem_c" else ("data_pagamento" if apelido == "origem_d" else b["chave"][0])
        corpo = ",\n".join(f"  {c} {t} COMMENT '{comentario(d)}'" for c, t, d in cols)
        cmds.append(f"CREATE TABLE IF NOT EXISTS {{catalogo_piloto}}.silver.{tabela} (\n{corpo}\n) CLUSTER BY ({cluster})\n"
                    f"COMMENT '{comentario('Piloto C08: ' + desc)}'")
        filtro = " AND ".join(f"coalesce({e}, false)" for _, e in erros) or "true"
        aptas = f"SELECT * FROM {{{apelido}}} WHERE {filtro}"
        if unicas:
            chave = ", ".join(unicas[0])
            aptas = (f"SELECT * FROM (SELECT *, row_number() OVER (PARTITION BY {chave} ORDER BY {b['ordem']}) AS _n\n"
                     f"    FROM ({aptas})) WHERE _n = 1")
        cmds.append(f"INSERT OVERWRITE {{catalogo_piloto}}.silver.{tabela}\nSELECT {selecao[apelido]}\n  FROM ({aptas})")
    return cmds


def sql_gold_dimensoes():
    g, s = "{catalogo_piloto}.gold", "{catalogo_piloto}.silver"
    atributos = "cpf, nome, data_nascimento, uf, segmento, renda_mensal, data_cadastro"
    hash_s = "sha2(to_json(struct(" + ", ".join("s." + a for a in atributos.split(", ")) + ")), 256)"
    return [
        f"CREATE TABLE IF NOT EXISTS {g}.dim_data (\n"
        "  data_sk INT COMMENT 'Chave da data, no formato AAAAMMDD',\n  data DATE COMMENT 'Data',\n"
        "  ano INT COMMENT 'Ano',\n  mes INT COMMENT 'Mês (1 a 12)',\n  dia INT COMMENT 'Dia do mês',\n"
        "  ano_mes STRING COMMENT 'Ano e mês, AAAA-MM',\n  dia_semana STRING COMMENT 'Dia da semana, em português',\n"
        "  fim_de_mes BOOLEAN COMMENT 'Último dia do mês'\n) COMMENT 'Piloto C08: dimensão de datas, do menor ao maior dia usado pelos fatos e pelos contratos'",
        f"INSERT OVERWRITE {g}.dim_data\n"
        "SELECT cast(date_format(d, 'yyyyMMdd') AS INT), d, year(d), month(d), day(d), date_format(d, 'yyyy-MM'),\n"
        "       element_at(array('domingo', 'segunda', 'terça', 'quarta', 'quinta', 'sexta', 'sábado'), dayofweek(d)),\n"
        "       d = last_day(d)\n"
        "  FROM (SELECT explode(sequence(min(d), max(d))) AS d FROM (\n"
        f"    SELECT data_base AS d FROM {s}.posicao UNION ALL SELECT data_vencimento FROM {s}.posicao\n"
        f"    UNION ALL SELECT data_pagamento FROM {s}.pagamento UNION ALL SELECT data_contratacao FROM {s}.contrato))",
        f"CREATE TABLE IF NOT EXISTS {g}.dim_cliente (\n"
        "  cliente_sk BIGINT COMMENT 'Chave substituta da versão do cliente (-1 = não identificado, L87); a ontologia liga por ela, nunca pelo CPF',\n"
        "  cliente_id STRING COMMENT 'Identificador do cliente na origem (chave natural e durável)',\n"
        "  cpf STRING COMMENT 'CPF (dado pessoal)',\n  nome STRING COMMENT 'Nome (dado pessoal)',\n"
        "  data_nascimento DATE COMMENT 'Data de nascimento (dado pessoal)',\n  uf STRING COMMENT 'UF do cliente',\n"
        "  segmento STRING COMMENT 'Segmento do cliente',\n  renda_mensal DECIMAL(18,2) COMMENT 'Renda mensal declarada, em BRL',\n"
        "  data_cadastro DATE COMMENT 'Data do cadastro',\n  hash_atributos STRING COMMENT 'Hash dos atributos, para detectar mudança (SCD2)',\n"
        "  vigente_de DATE COMMENT 'Início da vigência da versão',\n  vigente_ate DATE COMMENT 'Fim da vigência (9999-12-31 na versão atual)',\n"
        "  atual BOOLEAN COMMENT 'Versão atual do cliente'\n) CLUSTER BY (cliente_id)\n"
        "COMMENT 'Piloto C08: dimensão conformada de clientes, SCD2 (D-003); a primeira versão vale desde 1900-01-01'",
        # SCD2 em dois passos: fecha a versão atual que mudou e abre a nova; rodar de novo com o mesmo dado não muda nada
        f"MERGE INTO {g}.dim_cliente d\nUSING {s}.cliente s\n"
        "  ON d.cliente_id = s.cliente_id AND d.atual AND d.cliente_sk <> -1\n"
        f"WHEN MATCHED AND d.hash_atributos <> {hash_s}\n"
        "  THEN UPDATE SET atual = false, vigente_ate = date_sub(current_date(), 1)",
        f"INSERT INTO {g}.dim_cliente\n"
        "SELECT xxhash64(s.cliente_id, v.vigente_de), s.cliente_id, s.cpf, s.nome, s.data_nascimento, s.uf, s.segmento,\n"
        f"       s.renda_mensal, s.data_cadastro, {hash_s}, v.vigente_de, DATE'9999-12-31', true\n"
        f"  FROM {s}.cliente s\n"
        f"  LEFT JOIN (SELECT cliente_id, max(atual) AS tem_atual FROM {g}.dim_cliente WHERE cliente_sk <> -1 GROUP BY 1) h\n"
        "    ON h.cliente_id = s.cliente_id\n"
        "  JOIN LATERAL (SELECT IF(h.cliente_id IS NULL, DATE'1900-01-01', current_date()) AS vigente_de) v\n"
        "  WHERE h.tem_atual IS NULL OR NOT h.tem_atual",
        f"INSERT INTO {g}.dim_cliente\n"
        f"SELECT -1, '{NAO_IDENTIFICADO}', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, DATE'1900-01-01', DATE'9999-12-31', true\n"
        f"  WHERE NOT EXISTS (SELECT 1 FROM {g}.dim_cliente WHERE cliente_sk = -1)",
        f"CREATE TABLE IF NOT EXISTS {g}.dim_contrato (\n"
        "  contrato_sk BIGINT COMMENT 'Chave substituta do contrato (-1 = não identificado, L87)',\n"
        "  contrato_id STRING COMMENT 'Identificador do contrato na origem',\n"
        "  cliente_id STRING COMMENT 'Cliente do contrato (chave natural); o fato liga pela versão da dim_cliente',\n"
        "  cliente_identificado BOOLEAN COMMENT 'O cliente do contrato existe na dim_cliente (falso = aviso contrato_sem_cliente)',\n"
        "  produto STRING COMMENT 'Produto de crédito',\n  canal STRING COMMENT 'Canal de venda',\n"
        "  data_contratacao DATE COMMENT 'Data da contratação',\n  valor_contratado DECIMAL(18,2) COMMENT 'Valor contratado, em BRL',\n"
        "  taxa_mensal DECIMAL(10,6) COMMENT 'Taxa de juros ao mês',\n  prazo_meses INT COMMENT 'Prazo em meses',\n"
        "  valor_parcela DECIMAL(18,2) COMMENT 'Valor da parcela, em BRL'\n) CLUSTER BY (contrato_id)\n"
        "COMMENT 'Piloto C08: dimensão conformada de contratos, SCD1, com o produto como atributo'",
        f"INSERT OVERWRITE {g}.dim_contrato\n"
        "SELECT xxhash64(c.contrato_id), c.contrato_id, c.cliente_id, d.cliente_id IS NOT NULL,\n"
        "       c.produto, c.canal, c.data_contratacao, c.valor_contratado, c.taxa_mensal, c.prazo_meses, c.valor_parcela\n"
        f"  FROM {s}.contrato c\n"
        f"  LEFT JOIN (SELECT DISTINCT cliente_id FROM {g}.dim_cliente WHERE cliente_sk <> -1) d ON d.cliente_id = c.cliente_id\n"
        "UNION ALL\n"
        f"SELECT -1, '{NAO_IDENTIFICADO}', NULL, false, NULL, NULL, NULL, NULL, NULL, NULL, NULL",
    ]


def sql_gold_fatos():
    g, s = "{catalogo_piloto}.gold", "{catalogo_piloto}.silver"

    def junta_cliente(data):
        # a versão do cliente vigente na data do fato (as versões não se sobrepõem: no máximo uma casa)
        return (f"  LEFT JOIN {g}.dim_cliente d ON d.cliente_id = k.cliente_id AND d.cliente_sk <> -1\n"
                f"    AND {data} BETWEEN d.vigente_de AND d.vigente_ate")
    return [
        f"CREATE TABLE IF NOT EXISTS {g}.fact_posicao_parcela (\n"
        "  data_sk INT COMMENT 'Data da foto (dim_data)',\n  data_base DATE COMMENT 'Data da foto',\n"
        "  contrato_sk BIGINT COMMENT 'Contrato (dim_contrato; -1 = contrato inexistente, aviso contrato_inexistente)',\n"
        "  cliente_sk BIGINT COMMENT 'Versão do cliente vigente na data da foto (dim_cliente; -1 = não identificado)',\n"
        "  contrato_id STRING COMMENT 'Contrato na origem (dimensão degenerada, para rastrear)',\n"
        "  numero_parcela INT COMMENT 'Parcela em aberto',\n  vencimento_sk INT COMMENT 'Vencimento da parcela (dim_data)',\n"
        "  data_vencimento DATE COMMENT 'Vencimento da parcela',\n  status STRING COMMENT 'EM_DIA, ATRASADO ou RENEGOCIADO',\n"
        "  dias_atraso INT COMMENT 'Dias de atraso na data da foto',\n"
        "  valor_principal DECIMAL(18,2) COMMENT 'Principal em aberto, em BRL (semiaditivo)',\n"
        "  valor_juros DECIMAL(18,2) COMMENT 'Juros, em BRL (semiaditivo)',\n  valor_multa DECIMAL(18,2) COMMENT 'Multa, em BRL (semiaditivo)',\n"
        "  valor_saldo_devedor DECIMAL(18,2) COMMENT 'Saldo devedor, em BRL: semiaditivo, vale o último dia do contexto e nunca a soma entre dias'\n"
        ") CLUSTER BY (data_base, contrato_sk)\n"
        "COMMENT 'Piloto C08: fato snapshot diária da posição das parcelas em aberto, uma linha por (data_base, contrato)'",
        f"INSERT OVERWRITE {g}.fact_posicao_parcela\n"
        "SELECT cast(date_format(p.data_base, 'yyyyMMdd') AS INT), p.data_base, coalesce(k.contrato_sk, -1),\n"
        "       coalesce(d.cliente_sk, -1),\n"
        "       p.contrato_id, p.numero_parcela, cast(date_format(p.data_vencimento, 'yyyyMMdd') AS INT), p.data_vencimento,\n"
        "       p.status, p.dias_atraso, p.valor_principal, p.valor_juros, p.valor_multa, p.valor_saldo_devedor\n"
        f"  FROM {s}.posicao p\n  LEFT JOIN {g}.dim_contrato k ON k.contrato_id = p.contrato_id AND k.contrato_sk <> -1\n"
        + junta_cliente("p.data_base"),
        f"CREATE TABLE IF NOT EXISTS {g}.fact_pagamento (\n"
        "  pagamento_id STRING COMMENT 'Identificador do pagamento (chave do fato)',\n"
        "  data_sk INT COMMENT 'Data do pagamento (dim_data)',\n  data_pagamento DATE COMMENT 'Data do pagamento',\n"
        "  contrato_sk BIGINT COMMENT 'Contrato (dim_contrato; -1 = contrato fora da dimensão)',\n"
        "  cliente_sk BIGINT COMMENT 'Versão do cliente vigente na data do pagamento (dim_cliente; -1 = não identificado)',\n"
        "  contrato_id STRING COMMENT 'Contrato na origem (dimensão degenerada)',\n  numero_parcela INT COMMENT 'Parcela paga',\n"
        "  tipo_movimento STRING COMMENT 'PAGAMENTO ou ESTORNO',\n  forma_pagamento STRING COMMENT 'Forma de pagamento; nula no estorno',\n"
        "  valor_pago DECIMAL(18,2) COMMENT 'Valor pago, em BRL (aditivo; negativo no estorno)'\n) CLUSTER BY (data_pagamento)\n"
        "COMMENT 'Piloto C08: fato transacional dos pagamentos e estornos, uma linha por pagamento'",
        f"INSERT OVERWRITE {g}.fact_pagamento\n"
        "SELECT p.pagamento_id, cast(date_format(p.data_pagamento, 'yyyyMMdd') AS INT), p.data_pagamento,\n"
        "       coalesce(k.contrato_sk, -1), coalesce(d.cliente_sk, -1),\n"
        "       p.contrato_id, p.numero_parcela, p.tipo_movimento, p.forma_pagamento, p.valor_pago\n"
        f"  FROM {s}.pagamento p\n  LEFT JOIN {g}.dim_contrato k ON k.contrato_id = p.contrato_id AND k.contrato_sk <> -1\n"
        + junta_cliente("p.data_pagamento"),
    ]


# T3.7: chave primária com RELY só na gold (decisão do projeto; a unicidade é conferida antes, L100) e chaves
# estrangeiras sem RELY. Rodar de novo apaga e recria, na ordem que o Unity Catalog exige (FK antes da PK).
PKS = {"dim_cliente": ["cliente_sk"], "dim_contrato": ["contrato_sk"], "dim_data": ["data_sk"],
       "fact_posicao_parcela": ["data_base", "contrato_id"], "fact_pagamento": ["pagamento_id"]}
FKS = [("fact_posicao_parcela", "data_sk", "dim_data"), ("fact_posicao_parcela", "vencimento_sk", "dim_data"),
       ("fact_posicao_parcela", "contrato_sk", "dim_contrato"), ("fact_posicao_parcela", "cliente_sk", "dim_cliente"),
       ("fact_pagamento", "data_sk", "dim_data"), ("fact_pagamento", "contrato_sk", "dim_contrato"),
       ("fact_pagamento", "cliente_sk", "dim_cliente")]


def sql_chaves():
    g = "{catalogo_piloto}.gold"
    cmds = [f"ALTER TABLE {g}.{t} DROP CONSTRAINT IF EXISTS fk_{t}_{c}" for t, c, _ in FKS]
    cmds += [f"ALTER TABLE {g}.{t} DROP CONSTRAINT IF EXISTS pk_{t}" for t in PKS]
    for t, cols in PKS.items():
        cmds += [f"ALTER TABLE {g}.{t} ALTER COLUMN {c} SET NOT NULL" for c in cols]
        cmds.append(f"ALTER TABLE {g}.{t} ADD CONSTRAINT pk_{t} PRIMARY KEY ({', '.join(cols)}) RELY")
    cmds += [f"ALTER TABLE {g}.{t} ADD CONSTRAINT fk_{t}_{c} FOREIGN KEY ({c}) REFERENCES {g}.{d}" for t, c, d in FKS]
    return cmds


# ------------------------------------------------------------------------------------- DQX como código (E4A, trilha A)

DQX_VERSAO = "0.17.2"   # a mesma de dqx_codigo/aplicar_dqx.py
RELACAO = re.compile(r"^(?:(\w+) IS NULL OR )?(\w+) IN \(SELECT (\w+) FROM \{(origem_[a-z])\}\)$")


def check_dqx(check):
    """Traduz o check do catálogo para o DQX com o mesmo sentido da barreira: nulo reprova (coalesce false) e a
    relação vira foreign_key (o DQX ignora a chave nula, como o `IS NULL OR` da regra aprovada)."""
    f, a = check["function"], dict(check.get("arguments") or {})
    if f == "sql_expression":
        m = RELACAO.match(a["expression"].strip())
        if m:
            nulo, col, ref, base = m.groups()
            if nulo and nulo != col:
                raise ValueError(f"relação com nulo de outra coluna: {a['expression']}")
            return {"function": "foreign_key", "arguments": {"columns": [col], "ref_columns": [ref], "ref_table": "{" + base + "}"}}
        if "SELECT" in a["expression"].upper():
            raise ValueError(f"subconsulta que o DQX não traduz: {a['expression']}")
        return {"function": "sql_expression", "arguments": {"expression": f"coalesce(({a['expression']}), false)",
                                                             "msg": a.get("msg") or f"reprova: {a['expression']}"}}
    if f in ("is_not_null", "is_unique"):
        return {"function": f, "arguments": a}
    raise ValueError(f"função {f} sem tradução para o DQX")


def checks_dqx(apelido, regras):
    coluna_data = BASES[apelido]["data"]
    data = DATA_PAGAMENTO if apelido == "origem_d" else coluna_data
    out = []
    for r in regras:
        cat = yaml.safe_load((REGRAS / f"{apelido}.yml").read_text(encoding="utf-8"))
        for v in next(x for x in cat["regras"] if x["regra_id"] == r["regra_id"])["versoes"]:
            if v["status"] != "aprovada":
                continue
            filtro = " AND ".join(x for x in [f"{data} >= DATE'{v['vigente_de']}'" if v.get("vigente_de") else "",
                                               f"{data} < DATE'{v['vigente_ate']}'" if v.get("vigente_ate") else ""] if x)
            c = {"name": r["regra_id"], "criticality": "error" if r["tipo"] == "erro" else "warn", "check": check_dqx(v["check"])}
            if filtro:
                c["filter"] = filtro
            c["user_metadata"] = {"regra_id": r["regra_id"], "versao": str(v["versao"]), "titulo": r["titulo"],
                                  "dimensao": r["dimensao"], "base": apelido}
            out.append(c)
    return out


def texto_checks(apelido, checks):
    return ("# GERADO por dominios/piloto_credito/gerar_medalhao.py a partir de specs/piloto_credito/regras/"
            f"{apelido}.yml: não edite.\n# Checagens do DQX {DQX_VERSAO} (trilha A). {{origem_x}} é apelido: o nome real entra"
            " na execução (R10).\n\n" + yaml.safe_dump(checks, allow_unicode=True, sort_keys=False, width=120))


NOTEBOOK_DQX = '''# Databricks notebook source
# GERADO por dominios/piloto_credito/gerar_medalhao.py: não edite. Adaptado de dqx_codigo/aplicar_dqx.py (trilha A):
# avalia as 4 bases de origem com as checagens de src/dqx/checks_<base>.yml e grava, no schema dq do piloto,
# dqx_quarentena_<base> (linhas com erro), dq_metricas_regras (uma linha por execução, base e regra, mesmo com zero)
# e dqx_falhas_dia (uma linha por execução, base, dia do dado e regra: base da v_falhas_regras do catálogo, T4.8).
# A tabela de válidos do modelo não é gravada: a silver já é o dado apto (E3).

# COMMAND ----------

# MAGIC %pip install databricks-labs-dqx=={versao} pyyaml

# COMMAND ----------

dbutils.library.restartPython()  # noqa: F821

# COMMAND ----------

import pathlib, re, uuid
from datetime import datetime, timezone

import yaml
from databricks.labs.dqx.engine import DQEngine
from databricks.sdk import WorkspaceClient
from pyspark.sql import functions as F

PARAMETROS = {parametros}
BASES = {bases}
DIAS = {dias}
dbutils.widgets.text("pasta_checks", "")  # noqa: F821
for p in PARAMETROS:
    dbutils.widgets.text(p, "")  # noqa: F821
valores = {{p: dbutils.widgets.get(p).strip() for p in PARAMETROS}}  # noqa: F821
faltam = [p for p, v in valores.items() if not re.fullmatch(r"[A-Za-z0-9_]+(\\.[A-Za-z0-9_]+)*", v)]
if faltam:
    raise ValueError(f"parâmetros vazios ou inválidos: {{faltam}}")
DESTINO = valores["catalogo_piloto"] + ".dq"
pasta = pathlib.Path(dbutils.widgets.get("pasta_checks"))  # noqa: F821
dq_engine = DQEngine(WorkspaceClient())
execucao, agora = str(uuid.uuid4()), datetime.now(timezone.utc)
metricas = []

# COMMAND ----------

for base in BASES:
    texto = (pasta / f"checks_{{base}}.yml").read_text(encoding="utf-8")
    for p, v in valores.items():
        texto = texto.replace("{{" + p + "}}", v)
    checks = yaml.safe_load(texto)
    validacao = DQEngine.validate_checks(checks)
    if validacao.has_errors:
        raise ValueError(f"{{base}}: checagens inválidas: {{validacao.errors}}")
    df = spark.table(valores[base])  # noqa: F821
    avaliado = dq_engine.apply_checks_by_metadata(df, checks)
    col_erro = next(c for c in ("_errors", "_error") if c in avaliado.columns)
    col_aviso = next(c for c in ("_warnings", "_warning") if c in avaliado.columns)
    tem_erro = F.coalesce(F.size(F.col(col_erro)), F.lit(0)) > 0
    avaliado.where(tem_erro).write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(f"{{DESTINO}}.dqx_quarentena_{{base}}")
    total = df.count()
    # falhas por dia do dado (T4.8): base da v_falhas_regras do catálogo, que decide a versão pela data do dado (P41)
    dia = F.expr(DIAS[base]).cast("date").alias("dia")
    nomes_r = F.explode(F.concat(F.coalesce(F.col(col_erro), F.array()), F.coalesce(F.col(col_aviso), F.array()))).alias("r")
    por_dia = avaliado.groupBy(dia).agg(F.count(F.lit(1)).alias("avaliadas"))
    falhas_dia = (avaliado.select(dia, nomes_r).select("dia", F.col("r.name").alias("regra"))
                  .groupBy("dia", "regra").agg(F.count(F.lit(1)).alias("reprovadas")))
    nomes = spark.createDataFrame([(n,) for n in sorted({{c["name"] for c in checks}})], "regra string")  # noqa: F821
    a, b = por_dia.crossJoin(nomes).alias("a"), falhas_dia.alias("b")
    (a.join(b, F.col("a.dia").eqNullSafe(F.col("b.dia")) & (F.col("a.regra") == F.col("b.regra")), "left")
      .select(F.lit(execucao).alias("execucao_id"), F.lit(agora).cast("timestamp").alias("executado_em"), F.lit(base).alias("base"),
              F.col("a.dia").alias("dia"), F.col("a.regra").alias("regra"), F.col("a.avaliadas").alias("avaliadas"),
              F.coalesce(F.col("b.reprovadas"), F.lit(0)).cast("bigint").alias("reprovadas"))
      .write.mode("append").saveAsTable(f"{{DESTINO}}.dqx_falhas_dia"))
    violacoes = (avaliado.select(F.explode(F.concat(F.coalesce(F.col(col_erro), F.array()), F.coalesce(F.col(col_aviso), F.array()))).alias("r"))
                 .select(F.col("r.name").alias("regra"), F.col("r.user_metadata").getItem("versao").alias("versao"))
                 .groupBy("regra", "versao").count().collect())
    contagem = {{(r["regra"], r["versao"]): r["count"] for r in violacoes}}
    for c in checks:
        md = c.get("user_metadata") or {{}}
        avaliadas = df.where(c["filter"]).count() if c.get("filter") else total
        reprovadas = contagem.get((c["name"], md.get("versao")), 0)
        metricas.append((execucao, agora, base, c["name"], c.get("criticality", "error"), md.get("dimensao"), md.get("versao"),
                         avaliadas, reprovadas, reprovadas / avaliadas if avaliadas else None))
    print(f"{{base}}: {{total}} linhas, {{len(checks)}} checagens")

# COMMAND ----------

esquema = ("execucao_id string, executado_em timestamp, base string, regra string, criticidade string, dimensao string, "
           "versao string, linhas_avaliadas bigint, reprovadas bigint, taxa double")
spark.createDataFrame(metricas, esquema).write.mode("append").saveAsTable(f"{{DESTINO}}.dq_metricas_regras")  # noqa: F821
COMENTARIOS = {{
    "execucao_id": "Identificador da execução do DQX como código; agrupa as métricas da mesma rodada",
    "executado_em": "Quando a execução aplicou as checagens (UTC)",
    "base": "Apelido da base avaliada (origem_a a origem_d); o nome real não entra aqui (R10)",
    "regra": "Nome estável da regra (P09); nas regras de erro, é o mesmo motivo da dq.quarentena",
    "criticidade": "error barra a linha na silver; warn deixa entrar e marca",
    "dimensao": "Dimensão de qualidade da regra no catálogo (unicidade, completude, validade, consistencia, tempestividade)",
    "versao": "Versão da regra no catálogo (P41)",
    "linhas_avaliadas": "Linhas avaliadas nesta execução (as da vigência da versão)",
    "reprovadas": "Linhas que reprovaram a regra; zero aparece para mostrar que foi checada. Na unicidade, todas as linhas do grupo repetido",
    "taxa": "Reprovadas / avaliadas, entre 0 e 1 (o painel mostra 1 - taxa como o percentual que atende)",
}}
alvo = f"{{DESTINO}}.dq_metricas_regras"
spark.sql(f"COMMENT ON TABLE {{alvo}} IS 'Piloto C08: histórico do DQX como código (trilha A), uma linha por execução, base e regra. Base do painel de qualidade por regra (T4A.4) e do plano de ação.'")  # noqa: F821
for col, txt in COMENTARIOS.items():
    spark.sql(f"ALTER TABLE {{alvo}} ALTER COLUMN {{col}} COMMENT '{{txt}}'")  # noqa: F821
COLUNAS_QUARENTENA = {colunas_quarentena}
TAGS_QUARENTENA = {tags_quarentena}
for base in BASES:
    for col, txt in COLUNAS_QUARENTENA[base].items():   # T5.1: a tabela é recriada a cada execução e perde os comentários
        spark.sql(f"ALTER TABLE {{DESTINO}}.dqx_quarentena_{{base}} ALTER COLUMN {{col}} COMMENT '{{txt}}'")  # noqa: F821
    for col, tags in TAGS_QUARENTENA.get(base, {{}}).items():   # T5.2: e perde as tags de dado pessoal
        lista = ", ".join(f"'{{k}}' = '{{v}}'" for k, v in tags.items())
        spark.sql(f"ALTER TABLE {{DESTINO}}.dqx_quarentena_{{base}} ALTER COLUMN {{col}} SET TAGS ({{lista}})")  # noqa: F821
    if base in TAGS_QUARENTENA:
        spark.sql(f"ALTER TABLE {{DESTINO}}.dqx_quarentena_{{base}} SET TAGS ('contem_dado_pessoal' = 'sim')")  # noqa: F821
    spark.sql(f"COMMENT ON TABLE {{DESTINO}}.dqx_quarentena_{{base}} IS 'Piloto C08: linhas de {{base}} com ao menos um erro no DQX como código, com cada regra violada. Deve bater com dq.quarentena (barreira).'")  # noqa: F821
display(spark.table(alvo).where(F.col("execucao_id") == execucao).orderBy("base", "regra"))  # noqa: F821
'''


# ------------------------------------------------------------------------------------- catálogo de regras (T4.8, P41)

def dia_do_dado(apelido):
    """Expressão da data do dado de cada base (a coluna_data do catálogo; a de pagamento vem em dois formatos)."""
    return DATA_PAGAMENTO if apelido == "origem_d" else BASES[apelido]["data"]


def sql_falhas(S, vig):
    """Corpo da v_falhas_regras do piloto: uma base por regra, a barreira grava todas as regras que a linha reprovou."""
    c = "{catalogo_piloto}"
    dias = "\n  UNION ALL\n  ".join(
        f"SELECT '{a}' AS base, {dia_do_dado(a)} AS dia, count(*) AS avaliados FROM {{{a}}} GROUP BY 1, 2" for a in BASES)
    return f"""CREATE OR REPLACE VIEW {S}.v_falhas_regras (
  base COMMENT 'Base de origem (apelido) que a regra julga.',
  dia COMMENT 'Dia do dado (coluna_data do catálogo da base).',
  fonte COMMENT 'barreira (dq.quarentena, só erros) ou dqx (última execução do DQX como código, erros e avisos).',
  regra_id COMMENT 'Nome estável da regra.',
  versao COMMENT 'Versão vigente no dia do dado, pelo catálogo.',
  titulo COMMENT 'A regra em linguagem de negócio.',
  tipo COMMENT 'erro (barra a linha) ou aviso (a linha entra marcada).',
  dimensao COMMENT 'Dimensão de qualidade da regra: completude, validade, consistencia, unicidade ou tempestividade.',
  dono COMMENT 'Área dona da regra.',
  limite_taxa COMMENT 'Taxa de reprovação aceita pelo negócio; nulo = ainda não definida.',
  avaliados COMMENT 'Linhas do dia avaliadas pela fonte.',
  reprovados COMMENT 'Linhas do dia reprovadas pela regra; zero aparece, para mostrar que a regra foi checada (L84).',
  taxa COMMENT 'Reprovados dividido por avaliados, entre 0 e 1.',
  acima_do_limite COMMENT 'Verdadeiro quando a taxa passa do limite aceito (limite nulo conta como zero).'
)
COMMENT 'Piloto C08: falhas por base, dia do dado, fonte, regra e versão vigente (P41). Na barreira e no DQX, a linha conta em todas as regras que reprovou; na unicidade, o DQX conta todas as linhas do grupo repetido. Base da triagem e do plano de ação (T4.9).'
AS WITH dias AS (
  {dias}),
barreira AS (SELECT origem AS base, data_ref AS dia, r AS regra_id, count(*) AS reprovados
             FROM {c}.dq.quarentena LATERAL VIEW explode(regras) t AS r GROUP BY 1, 2, 3),
dqx AS (SELECT f.base, f.dia, f.regra AS regra_id, f.avaliadas, f.reprovadas
        FROM {c}.dq.dqx_falhas_dia f
        JOIN (SELECT base, max_by(execucao_id, executado_em) AS id FROM {c}.dq.dqx_falhas_dia GROUP BY 1) u
          ON f.base = u.base AND f.execucao_id = u.id),
dqx_dias AS (SELECT DISTINCT base, dia, avaliadas AS avaliados FROM dqx),
base AS (
  SELECT d.base, d.dia, 'barreira' AS fonte, c.regra_id, c.versao, c.titulo, c.tipo, c.dimensao, c.dono, c.limite_taxa,
         d.avaliados, coalesce(b.reprovados, 0) AS reprovados
  FROM dias d JOIN {S}.catalogo_regras c ON c.base = d.base AND c.tipo = 'erro' AND {vig}
  LEFT JOIN barreira b ON b.base = d.base AND b.dia = d.dia AND b.regra_id = c.regra_id
  UNION ALL
  SELECT d.base, d.dia, 'dqx', c.regra_id, c.versao, c.titulo, c.tipo, c.dimensao, c.dono, c.limite_taxa, d.avaliados,
         coalesce(x.reprovadas, 0)
  FROM dqx_dias d JOIN {S}.catalogo_regras c ON c.base = d.base AND {vig}
  LEFT JOIN dqx x ON x.base = d.base AND x.dia = d.dia AND x.regra_id = c.regra_id)
SELECT base, dia, fonte, regra_id, versao, titulo, tipo, dimensao, dono, limite_taxa, avaliados, reprovados,
       reprovados / avaliados AS taxa, reprovados / avaliados > coalesce(limite_taxa, 0) AS acima_do_limite
FROM base"""


DESTINO_REGRAS = {
    "schema": "{catalogo_piloto}.regras", "dominio": "do piloto C08 (4 bases, uma regra julga uma base)",
    "gerado": "dominios/piloto_credito/gerar_medalhao.py a partir de specs/piloto_credito/regras/*.yml",
    "exemplo": "cpf_nulo", "dia": "coluna_data do catálogo da base",
    "fontes": "barreira (dq.quarentena) ou dqx (DQX como código)", "multibase": True, "falhas": sql_falhas,
    "termos": (("barra o evento", "barra a linha"), ("o evento entra marcado", "a linha entra marcada"),
               ("Eventos da semana", "Linhas da semana")),
}


def sql_regras():
    """Objetos do catálogo de regras do piloto (T4.8), pelo gerador do framework (regras/catalogo/gerar_catalogo.py)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("gerar_catalogo", RAIZ / "regras" / "catalogo" / "gerar_catalogo.py")
    gc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gc)
    cats = {a: gc.carregar(REGRAS / f"{a}.yml") for a in BASES}
    for a, cat in cats.items():
        erros = gc.validar_catalogo(cat)
        if erros:
            sys.exit(f"{a}: catálogo inválido: {erros}")
    return [
        "CREATE SCHEMA IF NOT EXISTS {catalogo_piloto}.regras COMMENT 'Piloto C08: catálogo das regras de qualidade com versão e "
        "vigência, triagem das falhas e visões da retroalimentação (T4.8, P41)'",
        "CREATE TABLE IF NOT EXISTS {catalogo_piloto}.dq.dqx_falhas_dia (\n"
        "  execucao_id STRING COMMENT 'Execução do DQX como código; agrupa as linhas da mesma rodada',\n"
        "  executado_em TIMESTAMP COMMENT 'Quando a execução aplicou as checagens (UTC)',\n"
        "  base STRING COMMENT 'Apelido da base avaliada (origem_a a origem_d; R10)',\n"
        "  dia DATE COMMENT 'Dia do dado (coluna_data do catálogo da base): decide a versão vigente da regra (P41)',\n"
        "  regra STRING COMMENT 'Nome estável da regra (P09)',\n"
        "  avaliadas BIGINT COMMENT 'Linhas da base nesse dia',\n"
        "  reprovadas BIGINT COMMENT 'Linhas do dia que reprovaram a regra; zero aparece. Na unicidade, todas as linhas do grupo'\n"
        ") COMMENT 'Piloto C08: falhas do DQX como código por execução, base, dia do dado e regra. Gravada pela tarefa dqx do "
        "job; lida pela regras.v_falhas_regras (T4.8)'",
    ] + gc.ddl(gc.multibase(cats), DESTINO_REGRAS)


# T4.9 (DECISOES § Plano de ação, aprovado pelo dono em 06/12/2026): quem age em cada base e a triagem inicial
QUEM_AGE = {"origem_a": "cadastro", "origem_b": "originacao", "origem_c": "cobranca", "origem_d": "tesouraria"}
TRIAGEM_ATE = "2026-12-06"   # as falhas até esta data do dado são defeitos plantados pelo gerador da base fictícia


def sql_triagem():
    """Triagem inicial: uma linha `esperado` por regra com falha até TRIAGEM_ATE. Só insere (MERGE): rodar de novo não
    muda uma triagem já gravada, mesmo que o dado mude."""
    c = "{catalogo_piloto}.regras"
    dono = "CASE f.base " + " ".join(f"WHEN '{a}' THEN '{q}'" for a, q in QUEM_AGE.items()) + " END"
    decisao = ("Defeito plantado pelo gerador da base fictícia (gabarito em specs/piloto_credito/MAPEAMENTO.md): "
               "falha esperada no piloto")
    acao = "Nenhuma na origem fictícia; com dado real, vale a ação da regra em DECISOES § Plano de ação (T4.9)"
    return [f"""MERGE INTO {c}.triagem_regras t
USING (
  SELECT concat('T-2026-12-06-', f.regra_id) AS triagem_id, f.regra_id, min(f.dia) AS periodo_de,
         DATE'{TRIAGEM_ATE}' AS periodo_ate, {dono} AS dono
    FROM {c}.v_falhas_regras f
   WHERE f.reprovados > 0 AND f.dia <= DATE'{TRIAGEM_ATE}'
   GROUP BY f.base, f.regra_id) s
ON t.triagem_id = s.triagem_id
WHEN NOT MATCHED THEN INSERT (triagem_id, regra_id, versao, periodo_de, periodo_ate, classificacao, decisao, acao, dono, registrado_em)
VALUES (s.triagem_id, s.regra_id, NULL, s.periodo_de, s.periodo_ate, 'esperado', '{comentario(decisao)}', '{comentario(acao)}',
        s.dono, current_timestamp())"""]


def arquivos_sql():
    regras = carregar_regras()
    return {"00_schemas.sql": sql_schemas(), "10_silver.sql": sql_silver(regras),
            "20_gold_dimensoes.sql": sql_gold_dimensoes(), "30_gold_fatos.sql": sql_gold_fatos(),
            "40_chaves.sql": sql_chaves()}


CABECALHO = ("-- GERADO por dominios/piloto_credito/gerar_medalhao.py: não edite, mude o gerador e rode `gerar`.\n"
             "-- {catalogo_piloto} e {origem_a} a {origem_d} são apelidos (R10): o nome real entra só na execução.\n\n")


def texto_sql(cmds):
    return CABECALHO + SEP.join(cmds) + ";\n"


def comandos(texto):
    corpo = texto.split("\n\n", 1)[1] if texto.startswith("-- GERADO") else texto
    return [c.strip().rstrip(";") for c in corpo.split(SEP) if c.strip()]


# --------------------------------------------------------------------------------------------------------- job (bundle)

NOTEBOOK = '''# Databricks notebook source
# GERADO por dominios/piloto_credito/gerar_medalhao.py: não edite.
# Roda um arquivo de src/sql/ com os nomes reais vindos dos parâmetros do job (no Git só há apelidos, R10).
import pathlib, re

PARAMETROS = {parametros}
dbutils.widgets.text("arquivo", "")  # noqa: F821
for p in PARAMETROS:
    dbutils.widgets.text(p, "")  # noqa: F821
valores = {{p: dbutils.widgets.get(p).strip() for p in PARAMETROS}}  # noqa: F821
faltam = [p for p, v in valores.items() if not re.fullmatch(r"[A-Za-z0-9_]+(\\.[A-Za-z0-9_]+)*", v)]
if faltam:
    raise ValueError(f"parâmetros vazios ou inválidos: {{faltam}} (o deploy passa os nomes com --var)")
arquivo = pathlib.Path(dbutils.widgets.get("arquivo"))  # noqa: F821
texto = arquivo.read_text(encoding="utf-8")
corpo = texto.split("\\n\\n", 1)[1]
for i, cmd in enumerate(c.strip().rstrip(";") for c in corpo.split({sep!r}) if c.strip()):
    for p, v in valores.items():
        cmd = cmd.replace("{{" + p + "}}", v)
    print(f"[{{i + 1}}] {{cmd.splitlines()[0][:100]}}")
    spark.sql(cmd)  # noqa: F821
'''

JOB = """# GERADO por dominios/piloto_credito/gerar_medalhao.py: não edite.
# Medalhão do piloto C08: silver (barreira + quarentena) -> dimensões -> fatos. Agenda às 07:00 (D-014), que nasce
# pausada (R7): o target dev deste workspace a liga (T7.4, L106).
resources:
  jobs:
    piloto_credito_medalhao:
      name: piloto_credito_medalhao%(politica)s
      description: >-
        Piloto C08 (base fictícia de crédito): a barreira aplica as regras de erro do catálogo e grava a quarentena; a
        silver deduplica; a gold monta a estrela do desenho 3 (posição e pagamento, com cliente SCD2, contrato e data).
        Reprocessa tudo a cada execução (INSERT OVERWRITE; o SCD2 do cliente por MERGE).
      tags:
        project: %(project)s
        team: %(team)s
        environment: ${bundle.target}
        cost_center: %(cost_center)s
        dominio: piloto_credito
      performance_target: STANDARD
      max_concurrent_runs: 1
      timeout_seconds: 3600
      schedule:
        quartz_cron_expression: "0 0 7 * * ?"     # todo dia às 07:00; meta às 07:30 (D-014)
        timezone_id: America/Sao_Paulo
        pause_status: ${var.carga_schedule_status}
      parameters:
%(parametros)s
      tasks:
%(tarefas)s
"""


def yaml_job():
    parametros = "\n".join(f"        - name: {p}\n          default: ${{var.{p}}}" for p in PARAMETROS)
    tarefas, anterior = [], None
    for nome in arquivos_sql():
        chave = nome[3:-4]
        t = (f"        - task_key: {chave}\n"
             + (f"          depends_on:\n            - task_key: {anterior}\n" if anterior else "")
             + "          notebook_task:\n            notebook_path: ../src/rodar_sql.py\n"
             f"            base_parameters:\n              arquivo: ${{workspace.file_path}}/src/sql/{nome}\n")
        tarefas.append(t)
        anterior = chave
    tarefas.append(f"        - task_key: dqx\n          depends_on:\n            - task_key: {anterior}\n"
                   "          notebook_task:\n            notebook_path: ../src/dqx/aplicar_dqx.py\n"
                   "            base_parameters:\n              pasta_checks: ${workspace.file_path}/src/dqx\n")
    tags = TAGS_JOB or {"project": "a_decidir_g10", "team": "a_decidir_g10", "cost_center": "a_decidir_g10"}
    return JOB % dict(tags, parametros=parametros, tarefas="".join(tarefas).rstrip("\n"), politica=politica_uso())


def politica_uso():
    """Linha do budget_policy_id da política do perfil piloto-credito (C02), lida de governanca/tags_obrigatorias.yml;
    vazia enquanto a política não tem ID."""
    cfg = yaml.safe_load((RAIZ / "governanca" / "tags_obrigatorias.yml").read_text(encoding="utf-8"))
    pid = cfg["computacao"]["perfis"]["piloto-credito"].get("politica_id")
    return f"\n      budget_policy_id: {pid}   # política de uso piloto-credito (C02; ID em governanca/tags_obrigatorias.yml)" if pid else ""


# ------------------------------------------------------------------------------------------------------------ comandos

def cmd_gerar():
    SAIDA_SQL.mkdir(parents=True, exist_ok=True)
    for nome, cmds in arquivos_sql().items():
        (SAIDA_SQL / nome).write_text(texto_sql(cmds), encoding="utf-8")
    REGRAS_SQL.parent.mkdir(parents=True, exist_ok=True)
    REGRAS_SQL.write_text(texto_sql(sql_regras()), encoding="utf-8")
    TRIAGEM_SQL.write_text(texto_sql(sql_triagem()), encoding="utf-8")
    (AQUI / "src" / "rodar_sql.py").write_text(NOTEBOOK.format(parametros=PARAMETROS, sep=SEP), encoding="utf-8")
    dqx = AQUI / "src" / "dqx"
    dqx.mkdir(exist_ok=True)
    regras = carregar_regras()
    for apelido in BASES:
        (dqx / f"checks_{apelido}.yml").write_text(texto_checks(apelido, checks_dqx(apelido, regras[apelido])), encoding="utf-8")
    (dqx / "aplicar_dqx.py").write_text(NOTEBOOK_DQX.format(versao=DQX_VERSAO, parametros=PARAMETROS, bases=list(BASES),
                                                                 dias={a: dia_do_dado(a) for a in BASES},
                                                                 colunas_quarentena={a: {c: comentario(x) for c, x in d.items()} for a, d in descricoes_quarentena_dqx().items()},
                                                                 tags_quarentena=tags_quarentena_dqx()),
                                        encoding="utf-8")
    job = AQUI / "resources" / "piloto_credito.job.yml"
    if TAGS_JOB:
        job.parent.mkdir(exist_ok=True)
        job.write_text(yaml_job(), encoding="utf-8")
        print(f"gerados: {len(arquivos_sql())} arquivos SQL, o notebook e o job")
    else:
        if job.exists():
            job.unlink()
        print(f"gerados: {len(arquivos_sql())} arquivos SQL e o notebook; o job espera as tags do G10 (TAGS_JOB)")


def substituir(cmd, nomes):
    for p in PARAMETROS:
        cmd = cmd.replace("{" + p + "}", nomes[p])
    resto = re.findall(r"\{[a-z_]+\}", cmd)
    if resto:
        sys.exit(f"apelido sem nome real: {sorted(set(resto))}")
    return cmd


def nomes_reais():
    """{parâmetro: nome real} do mapa local (specs/.local/origens.yml)."""
    import apelidos
    mapa = apelidos.carregar_mapa()
    faltam = [p for p in PARAMETROS if not mapa.get(p)]
    if faltam:
        sys.exit(f"o mapa local não tem {faltam}: rode a T0.0 (SPEC § 11)")
    return {p: mapa[p][0] for p in PARAMETROS}


def cmd_aplicar(arquivos):
    import sql_util
    nomes = nomes_reais()
    alvo = sorted(SAIDA_SQL.glob("*.sql"))
    if arquivos == ["regras"]:      # catálogo de regras (T4.8): fora do job, aplicado à parte, como no pos_venda
        alvo = [REGRAS_SQL]
    elif arquivos == ["triagem"]:   # triagem inicial (T4.9): só insere
        alvo = [TRIAGEM_SQL]
    elif arquivos == ["ontologia"]:  # ontologia (T5.3): views das entidades, relações e glossário
        alvo = [ONTOLOGIA_SQL]
    elif arquivos:
        alvo = [a for a in alvo if any(a.name.startswith(x) for x in arquivos)]
    falhas = 0
    for arq in alvo:
        print(f"== {arq.name}")
        cmds = [substituir(c, nomes) for c in comandos(arq.read_text(encoding="utf-8"))]
        f = sql_util.executar_lista(cmds, rotulo=lambda s: anonimo(s.splitlines()[0][:90]))
        falhas += f
        if f:
            break
    sys.exit(1 if falhas else 0)


def anonimo(texto):
    import apelidos
    return apelidos.anonimizar(texto, apelidos.carregar_mapa())


def conferencias():
    """(nome, SQL, como ler o resultado) das verificações da E3 (critérios do SPEC § 6)."""
    c, s, g, q = "{catalogo_piloto}", "{catalogo_piloto}.silver", "{catalogo_piloto}.gold", "{catalogo_piloto}.dq.quarentena"
    out = []
    for apelido, b in BASES.items():
        erros, unicas = barreira(carregar_regras()[apelido])
        filtro = " AND ".join(f"coalesce({e}, false)" for _, e in erros) or "true"
        chave = ", ".join(unicas[0]) if unicas else ", ".join(b["chave"])
        out.append((f"balanço {apelido}", f"""
SELECT (SELECT count(*) FROM {{{apelido}}}) AS origem,
       (SELECT count(*) FROM {q} WHERE origem = '{apelido}') AS quarentena,
       (SELECT count(*) FROM {s}.{b['tabela']}) AS silver,
       (SELECT count(*) - count(DISTINCT {chave}) FROM {{{apelido}}} WHERE {filtro}) AS duplicatas_esperadas,
       (SELECT count(*) FROM {{{apelido}}} WHERE {filtro}) - (SELECT count(*) FROM {s}.{b['tabela']}) AS duplicatas_descartadas,
       (SELECT count(*) FROM {s}.{b['tabela']}) + (SELECT count(*) FROM {q} WHERE origem = '{apelido}')
         + (SELECT count(*) FROM {{{apelido}}} WHERE {filtro}) - (SELECT count(*) FROM {s}.{b['tabela']}) AS soma""",
                    "origem = silver + quarentena + duplicatas descartadas, e as descartadas = as esperadas"))
    out.append(("quarentena por regra", f"SELECT origem, r AS regra, count(*) AS linhas FROM {q} LATERAL VIEW explode(regras) t AS r GROUP BY 1, 2 ORDER BY 1, 2",
                "cada regra de erro reprova o que a prova da T2.3 achou"))
    out.append(("fato posição = silver na foto do dia", f"""
SELECT f.data_base, f.linhas AS fato, s.linhas AS silver, f.saldo AS saldo_fato, s.saldo AS saldo_silver
  FROM (SELECT data_base, count(*) AS linhas, sum(valor_saldo_devedor) AS saldo FROM {g}.fact_posicao_parcela GROUP BY 1) f
  FULL JOIN (SELECT data_base, count(*) AS linhas, sum(valor_saldo_devedor) AS saldo FROM {s}.posicao GROUP BY 1) s USING (data_base)
 WHERE f.linhas IS DISTINCT FROM s.linhas OR f.saldo IS DISTINCT FROM s.saldo""",
                "nenhuma linha: cada foto da gold bate com a silver em linhas e saldo"))
    out.append(("fato pagamento = silver", f"""
SELECT (SELECT count(*) FROM {g}.fact_pagamento) AS fato, (SELECT count(*) FROM {s}.pagamento) AS silver,
       (SELECT sum(valor_pago) FROM {g}.fact_pagamento) AS valor_fato, (SELECT sum(valor_pago) FROM {s}.pagamento) AS valor_silver""",
                "fato = silver em linhas e valor"))
    for tabela, chave in [("dim_cliente", "cliente_sk"), ("dim_contrato", "contrato_sk"), ("dim_data", "data_sk"),
                          ("fact_posicao_parcela", "data_base, contrato_sk, contrato_id"), ("fact_pagamento", "pagamento_id")]:
        out.append((f"chave única {tabela}", f"SELECT count(*) AS linhas, count(DISTINCT {chave}) AS distintas, "
                    f"count_if({chave.split(',')[0]} IS NULL) AS nulas FROM {g}.{tabela}", "linhas = distintas e nulas = 0 (L100)"))
    out.append(("chaves declaradas na gold", f"""
SELECT tc.table_name AS tabela, tc.constraint_type AS tipo, count(*) AS chaves
  FROM {c}.information_schema.table_constraints tc
 WHERE tc.table_schema = 'gold' AND tc.constraint_type IN ('PRIMARY KEY', 'FOREIGN KEY')
 GROUP BY 1, 2 ORDER BY 1, 2""", f"{len(PKS)} PK com RELY (uma por tabela) e {len(FKS)} FK sem RELY"))
    out.append(("uma versão atual por cliente", f"SELECT count(*) AS clientes_com_mais_de_uma FROM (SELECT cliente_id FROM {g}.dim_cliente WHERE atual GROUP BY 1 HAVING count(*) > 1)",
                "0"))
    out.append(("membro não identificado nos fatos", f"""
SELECT 'posicao' AS fato, count_if(contrato_sk = -1) AS contrato_nao_identificado, count_if(cliente_sk = -1) AS cliente_nao_identificado, count(*) AS linhas FROM {g}.fact_posicao_parcela
UNION ALL
SELECT 'pagamento', count_if(contrato_sk = -1), count_if(cliente_sk = -1), count(*) FROM {g}.fact_pagamento""",
                "os -1 explicam os avisos de relação (contrato_inexistente, contrato_sem_cliente) e os cadastros barrados"))
    out.append(("datas dos fatos na dim_data", f"""
SELECT count_if(d.data_sk IS NULL) AS sem_data FROM (SELECT data_sk FROM {g}.fact_posicao_parcela UNION ALL SELECT vencimento_sk FROM {g}.fact_posicao_parcela
  UNION ALL SELECT data_sk FROM {g}.fact_pagamento) f LEFT JOIN {g}.dim_data d USING (data_sk)""", "0"))
    # E4A (trilha A): o DQX na última execução
    m = "{catalogo_piloto}.dq.dq_metricas_regras"
    ultima = f"(SELECT max_by(execucao_id, executado_em) FROM {m})"
    n_regras = sum(len(v) for v in carregar_regras().values())
    n_versoes = sum(1 for a in BASES for r in yaml.safe_load((REGRAS / f"{a}.yml").read_text(encoding="utf-8"))["regras"]
                    for v in r["versoes"] if v["status"] == "aprovada")
    out.append(("E4A · toda regra nas métricas da última execução", f"""
SELECT base, count(*) AS regras, count_if(reprovadas = 0) AS com_zero, sum(reprovadas) AS reprovadas
  FROM {m} WHERE execucao_id = {ultima} GROUP BY 1 ORDER BY 1""", f"{n_versoes} versões de {n_regras} regras no total, inclusive as com zero"))
    uniao = "\nUNION ALL\n".join(f"SELECT '{a}' AS base, count(*) AS dqx FROM {c}.dq.dqx_quarentena_{a}" for a in BASES)
    out.append(("E4A · erros do DQX = quarentena da barreira", f"""
SELECT d.base, d.dqx, b.barreira, d.dqx = b.barreira AS igual
  FROM ({uniao}) d
  JOIN (SELECT origem AS base, count(*) AS barreira FROM {q} GROUP BY 1) b USING (base) ORDER BY 1""",
                "igual = true nas 4 bases"))
    out.append(("E4A · reprovadas por regra de erro = barreira", f"""
SELECT x.base, x.regra, x.reprovadas AS dqx, coalesce(b.linhas, 0) AS barreira, x.reprovadas = coalesce(b.linhas, 0) AS igual
  FROM (SELECT base, regra, reprovadas FROM {m} WHERE execucao_id = {ultima} AND criticidade = 'error') x
  LEFT JOIN (SELECT origem AS base, r AS regra, count(*) AS linhas FROM {q} LATERAL VIEW explode(regras) t AS r GROUP BY 1, 2) b
    USING (base, regra) ORDER BY 1, 2""", "igual = true em toda regra de erro"))
    out.append(("E4A · percentual que atende cada regra (base do painel, T4A.4)", f"""
SELECT base, regra, criticidade, dimensao, linhas_avaliadas, reprovadas,
       round(100 * (1 - taxa), 2) AS pct_atende, round(100 * taxa, 2) AS pct_nao_atende
  FROM {m} WHERE execucao_id = {ultima} ORDER BY base, regra""", "uma linha por regra; na unicidade, conta todas as linhas do grupo repetido"))
    # T4.8: catálogo de regras no workspace (P41), criado por `aplicar regras`
    r = f"{c}.regras"
    dias = "\n  UNION ALL\n  ".join(f"SELECT DISTINCT '{a}' AS base, {dia_do_dado(a)} AS dia FROM {{{a}}}" for a in BASES)
    out.append(("T4.8 · catálogo no Unity Catalog = YAML", f"""
SELECT base, count(*) AS versoes, count_if(status = 'aprovada') AS aprovadas, count_if(tipo = 'erro') AS erros
  FROM {r}.catalogo_regras GROUP BY 1 ORDER BY 1""", f"{n_versoes} versões aprovadas ({n_regras} regras) nas 4 bases, como nos YAML de specs/piloto_credito/regras/"))
    out.append(("T4.8 · uma versão aprovada por regra em cada dia da base", f"""
WITH dias AS (
  {dias}),
rg AS (SELECT DISTINCT base, regra_id FROM {r}.catalogo_regras WHERE status = 'aprovada')
SELECT count(*) AS dia_regra_fora FROM (
  SELECT d.base, d.dia, rg.regra_id FROM dias d JOIN rg ON rg.base = d.base
  LEFT JOIN {r}.catalogo_regras v ON v.base = rg.base AND v.regra_id = rg.regra_id AND v.status = 'aprovada'
   AND d.dia >= coalesce(v.vigente_de, DATE'0001-01-01') AND d.dia < coalesce(v.vigente_ate, DATE'9999-12-31')
  GROUP BY ALL HAVING count(v.versao) <> 1)""", "dia_regra_fora = 0"))
    out.append(("T4.8 · todo motivo da quarentena é regra de erro da mesma base", f"""
SELECT count(*) AS motivos_fora FROM (SELECT DISTINCT origem, r AS regra FROM {q} LATERAL VIEW explode(regras) t AS r) x
 WHERE NOT EXISTS (SELECT 1 FROM {r}.catalogo_regras c WHERE c.base = x.origem AND c.regra_id = x.regra AND c.tipo = 'erro')""",
                "motivos_fora = 0"))
    out.append(("T4.8 · falhas da barreira na visão = quarentena (linha × regra), linhas avaliadas = origem", f"""
SELECT v.base, v.reprovados AS visao, coalesce(b.pares, 0) AS quarentena, v.avaliados AS linhas_visao,
       v.reprovados = coalesce(b.pares, 0) AS igual
  FROM (SELECT base, sum(reprovados) AS reprovados, max(avaliados_base) AS avaliados
          FROM (SELECT base, reprovados, sum(avaliados) OVER (PARTITION BY base, regra_id) AS avaliados_base
                  FROM {r}.v_falhas_regras WHERE fonte = 'barreira') GROUP BY 1) v
  LEFT JOIN (SELECT origem AS base, count(*) AS pares FROM {q} LATERAL VIEW explode(regras) t AS r GROUP BY 1) b USING (base)
 ORDER BY 1""", "igual = true nas 4 bases; linhas_visao = linhas da origem (balanço)"))
    out.append(("T4.8 · fonte dqx na visão = métricas da última execução", f"""
SELECT x.base, x.regra, x.reprovadas AS metricas, coalesce(v.reprovados, -1) AS visao, x.reprovadas = v.reprovados AS igual
  FROM (SELECT base, regra, sum(reprovadas) AS reprovadas FROM {m} WHERE execucao_id = {ultima} GROUP BY 1, 2) x
  LEFT JOIN (SELECT base, regra_id AS regra, sum(reprovados) AS reprovados FROM {r}.v_falhas_regras WHERE fonte = 'dqx'
              GROUP BY 1, 2) v USING (base, regra)
 ORDER BY 1, 2""", "igual = true em toda regra, somando as versões (antes da tarefa dqx nova, visao = -1)"))
    out.append(("T4.9 · triagem inicial e pauta do rito", f"""
SELECT (SELECT count(*) FROM {r}.triagem_regras WHERE triagem_id LIKE 'T-2026-12-06-%') AS triagens_iniciais,
       (SELECT count(*) FROM {r}.v_triagem_pendente) AS pauta,
       (SELECT concat_ws(', ', collect_set(regra_id)) FROM {r}.v_triagem_pendente) AS regras_na_pauta""",
                "uma triagem por regra com falha até 06/12/2026; na pauta, só o que falha depois disso acima do limite"))
    out.append(("T4.8 · versao_vigente e visões respondem", f"""
SELECT {r}.versao_vigente('cpf_nulo', current_date()) AS cpf_nulo_hoje,
       {r}.versao_vigente('cpf_nulo', DATE'2026-01-01') AS cpf_nulo_em_2026_01_01,
       {r}.versao_vigente('regra_que_nao_existe', current_date()) AS inexistente,
       (SELECT count(*) FROM {r}.v_triagem_pendente) AS semanas_a_triar,
       (SELECT count(*) FROM {r}.v_retroalimentacao) AS regras_na_retroalimentacao,
       (SELECT count(*) FROM {r}.v_mudancas_regras) AS mudancas, (SELECT count(*) FROM {r}.triagem_regras) AS triagens""",
                "cpf_nulo_hoje = 2 (limite de 1%, T4.9), em 01/01/2026 = 1; inexistente nulo; retroalimentação com as 15 regras"))
    return out


def cmd_conferir():
    import sql_util
    nomes = nomes_reais()
    linhas = ["# Conferência da E3 · piloto_credito", "",
              "> GERADO por `dominios/piloto_credito/gerar_medalhao.py conferir`, com apelidos (R10). Critérios do SPEC § 6 (E3).", ""]
    falhas = 0
    for nome, sql, leitura in conferencias():
        estado, erro, res = sql_util.executar(substituir(sql.strip(), nomes))
        linhas += [f"## {nome}", "", f"Esperado: {leitura}.", ""]
        if estado != "SUCCEEDED":
            falhas += 1
            linhas += [f"**Falhou:** {anonimo(erro[:300])}", ""]
            continue
        if res:
            cols = list(res[0])
            linhas += ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
            linhas += ["| " + " | ".join(str(r[c]) for c in cols) + " |" for r in res[:60]]
        else:
            linhas.append("Nenhuma linha.")
        linhas.append("")
        print(f"{nome}: {json.dumps(res[:6], ensure_ascii=False)}")
    CONFERENCIA.write_text(anonimo("\n".join(linhas)), encoding="utf-8")
    print(f"gravado {CONFERENCIA.relative_to(RAIZ)}; {falhas} consulta(s) com erro")
    sys.exit(1 if falhas else 0)


def cmd_qualidade():
    """Prova de execução da qualidade para o E9 (v1.6.1): as métricas da última execução do DQX como código, por base e
    regra, em specs/piloto_credito/qualidade_conferencia.json (o mesmo formato do piloto de sinistros), com apelidos."""
    import sql_util
    nomes = nomes_reais()
    m = substituir("{catalogo_piloto}.dq.dq_metricas_regras", nomes)
    estado, erro, linhas = sql_util.executar(
        f"SELECT base, regra, criticidade, versao, linhas_avaliadas, reprovadas, executado_em FROM {m} "
        f"WHERE execucao_id = (SELECT max_by(execucao_id, executado_em) FROM {m}) ORDER BY base, regra")
    if estado != "SUCCEEDED":
        sys.exit(f"{estado}: {anonimo(erro[:300])}")
    if not linhas:
        sys.exit("nenhuma execução do DQX como código nas métricas")
    out = {"fonte": "{catalogo_piloto}.dq.dq_metricas_regras, última execução", "executado_em": str(linhas[0]["executado_em"]),
           "regras": [{"base": r["base"], "regra": r["regra"], "criticidade": r["criticidade"], "versao": r["versao"],
                       "avaliadas": int(r["linhas_avaliadas"]), "reprovadas": int(r["reprovadas"])} for r in linhas]}
    alvo = RAIZ / "specs" / "piloto_credito" / "qualidade_conferencia.json"
    alvo.write_text(anonimo(json.dumps(out, ensure_ascii=False, indent=2)) + "\n", encoding="utf-8")
    print(f"gravado {alvo.relative_to(RAIZ)}: {len(linhas)} regras na execução de {out['executado_em'][:10]}")


def cmd_vars():
    nomes = nomes_reais()
    print(" ".join(f'--var="{p}={nomes[p]}"' for p in PARAMETROS))


def cmd_testar():
    regras = carregar_regras()
    arqs = arquivos_sql()
    texto = "\n".join(texto_sql(c) for c in arqs.values())
    casos = []
    erros_cat = {r["regra_id"] for a in regras for r in regras[a] if r["tipo"] == "erro"}
    silver = "\n".join(arqs["10_silver.sql"])
    casos.append(("toda regra de erro está na barreira", all(f"'{r}'" in silver for r in erros_cat), sorted(erros_cat)))
    unicas = [(a, barreira(regras[a])[1]) for a in BASES]
    casos.append(("todo aviso de unicidade vira a deduplicação",
                  all(f"PARTITION BY {', '.join(u[0])}" in silver for a, u in unicas if u), [u for _, u in unicas]))
    usados = set(re.findall(r"\{([a-z_]+)\}", texto))
    casos.append(("só os apelidos conhecidos no SQL", usados <= set(PARAMETROS), sorted(usados)))
    import apelidos
    reais = [r for v in apelidos.carregar_mapa().values() for r in v]
    casos.append(("nenhum nome real no SQL gerado", not any(r.lower() in texto.lower() for r in reais), f"{len(reais)} nomes no mapa"))
    casos.append(("comandos se separam e voltam iguais",
                  all(comandos(texto_sql(c)) == [x.strip() for x in c] for c in arqs.values()), sum(map(len, arqs.values()))))
    casos.append(("nenhum comando tem o separador dentro", all(SEP not in x for c in arqs.values() for x in c), ""))
    casos.append(("expressão do DQX traduzida", expressao_ok({"function": "is_not_null", "arguments": {"column": "x"}}) == "x IS NOT NULL", ""))
    try:
        expressao_ok({"function": "is_unique", "arguments": {"columns": ["x"]}})
        casos.append(("is_unique não entra na barreira", False, ""))
    except ValueError:
        casos.append(("is_unique não entra na barreira", True, ""))
    casos.append(("o membro -1 existe nas duas dimensões", texto.count(f"'{NAO_IDENTIFICADO}'") >= 2, ""))
    job = yaml.safe_load(yaml_job())["resources"]["jobs"]["piloto_credito_medalhao"]
    sqls = [t for t in job["tasks"] if "arquivo" in t["notebook_task"]["base_parameters"]]
    casos.append(("o job tem uma tarefa por arquivo, em ordem",
                  [t["notebook_task"]["base_parameters"]["arquivo"].rsplit("/", 1)[1] for t in sqls] == list(arqs), list(arqs)))
    casos.append(("o DQX é a última tarefa (T4A.5)", job["tasks"][-1]["task_key"] == "dqx"
                  and job["tasks"][-1]["depends_on"][0]["task_key"] == sqls[-1]["task_key"], ""))
    todos = {a: checks_dqx(a, regras[a]) for a in BASES}
    n_cat = sum(len(regras[a]) for a in BASES)
    n_ver = sum(1 for a in BASES for r in yaml.safe_load((REGRAS / f"{a}.yml").read_text(encoding="utf-8"))["regras"]
                for v in r["versoes"] if v["status"] == "aprovada")
    casos.append(("toda versão aprovada do catálogo vira um check do DQX", sum(map(len, todos.values())) == n_ver,
                  f"{n_cat} regras, {n_ver} versões"))
    tipo = {r["regra_id"]: r["tipo"] for a in BASES for r in regras[a]}
    casos.append(("criticidade igual à do catálogo",
                  all((c["criticality"] == "error") == (tipo[c["name"]] == "erro") for a in BASES for c in todos[a]), ""))
    casos.append(("versões com vigência viram filtro pela data do dado (P41)",
                  all(("filter" in c) == (sum(1 for x in todos[a] if x["name"] == c["name"]) > 1) for a in BASES for c in todos[a]), ""))
    fks = [c for a in BASES for c in todos[a] if c["check"]["function"] == "foreign_key"]
    casos.append(("as 2 regras de relação viram foreign_key com apelido", len({c["name"] for c in fks}) == 2
                  and all(re.fullmatch(r"\{origem_[a-d]\}", c["check"]["arguments"]["ref_table"]) for c in fks),
                  sorted({c["name"] for c in fks})))
    casos.append(("expressão do DQX trata nulo como a barreira",
                  all(c["check"]["arguments"]["expression"].startswith("coalesce((") for a in BASES for c in todos[a]
                      if c["check"]["function"] == "sql_expression"), ""))
    try:
        check_dqx({"function": "sql_expression", "arguments": {"expression": "x IN (SELECT y FROM t WHERE z)"}})
        casos.append(("subconsulta desconhecida é recusada", False, ""))
    except ValueError:
        casos.append(("subconsulta desconhecida é recusada", True, ""))
    gerados_dqx = [(AQUI / "src" / "dqx" / f"checks_{a}.yml", texto_checks(a, todos[a])) for a in BASES]
    casos.append(("checks do DQX em dia com o gerador",
                  all(p.exists() and p.read_text(encoding="utf-8") == t for p, t in gerados_dqx), "rode `gerar`"))
    casos.append(("agenda das 07:00 pela variável, que nasce pausada no bundle (R7, D-014)",
                  job.get("schedule", {}).get("quartz_cron_expression") == "0 0 7 * * ?"
                  and job["schedule"].get("pause_status") == "${var.carga_schedule_status}" and "trigger" not in job, ""))
    regras_sql = sql_regras()
    casos.append(("catálogo de regras: uma linha por regra e base, schema do piloto (T4.8)",
                  [c.count("('origem_") for c in regras_sql if c.startswith("INSERT INTO {catalogo_piloto}.regras.catalogo_regras")]
                  == [n_ver], n_ver))
    casos.append(("catálogo de regras em dia com o gerador",
                  REGRAS_SQL.exists() and REGRAS_SQL.read_text(encoding="utf-8") == texto_sql(regras_sql), "rode `gerar`"))
    casos.append(("triagem inicial em dia com o gerador e só insere (T4.9)",
                  TRIAGEM_SQL.exists() and TRIAGEM_SQL.read_text(encoding="utf-8") == texto_sql(sql_triagem())
                  and "WHEN MATCHED" not in sql_triagem()[0], "rode `gerar`"))
    dq = descricoes_quarentena_dqx()
    casos.append(("toda coluna da quarentena do DQX tem descrição (T5.1)",
                  all(len(dq[a]) == len(BASES[a]["colunas"]) + 2 and all(dq[a].values()) for a in BASES), sum(map(len, dq.values()))))
    tq = tags_quarentena_dqx()
    casos.append(("dado pessoal da quarentena do DQX volta com tag a cada execução (T5.2)",
                  set(tq) == {"origem_a"} and set(tq["origem_a"]) == {"cpf", "nome", "data_nascimento", "renda_mensal"},
                  {a: sorted(c) for a, c in tq.items()}))
    casos.append(("nenhum nome do pos_venda no catálogo do piloto", "pos_venda" not in "\n".join(regras_sql), ""))
    gerados = [(SAIDA_SQL / n, texto_sql(c)) for n, c in arqs.items()]
    casos.append(("arquivos gerados em dia com o gerador",
                  all(p.exists() and p.read_text(encoding="utf-8") == t for p, t in gerados), "rode `gerar`"))
    falhas = 0
    for nome, ok, info in casos:
        falhas += not ok
        print(f"{'ok ' if ok else 'ERRO'} {nome}" + (f" ({info})" if info != "" else ""))
    print(f"{len(casos) - falhas}/{len(casos)} casos")
    return 1 if falhas else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["gerar"]:
        cmd_gerar()
    elif a[:1] == ["testar"]:
        sys.exit(cmd_testar())
    elif a[:1] == ["aplicar"]:
        cmd_aplicar(a[1:])
    elif a[:1] == ["conferir"]:
        cmd_conferir()
    elif a[:1] == ["qualidade"]:
        cmd_qualidade()
    elif a[:1] == ["vars"]:
        cmd_vars()
    else:
        sys.exit(__doc__)
