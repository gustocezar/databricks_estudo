"""Apelido genérico de cada base de origem: o nome real nunca vai para o Git.

O repositório é público e o framework é aplicado em bases de trabalho. A pasta `specs/<apelido>/`, os documentos, o
código parametrizado, os commits e os relatórios usam só o apelido (`origem_a`, `origem_b`...). O nome real fica num
mapa local, fora do Git (`specs/.local/` está no .gitignore):

    # specs/.local/origens.yml · NÃO vai para o Git
    origem_a:
      tabela: catalogo_real.schema_real.tabela_real
      outros_nomes: [catalogo_real.schema_real, nome_do_sistema]   # opcional: outros textos reais a esconder
    origem_b:
      tabela: ...

O código lê o nome real em tempo de execução (variável do bundle por `--var` ou pelo
`.databricks/bundle/<target>/variable-overrides.json`, que também fica fora do Git).

Uso:
  python3 governanca/apelidos.py aplicar <arquivo|pasta>...   # troca os nomes reais pelos apelidos nesses arquivos
  python3 governanca/apelidos.py verificar                    # falha se um nome real aparece num arquivo do Git
  python3 governanca/apelidos.py testar                       # testes sem workspace e sem mapa real
"""
import pathlib
import re
import subprocess
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
MAPA = RAIZ / "specs" / ".local" / "origens.yml"
APELIDO = re.compile(r"^[a-z][a-z0-9_]{2,40}$")


def carregar_mapa(caminho=MAPA):
    """{apelido: [textos reais]} do mapa local; vazio quando o mapa não existe. Junta os mapas dos ativos achados pela
    linhagem (`ativos_<apelido>.yml`, gravados por governanca/linhagem_base.py verificar), no mesmo formato."""
    if not caminho.exists():
        return {}
    import yaml
    dados = yaml.safe_load(caminho.read_text(encoding="utf-8")) or {}
    for extra in sorted(caminho.parent.glob("ativos_*.yml")):
        dados.update(yaml.safe_load(extra.read_text(encoding="utf-8")) or {})
    mapa = {}
    for apelido, info in dados.items():
        if not APELIDO.match(str(apelido)):
            sys.exit(f"apelido inválido no mapa local: use minúsculas, dígitos e _ (ex.: origem_a)")
        info = info or {}
        reais = [info.get("tabela")] + list(info.get("outros_nomes") or [])
        mapa[apelido] = [str(r) for r in reais if r and len(str(r)) >= 4]
    return mapa


def anonimizar(texto, mapa):
    """Troca cada texto real pelo apelido, do mais longo para o mais curto (o nome completo antes do catálogo)."""
    pares = sorted(((r, a) for a, reais in mapa.items() for r in reais), key=lambda p: -len(p[0]))
    for real, apelido in pares:
        texto = re.sub(re.escape(real), apelido, texto, flags=re.IGNORECASE)
    return texto


def arquivos_do_git():
    saida = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=RAIZ,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stdout
    return [RAIZ / p for p in saida.splitlines() if p]


def achados(mapa, arquivos):
    """(arquivo, linha, apelido) de cada nome real encontrado; nunca devolve o nome real."""
    ruins = []
    for arq in arquivos:
        try:
            linhas = arq.read_text(encoding="utf-8").splitlines()
        except (UnicodeDecodeError, OSError):
            continue
        for n, linha in enumerate(linhas, 1):
            for apelido, reais in mapa.items():
                if any(r.lower() in linha.lower() for r in reais):
                    ruins.append((arq, n, apelido))
    return ruins


def cmd_aplicar(alvos):
    mapa = carregar_mapa()
    if not mapa:
        print("sem mapa local (specs/.local/origens.yml): nada a trocar")
        return 0
    trocados = 0
    for alvo in alvos:
        p = pathlib.Path(alvo)
        for arq in ([p] if p.is_file() else [x for x in p.rglob("*") if x.is_file()]):
            try:
                texto = arq.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            novo = anonimizar(texto, mapa)
            if novo != texto:
                arq.write_text(novo, encoding="utf-8")
                trocados += 1
    print(f"{trocados} arquivo(s) com nome real trocado pelo apelido")
    return 0


def cmd_verificar():
    mapa = carregar_mapa()
    if not mapa:
        print("sem mapa local (specs/.local/origens.yml): nada a verificar")
        return 0
    ruins = achados(mapa, arquivos_do_git())
    for arq, n, apelido in ruins[:20]:
        print(f"  {arq.relative_to(RAIZ)}:{n}: nome real da base {apelido}")
    print(f"{len(ruins)} linha(s) com nome real de base" if ruins else "nenhum nome real de base nos arquivos do Git")
    return 1 if ruins else 0


def cmd_testar():
    mapa = {"origem_a": ["empresa_x.raw.pendencias_vida", "empresa_x.raw"], "origem_b": ["sistema_cobranca_y"]}
    casos = [
        ("troca o nome completo antes do catálogo",
         anonimizar("SELECT * FROM empresa_x.raw.pendencias_vida", mapa) == "SELECT * FROM origem_a"),
        ("troca o catálogo sozinho", anonimizar("USE empresa_x.raw;", mapa) == "USE origem_a;"),
        ("ignora maiúsculas", anonimizar("Sistema_Cobranca_Y", mapa) == "origem_b"),
        ("texto sem nome real fica igual", anonimizar("pos_venda.gold.fact_baixa", mapa) == "pos_venda.gold.fact_baixa"),
        ("apelido válido", bool(APELIDO.match("origem_a")) and not APELIDO.match("Origem A")),
    ]
    tmp = RAIZ / "specs" / ".local" / "_teste_apelidos.md"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text("linha boa\nlê empresa_x.raw.pendencias_vida\n", encoding="utf-8")
    try:
        casos.append(("achados aponta arquivo, linha e apelido", achados(mapa, [tmp]) == [(tmp, 2, "origem_a")]))
    finally:
        tmp.unlink()
    falhas = [n for n, ok in casos if not ok]
    for n, ok in casos:
        print(f"{'ok  ' if ok else 'ERRO'}  {n}")
    print("todos os testes passaram" if not falhas else f"{len(falhas)} teste(s) falharam")
    return 1 if falhas else 0


if __name__ == "__main__":
    acao = sys.argv[1] if len(sys.argv) > 1 else ""
    if acao == "aplicar" and len(sys.argv) > 2:
        sys.exit(cmd_aplicar(sys.argv[2:]))
    if acao == "verificar":
        sys.exit(cmd_verificar())
    if acao == "testar":
        sys.exit(cmd_testar())
    sys.exit(__doc__)
