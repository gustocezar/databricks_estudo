"""Schema drift: o que mudou no layout das tabelas e visões de um dia para o outro (direcionamento da diretoria de dados).

A sonda diária (tarefa `drift`, `conformidade/src/schema_drift.py`) grava uma foto de `pos_venda.conformidade.colunas`
(as colunas dos catálogos do projeto, com o do piloto) em `pos_venda.conformidade.colunas_foto`, uma vez por dia. A
visão `v_schema_drift` compara cada foto com a anterior: coluna nova, coluna removida, tipo mudado, ativo novo e ativo
removido, com a camada, para separar a mudança esperada (um deploy nosso) da que veio da origem.

    python3 governanca/schema_drift.py gerar     # sem rede: governanca/schema_drift.sql
    python3 governanca/schema_drift.py testar    # sem rede
    python3 governanca/schema_drift.py aplicar   # cota: tabela da foto, visões e a primeira foto (só se não houver a de hoje)
    python3 governanca/schema_drift.py conferir  # cota: fotos, mudanças por tipo e camada (só contagens, sem nomes reais)
"""
from __future__ import annotations

import pathlib
import sys

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))

SQL_ARQ = AQUI / "schema_drift.sql"
S = "pos_venda.conformidade"
TIPOS = ["coluna_nova", "coluna_removida", "tipo_mudou", "ativo_novo", "ativo_removido"]
# camadas em que a mudança vem de fora (a origem ou o que chega dela) e pede atenção; nas outras, costuma ser deploy nosso
CAMADAS_DE_FORA = ["fonte", "landing", "bronze"]

FOTO = f"""INSERT INTO {S}.colunas_foto
SELECT current_date() AS dia, catalogo, esquema, ativo, tipo_ativo, camada, coluna, posicao, tipo_dado
FROM {S}.colunas
WHERE NOT EXISTS (SELECT 1 FROM {S}.colunas_foto WHERE dia = current_date())"""


def ddl():
    fora = ", ".join(f"'{c}'" for c in CAMADAS_DE_FORA)
    return [
        f"""CREATE TABLE IF NOT EXISTS {S}.colunas_foto (
  dia DATE COMMENT 'Dia da foto (uma por dia).',
  catalogo STRING COMMENT 'Catálogo do ativo.', esquema STRING COMMENT 'Schema do ativo.', ativo STRING COMMENT 'Tabela ou visão.',
  tipo_ativo STRING COMMENT 'Tipo do ativo no Unity Catalog.', camada STRING COMMENT 'Camada do schema (config_camadas).',
  coluna STRING COMMENT 'Nome da coluna.', posicao INT COMMENT 'Posição da coluna no ativo.', tipo_dado STRING COMMENT 'Tipo da coluna.')
COMMENT 'Foto diária das colunas dos catálogos do projeto (schema drift), gravada pela tarefa drift da sonda a partir de conformidade.colunas. Uma foto por dia; nada é apagado.'""",
        f"""CREATE OR REPLACE VIEW {S}.v_schema_drift (
  dia COMMENT 'Dia da foto em que a mudança apareceu.', dia_anterior COMMENT 'Foto com que foi comparada.',
  catalogo COMMENT 'Catálogo do ativo.', esquema COMMENT 'Schema do ativo.', ativo COMMENT 'Tabela ou visão.',
  camada COMMENT 'Camada do schema.', coluna COMMENT 'Coluna; nula quando o ativo inteiro entrou ou saiu.',
  tipo_mudanca COMMENT 'coluna_nova, coluna_removida, tipo_mudou, ativo_novo ou ativo_removido.',
  tipo_antes COMMENT 'Tipo da coluna na foto anterior.', tipo_depois COMMENT 'Tipo da coluna na foto do dia.',
  de_fora COMMENT 'Verdadeiro nas camadas que recebem a origem ({", ".join(CAMADAS_DE_FORA)}): a mudança não veio de um deploy nosso.')
COMMENT 'Schema drift: cada mudança de layout entre duas fotos seguidas de conformidade.colunas_foto. Uma mudança em camada de fora pede atenção; nas outras, confira se houve deploy.'
AS WITH f AS (SELECT * FROM {S}.colunas_foto),
par AS (
  SELECT dia, dia_anterior FROM (SELECT dia, lag(dia) OVER (ORDER BY dia) AS dia_anterior FROM (SELECT DISTINCT dia FROM f))
  WHERE dia_anterior IS NOT NULL
),
cur AS (SELECT p.dia, p.dia_anterior, f.* EXCEPT (dia) FROM par p JOIN f ON f.dia = p.dia),
prev AS (SELECT p.dia, p.dia_anterior, f.* EXCEPT (dia) FROM par p JOIN f ON f.dia = p.dia_anterior),
col AS (
  SELECT coalesce(n.dia, v.dia) AS dia, coalesce(n.dia_anterior, v.dia_anterior) AS dia_anterior,
         coalesce(n.catalogo, v.catalogo) AS catalogo, coalesce(n.esquema, v.esquema) AS esquema,
         coalesce(n.ativo, v.ativo) AS ativo, coalesce(n.camada, v.camada) AS camada, coalesce(n.coluna, v.coluna) AS coluna,
         v.tipo_dado AS tipo_antes, n.tipo_dado AS tipo_depois,
         CASE WHEN v.coluna IS NULL THEN 'coluna_nova' WHEN n.coluna IS NULL THEN 'coluna_removida' ELSE 'tipo_mudou' END AS tipo
  FROM cur n FULL OUTER JOIN prev v
    ON v.dia = n.dia AND v.catalogo = n.catalogo AND v.esquema = n.esquema AND v.ativo = n.ativo AND v.coluna = n.coluna
  WHERE n.coluna IS NULL OR v.coluna IS NULL OR n.tipo_dado <> v.tipo_dado
),
atv AS (
  SELECT coalesce(n.dia, v.dia) AS dia, coalesce(n.dia_anterior, v.dia_anterior) AS dia_anterior,
         coalesce(n.catalogo, v.catalogo) AS catalogo, coalesce(n.esquema, v.esquema) AS esquema,
         coalesce(n.ativo, v.ativo) AS ativo, coalesce(n.camada, v.camada) AS camada,
         CASE WHEN v.ativo IS NULL THEN 'ativo_novo' ELSE 'ativo_removido' END AS tipo
  FROM (SELECT DISTINCT dia, dia_anterior, catalogo, esquema, ativo, camada FROM cur) n
  FULL OUTER JOIN (SELECT DISTINCT dia, dia_anterior, catalogo, esquema, ativo, camada FROM prev) v
    ON v.dia = n.dia AND v.catalogo = n.catalogo AND v.esquema = n.esquema AND v.ativo = n.ativo
  WHERE n.ativo IS NULL OR v.ativo IS NULL
)
SELECT dia, dia_anterior, catalogo, esquema, ativo, camada, coluna, tipo, tipo_antes, tipo_depois, camada IN ({fora})
FROM col c
WHERE NOT EXISTS (SELECT 1 FROM atv x WHERE x.dia = c.dia AND x.catalogo = c.catalogo AND x.esquema = c.esquema AND x.ativo = c.ativo)
UNION ALL
SELECT dia, dia_anterior, catalogo, esquema, ativo, camada, NULL, tipo, NULL, NULL, camada IN ({fora}) FROM atv""",
        f"""CREATE OR REPLACE VIEW {S}.v_schema_drift_resumo (
  dia COMMENT 'Dia da foto.', camada COMMENT 'Camada do schema.', tipo_mudanca COMMENT 'Tipo da mudança.',
  de_fora COMMENT 'Camada que recebe a origem.', ativos COMMENT 'Ativos afetados.', mudancas COMMENT 'Mudanças.')
COMMENT 'Schema drift por dia, camada e tipo de mudança: o painel de leitura rápida da v_schema_drift.'
AS SELECT dia, camada, tipo_mudanca, de_fora, count(DISTINCT catalogo, esquema, ativo), count(*)
FROM {S}.v_schema_drift GROUP BY ALL""",
    ]


def cmd_gerar():
    SQL_ARQ.write_text("-- Gerado por governanca/schema_drift.py gerar: não edite.\n\n" + ";\n\n".join(ddl() + [FOTO]) + ";\n",
                       encoding="utf-8")
    print("gravado:", SQL_ARQ.relative_to(RAIZ))


def cmd_testar():
    casos, d = [], ddl()
    tudo = "\n".join(d + [FOTO]).upper()
    casos.append(("nada apaga nem sobrescreve", not any(x in tudo for x in ("DROP ", "DELETE ", "TRUNCATE ", "INSERT OVERWRITE"))))
    casos.append(("uma foto por dia: só grava se não houver a de hoje", "NOT EXISTS" in FOTO and "dia = current_date()" in FOTO))
    casos.append(("a foto lê conformidade.colunas", f"FROM {S}.colunas\n" in FOTO))
    casos.append(("os 5 tipos de mudança", all(f"'{t}'" in d[1] for t in TIPOS)))
    casos.append(("compara fotos seguidas (lag), não só as duas últimas", "lag(dia) OVER (ORDER BY dia)" in d[1] and "FROM par p JOIN f ON f.dia = p.dia_anterior" in d[1]))
    casos.append(("coluna de ativo novo ou removido não conta duas vezes", "WHERE NOT EXISTS (SELECT 1 FROM atv x" in d[1]))
    casos.append(("camadas de fora marcadas", all(f"'{c}'" in d[1] for c in CAMADAS_DE_FORA)))
    casos.append(("sem nome real no código (só pos_venda)", "piloto" not in "\n".join(d + [FOTO]).lower()))
    casos.append(("a prova sintética troca só a tabela da foto", corpo_prova().count("FROM (SELECT * FROM VALUES") == 1
                  and f"{S}.colunas_foto" not in corpo_prova()))
    casos.append(("arquivo gerado em dia", SQL_ARQ.exists() and all(x in SQL_ARQ.read_text(encoding="utf-8") for x in d)))
    falhas = sum(not ok for _, ok in casos)
    for n, ok in casos:
        print(f"{'ok   ' if ok else 'FALHA'} {n}")
    print(f"{len(casos) - falhas}/{len(casos)}")
    sys.exit(1 if falhas else 0)


def cmd_aplicar():
    import sql_util
    sys.exit(1 if sql_util.executar_lista(ddl() + [FOTO], rotulo=lambda x: " ".join(x.split()[:5])[:70]) else 0)


# duas fotos fictícias com uma mudança de cada tipo: a prova da visão sem gravar nada na tabela
PROVA = """SELECT * FROM VALUES
  (DATE'2026-01-01', 'c', 'bronze', 't1', 'TABLE', 'bronze', 'a', 1, 'string'),
  (DATE'2026-01-01', 'c', 'bronze', 't1', 'TABLE', 'bronze', 'b', 2, 'int'),
  (DATE'2026-01-01', 'c', 'bronze', 't1', 'TABLE', 'bronze', 'x', 3, 'string'),
  (DATE'2026-01-01', 'c', 'gold', 'velha', 'VIEW', 'gold', 'k', 1, 'int'),
  (DATE'2026-01-02', 'c', 'bronze', 't1', 'TABLE', 'bronze', 'a', 1, 'string'),
  (DATE'2026-01-02', 'c', 'bronze', 't1', 'TABLE', 'bronze', 'b', 2, 'bigint'),
  (DATE'2026-01-02', 'c', 'bronze', 't1', 'TABLE', 'bronze', 'n', 3, 'string'),
  (DATE'2026-01-02', 'c', 'gold', 'nova', 'VIEW', 'gold', 'k', 1, 'int')
AS t(dia, catalogo, esquema, ativo, tipo_ativo, camada, coluna, posicao, tipo_dado)"""
ESPERADO = {("t1", "n", "coluna_nova", True), ("t1", "x", "coluna_removida", True), ("t1", "b", "tipo_mudou", True),
            ("nova", None, "ativo_novo", False), ("velha", None, "ativo_removido", False)}


def corpo_prova():
    corpo = ddl()[1].split("\nAS WITH ", 1)[1]
    return "WITH " + corpo.replace(f"FROM {S}.colunas_foto", f"FROM ({PROVA})")


def cmd_conferir():
    import sql_util
    ok = True
    st, er, linhas = sql_util.executar(corpo_prova())
    obtido = {(x[list(x)[4]], x[list(x)[6]], x[list(x)[7]], x[list(x)[10]] == "true") for x in linhas}
    certo = st == "SUCCEEDED" and obtido == ESPERADO
    print(f"{'ok   ' if certo else 'FALHA'} prova sintética da visão (uma mudança de cada tipo): {st} {er[:200] if er else ''}"
          + ("" if certo else f"\n      obtido {sorted(obtido, key=str)}"))
    ok &= certo
    for rot, q in (("fotos", f"SELECT dia, count(*) AS colunas, count(DISTINCT catalogo, esquema, ativo) AS ativos FROM {S}.colunas_foto GROUP BY 1 ORDER BY 1 DESC LIMIT 3"),
                   ("foto de hoje = conformidade.colunas", f"SELECT (SELECT count(*) FROM {S}.colunas_foto WHERE dia = current_date()) AS foto, (SELECT count(*) FROM {S}.colunas) AS visao"),
                   ("mudanças", f"SELECT dia, camada, tipo_mudanca, de_fora, ativos, mudancas FROM {S}.v_schema_drift_resumo ORDER BY 1 DESC, 2, 3 LIMIT 30")):
        st, er, linhas = sql_util.executar(q)
        ok &= st == "SUCCEEDED"
        print(f"== {rot}: {st} {er[:200] if er else ''}")
        for x in linhas:
            print("  ", x)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    {"gerar": cmd_gerar, "testar": cmd_testar, "aplicar": cmd_aplicar, "conferir": cmd_conferir}[
        sys.argv[1] if len(sys.argv) > 1 else "testar"]()
