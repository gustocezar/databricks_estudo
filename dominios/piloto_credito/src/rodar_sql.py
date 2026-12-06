# Databricks notebook source
# GERADO por dominios/piloto_credito/gerar_medalhao.py: não edite.
# Roda um arquivo de src/sql/ com os nomes reais vindos dos parâmetros do job (no Git só há apelidos, R10).
import pathlib, re

PARAMETROS = ['catalogo_piloto', 'origem_a', 'origem_b', 'origem_c', 'origem_d']
dbutils.widgets.text("arquivo", "")  # noqa: F821
for p in PARAMETROS:
    dbutils.widgets.text(p, "")  # noqa: F821
valores = {p: dbutils.widgets.get(p).strip() for p in PARAMETROS}  # noqa: F821
faltam = [p for p, v in valores.items() if not re.fullmatch(r"[A-Za-z0-9_]+(\.[A-Za-z0-9_]+)*", v)]
if faltam:
    raise ValueError(f"parâmetros vazios ou inválidos: {faltam} (o deploy passa os nomes com --var)")
arquivo = pathlib.Path(dbutils.widgets.get("arquivo"))  # noqa: F821
texto = arquivo.read_text(encoding="utf-8")
corpo = texto.split("\n\n", 1)[1]
for i, cmd in enumerate(c.strip().rstrip(";") for c in corpo.split(';\n\n') if c.strip()):
    for p, v in valores.items():
        cmd = cmd.replace("{" + p + "}", v)
    print(f"[{i + 1}] {cmd.splitlines()[0][:100]}")
    spark.sql(cmd)  # noqa: F821
