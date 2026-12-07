"""Domínios que os scripts de governança da E5 atendem (D-011 do piloto C08): catálogo, camadas e onde gravam.

Sem `--dominio`, todo script trabalha no pos_venda, como antes. Num domínio com apelido (R10), o nome real do
catálogo sai do mapa local (specs/.local/origens.yml) só em tempo de execução, e o que vai para o Git passa por
`anon()`; `real()` desfaz o apelido ao ler de volta um arquivo gravado com apelidos.
"""
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[1]

DOMINIOS = {
    "pos_venda": {
        "catalogo": "pos_venda", "apelido": None,
        # camadas do fluxo diário (o que a ontologia e a Genie vão usar) x legado (medalhão estático da primeira versão)
        "principais": ["landing", "fonte", "bronze", "silver", "gold", "dq", "ontologia", "regras", "bi",
                       "qualidade_central"],   # v1.4.0: a visão central entra na semântica (Wiki e tags)
        "legado": ["bronze_sql", "silver_sql", "gold_sql", "bronze_ldp", "silver_ldp", "gold_ldp"],
        "auditoria": RAIZ / "governanca" / "auditoria_metadados.json",
        "semantica": RAIZ / "governanca" / "ontologia.py",            # conteúdo do aplicar_semantica.py
        "modelo": RAIZ / "governanca" / "modelo_dados.json",
        "semantica_aplicada": RAIZ / "governanca" / "semantica_aplicada.json",
    },
    "piloto_credito": {
        "catalogo": None, "apelido": "catalogo_piloto",
        # valor da tag `domain` dos schemas do domínio: a conformidade acha o catálogo por ela, sem o nome real (T7.3)
        "tag_domain": "credito_piloto",
        # a origem (schema de origem) só se lê (R1): não entra na auditoria nem recebe tag
        "principais": ["silver", "gold", "dq", "regras", "ontologia"],
        "legado": [],
        "auditoria": RAIZ / "specs" / "piloto_credito" / "auditoria_metadados.json",
        "semantica": RAIZ / "dominios" / "piloto_credito" / "semantica.py",
        "modelo": RAIZ / "specs" / "piloto_credito" / "modelo_dados.json",
        "semantica_aplicada": RAIZ / "specs" / "piloto_credito" / "semantica_aplicada.json",
        # ontologia (T5.3): conteúdo e o SQL gerado, com o catálogo como apelido
        # modelo de dados (T5.5): conteúdo e onde os documentos vão, com apelidos
        "modelo_conteudo": RAIZ / "dominios" / "piloto_credito" / "modelo.py",
        "modelo_docs": RAIZ / "specs" / "piloto_credito" / "modelo_dados",
        "ontologia_sql": RAIZ / "dominios" / "piloto_credito" / "ontologia_sql.py",
        "ontologia_saida": RAIZ / "dominios" / "piloto_credito" / "src" / "ontologia" / "ontologia.sql",
        # Genie (T6.1): conteúdo dos espaços e onde os arquivos vão, com apelidos
        "genie": RAIZ / "dominios" / "piloto_credito" / "genie_conteudo.py",
        "genie_saida": RAIZ / "specs" / "piloto_credito" / "genie",
        # sustentação (T8.1, D-014): job, meta, matriz e volume; as visões no schema `sustentacao` do catálogo
        "sustentacao_conteudo": RAIZ / "dominios" / "piloto_credito" / "sustentacao.py",
    },
}


def escolher(argv=None):
    """Lê `--dominio <nome>` dos argumentos (padrão pos_venda) e devolve o domínio com o catálogo real resolvido."""
    argv = sys.argv[1:] if argv is None else argv
    nome = argv[argv.index("--dominio") + 1] if "--dominio" in argv else "pos_venda"
    if nome not in DOMINIOS:
        sys.exit(f"domínio desconhecido: {nome} (conhecidos: {', '.join(DOMINIOS)})")
    d = dict(DOMINIOS[nome], nome=nome)
    if d["apelido"]:
        sys.path.insert(0, str(RAIZ / "governanca"))
        import apelidos
        mapa = apelidos.carregar_mapa()
        if not mapa.get(d["apelido"]):
            sys.exit(f"o mapa local não tem {d['apelido']}: rode a T0.0 (SPEC § 11)")
        d["catalogo"] = mapa[d["apelido"]][0]
        d["anon"] = lambda texto: apelidos.anonimizar(texto, mapa)
        d["real"] = lambda texto: texto.replace(d["apelido"], d["catalogo"])
    else:
        d["anon"] = d["real"] = lambda texto: texto
    return d


def conteudo(d):
    """Módulo com o conteúdo semântico do domínio (no pos_venda, governanca/ontologia.py, importado como antes)."""
    if d["nome"] == "pos_venda":
        import ontologia
        return ontologia
    import importlib.util
    spec = importlib.util.spec_from_file_location(f"semantica_{d['nome']}", d["semantica"])
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
