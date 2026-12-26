"""Antes × depois do framework numa base (E9 do spec aplicar-base-bruta, P49).

Monta, sem rede e sem cota, a comparação entre a base bruta como chegou (o antes) e o que o framework entregou a
partir dela (o depois). Cada número sai de um arquivo que as etapas anteriores já gravaram em `specs/<apelido>/`, e o
documento cita esse arquivo ao lado do número. Se o arquivo de uma etapa não existe, a linha diz "não medido": o
script nunca estima nem completa um número.

    python3 governanca/antes_depois.py gerar  --dominio piloto_credito   # grava ANTES_DEPOIS.md e antes_depois.json
    python3 governanca/antes_depois.py checar --dominio piloto_credito   # o gravado bate com as evidências de hoje e
                                                                         # toda dimensão do plano foi medida (N81)
    python3 governanca/antes_depois.py testar                            # casos sem rede (evidência faltando, sem evidência)

O antes vem da descoberta (E1, `descoberta.json`) e da linhagem (E0, `linhagem.json`); o depois, da auditoria de
metadados (E5), do modelo de dados (E5), dos catálogos de regras (E2), da avaliação da Genie (E6), dos painéis gerados
(E6) e da conferência da sustentação (E8). Os arquivos já estão com apelidos (R10); o script não lê o mapa local.
"""
import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[1]

# Pasta das evidências e do código de cada domínio aplicado pelo spec. O pos_venda não passou pelo spec: fica de fora.
DOMINIOS = {
    "piloto_credito": {
        "specs": RAIZ / "specs" / "piloto_credito",
        "codigo": RAIZ / "dominios" / "piloto_credito",
        "titulo": "Piloto C08 · carteira de crédito",
    },
    "piloto_sinistros": {
        "specs": RAIZ / "specs" / "piloto_sinistros",
        "codigo": RAIZ / "dominios" / "piloto_sinistros",
        "titulo": "Piloto de sinistros · só regras e qualidade (P50)",
    },
}

NAO_MEDIDO = "não medido"
FORA_DO_PLANO = "fora do plano (P50)"


def _ler(pasta, nome):
    p = pasta / nome
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def _yaml(p):
    import yaml
    return yaml.safe_load(p.read_text(encoding="utf-8")) or {}


def _pct(a, b):
    return f"{100 * a / b:.0f}%" if b else "0%"


def _n(x):
    return f"{x:,}".replace(",", ".")


def linhas(specs, codigo):
    """Devolve as linhas da comparação: dimensão, antes, depois e o arquivo de cada lado (relativo à raiz)."""
    rel = lambda p: p.relative_to(RAIZ).as_posix() if p.is_absolute() and RAIZ in p.parents else str(p)
    desc = _ler(specs, "descoberta.json")
    lin = _ler(specs, "linhagem.json")
    aud = _ler(specs, "auditoria_metadados.json")
    mod = _ler(specs, "modelo_dados.json")
    sem = _ler(specs, "semantica_aplicada.json")
    gen = _ler(specs, "genie/avaliacao.json")
    sus = _ler(specs, "sustentacao_conferencia.json")
    f_desc, f_lin = rel(specs / "descoberta.json"), rel(specs / "linhagem.json")
    f_aud, f_mod = rel(specs / "auditoria_metadados.json"), rel(specs / "modelo_dados.json")
    out = []

    def linha(dim, antes, f_antes, depois, f_depois):
        out.append({"dimensao": dim, "antes": antes, "fonte_antes": f_antes if antes != NAO_MEDIDO else None,
                    "depois": depois, "fonte_depois": f_depois if depois != NAO_MEDIDO else None})

    tabs = (desc or {}).get("tabelas", [])
    cols = [c for t in tabs for c in t.get("metadados", {}).get("colunas", t.get("colunas", []))
            if isinstance(c, dict)]
    # 1 · o que chegou e o que virou
    if tabs:
        antes = f"{len(tabs)} bases brutas, {_n(sum(t['linhas'] for t in tabs))} linhas, sem camada de consumo"
    else:
        antes = NAO_MEDIDO
    if mod:
        por_base = {}
        for v in mod.values():
            por_base[v["base"]] = por_base.get(v["base"], 0) + 1
        depois = (f"{len(mod)} ativos em {len(por_base)} schemas ("
                  + ", ".join(f"{b} {n}" for b, n in sorted(por_base.items())) + ")")
    else:
        depois = NAO_MEDIDO
    linha("Base e camadas", antes, f_desc, depois, f_mod)

    # 2 · chave declarada
    if tabs:
        com_pk = sum(1 for t in tabs if (t.get("metadados") or {}).get("pk"))
        com_chave = sum(1 for t in tabs if t.get("chave"))
        antes = f"{com_pk} de {len(tabs)} bases com chave declarada; {com_chave} com chave única achada nos dados"
    else:
        antes = NAO_MEDIDO
    if mod:
        pk = sum(1 for v in mod.values() if v.get("chave_origem") == "PK no Unity Catalog")
        logica = sum(1 for v in mod.values() if v.get("chave_origem") == "lógica")
        unicas = sum(1 for v in mod.values() if v.get("chave_origem")
                     and not (v.get("chave_nota") or "").startswith("não única"))
        depois = (f"{pk + logica} tabelas com chave ({pk} PK no Unity Catalog, {logica} lógicas); {unicas} devem ser "
                  "únicas e entram no teste diário da sonda (T7.5)")
    else:
        depois = NAO_MEDIDO
    linha("Chaves", antes, f_desc, depois, f_mod)

    # 3 · relações
    rels = (desc or {}).get("relacoes", [])
    if desc:
        orf = [r for r in rels if r.get("orfaos")]
        antes = (f"{len(rels)} relações sem FK declarada; {len(orf)} com órfãos ("
                 + ", ".join(f"{r['origem']}→{r['destino']} {r['pct_orfaos']}%" for r in orf) + ")") if orf else \
            f"{len(rels)} relações sem FK declarada"
    else:
        antes = NAO_MEDIDO
    if mod:
        fk = sum(1 for v in mod.values() for r in v.get("relacoes", []) if r.get("tipo") == "FK no Unity Catalog")
        todas = sum(len(v.get("relacoes", [])) for v in mod.values())
        depois = f"{todas} relacionamentos no modelo, {fk} como FK no Unity Catalog"
    else:
        depois = NAO_MEDIDO
    linha("Relações", antes, f_desc, depois, f_mod)

    # 4 · descrição
    if tabs:
        t_desc = sum(1 for t in tabs if (t.get("metadados") or {}).get("descricao"))
        c_desc = sum(1 for c in cols if c.get("descricao"))
        antes = f"{t_desc} de {len(tabs)} tabelas e {c_desc} de {len(cols)} colunas descritas"
    else:
        antes = NAO_MEDIDO
    if aud:
        ts = [t for s in aud.get("schemas", []) for t in s.get("tabelas", [])]
        cs = [c for t in ts for c in t.get("colunas", [])]
        depois = (f"{sum(1 for t in ts if t.get('comentario'))} de {len(ts)} tabelas e "
                  f"{sum(1 for c in cs if c.get('comentario'))} de {len(cs)} colunas descritas "
                  f"({_pct(sum(1 for c in cs if c.get('comentario')), len(cs))})")
    else:
        depois = NAO_MEDIDO
    linha("Descrição", antes, f_desc, depois, f_aud)

    # 5 · dado pessoal
    if tabs:
        pes = sum(1 for c in cols if c.get("pessoal"))
        ctag = [c for t in tabs for c in t.get("colunas", [])]   # o perfil da coluna traz as tags (N61)
        if any("tags" in c for c in ctag):   # N61: a tag dado_pessoal é de coluna, não da tabela
            antes = f"{pes} colunas com dado pessoal, {sum(1 for c in ctag if 'dado_pessoal' in (c.get('tags') or []))} marcadas"
        else:
            antes = f"{pes} colunas com dado pessoal; a marcação por tag não foi lida nessa descoberta"
    else:
        antes = NAO_MEDIDO
    if aud:
        cs = [c for s in aud.get("schemas", []) for t in s.get("tabelas", []) for c in t.get("colunas", [])]
        onto = sum(1 for s in aud.get("schemas", []) if s.get("nome") == "ontologia" for t in s.get("tabelas", [])
                   for c in t.get("colunas", []) if "dado_pessoal" in (c.get("tags") or {}))
        depois = (f"{sum(1 for c in cs if 'dado_pessoal' in (c.get('tags') or {}))} colunas com a tag dado_pessoal; "
                  f"{onto} na ontologia")
    else:
        depois = NAO_MEDIDO
    linha("Dado pessoal", antes, f_desc, depois, f_aud)

    # 6 · qualidade
    if tabs:
        inc = [i for t in tabs for i in t.get("incoerencias", [])]
        nulos = sum(n for t in tabs for n in (t.get("nulos_chave") or {}).values())
        viol = _n(sum(i.get("linhas", 0) for i in inc))
        com_inc = [t for t in tabs if t.get("incoerencias")]
        if all("linhas_com_incoerencia" in t for t in com_inc):   # N60: violações não são linhas
            distintas = f"{viol} violações em {_n(sum(t['linhas_com_incoerencia'] for t in com_inc))} linhas distintas"
        else:
            distintas = f"{viol} violações; as linhas distintas não foram medidas nessa descoberta"
        antes = (f"{len(inc)} incoerências achadas na descoberta ({distintas}) "
                 f"e {_n(nulos)} chaves nulas, sem regra que barre ou avise")
    else:
        antes = NAO_MEDIDO
    ymls = sorted((specs / "regras").glob("*.yml")) if (specs / "regras").exists() else []
    regras = [r for p in ymls for r in (_yaml(p).get("regras") or [])]
    med = _ler(specs, "qualidade_conferencia.json")
    rs = (med or {}).get("regras") or []
    # Reavaliação de 10/12 (v1.6.1): regra configurada não é qualidade medida. O depois só conta com a prova de execução
    # (qualidade_conferencia.json) e com toda regra do YAML nessa execução; sem isso, "não medido".
    # Reavaliação de 14/12: a execução tem de ser da mesma regra, não só do mesmo identificador (regras_sem_medida).
    # Reavaliação de 20/12: uma contagem impossível derruba a execução inteira, porque o resultado não é confiável.
    if regras and rs and not contagens_impossiveis(rs) and not regras_sem_medida(ymls, rs):
        erro = sum(1 for r in regras if r.get("tipo") == "erro")
        aviso = sum(1 for r in regras if r.get("tipo") == "aviso")
        depois = (f"{len(regras)} regras versionadas, com vigência e dono ({erro} de erro, que mandam a linha para a "
                  f"quarentena; {aviso} de aviso); medidas a cada execução: {sum(1 for r in rs if r['reprovadas'])} de "
                  f"{len(rs)} checagens reprovaram linhas na execução de {med['executado_em'][:10]} "
                  f"({sum(1 for r in rs if not r['reprovadas'])} em zero)")
        f_reg = rel(specs / "qualidade_conferencia.json")
    else:
        depois, f_reg = NAO_MEDIDO, None
    linha("Qualidade", antes, f_desc, depois, f_reg)

    # 7 · semântica
    if lin is not None:
        antes = f"{len(lin.get('entidades') or {})} entidades e {len(lin.get('genie') or [])} espaços Genie a partir das bases"
    else:
        antes = NAO_MEDIDO
    if mod:
        mv = sum(1 for v in mod.values() if v.get("tipo") == "METRIC_VIEW")
        extra = f", {len(sem.get('wikis', []))} Wikis e {len(sem.get('pages', []))} Pages do glossário" if sem else ""
        depois = f"{mv} metric views{extra}"
    else:
        depois = NAO_MEDIDO
    linha("Semântica", antes, f_lin, depois, f_mod)

    # 8 · consumo
    paineis = sorted((codigo / "src").glob("*.lvdash.json")) if (codigo / "src").exists() else []
    paineis += sorted((codigo / "src" / "sustentacao").glob("*.lvdash.json")) if (codigo / "src" / "sustentacao").exists() else []
    if lin is not None:
        antes = f"{len(lin.get('genie') or [])} espaços Genie e nenhum painel sobre as bases"
    else:
        antes = NAO_MEDIDO
    if gen:
        ok = sum(1 for g in gen if g.get("acertou"))
        espacos = sorted({g.get("espaco") for g in gen})
        depois = (f"{len(espacos)} espaços Genie, {ok} de {len(gen)} perguntas certas na avaliação ({_pct(ok, len(gen))}); "
                  f"{len(paineis)} painéis AI/BI")
        f_gen = rel(specs / "genie" / "avaliacao.json")
    else:
        depois, f_gen = NAO_MEDIDO, None
    linha("Consumo", antes, f_lin, depois, f_gen)

    # 9 · operação
    if tabs:
        escritas = sum(len((t.get("metadados") or {}).get("escrita_por") or []) for t in tabs)
        antes = f"nenhum job do domínio; {escritas} escritas registradas nas bases"
    else:
        antes = NAO_MEDIDO
    if sus and sus.get("linha_base_carga"):
        lb = next((x for x in sus["linha_base_carga"] if x.get("tarefa") == "(job inteiro)"), sus["linha_base_carga"][0])
        ult = (sus.get("ultima_execucao_carga") or [{}])[0]
        depois = (f"job {lb['job']} com {lb['execucoes_base']} execuções na linha de base, mediana de "
                  f"{lb['mediana_min'].replace('.', ',')} min, meta às {ult.get('hora_meta') or '?'} e alerta de atraso")
        f_sus = rel(specs / "sustentacao_conferencia.json")
    else:
        depois, f_sus = NAO_MEDIDO, None
    linha("Operação", antes, f_desc, depois, f_sus)
    # 10 · plano por módulos (P50): a dimensão de um módulo que o dono deixou fora não conta como ganho nem como falta
    plano = _ler(specs, "plano.json")
    if plano:
        sys.path.insert(0, str(RAIZ / "governanca"))
        import modulos
        mods = {m["id"]: m for m in modulos.carregar()}
        dentro = {d for i in plano.get("ordem", []) for d in mods[i].get("antes_depois", [])}
        fora = {d for i in plano.get("fora", []) for d in mods[i].get("antes_depois", [])} - dentro
        for r in out:
            if r["dimensao"] in fora:
                r.update(depois=FORA_DO_PLANO, fonte_depois=rel(specs / "plano.json"))
    return out


def documento(nome, titulo, rows, data):
    medidas = sum(1 for r in rows if r["antes"] != NAO_MEDIDO and r["depois"] not in (NAO_MEDIDO, FORA_DO_PLANO))
    fora = sum(1 for r in rows if r["depois"] == FORA_DO_PLANO)
    md = [f"# Antes × depois do framework · {titulo}", "",
          f"> Gerado por `governanca/antes_depois.py gerar --dominio {nome}` em {data} (E9, P49). Não edite: rode de",
          "> novo. Cada número sai do arquivo citado na linha, gravado pelas etapas E0 a E8; \"não medido\" quer dizer que",
          "> a etapa ainda não gravou a evidência. Só apelidos (R10).", "",
          f"{medidas} de {len(rows)} dimensões medidas dos dois lados" + (f"; {fora} fora do plano por módulos (`plano.json`, P50)" if fora else "") + ".", "",
          "| Dimensão | Antes (base bruta) | Depois (com o framework) | Fontes |", "|---|---|---|---|"]
    for r in rows:
        fontes = " · ".join(f"`{f}`" for f in (r["fonte_antes"], r["fonte_depois"]) if f) or "—"
        md.append(f"| {r['dimensao']} | {r['antes']} | {r['depois']} | {fontes} |")
    md += ["", "## Como ler", "",
           "- O **antes** é a base como chegou, lida pela descoberta (E1) e pela linhagem (E0), antes de qualquer objeto",
           "  novo. O **depois** é o que está no catálogo de destino depois da E8.",
           "- O que esta tabela não mede: custo (veja a FinOps do domínio), tempo de quem analisa e a leitura do cliente.",
           "  Ganho de negócio entra só com o número do negócio, nunca estimado.",
           "- Para a apresentação (P48), use esta tabela como fonte do slide de antes × depois e cite este arquivo.", ""]
    return "\n".join(md)


def _dominio(argv):
    nome = argv[argv.index("--dominio") + 1] if "--dominio" in argv else "piloto_credito"
    if nome not in DOMINIOS:
        sys.exit(f"antes × depois vale para domínios aplicados pelo spec: {', '.join(DOMINIOS)} (pedido: {nome})")
    return nome, DOMINIOS[nome]


def cmd_gerar(argv, gravar=True):
    import datetime
    nome, d = _dominio(argv)
    rows = linhas(d["specs"], d["codigo"])
    data = datetime.date.today().isoformat()
    js = {"dominio": nome, "gerado_em": data, "linhas": rows}
    md = documento(nome, d["titulo"], rows, data)
    if gravar:
        (d["specs"] / "antes_depois.json").write_text(json.dumps(js, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (d["specs"] / "ANTES_DEPOIS.md").write_text(md, encoding="utf-8")
        for r in rows:
            print(f"  {r['dimensao']:<15} {r['antes'][:55]:<55} → {r['depois'][:60]}")
        print(f"gravado: {(d['specs'] / 'ANTES_DEPOIS.md').relative_to(RAIZ)}")
    return rows


CAMPOS_EXCECAO = ("dimensao", "motivo", "aprovado_por", "data")


def excecoes_e9(pasta):
    """Dimensões que o dono aceitou fechar sem medição (N81), em `specs/<base>/excecoes_e9.yml`: lista de itens com
    dimensao, motivo, aprovado_por e data. Sem o arquivo, nenhuma exceção."""
    arq = pathlib.Path(pasta) / "excecoes_e9.yml"
    if not arq.exists():
        return []
    import yaml
    return yaml.safe_load(arq.read_text(encoding="utf-8")) or []


def contagens_impossiveis(rs):
    """Resultados que não respeitam 0 ≤ reprovadas ≤ avaliadas, com números inteiros (reavaliação de 20/12)."""
    def possivel(r):
        a, b = r.get("avaliadas"), r.get("reprovadas")
        return type(a) is int and type(b) is int and 0 <= b <= a
    return [f"{r.get('base')}.{r.get('regra')} v{r.get('versao')}: {r.get('reprovadas')} reprovadas em {r.get('avaliadas')} avaliadas"
            for r in rs if not possivel(r)]


def regras_sem_medida(ymls, rs):
    """Regras do catálogo sem medição correspondente na execução (reavaliação de 14/12).

    Cada regra de cada base (o arquivo regras/<base>.yml) precisa de ao menos um resultado com a mesma base, o mesmo
    identificador, uma versão aprovada declarada no catálogo e linhas avaliadas (> 0). Não se exige a versão "vigente
    na execução": a vigência segue a data do dado (P41), e uma versão nova com 0 linhas na janela é legítima se outra
    versão da mesma regra mediu as linhas.
    """
    medidas = {(str(r.get("base")), str(r.get("regra")), str(r.get("versao"))) for r in rs if (r.get("avaliadas") or 0) > 0}
    faltam = []
    for p in ymls:
        for r in (_yaml(p).get("regras") or []):
            versoes = {str(v.get("versao")) for v in (r.get("versoes") or []) if v.get("status") == "aprovada"}
            if not any((p.stem, str(r.get("regra_id")), v) in medidas for v in versoes):
                faltam.append(f"{p.stem}.{r.get('regra_id')}")
    return faltam


def sem_cobertura(nao_medidas, excecoes):
    """N81: o E9 só fecha se toda dimensão do plano foi medida ou tem exceção aprovada, com os quatro campos."""
    falhas = [f"exceção incompleta (faltam {', '.join(c for c in CAMPOS_EXCECAO if not e.get(c))}): {e.get('dimensao', '?')}"
              for e in excecoes if not all(e.get(c) for c in CAMPOS_EXCECAO)]
    aceitas = {e["dimensao"] for e in excecoes if all(e.get(c) for c in CAMPOS_EXCECAO)}
    falhas += [f"dimensão do plano sem medição e sem exceção aprovada pelo dono: {d}" for d in nao_medidas
               if d not in aceitas]
    return falhas


def sem_medida(rows):
    """(não medidas, fora do plano). Fora do plano conta uma vez só, mesmo com o antes não medido (reavaliação de 10/12:
    a mesma dimensão entrava nas duas listas e o resumo dava "-1 de 9")."""
    fora = [r["dimensao"] for r in rows if r["depois"] == FORA_DO_PLANO]
    nao = [r["dimensao"] for r in rows if NAO_MEDIDO in (r["antes"], r["depois"]) and r["dimensao"] not in fora]
    return nao, fora


def cmd_checar(argv):
    nome, d = _dominio(argv)
    gravado = _ler(d["specs"], "antes_depois.json")
    if gravado is None:
        sys.exit("falta antes_depois.json: rode `gerar` (E9)")
    atual = cmd_gerar(argv, gravar=False)
    falhas = []
    if gravado["linhas"] != atual:
        falhas.append("o antes × depois gravado não bate com as evidências de hoje: rode `gerar` de novo")
    for r in atual:
        for f in (r["fonte_antes"], r["fonte_depois"]):
            if f and not (RAIZ / f).exists():
                falhas.append(f"fonte citada não existe: {f}")
    nao, fora = sem_medida(atual)
    falhas += sem_cobertura(nao, excecoes_e9(d["specs"]))
    falhas += [f"contagem impossível em qualidade_conferencia.json: {c}"
               for c in contagens_impossiveis((_ler(d["specs"], "qualidade_conferencia.json") or {}).get("regras") or [])]
    print(f"{len(atual) - len(nao) - len(fora)} de {len(atual)} dimensões medidas" + (f"; sem medida: {', '.join(nao)}" if nao else "")
          + (f"; fora do plano (P50): {', '.join(fora)}" if fora else ""))
    for f in falhas:
        print("FALHA", f)
    sys.exit(1 if falhas else 0)


def _saida_do_checar(rows, gravadas=None, medicao=None):
    """Código de saída do `checar` com estas linhas como as evidências de hoje (só no testar)."""
    import contextlib
    import io
    import tempfile
    global linhas
    real = linhas
    with tempfile.TemporaryDirectory() as tmp:
        pasta = pathlib.Path(tmp)
        (pasta / "antes_depois.json").write_text(json.dumps({"linhas": rows if gravadas is None else gravadas}), encoding="utf-8")
        if medicao:
            (pasta / "qualidade_conferencia.json").write_text(json.dumps(medicao), encoding="utf-8")
        DOMINIOS["_teste"] = {"specs": pasta, "codigo": pasta, "titulo": "teste"}
        linhas = lambda *_: rows  # noqa: E731
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                cmd_checar(["--dominio", "_teste"])
        except SystemExit as e:
            return e.code
        finally:
            linhas = real
            del DOMINIOS["_teste"]
    return None


def cmd_testar(_argv):
    import tempfile
    casos = []
    with tempfile.TemporaryDirectory() as tmp:
        vazio = pathlib.Path(tmp)
        rows = linhas(vazio, vazio)
        casos.append(("sem nenhuma evidência, toda linha diz não medido e não cita fonte",
                      all(r["antes"] == NAO_MEDIDO and r["depois"] == NAO_MEDIDO and not r["fonte_antes"]
                          and not r["fonte_depois"] for r in rows)))
        (vazio / "descoberta.json").write_text(json.dumps({"tabelas": [
            {"tabela": "origem_x", "linhas": 10, "chave": ["id"], "metadados": {"pk": [], "descricao": None, "tags": {},
             "escrita_por": [], "colunas": [{"coluna": "id", "descricao": None, "pessoal": False}]},
             "incoerencias": [{"regra": "r", "linhas": 2}], "nulos_chave": {"id": 1}}],
            "relacoes": []}), encoding="utf-8")
        rows = linhas(vazio, vazio)
        base = next(r for r in rows if r["dimensao"] == "Base e camadas")
        casos.append(("com só a descoberta, o antes é medido e o depois não", base["antes"].startswith("1 bases")
                      and base["depois"] == NAO_MEDIDO))
        chaves = next(r for r in rows if r["dimensao"] == "Chaves")
        casos.append(("chave achada nos dados não conta como declarada", "0 de 1 bases com chave declarada; 1 com" in chaves["antes"]))
        qual = next(r for r in rows if r["dimensao"] == "Qualidade")
        casos.append(("incoerências e chaves nulas somadas no antes", "1 incoerências" in qual["antes"] and "1 chaves nulas" in qual["antes"]))
        pes = next(r for r in rows if r["dimensao"] == "Dado pessoal")
        casos.append(("descoberta antiga, sem tags de coluna: o antes não inventa zero marcadas (N61)",
                      "não foi lida" in pes["antes"]))
        casos.append(("sem a contagem de linhas distintas, o antes diz violações e que as linhas não foram medidas (N60)",
                      "2 violações; as linhas distintas não foram medidas" in qual["antes"]))
        d = json.loads((vazio / "descoberta.json").read_text(encoding="utf-8"))
        d["tabelas"][0]["incoerencias"].append({"regra": "s", "linhas": 2})
        d["tabelas"][0]["linhas_com_incoerencia"] = 2   # as duas regras nas mesmas 2 linhas
        (vazio / "descoberta.json").write_text(json.dumps(d), encoding="utf-8")
        qual2 = next(r for r in linhas(vazio, vazio) if r["dimensao"] == "Qualidade")
        casos.append(("duas regras nas mesmas linhas: 4 violações em 2 linhas distintas (N60)",
                      "4 violações em 2 linhas distintas" in qual2["antes"]))
        d["tabelas"][0]["colunas"] = [{"coluna": "campo_x", "pessoal": False, "tags": ["dado_pessoal"]},
                                      {"coluna": "id", "pessoal": False, "tags": []}]
        (vazio / "descoberta.json").write_text(json.dumps(d), encoding="utf-8")
        pes2 = next(r for r in linhas(vazio, vazio) if r["dimensao"] == "Dado pessoal")
        casos.append(("coluna com a tag dado_pessoal só na coluna conta 1 marcada (N61)", "1 marcadas" in pes2["antes"]))
        (vazio / "plano.json").write_text(json.dumps({"ordem": ["nucleo", "regras", "antes_depois"],
                                                      "fora": ["medalhao", "governanca", "genie", "paineis"]}), encoding="utf-8")
        rows = {r["dimensao"]: r for r in linhas(vazio, vazio)}
        casos.append(("com plano por módulos, a dimensão de módulo fora do plano diz fora do plano e a do plano não",
                      rows["Descrição"]["depois"] == rows["Consumo"]["depois"] == FORA_DO_PLANO
                      and rows["Qualidade"]["depois"] != FORA_DO_PLANO and rows["Chaves"]["depois"] == NAO_MEDIDO))
        nao, fora = sem_medida(list(rows.values()))
        casos.append(("dimensão fora do plano com o antes não medido conta uma vez só (reavaliação de 10/12)",
                      not set(nao) & set(fora) and len(nao) + len(fora) <= len(rows)))
        # reavaliação de 10/12 (v1.6.1): regra configurada não é qualidade medida
        (vazio / "regras").mkdir()
        (vazio / "regras" / "origem_x.yml").write_text("regras: []\n", encoding="utf-8")
        q = lambda: next(r for r in linhas(vazio, vazio) if r["dimensao"] == "Qualidade")["depois"]  # noqa: E731
        casos.append(("YAML com regras: [] não mede qualidade", q() == NAO_MEDIDO))
        (vazio / "regras" / "origem_x.yml").write_text(
            "regras:\n  - regra_id: id_nulo\n    tipo: erro\n  - regra_id: valor_negativo\n    tipo: aviso\n", encoding="utf-8")
        casos.append(("regras no YAML sem prova de execução: não medido", q() == NAO_MEDIDO))
        (vazio / "regras" / "origem_x.yml").write_text(
            "regras:\n  - regra_id: id_nulo\n    tipo: erro\n    versoes:\n      - versao: 1\n        status: aprovada\n"
            "  - regra_id: valor_negativo\n    tipo: aviso\n    versoes:\n      - versao: 1\n        status: aprovada\n"
            "      - versao: 2\n        status: aprovada\n", encoding="utf-8")
        exe = {"executado_em": "2026-12-11T10:00:00Z",
               "regras": [{"base": "origem_x", "regra": "id_nulo", "versao": "1", "avaliadas": 10, "reprovadas": 3}]}
        (vazio / "qualidade_conferencia.json").write_text(json.dumps(exe), encoding="utf-8")
        casos.append(("execução sem uma das regras do YAML: não medido", q() == NAO_MEDIDO))
        for errado, nome in (({"base": "origem_y"}, "outra base"), ({"versao": "9"}, "versão que o catálogo não declara"),
                             ({"avaliadas": 0}, "zero linhas avaliadas")):
            exe["regras"][1:] = [{"base": "origem_x", "regra": "valor_negativo", "versao": "1", "avaliadas": 10,
                                  "reprovadas": 0, **errado}]
            (vazio / "qualidade_conferencia.json").write_text(json.dumps(exe), encoding="utf-8")
            casos.append((f"reavaliação de 14/12: mesmo identificador com {nome} não mede", q() == NAO_MEDIDO))
        yml = vazio / "regras" / "origem_x.yml"
        aprovadas = yml.read_text(encoding="utf-8")
        yml.write_text(aprovadas + "      - versao: 3\n        status: proposta\n", encoding="utf-8")
        exe["regras"][1:] = [{"base": "origem_x", "regra": "valor_negativo", "versao": "3", "avaliadas": 10, "reprovadas": 0}]
        (vazio / "qualidade_conferencia.json").write_text(json.dumps(exe), encoding="utf-8")
        casos.append(("execução só de versão proposta, que o dono não aprovou, não mede", q() == NAO_MEDIDO))
        yml.write_text(aprovadas, encoding="utf-8")
        exe["regras"][1:] = [{"base": "origem_x", "regra": "valor_negativo", "versao": "2", "avaliadas": 0, "reprovadas": 0},
                             {"base": "origem_x", "regra": "valor_negativo", "versao": "1", "avaliadas": 10, "reprovadas": 0}]
        (vazio / "qualidade_conferencia.json").write_text(json.dumps(exe), encoding="utf-8")
        casos.append(("execução com todas as regras do YAML: medido, com a data da execução",
                      "2 regras versionadas" in q() and "1 de 3 checagens reprovaram" in q() and "2026-12-11" in q()))
        # reavaliação de 20/12: contagem impossível não é medição, em nenhuma linha do resultado
        def com(**troca):
            certo = {"base": "origem_x", "regra": "valor_negativo", "versao": "1", "avaliadas": 10, "reprovadas": 0}
            exe["regras"][1:] = [certo, {**certo, "versao": "2", **troca}]
            (vazio / "qualidade_conferencia.json").write_text(json.dumps(exe), encoding="utf-8")
            return q()
        for troca, nome in (({"avaliadas": 1, "reprovadas": 2}, "2 reprovações em 1 avaliada"), ({"reprovadas": -1}, "reprovadas negativas"),
                            ({"avaliadas": -1, "reprovadas": -1}, "avaliadas negativas"), ({"avaliadas": 0, "reprovadas": 1}, "reprovação sem linha avaliada"),
                            ({"reprovadas": None}, "reprovadas em branco"), ({"reprovadas": "1"}, "contagem em texto"), ({"reprovadas": True}, "verdadeiro no lugar do número")):
            casos.append((f"reavaliação de 20/12: {nome} não mede", com(**troca) == NAO_MEDIDO))
        casos.append(("todas as linhas reprovadas (1 em 1) é contagem possível", com(avaliadas=1, reprovadas=1) != NAO_MEDIDO))
        casos.append(("checar: contagem impossível sai com 1, mesmo com a dimensão aceita sem medição", _saida_do_checar(
            [{"dimensao": "Consumo", "antes": "a", "depois": "b", "fonte_antes": None, "fonte_depois": None}],
            medicao={"regras": [{"base": "origem_x", "regra": "r", "versao": "1", "avaliadas": 1, "reprovadas": 2}]}) == 1))
    nome, d = "piloto_credito", DOMINIOS["piloto_credito"]
    if (d["specs"] / "descoberta.json").exists():
        rows = linhas(d["specs"], d["codigo"])
        casos.append(("no piloto, as 9 dimensões têm os dois lados medidos",
                      len(rows) == 9 and all(NAO_MEDIDO not in (r["antes"], r["depois"]) for r in rows)))
        texto = json.dumps(rows, ensure_ascii=False)
        try:
            sys.path.insert(0, str(RAIZ / "governanca"))
            import apelidos
            mapa = apelidos.carregar_mapa()
        except (ImportError, SystemExit, FileNotFoundError):
            mapa = {}
        sem_real = apelidos.anonimizar(texto, mapa) == texto if mapa else True
        casos.append(("no piloto, nenhum nome real aparece (só apelidos; com o mapa local, quando existe)",
                      "origem_" in texto and sem_real))
    ex = {"dimensao": "Consumo", "motivo": "sem painel nesta fase", "aprovado_por": "dono", "data": "2026-12-08"}
    casos.append(("N81: dimensão sem medição e sem exceção falha o fechamento",
                  sem_cobertura(["Consumo"], []) == ["dimensão do plano sem medição e sem exceção aprovada pelo dono: Consumo"]))
    casos.append(("N81: exceção aprovada com os quatro campos libera a dimensão", sem_cobertura(["Consumo"], [ex]) == []))
    casos.append(("N81: exceção sem aprovação não vale", len(sem_cobertura(["Consumo"], [{**ex, "aprovado_por": ""}])) == 2))
    casos.append(("N81: tudo medido fecha", sem_cobertura([], []) == []))
    # o comando checar é o que fecha o E9: cada trava dele, sozinha, tem de dar código de saída 1
    boa = {"dimensao": "Consumo", "antes": "a", "depois": "b", "fonte_antes": "README.md", "fonte_depois": "README.md"}
    casos.append(("checar: tudo medido, gravado em dia e com fonte sai com 0", _saida_do_checar([boa]) == 0))
    casos.append(("checar: dimensão sem medição e sem exceção sai com 1",
                  _saida_do_checar([{**boa, "depois": NAO_MEDIDO, "fonte_depois": None}]) == 1))
    casos.append(("checar: gravado diferente das evidências de hoje sai com 1",
                  _saida_do_checar([boa], gravadas=[{**boa, "depois": "c"}]) == 1))
    casos.append(("checar: fonte citada que não existe sai com 1",
                  _saida_do_checar([{**boa, "fonte_depois": "specs/nao_existe.json"}]) == 1))
    ok = sum(1 for _, c in casos if c)
    for nome_caso, c in casos:
        print(("ok    " if c else "FALHA ") + nome_caso)
    print(f"{ok}/{len(casos)}")
    sys.exit(0 if ok == len(casos) else 1)


if __name__ == "__main__":
    cmds = {"gerar": cmd_gerar, "checar": cmd_checar, "testar": cmd_testar}
    if len(sys.argv) < 2 or sys.argv[1] not in cmds:
        sys.exit(__doc__)
    cmds[sys.argv[1]](sys.argv[2:])
