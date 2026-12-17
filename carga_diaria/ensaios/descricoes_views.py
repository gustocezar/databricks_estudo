"""Teste sem rede do `garantir_view` (carga_diaria/views_preservadas.py): que descrição de coluna fica ao recriar a view.

Um Unity Catalog de brinquedo guarda a view, as descrições e as tags, e apaga tudo no CREATE OR REPLACE VIEW, como o de
verdade (L31). O defeito de 17/12 na visão `execucoes_job` do piloto: com o DDL trazendo a descrição nova de uma coluna, a
antiga voltava por cima. Os casos também cobrem o que não pode mudar: sem DDL, ou com a coluna sem COMMENT nele, a
descrição explícita continua voltando. O mesmo vale para os notebooks gerados, que levam uma cópia da função.

Uso: python3 carga_diaria/ensaios/descricoes_views.py [testar]
"""
import re
import sys
from pathlib import Path

CARGA = Path(__file__).resolve().parents[1]
NOTEBOOKS = ["25_dq_metricas.py", "35_fato_baixa.py", "37_fechamento_mensal.py"]
NOME = "c.s.v"
Q = "SELECT a, b, c FROM c.s.t"


class Catalogo:
    """Uma view só. `herdadas`: as descrições da tabela de origem, que a view sem lista de colunas recebe."""

    def __init__(self, definicao=None, descricoes=None, tags=(), tags_coluna=()):
        self.definicao, self.descricoes = definicao, descricoes or {}
        self.tags, self.tags_coluna, self.comandos = list(tags), list(tags_coluna), []
        self.herdadas = {"a": "da origem", "b": "da origem", "c": "da origem"}

    def sql(self, s):
        if s.startswith("SELECT view_definition"):
            return [{"view_definition": self.definicao}] if self.definicao else []
        if s.startswith("SELECT column_name, comment"):
            return [{"column_name": c, "comment": self.descricoes.get(c)} for c in "abc"
                    if "IS NOT NULL" not in s or self.descricoes.get(c)]
        if ".table_tags" in s:
            return [{"tag_name": k, "tag_value": v} for k, v in self.tags]
        if ".column_tags" in s:
            return [{"column_name": c, "tag_name": k, "tag_value": v} for c, k, v in self.tags_coluna]
        self.comandos.append(s)
        m = re.fullmatch(r"COMMENT ON COLUMN c\.s\.v\.`(\w)` IS '(.*)'", s, re.S)
        if m:
            self.descricoes[m[1]] = m[2].replace("\\'", "'")
            return []
        assert s.startswith("CREATE OR REPLACE VIEW"), s
        self.definicao, self.tags, self.tags_coluna = s.rsplit("AS " + Q[:7], 1)[0] and Q, [], []
        lista = re.search(r"VIEW c\.s\.v \(\n(.*)\n\)", s, re.S)
        self.descricoes = {} if lista else dict(self.herdadas)
        for linha in (lista[1].split("\n") if lista else []):
            m = re.match(r"\s*`?(\w)`?(?: COMMENT '(.*)')?,?$", linha)
            if m[2]:
                self.descricoes[m[1]] = m[2].replace("\\'", "'")
        return []

    def api(self, metodo, caminho, corpo=None):
        if caminho.endswith("entity-tag-assignments"):
            if corpo["entity_type"] == "tables":
                self.tags.append((corpo["tag_key"], corpo.get("tag_value")))
            else:
                self.tags_coluna.append((corpo["entity_name"].rsplit(".", 1)[1], corpo["tag_key"], corpo.get("tag_value")))
            return 200, {}
        return 404, {}


def ddl(*colunas):
    return f"CREATE OR REPLACE VIEW {NOME} (\n  " + ",\n  ".join(colunas) + f"\n)\nCOMMENT 'b COMMENT \\'da view\\''\nAS {Q}"


def casos(garantir):
    velho = {"a": "a antiga", "b": "b antiga", "c": "c antiga"}

    def rodar(d=None, antes="SELECT a FROM c.s.t", **k):
        cat = Catalogo(antes, dict(velho), **k)
        return garantir(NOME, "", Q, cat.sql, cat.api, log=lambda *_: None, ddl=d), cat

    todas = ddl("a COMMENT 'a nova'", "`b` COMMENT 'b nova'", "c COMMENT 'c, com b COMMENT \\'aspas\\''")
    acao, cat = rodar(todas, tags=[("domain", "x")], tags_coluna=[("a", "dado_pessoal", "cpf")])
    yield "a descrição do DDL vale, e a antiga não volta por cima", acao == "recriada" and \
        cat.descricoes == {"a": "a nova", "b": "b nova", "c": "c, com b COMMENT 'aspas'"}
    yield "as tags da view e da coluna continuam voltando", cat.tags == [("domain", "x")] and cat.tags_coluna == [("a", "dado_pessoal", "cpf")]
    _, cat = rodar(ddl("a COMMENT 'cita b COMMENT \\'x\\', c COMMENT \\'y\\''", "b", "c"))
    yield "coluna sem COMMENT no DDL recebe a antiga de volta, mesmo citada no texto de outra", \
        cat.descricoes["a"].startswith("cita b") and cat.descricoes["b"] == "b antiga" and cat.descricoes["c"] == "c antiga"
    _, cat = rodar()
    yield "sem DDL, a descrição explícita volta no lugar da herdada", cat.descricoes == velho
    acao, cat = rodar(todas, antes=Q)
    yield "definição igual: nada é recriado", acao == "igual" and cat.comandos == []
    acao, cat = rodar(todas, antes=None)
    yield "view nova nasce com as descrições do DDL", acao == "criada" and cat.descricoes["a"] == "a nova"


def testar():
    fonte = (CARGA / "views_preservadas.py").read_text(encoding="utf-8")
    escopo = {}
    exec(compile(fonte, "views_preservadas.py", "exec"), escopo)
    res = list(casos(escopo["garantir_view"]))
    for n in NOTEBOOKS:
        texto = (CARGA / "src" / "notebooks" / n).read_text(encoding="utf-8")
        res.append((f"o notebook {n} leva a função de hoje", fonte.strip() in texto))
    for nome, ok in res:
        print(("ok    " if ok else "FALHA ") + nome)
    print(f"{sum(ok for _, ok in res)}/{len(res)} casos")
    return 0 if all(ok for _, ok in res) else 1


if __name__ == "__main__":
    sys.exit(testar())
