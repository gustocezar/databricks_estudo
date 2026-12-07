"""Piloto de sinistros: só os módulos regras + qualidade (P50), sobre a base bruta, sem medalhão.

Segunda base da prova da P50 (`specs/piloto_sinistros/PLANO.md`): o dono escolheu só regras e qualidade (G11), então
não há silver, gold nem barreira. As regras aprovadas no G4 (`specs/piloto_sinistros/regras/*.yml`) viram:
- o catálogo de regras com versão e vigência (T4.8), em `{catalogo_piloto}.sinistros_regras`, pelo gerador do framework
  (`regras/catalogo/gerar_catalogo.py`), com a `v_falhas_regras` só da fonte DQX (não há barreira);
- as checagens do DQX (trilha A, T4A.2), com o `filter` da vigência na coluna de data de cada base (P41), e um job que
  só roda o DQX (T4A.3 e T4A.5: sem medalhão, o DQX é o próprio job), gravando em `{catalogo_piloto}.sinistros_dq`;
- a triagem inicial (T4.9).

    python3 dominios/piloto_sinistros/gerar_qualidade.py gerar             # sem rede
    python3 dominios/piloto_sinistros/gerar_qualidade.py testar            # sem rede
    python3 dominios/piloto_sinistros/gerar_qualidade.py vars              # --var do deploy, do mapa local (R10)
    python3 dominios/piloto_sinistros/gerar_qualidade.py aplicar regras    # cota, com o sim do dono (G5)
    python3 dominios/piloto_sinistros/gerar_qualidade.py aplicar triagem   # depois da 1ª execução do DQX
    python3 dominios/piloto_sinistros/gerar_qualidade.py conferir [--gravar]  # cota: métricas da última execução

Os nomes reais (catálogo e bases) só entram na execução, pelo mapa local `specs/.local/origens.yml` (R10).
"""
import importlib.util
import pathlib
import sys

import yaml

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
sys.path.insert(0, str(RAIZ / "governanca"))
sys.path.insert(0, str(RAIZ / "dominios" / "piloto_credito"))
import gerar_medalhao as gm  # noqa: E402  (reaproveita a tradução do check, os separadores e o executor de SQL)

REGRAS = RAIZ / "specs" / "piloto_sinistros" / "regras"
REGRAS_SQL = AQUI / "src" / "regras" / "catalogo_regras.sql"
TRIAGEM_SQL = AQUI / "src" / "regras" / "triagem_inicial.sql"
PARAMETROS = ["catalogo_piloto", "origem_e", "origem_f"]
BASES = {"origem_e": "data_aviso", "origem_f": "data_pagamento"}
S_REGRAS, S_DQ = "{catalogo_piloto}.sinistros_regras", "{catalogo_piloto}.sinistros_dq"
TAGS_JOB = {"project": "piloto_sinistros", "team": "squad-sinistros-piloto", "cost_center": "cc-piloto-sinistros"}
QUEM_AGE = {"origem_e": "regulacao_sinistros", "origem_f": "pagamento_indenizacoes"}
TRIAGEM_ATE = "2026-12-06"   # falhas até esta data do dado são defeitos plantados pelo gerador da base fictícia


def _gc():
    spec = importlib.util.spec_from_file_location("gerar_catalogo", RAIZ / "regras" / "catalogo" / "gerar_catalogo.py")
    gc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gc)
    return gc


def catalogos():
    gc = _gc()
    cats = {a: gc.carregar(REGRAS / f"{a}.yml") for a in BASES}
    for a, cat in cats.items():
        erros = gc.validar_catalogo(cat)
        if erros:
            sys.exit(f"{a}: catálogo inválido: {erros}")
        if cat["padrao"]["coluna_data"] != BASES[a]:
            sys.exit(f"{a}: coluna_data do catálogo ({cat['padrao']['coluna_data']}) ≠ a do gerador ({BASES[a]})")
    return cats


# ---------------------------------------------------------------------------------------------- DQX (trilha A, P41)
def checks_dqx(apelido, cat):
    """Uma checagem por versão aprovada, com o filtro da vigência na coluna de data da base (início inclusive)."""
    col, out = BASES[apelido], []
    for r in cat["regras"]:
        for v in r["versoes"]:
            if v["status"] != "aprovada":
                continue
            filtro = " AND ".join(x for x in [f"{col} >= DATE'{v['vigente_de']}'" if v.get("vigente_de") else "",
                                               f"{col} < DATE'{v['vigente_ate']}'" if v.get("vigente_ate") else ""] if x)
            c = {"name": r["regra_id"], "criticality": "error" if r["tipo"] == "erro" else "warn",
                 "check": gm.check_dqx(v["check"])}
            if filtro:
                c["filter"] = filtro
            c["user_metadata"] = {"regra_id": r["regra_id"], "versao": str(v["versao"]), "titulo": r["titulo"],
                                  "dimensao": r["dimensao"], "base": apelido}
            out.append(c)
    return out


def texto_checks(apelido, checks):
    return ("# GERADO por dominios/piloto_sinistros/gerar_qualidade.py a partir de specs/piloto_sinistros/regras/"
            f"{apelido}.yml: não edite.\n# Checagens do DQX {gm.DQX_VERSAO} (trilha A). {{origem_x}} é apelido: o nome real"
            " entra na execução (R10).\n\n" + yaml.safe_dump(checks, allow_unicode=True, sort_keys=False, width=120))


def notebook_dqx():
    """O notebook do piloto de crédito, com o destino do domínio de sinistros e sem as descrições da quarentena dele."""
    nb = gm.NOTEBOOK_DQX.format(versao=gm.DQX_VERSAO, parametros=PARAMETROS, bases=list(BASES),
                                dias=dict(BASES), colunas_quarentena={a: {} for a in BASES}, tags_quarentena={})
    trocas = [('DESTINO = valores["catalogo_piloto"] + ".dq"', 'DESTINO = valores["catalogo_piloto"] + ".sinistros_dq"'),
              ("GERADO por dominios/piloto_credito/gerar_medalhao.py", "GERADO por dominios/piloto_sinistros/gerar_qualidade.py"),
              ("avalia as 4 bases de origem", "avalia as 2 bases de origem"),
              ("no schema dq do piloto", "no schema sinistros_dq"),
              ("# A tabela de válidos do modelo não é gravada: a silver já é o dado apto (E3).",
               "# Sem medalhão neste plano (P50): o DQX roda direto sobre a base bruta e a quarentena só marca, não barra."),
              ("Piloto C08: histórico do DQX", "Piloto de sinistros (P50): histórico do DQX"),
              ("Piloto C08: linhas de", "Piloto de sinistros (P50): linhas de"),
              (" Deve bater com dq.quarentena (barreira).", " Sem barreira neste plano: é a lista do que a regra de erro reprovou."),
              ("(origem_a a origem_d)", "(origem_e e origem_f)"),
              ("; nas regras de erro, é o mesmo motivo da dq.quarentena", ""),
              ("error barra a linha na silver; warn deixa entrar e marca", "error reprova a linha (vai para a quarentena do DQX); warn só marca")]
    for de, para in trocas:
        if de not in nb:
            raise ValueError(f"o notebook do piloto de crédito mudou: não achei {de!r}")
        nb = nb.replace(de, para)
    return nb


# ------------------------------------------------------------------------------------- catálogo de regras (T4.8, P41)
def sql_falhas(S, vig):
    """v_falhas_regras só da fonte DQX: sem medalhão, não há barreira nem dq.quarentena."""
    return f"""CREATE OR REPLACE VIEW {S}.v_falhas_regras (
  base COMMENT 'Base de origem (apelido) que a regra julga.',
  dia COMMENT 'Dia do dado (coluna_data do catálogo da base).',
  fonte COMMENT 'dqx (última execução do DQX como código, erros e avisos). Sem barreira neste plano (P50).',
  regra_id COMMENT 'Nome estável da regra.',
  versao COMMENT 'Versão vigente no dia do dado, pelo catálogo.',
  titulo COMMENT 'A regra em linguagem de negócio.',
  tipo COMMENT 'erro (reprova a linha) ou aviso (só marca).',
  dimensao COMMENT 'Dimensão de qualidade da regra: completude, validade, consistencia, unicidade ou tempestividade.',
  dono COMMENT 'Área dona da regra.',
  limite_taxa COMMENT 'Taxa de reprovação aceita pelo negócio; nulo = ainda não definida.',
  avaliados COMMENT 'Linhas do dia avaliadas pelo DQX.',
  reprovados COMMENT 'Linhas do dia reprovadas pela regra; zero aparece, para mostrar que a regra foi checada (L84).',
  taxa COMMENT 'Reprovados dividido por avaliados, entre 0 e 1.',
  acima_do_limite COMMENT 'Verdadeiro quando a taxa passa do limite aceito (limite nulo conta como zero).'
)
COMMENT 'Piloto de sinistros (P50, só regras e qualidade): falhas por base, dia do dado, regra e versão vigente (P41), da última execução do DQX. Base da triagem (T4.9).'
AS WITH dqx AS (SELECT f.base, f.dia, f.regra AS regra_id, f.avaliadas, f.reprovadas
        FROM {S_DQ}.dqx_falhas_dia f
        JOIN (SELECT base, max_by(execucao_id, executado_em) AS id FROM {S_DQ}.dqx_falhas_dia GROUP BY 1) u
          ON f.base = u.base AND f.execucao_id = u.id),
dqx_dias AS (SELECT DISTINCT base, dia, avaliadas AS avaliados FROM dqx),
base AS (
  SELECT d.base, d.dia, 'dqx' AS fonte, c.regra_id, c.versao, c.titulo, c.tipo, c.dimensao, c.dono, c.limite_taxa,
         d.avaliados, coalesce(x.reprovadas, 0) AS reprovados
  FROM dqx_dias d JOIN {S}.catalogo_regras c ON c.base = d.base AND {vig}
  LEFT JOIN dqx x ON x.base = d.base AND x.dia = d.dia AND x.regra_id = c.regra_id)
SELECT base, dia, fonte, regra_id, versao, titulo, tipo, dimensao, dono, limite_taxa, avaliados, reprovados,
       reprovados / avaliados AS taxa, reprovados / avaliados > coalesce(limite_taxa, 0) AS acima_do_limite
FROM base"""


DESTINO_REGRAS = {
    "schema": S_REGRAS, "dominio": "do piloto de sinistros (2 bases, só regras e qualidade, P50)",
    "gerado": "dominios/piloto_sinistros/gerar_qualidade.py a partir de specs/piloto_sinistros/regras/*.yml",
    "exemplo": "aviso_duplicado", "dia": "coluna_data do catálogo da base",
    "fontes": "dqx (DQX como código; sem barreira neste plano)", "multibase": True, "falhas": sql_falhas,
    "termos": (("barra o evento", "reprova a linha"), ("o evento entra marcado", "a linha fica marcada"),
               ("Eventos da semana", "Linhas da semana")),
}


def sql_regras():
    gc = _gc()
    return [
        f"CREATE SCHEMA IF NOT EXISTS {S_REGRAS} COMMENT 'Piloto de sinistros (P50): catálogo das regras de qualidade "
        "com versão e vigência e triagem das falhas (T4.8)'",
        f"CREATE SCHEMA IF NOT EXISTS {S_DQ} COMMENT 'Piloto de sinistros (P50): resultados do DQX como código (trilha A): "
        "métricas por regra, falhas por dia do dado e quarentena das regras de erro'",
        f"CREATE TABLE IF NOT EXISTS {S_DQ}.dqx_falhas_dia (\n"
        "  execucao_id STRING COMMENT 'Execução do DQX como código; agrupa as linhas da mesma rodada',\n"
        "  executado_em TIMESTAMP COMMENT 'Quando a execução aplicou as checagens (UTC)',\n"
        "  base STRING COMMENT 'Apelido da base avaliada (origem_e ou origem_f; R10)',\n"
        "  dia DATE COMMENT 'Dia do dado (coluna_data do catálogo da base): decide a versão vigente da regra (P41)',\n"
        "  regra STRING COMMENT 'Nome estável da regra (P09)',\n"
        "  avaliadas BIGINT COMMENT 'Linhas da base nesse dia',\n"
        "  reprovadas BIGINT COMMENT 'Linhas do dia que reprovaram a regra; zero aparece. Na unicidade, todas as linhas do grupo'\n"
        ") COMMENT 'Piloto de sinistros (P50): falhas do DQX por execução, base, dia do dado e regra. Lida pela "
        "sinistros_regras.v_falhas_regras (T4.8)'",
    ] + gc.ddl(gc.multibase(catalogos()), DESTINO_REGRAS)


def sql_triagem():
    c = S_REGRAS
    dono = "CASE f.base " + " ".join(f"WHEN '{a}' THEN '{q}'" for a, q in QUEM_AGE.items()) + " END"
    decisao = ("Defeito plantado pelo gerador da base fictícia (gabarito em specs/aplicar-base-bruta/"
               "base_ficticia_sinistros.py): falha esperada no piloto")
    acao = "Nenhuma na origem fictícia; com dado real, a área dona corrige na origem e a regra continua medindo"
    return [f"""MERGE INTO {c}.triagem_regras t
USING (
  SELECT concat('T-2026-12-06-', f.regra_id) AS triagem_id, f.regra_id, min(f.dia) AS periodo_de,
         DATE'{TRIAGEM_ATE}' AS periodo_ate, {dono} AS dono
    FROM {c}.v_falhas_regras f
   WHERE f.reprovados > 0 AND f.dia <= DATE'{TRIAGEM_ATE}'
   GROUP BY f.base, f.regra_id) s
ON t.triagem_id = s.triagem_id
WHEN NOT MATCHED THEN INSERT (triagem_id, regra_id, versao, periodo_de, periodo_ate, classificacao, decisao, acao, dono, registrado_em)
VALUES (s.triagem_id, s.regra_id, NULL, s.periodo_de, s.periodo_ate, 'esperado', '{gm.comentario(decisao)}', '{gm.comentario(acao)}',
        s.dono, current_timestamp())"""]


CABECALHO = ("-- GERADO por dominios/piloto_sinistros/gerar_qualidade.py: não edite, mude o gerador e rode `gerar`.\n"
             "-- {catalogo_piloto}, {origem_e} e {origem_f} são apelidos (R10): o nome real entra só na execução.\n\n")


def texto_sql(cmds):
    return CABECALHO + gm.SEP.join(cmds) + ";\n"


# --------------------------------------------------------------------------------------------------------------- job
JOB = """# GERADO por dominios/piloto_sinistros/gerar_qualidade.py: não edite.
# Piloto de sinistros (P50, só regras e qualidade): o job roda só o DQX sobre a base bruta. Sem agenda: a sustentação
# ficou fora do plano (PLANO.md), e o job roda à mão, com o sim do dono (G6).
resources:
  jobs:
    piloto_sinistros_qualidade:
      name: piloto_sinistros_qualidade
      description: >-
        Piloto de sinistros (base fictícia, P50): aplica as regras aprovadas no G4 com o DQX como código (trilha A),
        cada versão só no período de vigência pela data do dado (P41), e grava métricas por regra, falhas por dia e a
        quarentena das regras de erro em sinistros_dq.
      tags:
        project: %(project)s
        team: %(team)s
        environment: ${bundle.target}
        cost_center: %(cost_center)s
        dominio: piloto_sinistros
      performance_target: STANDARD
      max_concurrent_runs: 1
      timeout_seconds: 3600
      parameters:
%(parametros)s
      tasks:
        - task_key: dqx
          notebook_task:
            notebook_path: ../src/dqx/aplicar_dqx.py
            base_parameters:
              pasta_checks: ${workspace.file_path}/src/dqx
"""


def yaml_job():
    parametros = "\n".join(f"        - name: {p}\n          default: ${{var.{p}}}" for p in PARAMETROS)
    return JOB % dict(TAGS_JOB, parametros=parametros)


def cmd_gerar(_argv=None):
    cats = catalogos()
    REGRAS_SQL.parent.mkdir(parents=True, exist_ok=True)
    REGRAS_SQL.write_text(texto_sql(sql_regras()), encoding="utf-8")
    TRIAGEM_SQL.write_text(texto_sql(sql_triagem()), encoding="utf-8")
    dqx = AQUI / "src" / "dqx"
    dqx.mkdir(parents=True, exist_ok=True)
    for a, cat in cats.items():
        (dqx / f"checks_{a}.yml").write_text(texto_checks(a, checks_dqx(a, cat)), encoding="utf-8")
    (dqx / "aplicar_dqx.py").write_text(notebook_dqx(), encoding="utf-8")
    (AQUI / "resources").mkdir(exist_ok=True)
    (AQUI / "resources" / "piloto_sinistros.job.yml").write_text(yaml_job(), encoding="utf-8")
    n = sum(len(checks_dqx(a, c)) for a, c in cats.items())
    print(f"gerados: catálogo de regras, triagem, {n} checagens do DQX em 2 bases, o notebook e o job")


def nomes_reais():
    import apelidos
    mapa = apelidos.carregar_mapa()
    faltam = [p for p in PARAMETROS if not mapa.get(p)]
    if faltam:
        sys.exit(f"o mapa local não tem {faltam}: rode a T0.0 (SPEC § 11)")
    return {p: mapa[p][0] for p in PARAMETROS}


def substituir(cmd, nomes):
    for p in PARAMETROS:
        cmd = cmd.replace("{" + p + "}", nomes[p])
    return cmd


def cmd_vars(_argv=None):
    print(" ".join(f'--var="{p}={v}"' for p, v in nomes_reais().items()))


def cmd_aplicar(argv):
    import sql_util
    alvo = {"regras": REGRAS_SQL, "triagem": TRIAGEM_SQL}.get((argv or [""])[0]) or sys.exit("aplicar regras|triagem")
    nomes = nomes_reais()
    cmds = [substituir(c, nomes) for c in gm.comandos(alvo.read_text(encoding="utf-8"))]
    sys.exit(1 if sql_util.executar_lista(cmds, rotulo=lambda s: gm.anonimo(s.splitlines()[0][:90])) else 0)


def cmd_conferir(_argv=None):
    """Métricas da última execução por regra, ao lado do gabarito da base fictícia (o que foi plantado)."""
    import sql_util
    nomes = nomes_reais()
    m = substituir(f"{S_DQ}.dq_metricas_regras", nomes)
    estado, erro, linhas = sql_util.executar(
        f"SELECT base, regra, criticidade, versao, linhas_avaliadas, reprovadas FROM {m} "
        f"WHERE execucao_id = (SELECT max_by(execucao_id, executado_em) FROM {m}) ORDER BY base, regra")
    if estado != "SUCCEEDED":
        sys.exit(f"{estado}: {gm.anonimo(erro[:300])}")
    for r in linhas:
        print(f"  {r['base']}  {r['regra']:<34} {r['criticidade']:<5} v{r['versao']}  {r['reprovadas']:>5} de {r['linhas_avaliadas']}")
    if "--gravar" in (_argv or []):
        import json
        estado, erro, quando = sql_util.executar(f"SELECT max(executado_em) AS t FROM {m}")
        out = {"fonte": "sinistros_dq.dq_metricas_regras, última execução", "executado_em": str(quando[0]["t"]),
               "regras": [{"base": r["base"], "regra": r["regra"], "criticidade": r["criticidade"], "versao": r["versao"],
                           "avaliadas": int(r["linhas_avaliadas"]), "reprovadas": int(r["reprovadas"])} for r in linhas]}
        alvo = RAIZ / "specs" / "piloto_sinistros" / "qualidade_conferencia.json"
        alvo.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"gravado: {alvo.relative_to(RAIZ)}")


def cmd_testar(_argv=None):
    casos = []
    cats = catalogos()
    ck = {a: checks_dqx(a, c) for a, c in cats.items()}
    casos.append(("12 regras aprovadas viram 12 checagens (8 em origem_e e 4 em origem_f)",
                  len(ck["origem_e"]) == 8 and len(ck["origem_f"]) == 4))
    rel = next(c for c in ck["origem_f"] if c["name"] == "indenizacao_sem_sinistro")
    casos.append(("a relação com a outra base vira foreign_key para {origem_e}",
                  rel["check"]["function"] == "foreign_key" and rel["check"]["arguments"]["ref_table"] == "{origem_e}"))
    casos.append(("erro vira error e aviso vira warn", {c["criticality"] for c in ck["origem_e"]} == {"error", "warn"}))
    import copy
    c2 = copy.deepcopy(cats["origem_e"])
    r0 = c2["regras"][0]
    r0["versoes"][0]["vigente_ate"] = "2026-12-10"
    r0["versoes"].append(dict(copy.deepcopy(r0["versoes"][0]), versao=2, vigente_de="2026-12-10", vigente_ate=None))
    ch = [c for c in checks_dqx("origem_e", c2) if c["name"] == r0["regra_id"]]
    casos.append(("com duas versões, cada checagem filtra a sua vigência na data do aviso (início inclusive, fim exclusive)",
                  [c.get("filter") for c in ch] == ["data_aviso < DATE'2026-12-10'", "data_aviso >= DATE'2026-12-10'"]))
    nb = notebook_dqx()
    casos.append(("o notebook grava em sinistros_dq e avalia origem_e e origem_f",
                  '+ ".sinistros_dq"' in nb and "['origem_e', 'origem_f']" in nb and "origem_a" not in nb))
    sql = "\n".join(sql_regras())
    casos.append(("a v_falhas_regras lê só o DQX (sem barreira) e o catálogo fica em sinistros_regras",
                  "dq.quarentena" not in sql and f"{S_REGRAS}.v_falhas_regras" in sql and "barreira AS" not in sql))
    job = yaml_job()
    casos.append(("o job não tem agenda (sustentação fora do plano) e tem as tags obrigatórias",
                  "schedule" not in job and all(f"{k}: {v}" in job for k, v in TAGS_JOB.items())))
    texto = sql + nb + job + "".join(texto_checks(a, c) for a, c in ck.items())
    try:
        import apelidos
        mapa = apelidos.carregar_mapa()
    except (ImportError, SystemExit, FileNotFoundError):
        mapa = {}
    sem_real = apelidos.anonimizar(texto, mapa) == texto if mapa else True
    casos.append(("nenhum nome real no que vai para o Git (só apelidos; com o mapa local, quando existe)",
                  "{origem_e}" in texto and sem_real))
    ok = sum(1 for _, c in casos if c)
    for n, c in casos:
        print(("ok    " if c else "FALHA ") + n)
    print(f"{ok}/{len(casos)}")
    sys.exit(0 if ok == len(casos) else 1)


if __name__ == "__main__":
    cmds = {"gerar": cmd_gerar, "testar": cmd_testar, "vars": cmd_vars, "aplicar": cmd_aplicar, "conferir": cmd_conferir}
    if len(sys.argv) < 2 or sys.argv[1] not in cmds:
        sys.exit(__doc__)
    cmds[sys.argv[1]](sys.argv[2:])
