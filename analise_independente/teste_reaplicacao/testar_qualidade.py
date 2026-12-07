"""Dois catálogos inéditos, com dados e gabaritos sintéticos. Rode com python3 e PyYAML.

O SQLite executa as expressões SQL e os filtros do YAML produzido pelo gerador DQX.
As datas ISO passam de DATE'...' a '...' para a sintaxe local. A nota usa a API Python da P51.
"""
import copy
import json
import re
import sqlite3
import sys
import tempfile
from collections import defaultdict
from contextlib import closing
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "regras" / "catalogo"))
import gerar_catalogo as catalogo


# Cada linha termina com o gabarito (versão da faixa, atende à faixa, tem identificação).
# O mesmo id de regra e o mesmo nome da tabela exercitam a separação entre os dois catálogos.
LOCACAO = {
    "nome": "locacao", "dia": "dia_da_locacao", "quantidade": "dias_contratados", "id": "patrimonio",
    "virada": "2026-12-07", "faixas": ["dias_contratados BETWEEN 1 AND 10", "dias_contratados BETWEEN 1 AND 7"],
    "meta": 95, "dimensoes": ["validade", "completude"],
    "linhas": [
        ("L1", "2026-12-05", 6, "EQ1", (1, True, True)),
        ("L2", "2026-12-06", 9, "EQ2", (1, True, True)),
        ("L3", "2026-12-06", 11, None, (1, False, False)),
        ("L4", "2026-12-07", 9, "EQ2", (2, False, True)),
        ("L5", "2026-12-07", 7, None, (2, True, False)),
        ("L6", "2026-12-07", 4, "EQ3", (2, True, True)),
    ],
    "notas": {"2026-12-05": (100, "certificavel"), "2026-12-06": (50, "vetado"),
              "2026-12-07": (66.67, "vetado")},
}
ENERGIA = {
    "nome": "energia", "dia": "dia_da_leitura", "quantidade": "kwh_liquido", "id": "medidor",
    "virada": "2026-12-15", "faixas": ["kwh_liquido >= 0", "kwh_liquido >= -2"],
    "meta": 90, "dimensoes": ["validade", "completude", "tempestividade"],
    "linhas": [
        ("E1", "2026-12-13", 8, "M1", (1, True, True)),
        ("E2", "2026-12-14", -2, "M1", (1, False, True)),
        ("E3", "2026-12-14", 0, "M2", (1, True, True)),
        ("E4", "2026-12-15", -2, "M1", (2, True, True)),
        ("E5", "2026-12-15", -9, None, (2, False, False)),
        ("E6", "2026-12-15", 0, "M2", (2, True, True)),
    ],
    "notas": {"2026-12-13": (100, "parcial"), "2026-12-14": (66.67, "vetado"),
              "2026-12-15": (66.67, "vetado")},
}


def versao(numero, expressao, de=None, ate=None):
    return {"versao": numero, "status": "aprovada", "aprovado_em": "2026-12-01", "aprovado_por": "ensaio",
            "vigente_de": de, "vigente_ate": ate, "limite_taxa": 0, "motivo": "cenário sintético",
            "origem": "gabarito deste ensaio",
            "check": {"function": "sql_expression", "arguments": {"expression": expressao}}}


def configurar(dominio):
    antes, depois = dominio["faixas"]
    return {
        "padrao": {"coluna_data": dominio["dia"], "dono": dominio["nome"], "meta_score": dominio["meta"],
                   "dimensoes_esperadas": dominio["dimensoes"]},
        "regras": [
            {"regra_id": "faixa_aceita", "area": "qualidade", "tipo": "erro", "titulo": "Valor na faixa aceita",
             "dimensao": "validade", "severidade": "P0", "versoes": [
                 versao(1, antes, ate=dominio["virada"]), versao(2, depois, de=dominio["virada"])]},
            {"regra_id": "identificacao_preenchida", "area": "qualidade", "tipo": "aviso",
             "titulo": "Identificação preenchida", "dimensao": "completude",
             "versoes": [versao(1, f"{dominio['id']} IS NOT NULL")]},
        ],
    }


def gerar(dominio, pasta):
    destino = pasta / dominio["nome"]
    destino.mkdir()
    fonte = destino / "catalogo.yml"
    fonte.write_text(yaml.safe_dump(configurar(dominio), allow_unicode=True), encoding="utf-8")
    cat = catalogo.carregar(fonte)
    assert catalogo.validar_catalogo(cat) == []
    saida = destino / "checks.yml"
    saida.write_text(catalogo.yaml_dqx(cat, dominio["nome"]), encoding="utf-8")
    checks = yaml.safe_load(saida.read_text(encoding="utf-8"))
    assert len(checks) == 3 and {c["user_metadata"]["dono"] for c in checks} == {dominio["nome"]}
    return cat, checks


def conferir(dominio, cat, checks):
    tabela = f"{dominio['nome']}.leituras"
    agregados = defaultdict(list)
    julgamentos = {}
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute(f"ATTACH ':memory:' AS {dominio['nome']}")
        db.execute(f"CREATE TABLE {tabela} (linha TEXT, {dominio['dia']} TEXT, {dominio['quantidade']} REAL, {dominio['id']} TEXT)")
        db.executemany(f"INSERT INTO {tabela} VALUES (?,?,?,?)", [r[:4] for r in dominio["linhas"]])
        for c in checks:
            assert c["check"]["function"] == "sql_expression"
            expressao = c["check"]["arguments"]["expression"]
            filtro = re.sub(r"\bDATE'([0-9-]+)'", r"'\1'", c.get("filter", "1=1"))
            consulta = f"SELECT linha, {dominio['dia']}, ({expressao}) FROM {tabela} WHERE {filtro}"
            for linha, dia, passou in db.execute(consulta):
                chave = (linha, c["name"])
                assert chave not in julgamentos, f"Duas versões julgaram {chave}"
                julgamentos[chave] = (int(c["user_metadata"]["versao"]), bool(passou))
                agregados[dia, c["name"], julgamentos[chave][0]].append(bool(passou))
    esperado = {}
    for linha, _, _, _, (v, faixa, identificacao) in dominio["linhas"]:
        esperado[linha, "faixa_aceita"] = (v, faixa)
        esperado[linha, "identificacao_preenchida"] = (1, identificacao)
    assert julgamentos == esperado, (dominio["nome"], julgamentos, esperado)
    sevs = {r["regra_id"]: catalogo.severidade(r)[0] for r in cat["regras"]}
    assert sevs == {"faixa_aceita": "P0", "identificacao_preenchida": "P2"}
    notas = {}
    for dia in dominio["notas"]:
        metricas = []
        for regra in cat["regras"]:
            versao_do_dia, = [v for d, nome, v in agregados if d == dia and nome == regra["regra_id"]]
            politica, = [v for v in regra["versoes"] if v["versao"] == versao_do_dia]
            resultados = agregados[dia, regra["regra_id"], versao_do_dia]
            taxa = resultados.count(False) / len(resultados)
            metricas.append({"regra_id": regra["regra_id"], "dimensao": regra["dimensao"], "taxa": taxa,
                             "acima_do_limite": taxa > politica["limite_taxa"]})
        resultado = catalogo.calcular_score(metricas, sevs, catalogo.esperadas(cat), meta=cat["padrao"]["meta_score"])
        notas[dia] = (resultado["score"], resultado["status"])
    assert notas == dominio["notas"], (notas, dominio["notas"])
    return {"linhas": len(dominio["linhas"]), "julgamentos": len(julgamentos),
            "reprovacoes": sum(not passou for _, passou in julgamentos.values()), "notas": notas}


def main():
    with tempfile.TemporaryDirectory() as tmp:
        pasta = Path(tmp)
        artefatos = {d["nome"]: gerar(d, pasta) for d in (LOCACAO, ENERGIA)}
        resultados = {d["nome"]: conferir(d, *artefatos[d["nome"]]) for d in (LOCACAO, ENERGIA)}
        # Trocar os arquivos dos domínios tem de falhar: os ids de regra coincidem, mas as colunas são outras.
        try:
            conferir(LOCACAO, artefatos["locacao"][0], artefatos["energia"][1])
        except sqlite3.OperationalError as erro:
            if "no such column" not in str(erro):
                raise
        else:
            raise AssertionError("O arquivo de energia foi aceito nos dados de locação")
        # Nome nativo de área: o catálogo compartilhado hoje só aceita o vocabulário governado do projeto.
        c = copy.deepcopy(artefatos["energia"][0])
        c["regras"][0]["area"] = "medicao"
        assert any("area fora" in erro for erro in catalogo.validar_catalogo(c))
        print(json.dumps(resultados, ensure_ascii=False, indent=2))
        print("Isolamento: checagens de energia rejeitadas nos dados de locação.")
        print("Controle negativo: área 'medicao' recusada. A área 'qualidade' passou nos dois domínios.")


if __name__ == "__main__":
    main()
