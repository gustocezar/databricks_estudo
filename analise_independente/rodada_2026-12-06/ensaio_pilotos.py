"""Reconta os gabaritos e testa a evidência das tags no E9 e a vigência da consulta do crédito, sem rede."""
import json
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
import sqlite3
import sys
import tempfile
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ / "governanca"), str(RAIZ / "regras/catalogo")]
import antes_depois
import descobrir_base
import eval_vigencia
import genie
sys.path.insert(0, str(RAIZ / "specs/aplicar-base-bruta"))
import base_ficticia_sinistros


def gabarito(pasta, espacos):
    registros = json.loads((pasta / "avaliacao.json").read_text())
    esperado = Counter()
    for espaco in espacos:
        config = json.loads((pasta / f"{espaco}.json").read_text())
        esperado.update((espaco, "".join(q["question"])) for q in config["benchmarks"]["questions"])
    assert Counter((r["espaco"], r["pergunta"]) for r in registros) == esperado
    acertos = Counter()
    for r in registros:
        assert r["status"] == "COMPLETED"
        assert len(r["esperado"]) == r["linhas_esperadas"] and len(r["obtido"]) == r["linhas_obtidas"]
        acertou = genie.comparar_linhas(r["esperado"], r["obtido"])[0]
        assert acertou == r["acertou"]
        acertos[r["espaco"]] += acertou
    return {"acertos": dict(acertos), "perguntas": len(registros), "cortadas": 0}


def conferir_tags():
    # Uma tabela sem tags e UMA coluna marcada no metadado de coluna. A fonte é simulada em SQLite.
    with sqlite3.connect(":memory:") as db, tempfile.TemporaryDirectory() as pasta:
        db.row_factory = sqlite3.Row
        db.executescript("CREATE TABLE origem(campo_x TEXT); INSERT INTO origem VALUES ('ABC');")

        def ler_sql(s):
            if "information_schema.columns" in s:
                return [{"column_name": "campo_x", "data_type": "STRING", "comment": None}]
            if "information_schema.column_tags" in s:
                return [{"column_name": "campo_x", "tag_name": "dado_pessoal"}]
            if "information_schema" in s or "system." in s:
                return []
            return [dict(r) for r in db.execute(descobrir_base.para_sqlite(s, {"c.s.origem": "origem"}))]

        perfil = descobrir_base.descobrir_tabela("c.s.origem", False, ler_sql)
        pasta = Path(pasta)
        (pasta / "descoberta.json").write_text(json.dumps({"tabelas": [perfil]}))
        linha = next(r for r in antes_depois.linhas(pasta, pasta) if r["dimensao"] == "Dado pessoal")
        assert "0 marcadas" in linha["antes"]
        return {"tags_de_coluna_na_fonte": 1, "antes_no_e9": linha["antes"]}


def conferir_vigencia():
    # Retira só o intervalo da versão no ramo DQX, conservando o ramo da barreira da MESMA view.
    original = eval_vigencia.PILOTO_SQL.read_text()
    predicado = " AND d.dia >= coalesce(c.vigente_de, DATE'0001-01-01') AND d.dia < coalesce(c.vigente_ate, DATE'9999-12-31')"
    ancora = "FROM dqx_dias d JOIN {catalogo_piloto}.regras.catalogo_regras c ON c.base = d.base AND c.status = 'aprovada'"
    assert original.count(ancora + predicado) == 1
    alterado = original.replace(ancora + predicado, ancora)
    conjuntos = [{"bases": {}, "sql": {"credito": s}} for s in [original, alterado]]
    v4 = [eval_vigencia.avaliar(c)[0][2] for c in conjuntos]
    with sqlite3.connect(":memory:") as db:
        db.executescript("""CREATE TABLE dqx_dias(base, dia); INSERT INTO dqx_dias VALUES ('b','2026-12-05');
            CREATE TABLE catalogo(base, status, versao, vigente_de, vigente_ate);
            INSERT INTO catalogo VALUES ('b','aprovada',1,NULL,'2026-12-06'), ('b','aprovada',2,'2026-12-06',NULL);""")
        versoes = []
        for sql in (original, alterado):
            trecho = next(l.strip() for l in sql.splitlines() if l.strip().startswith(ancora))
            trecho = trecho.replace("{catalogo_piloto}.regras.catalogo_regras", "catalogo").replace("DATE'", "'")
            versoes.append([r[0] for r in db.execute("SELECT c.versao " + trecho + " ORDER BY c.versao")])
    assert v4 == [True, True] and versoes == [[1], [1, 2]]
    return {"aprovacao_v4_original_e_mutada": v4, "versoes_no_dia_original_e_mutada": versoes}


def reconciliar_sinistros():
    pasta = RAIZ / "specs/piloto_sinistros"
    origem = json.loads((pasta / "descoberta.json").read_text())
    resultado = json.loads((pasta / "qualidade_conferencia.json").read_text())
    antes = {regra["regra"].split()[0]: regra["linhas"] for t in origem["tabelas"] for regra in t["incoerencias"]}
    assert antes == {"data_ocorrencia": 25, "data_aviso": 25, "data_pagamento": 9}
    dq = {r["regra"]: r["reprovadas"] for r in resultado["regras"]}
    assert [dq[n] for n in ("ocorrencia_no_futuro", "aviso_no_futuro", "pagamento_no_futuro")] == [25, 25, 9]

    # Verifica no SQL da base sintética por que as duas condições em avisos recaem nas mesmas linhas.
    # O evento E4 fica 60 dias à frente. Seu aviso mais cedo pode antecipar a ocorrência em apenas dez dias.
    sql = base_ficticia_sinistros.sql_avisos("c.s")
    assert "THEN date_add(current_date(), 60)" in sql and "+ 120) END AS data_ocorrencia" in sql
    assert "CASE WHEN aviso_antes THEN date_sub(data_ocorrencia, 10) ELSE date_add(data_ocorrencia, demora)" in sql
    assert "* 45 AS INT) AS demora" in sql
    dia_da_coleta = datetime.fromisoformat(resultado["executado_em"].replace("Z", "+00:00")).astimezone(ZoneInfo("America/Sao_Paulo")).date()
    avisos = next(t for t in origem["tabelas"] if t["tabela"] == "origem_e")
    ocorrencia = next(c for c in avisos["colunas"] if c["coluna"] == "data_ocorrencia")
    dia_comum_e4 = date.fromisoformat(ocorrencia["faixa"][1])
    ultimo_aviso_normal = date.fromisoformat(base_ficticia_sinistros.DATA_FIM) - timedelta(days=120) + timedelta(days=44)
    primeiro_aviso_e4 = dia_comum_e4 - timedelta(days=10)
    assert ultimo_aviso_normal <= dia_da_coleta < primeiro_aviso_e4
    # Os 9 pagamentos estão em outra tabela, logo acrescentam 9 linhas à união física.
    return {"ocorrencias": sum(antes.values()), "contagens": antes, "linhas_distintas_nas_duas_tabelas": antes["data_ocorrencia"] + antes["data_pagamento"],
            "ultimo_aviso_normal_possivel": str(ultimo_aviso_normal), "primeiro_aviso_e4_possivel": str(primeiro_aviso_e4)}


if __name__ == "__main__":
    print(json.dumps({"pos_venda": gabarito(RAIZ / "governanca/genie", ["analista", "diretor"]),
                      "credito": gabarito(RAIZ / "specs/piloto_credito/genie", ["negocio", "qualidade"]),
                      "sinistros": reconciliar_sinistros(), "tags": conferir_tags(), "vigencia": conferir_vigencia()}, ensure_ascii=False, indent=2))
