"""Exporta para o repositório os históricos que o código não recria (item N21 do loop noturno).

As tabelas de histórico (sonda, conformidade, chaves, triagem e as métricas do DQX Studio) acumulam um dia por vez e não
nascem de nenhum gerador: se o workspace se perder, elas se perdem junto. Este script grava, uma vez por semana, um CSV
de cada uma em historicos/AAAA-MM-DD/, só com as colunas da lista fixa abaixo.

Regras (do item N21 e do inventário de 30/11 em noturno/noites/2026-11-30.md):
- só as 6 tabelas e as colunas listadas em TABELAS; nunca dq_quarantine_records (row_data tem CPF e e-mail),
  dq_profiling_results (summary_json pode trazer valores), tabelas internas do app nem coluna com a tag dado_pessoal;
- de dq_validation_runs saem as colunas de usuário (requesting_user, canceled_by) e as que podem trazer valores do dado
  (sample_invalid_json, error_summary_json, error_message, checks_json);
- incremental por dia completo: cada exportação leva os dias de [fim da anterior, hoje), pela coluna de data de cada
  tabela. A primeira leva tudo antes de hoje. Rodar de novo no mesmo dia regrava a mesma pasta (idempotente);
- o catálogo de outro domínio (schemas com a tag domain de um domínio de governanca/dominios.py que tem apelido) sai
  com o apelido, nunca com o nome real (R10): a sonda das views e as chaves gravam o nome do catálogo (T7.3 do C08).
  A troca lê a tag pelo SQL, sem o mapa local, que não existe no clone da tarefa da nuvem;
- antes de gravar, recusa coluna com tag dado_pessoal, texto com cara de e-mail ou CPF e pasta com 1 MB ou mais;
- o lote nasce numa pasta .parcial e é conferido lá; só o lote aprovado entra, trocando a pasta inteira. Lote reprovado
  não vira pasta datada, e a próxima exportação continua do mesmo ponto. Troca interrompida devolve o lote antigo
  (N42, L102, L119);
- uma exportação por vez: a trava historicos/.exportar.trava segura a recuperação, o cálculo da retomada, a gravação e a
  troca; cada execução grava na sua própria pasta .parcial (nome único) e assina o lote no manifesto (id da execução e
  sha256 de cada CSV). O conferir reprova lote cujos CSVs não são os da execução do manifesto (N67).

Uso:
  python3 governanca/exportar_historicos.py exportar      # grava historicos/<hoje>/ e o manifesto
  python3 governanca/exportar_historicos.py exportar AAAA-MM-DD   # só os dias antes dessa data, em historicos/<data>/:
                                                          # divide em dois um lote que passou de 1 MB (semana pulada)
  python3 governanca/exportar_historicos.py conferir      # confere a última pasta (tamanho, padrões, manifesto)
"""
import contextlib
import csv
import datetime
import hashlib
import io
import json
import shutil
import pathlib
import re
import sys
import tempfile
import uuid

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
from sql_util import CotaEsgotada, executar  # noqa: E402

PASTA = RAIZ / "historicos"
LIMITE_BYTES = 1_000_000

# tabela: (colunas exportadas, coluna de data que decide o dia[, filtro extra])
TABELAS = {
    "pos_venda.conformidade.chaves_unicas": (
        ["verificado_em", "tabela", "colunas", "origem_chave", "linhas", "distintas", "repetidas", "unica", "erro"],
        "verificado_em"),
    "pos_venda.conformidade.historico": (
        ["registrado_em", "regra_id", "dimensao", "regra", "aplicavel", "conformes", "falhas", "pct_conforme", "meta_pct",
         "situacao"],
        "registrado_em"),
    "pos_venda.conformidade.sonda_views": (
        ["sondado_em", "catalogo", "esquema", "ativo", "tipo", "responde", "erro"],
        "sondado_em"),
    "pos_venda.regras.triagem_regras": (
        ["triagem_id", "regra_id", "versao", "periodo_de", "periodo_ate", "classificacao", "decisao", "acao", "dono",
         "registrado_em"],
        "registrado_em"),
    "main.dqx_studio.dq_metrics": (
        ["run_id", "run_name", "input_location", "output_location", "quarantine_location", "checks_location",
         "rule_set_fingerprint", "metric_name", "metric_value", "run_time", "error_column_name", "warning_column_name",
         "user_metadata"],
        "run_time",
        # check_metrics é um JSON por regra de até 20 kB por linha: fica fora pelo tamanho; os totais da execução ficam
        "metric_name <> 'check_metrics'"),
    "main.dqx_studio.dq_validation_runs": (
        ["run_id", "source_table_fqn", "view_fqn", "sample_size", "total_rows", "valid_rows", "invalid_rows", "error_rows",
         "warning_rows", "status", "updated_at", "run_type", "job_run_id", "rule_set_fingerprint", "created_at"],
        "created_at"),
}
PROIBIDAS = {"main.dqx_studio.dq_quarantine_records", "main.dqx_studio.dq_profiling_results"}
COLUNAS_PROIBIDAS = {"requesting_user", "canceled_by", "sample_invalid_json", "error_summary_json", "error_message",
                     "checks_json", "row_data", "summary_json"}
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}")
# 11 dígitos soltos ou CPF formatado; dígitos colados a letras (hash, fingerprint) não contam
CPF = re.compile(r"(?<![0-9A-Za-z])(\d{3}\.\d{3}\.\d{3}-\d{2}|\d{11})(?![0-9A-Za-z])")


# IDs numéricos do Databricks (execução de job) podem ter 11 dígitos e não são CPF: ficam fora do teste de padrão
SEM_PADRAO = {"job_run_id"}


def suspeitas(cols, linhas):
    """Colunas com célula que parece e-mail ou CPF (o teste é por célula, fora as colunas de SEM_PADRAO)."""
    return sorted({c for r in linhas for c, v in zip(cols, r) if c not in SEM_PADRAO and v and (EMAIL.search(v) or CPF.search(v))})


def sql(s):
    estado, erro, linhas = executar(s)
    if estado != "SUCCEEDED":
        raise RuntimeError(f"{s[:100]}... -> {estado}: {erro[:300]}")
    return linhas


def pastas():
    return sorted(p for p in PASTA.glob("????-??-??") if p.is_dir() and (p / "manifesto.json").exists())


def validar_lista():
    assert not PROIBIDAS & set(TABELAS), "tabela proibida na lista"
    for t, (cols, data, *_) in TABELAS.items():
        assert data in cols, f"{t}: a coluna de data {data} tem de ser exportada"
        assert not COLUNAS_PROIBIDAS & set(cols), f"{t}: coluna proibida {COLUNAS_PROIBIDAS & set(cols)}"


def checar_tags():
    """Recusa exportar coluna marcada como dado pessoal (a marcação segue o dado, L55)."""
    for t, (cols, *_) in TABELAS.items():
        cat, sch, nome = t.split(".")
        marcadas = sql(f"""SELECT column_name FROM {cat}.information_schema.column_tags
WHERE schema_name = '{sch}' AND table_name = '{nome}' AND tag_name = 'dado_pessoal'""")
        ruins = {r["column_name"] for r in marcadas} & set(cols)
        if ruins:
            sys.exit(f"{t}: colunas com a tag dado_pessoal na lista: {sorted(ruins)}")


def expressao(col, tipos):
    tipo = tipos.get(col, "")
    if tipo.startswith(("ARRAY", "MAP", "STRUCT")):
        return f"to_json(`{col}`) AS `{col}`"
    return f"CAST(`{col}` AS STRING) AS `{col}`"


def _anterior(destino):
    return destino.parent / f".{destino.name}.anterior"


def interrompidas():
    """Lotes guardados em .anterior cuja pasta do dia sumiu: a troca parou no meio."""
    return sorted(a for a in PASTA.glob(".????-??-??.anterior") if not (PASTA / a.name[1:-len(".anterior")]).exists())


def recuperar():
    """Termina a publicação que parou: o lote antigo volta se a pasta do dia sumiu; se a troca chegou ao fim, o
    .anterior é só sobra. Pasta .parcial é sempre sobra de uma exportação que não terminou."""
    for a in sorted(PASTA.glob(".????-??-??.anterior")):
        destino = PASTA / a.name[1:-len(".anterior")]
        if destino.exists():
            shutil.rmtree(a)
        else:
            a.replace(destino)
            print(f"publicação interrompida de {destino.name}: o lote anterior voltou inteiro")
    for p in PASTA.glob(".*.parcial"):
        shutil.rmtree(p, ignore_errors=True)


def publicar(parcial, destino):
    """Troca a pasta inteira, nunca arquivo por arquivo: o lote antigo vai para .anterior, o novo entra e o antigo sai.
    Se a troca para no meio, o lote antigo volta aqui ou no recuperar() da próxima execução (N42, L102)."""
    anterior = _anterior(destino)
    if destino.exists():
        destino.replace(anterior)
    try:
        parcial.replace(destino)
    except BaseException:
        if anterior.exists() and not destino.exists():
            try:
                anterior.replace(destino)
            except OSError:
                pass   # o .anterior fica; o conferir reprova e a próxima exportação devolve o lote
        shutil.rmtree(parcial, ignore_errors=True)
        raise
    shutil.rmtree(anterior, ignore_errors=True)


@contextlib.contextmanager
def trava():
    """Uma exportação por vez no repositório (N67). A trava cobre a recuperação (que apaga pastas .parcial), a data de
    retomada (lida do último lote) e a troca; duas exportações juntas esperam uma pela outra em vez de misturar lotes."""
    PASTA.mkdir(parents=True, exist_ok=True)
    with open(PASTA / ".exportar.trava", "a+") as f:
        try:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
        except ImportError:   # Windows
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
        yield


def assinatura(arquivo):
    return hashlib.sha256(arquivo.read_bytes()).hexdigest()


def ler_data(texto, hoje=None):
    """A data do lote pedida na linha de comando: depois da última pasta e nunca no futuro (dia incompleto)."""
    hoje = hoje or datetime.date.today()
    try:
        dia = datetime.date.fromisoformat(texto)
    except ValueError:
        sys.exit(f"data inválida: {texto} (use AAAA-MM-DD)")
    if dia > hoje:
        sys.exit(f"{dia} está no futuro: o lote só leva dias completos, até {hoje}")
    ultima = pastas()[-1].name if pastas() else ""
    if dia.isoformat() < ultima:
        sys.exit(f"{dia} é antes do último lote ({ultima}): regravar um lote antigo misturaria os períodos")
    return dia


def cmd_exportar(hoje=None):
    validar_lista()
    checar_tags()
    with trava():
        return _exportar(hoje)


def _exportar(hoje):
    recuperar()
    hoje = hoje or datetime.date.today()
    anteriores = [p for p in pastas() if p.name < hoje.isoformat()]
    de = json.loads((anteriores[-1] / "manifesto.json").read_text())["ate_exclusivo"] if anteriores else None
    destino = PASTA / hoje.isoformat()
    # grava numa pasta temporária e confere lá: uma falha no meio (página do resultado que não veio, cota) ou um lote
    # reprovado não deixa lote misturado nem manifesto novo, e a data de retomada não avança (02/12, achado 4; N42)
    # nome único por execução: duas exportações nunca gravam na mesma pasta (N67)
    parcial = pathlib.Path(tempfile.mkdtemp(prefix=f".{hoje.isoformat()}.", suffix=".parcial", dir=PASTA))
    try:
        total = exportar_tabelas(parcial, manifesto_base(de, hoje), de, hoje)
        tamanho, erros = conferir_pasta(parcial)
    except BaseException:
        shutil.rmtree(parcial, ignore_errors=True)
        raise
    if erros:
        shutil.rmtree(parcial, ignore_errors=True)
        for e in erros:
            print("ERRO ", e)
        print(f"lote de {hoje.isoformat()} reprovado ({tamanho / 1000:.1f} kB): nada publicado; a próxima exportação "
              f"continua de {de or 'o início'}")
        if tamanho >= LIMITE_BYTES:
            print("lote grande demais: divida o período com exportar AAAA-MM-DD (uma data no meio) e depois exportar")
        return 1
    publicar(parcial, destino)
    print(f"{PASTA.name}/{destino.name}: {total / 1000:.1f} kB")
    return cmd_conferir()


def manifesto_base(de, hoje):
    return {"gerado_por": "governanca/exportar_historicos.py", "execucao": uuid.uuid4().hex, "de": de,
            "ate_exclusivo": hoje.isoformat(),
            "regra": "dias completos de [de, ate_exclusivo) pela coluna de data; de = null na primeira exportação",
            "tabelas": {}}


def catalogos_com_apelido():
    """{catálogo real: apelido} dos domínios com apelido, achados pela tag domain dos schemas (sem o mapa local)."""
    from dominios import DOMINIOS
    por_tag = {d["tag_domain"]: d["apelido"] for d in DOMINIOS.values() if d.get("tag_domain") and d.get("apelido")}
    if not por_tag:
        return {}
    lista = ", ".join(f"'{x}'" for x in sorted(por_tag))
    linhas = sql(f"SELECT DISTINCT catalog_name, tag_value FROM system.information_schema.schema_tags "
                 f"WHERE tag_name = 'domain' AND tag_value IN ({lista})")
    return {r["catalog_name"]: por_tag[r["tag_value"]] for r in linhas}


def trocar_catalogos(texto, troca):
    """Troca o nome real de cada catálogo pelo apelido, só como palavra inteira (R10)."""
    for real, apelido in sorted(troca.items(), key=lambda p: -len(p[0])):
        texto = re.sub(rf"(?<![A-Za-z0-9_]){re.escape(real)}(?![A-Za-z0-9_])", apelido, texto, flags=re.IGNORECASE)
    return texto


def exportar_tabelas(destino, manifesto, de, hoje):
    total = 0
    troca = catalogos_com_apelido()
    for t, (cols, data, *extra) in TABELAS.items():
        cat, sch, nome = t.split(".")
        tipos = {r["column_name"]: r["data_type"] for r in sql(
            f"SELECT column_name, data_type FROM {cat}.information_schema.columns WHERE table_schema = '{sch}' AND table_name = '{nome}'")}
        faltam = [c for c in cols if c not in tipos]
        if faltam:
            sys.exit(f"{t}: colunas sumiram da tabela: {faltam}")
        filtro = f"to_date(`{data}`) < DATE'{hoje.isoformat()}'" + (f" AND to_date(`{data}`) >= DATE'{de}'" if de else "") + "".join(f" AND {e}" for e in extra)
        linhas = sql(f"SELECT {', '.join(expressao(c, tipos) for c in cols)} FROM {t} WHERE {filtro} ORDER BY `{data}`, 1")
        valores = [[r.get(c) if r.get(c) is not None else "" for c in cols] for r in linhas]
        ruins = suspeitas(cols, valores)
        if ruins:
            sys.exit(f"{t}: texto com cara de e-mail ou CPF nas colunas {ruins}; nada foi gravado desta tabela")
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(cols)
        w.writerows(valores)
        texto = trocar_catalogos(buf.getvalue(), troca)
        arquivo = destino / f"{nome}.csv"
        arquivo.write_text(texto, encoding="utf-8")
        total += len(texto.encode("utf-8"))
        manifesto["tabelas"][t] = {"arquivo": arquivo.name, "linhas": len(linhas), "coluna_data": data, "colunas": cols,
                                   "filtro": " AND ".join(extra) or None, "sha256": assinatura(arquivo)}
        print(f"{len(linhas):6} linhas  {nome}")
    (destino / "manifesto.json").write_text(json.dumps(manifesto, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return total


def conferir_pasta(p):
    """(tamanho, erros) de um lote: limite de tamanho, as 6 tabelas, linhas e colunas contra o manifesto e padrões."""
    m = json.loads((p / "manifesto.json").read_text())
    erros = []
    tamanho = sum(f.stat().st_size for f in p.iterdir())
    if tamanho >= LIMITE_BYTES:
        erros.append(f"{p.name.strip('.').removesuffix('.parcial')}: {tamanho} bytes, acima de {LIMITE_BYTES}")
    if set(m["tabelas"]) != set(TABELAS):
        erros.append("o manifesto não tem as 6 tabelas da lista")
    # N67: os CSVs são os da execução do manifesto (lotes anteriores ao N67 não têm assinatura e ficam como estão)
    assinados = [i for i in m["tabelas"].values() if "sha256" in i]
    if assinados and (not m.get("execucao") or len(assinados) != len(m["tabelas"])):
        erros.append("manifesto com assinatura pela metade: não dá para provar que os CSVs são de uma execução só")
    sobras = sorted({f.name for f in p.glob("*.csv")} - {i["arquivo"] for i in m["tabelas"].values()})
    if sobras:
        erros.append(f"CSVs fora do manifesto: {sobras}")
    for t, info in m["tabelas"].items():
        f = p / info["arquivo"]
        if "sha256" in info and assinatura(f) != info["sha256"]:
            erros.append(f"{f.name}: não é o CSV da execução {m.get('execucao')} do manifesto (lote misturado)")
        cab, *linhas = list(csv.reader(io.StringIO(f.read_text(encoding="utf-8"))))
        if len(linhas) != info["linhas"]:
            erros.append(f"{f.name}: {len(linhas)} linhas no CSV, {info['linhas']} no manifesto")
        if cab != info["colunas"]:
            erros.append(f"{f.name}: colunas diferentes das do manifesto")
        if suspeitas(cab, linhas):
            erros.append(f"{f.name}: texto com cara de e-mail ou CPF em {suspeitas(cab, linhas)}")
    return tamanho, erros


def cmd_conferir():
    paradas = interrompidas()
    if paradas:
        for a in paradas:
            print(f"ERRO  publicação de {a.name[1:-len('.anterior')]} interrompida: o lote antigo está em {a.name}; "
                  "rode exportar de novo, que o devolve antes de tudo")
        return 1
    ps = pastas()
    if not ps:
        sys.exit("nenhuma exportação em historicos/")
    p = ps[-1]
    tamanho, erros = conferir_pasta(p)
    for e in erros:
        print("ERRO ", e)
    print(f"conferência de {p.name}: {tamanho / 1000:.1f} kB,", "ok" if not erros else f"{len(erros)} problema(s)")
    return 1 if erros else 0


def cmd_testar():
    """Exportação com o SQL simulado, numa pasta temporária: a falha no meio não grava manifesto nem deixa a pasta
    parcial, e o lote anterior fica intacto; o lote completo grava tudo."""
    import tempfile
    from unittest import mock
    g = globals()
    casos = []
    # R10: o catálogo de outro domínio sai com o apelido, só como palavra inteira
    troca = {"cat_real_x": "catalogo_piloto"}
    casos.append(("R10: o catálogo real vira o apelido", trocar_catalogos(
        "sondado_em,catalogo\n2026-12-06,CAT_REAL_X\nx,cat_real_x.gold.dim\n", troca)
        == "sondado_em,catalogo\n2026-12-06,catalogo_piloto\nx,catalogo_piloto.gold.dim\n"))
    casos.append(("R10: parte de outra palavra não muda", trocar_catalogos("cat_real_xyz,a_cat_real_x", troca)
                  == "cat_real_xyz,a_cat_real_x"))
    with tempfile.TemporaryDirectory() as tmp:
        pasta = pathlib.Path(tmp)
        (pasta / "2026-11-01").mkdir()
        (pasta / "2026-11-01" / "manifesto.json").write_text('{"ate_exclusivo": "2026-11-01"}')
        tabelas = list(TABELAS)

        def sql_falso(falhar_em=None):
            def f(s):
                if "information_schema.column_tags" in s or "information_schema.schema_tags" in s:
                    return []
                if "information_schema.columns" in s:
                    nome = re.search(r"table_name = '(\w+)'", s).group(1)
                    t = next(x for x in tabelas if x.endswith("." + nome))
                    return [{"column_name": c, "data_type": "STRING"} for c in TABELAS[t][0]]
                t = next(x for x in tabelas if f"FROM {x} " in s)
                if t == falhar_em:
                    raise RuntimeError("a página 1 do resultado não veio")
                return [{c: "1" for c in TABELAS[t][0]}]
            return f
        with mock.patch.dict(g, {"PASTA": pasta, "sql": sql_falso(tabelas[-1]), "cmd_conferir": lambda: 0}):
            try:
                g["cmd_exportar"](datetime.date(2026, 12, 2))
                falhou = False
            except RuntimeError:
                falhou = True
        hoje = pasta / "2026-12-02"
        casos.append(("falha na última tabela: nada de manifesto novo nem pasta parcial", falhou
                      and not (hoje / "manifesto.json").exists() and not list(pasta.glob(".*.parcial"))))
        casos.append(("falha: a data de retomada continua no lote anterior", [x.name for x in sorted(
            x for x in pasta.glob("????-??-??") if (x / "manifesto.json").exists())] == ["2026-11-01"]))
        with mock.patch.dict(g, {"PASTA": pasta, "sql": sql_falso(), "cmd_conferir": lambda: 0}):
            g["cmd_exportar"](datetime.date(2026, 12, 2))
        m = json.loads((hoje / "manifesto.json").read_text())
        casos.append(("lote completo: manifesto com todas as tabelas, sem pasta parcial",
                      len(m["tabelas"]) == len(tabelas) and m["de"] == "2026-11-01" and not list(pasta.glob(".*.parcial"))))

    # N42 (reavaliação de 03/12): troca interrompida, queda no meio da troca e lote reprovado
    def sql_valor(valor):
        def f(s):
            if "information_schema.column_tags" in s or "information_schema.schema_tags" in s:
                return []
            if "information_schema.columns" in s:
                nome = re.search(r"table_name = '(\w+)'", s).group(1)
                t = next(x for x in TABELAS if x.endswith("." + nome))
                return [{"column_name": c, "data_type": "STRING"} for c in TABELAS[t][0]]
            t = next(x for x in TABELAS if f"FROM {x} " in s)
            return [dict.fromkeys(TABELAS[t][0], valor)]
        return f

    def exportar(dia, valor):
        with mock.patch.dict(g, {"sql": sql_valor(valor)}), contextlib.redirect_stdout(io.StringIO()):
            return g["cmd_exportar"](dia)

    def lote(dia):
        textos = [a.read_text(encoding="utf-8") for a in (pasta / dia.isoformat()).glob("*.csv")]
        return sum("novo" in x for x in textos), sum("antigo" in x for x in textos)

    def escondidas(pasta):   # sobras .parcial e .anterior; a trava fica de propósito
        return [x for x in pasta.glob(".*") if x.name != ".exportar.trava"]

    substituir = pathlib.Path.replace
    dia = datetime.date(2026, 12, 3)
    with tempfile.TemporaryDirectory() as tmp:
        pasta = pathlib.Path(tmp)
        with mock.patch.dict(g, {"PASTA": pasta}):
            exportar(dia, "antigo")

            def falha_ao_entrar(origem, destino):   # a troca falha ao trazer o lote novo
                if origem.name.endswith(".parcial"):
                    raise OSError("troca interrompida")
                return substituir(origem, destino)
            with mock.patch.object(pathlib.Path, "replace", falha_ao_entrar):
                try:
                    exportar(dia, "novo")
                    parou = False
                except OSError:
                    parou = True
            casos.append(("N42: regravação interrompida na troca devolve o lote antigo inteiro, sem lote misturado",
                          parou and lote(dia) == (0, len(TABELAS)) and not escondidas(pasta)))

            movidos = []

            def queda(origem, destino):   # só a 1ª troca passa: nem a volta do lote antigo acontece
                if movidos:
                    raise OSError("queda no meio da troca")
                movidos.append(origem.name)
                return substituir(origem, destino)
            with mock.patch.object(pathlib.Path, "replace", queda):
                try:
                    exportar(dia, "novo")
                except OSError:
                    pass
            with contextlib.redirect_stdout(io.StringIO()):
                conferiu = g["cmd_conferir"]()
            casos.append(("N42: queda no meio da troca: o conferir reprova (antes, 1 CSV novo e 5 antigos davam ok)",
                          conferiu == 1 and not (pasta / dia.isoformat()).exists()
                          and (pasta / f".{dia.isoformat()}.anterior").exists()))
            seguinte, depois = dia + datetime.timedelta(days=1), dia + datetime.timedelta(days=2)
            grande = exportar(seguinte, "a " * 8500)
            casos.append(("N42: a próxima exportação devolve o lote antigo antes de tudo",
                          lote(dia) == (0, len(TABELAS)) and not escondidas(pasta)))
            casos.append(("N42: lote acima de 1 MB devolve 1, não vira pasta datada nem ponto de retomada",
                          grande == 1 and not (pasta / seguinte.isoformat()).exists()
                          and [x.name for x in pastas()] == [dia.isoformat()]))
            exportar(depois, "pequeno")
            m = json.loads((pasta / depois.isoformat() / "manifesto.json").read_text())
            casos.append(("N42: depois do lote reprovado, a retomada continua do último lote aprovado",
                          m["de"] == dia.isoformat() and m["ate_exclusivo"] == depois.isoformat()))
    # N67: duas exportações simultâneas do mesmo dia; cada lote visível tem os 6 CSVs de uma execução só
    import threading
    import time
    vistos = []

    def sql_por_thread(s):
        if "information_schema.column_tags" in s or "information_schema.schema_tags" in s:
            return []
        if "information_schema.columns" in s:
            nome = re.search(r"table_name = '(\w+)'", s).group(1)
            t = next(x for x in TABELAS if x.endswith("." + nome))
            return [{"column_name": c, "data_type": "STRING"} for c in TABELAS[t][0]]
        t = next(x for x in TABELAS if f"FROM {x} " in s)
        time.sleep(0.02)   # dá tempo da outra execução entrar no meio
        if (pasta / dia.isoformat()).exists():   # o que um leitor vê enquanto as duas rodam
            vistos.append(lote_unico(pasta / dia.isoformat()))
        return [dict.fromkeys(TABELAS[t][0], threading.current_thread().name)]

    def lote_unico(p):
        try:
            nomes = {a.read_text(encoding="utf-8").splitlines()[1].split(",")[0] for a in p.glob("*.csv")}
            return len(list(p.glob("*.csv"))) == len(TABELAS) and len(nomes) == 1
        except (FileNotFoundError, IndexError):
            return True   # a pasta trocou durante a leitura: o leitor relê

    with tempfile.TemporaryDirectory() as tmp:
        pasta = pathlib.Path(tmp)
        with mock.patch.dict(g, {"PASTA": pasta, "sql": sql_por_thread}), contextlib.redirect_stdout(io.StringIO()):
            g["cmd_exportar"](dia)   # um lote antigo já publicado, que as duas vão regravar
            falhas_fio = []

            def rodar():
                try:
                    falhas_fio.append(g["cmd_exportar"](dia))
                except BaseException as erro:   # noqa: BLE001 (a falha de uma das duas é o que o teste procura)
                    falhas_fio.append(erro)
            fios = [threading.Thread(target=rodar, name=n) for n in ("execA", "execB")]
            for f in fios:
                f.start()
            for f in fios:
                f.join()
            conferiu = g["cmd_conferir"]()
        final = pasta / dia.isoformat()
        m = json.loads((final / "manifesto.json").read_text())
        casos.append(("N67: duas exportações juntas: o lote final tem os 6 CSVs de uma execução só e o conferir aprova",
                      falhas_fio == [0, 0] and lote_unico(final) and conferiu == 0 and not escondidas(pasta)
                      and len({i["sha256"] for i in m["tabelas"].values()}) == len(TABELAS)))
        casos.append(("N67: durante as duas exportações, todo lote visível era de uma execução só",
                      bool(vistos) and all(vistos)))
        # CSV de outra execução no lote (o que acontecia com a pasta .parcial de nome fixo): o conferir reprova
        outro = final / m["tabelas"][next(iter(TABELAS))]["arquivo"]
        outro.write_text(outro.read_text(encoding="utf-8").replace("execA", "execX").replace("execB", "execX"),
                         encoding="utf-8")
        with mock.patch.dict(g, {"PASTA": pasta}):
            _, erros = g["conferir_pasta"](final)
        casos.append(("N67: CSV de outra execução no lote, com as mesmas linhas e colunas: o conferir reprova",
                      any("lote misturado" in e for e in erros)))
        (final / "sobra.csv").write_text("a\n1\n", encoding="utf-8")
        _, erros = g["conferir_pasta"](final)
        casos.append(("N67: CSV fora do manifesto: o conferir reprova", any("fora do manifesto" in e for e in erros)))
    # lote dividido por data (semana pulada passou de 1 MB em 23/12)
    with tempfile.TemporaryDirectory() as tmp:
        pasta = pathlib.Path(tmp)
        with mock.patch.dict(g, {"PASTA": pasta}):
            hoje = datetime.date(2026, 12, 23)
            exportar(datetime.date(2026, 12, 8), "1")
            exportar(ler_data("2026-12-15", hoje), "1")
            exportar(hoje, "1")
            periodos = [(m["de"], m["ate_exclusivo"]) for m in
                        (json.loads((p / "manifesto.json").read_text()) for p in pastas())]
            casos.append(("lote dividido: os períodos se encostam, sem dia repetido nem faltando", periodos == [
                (None, "2026-12-08"), ("2026-12-08", "2026-12-15"), ("2026-12-15", "2026-12-23")]))

            def recusa(texto):
                try:
                    ler_data(texto, hoje)
                    return False
                except SystemExit:
                    return True
            casos.append(("data no futuro, antes do último lote ou inválida: recusada",
                          all(map(recusa, ("2026-12-24", "2026-12-14", "15/12/2026"))) and not recusa("2026-12-23")))
    for n, ok in casos:
        print(f"{'ok  ' if ok else 'ERRO'}  {n}")
    falhas = sum(not ok for _, ok in casos)
    print("todos os testes passaram" if not falhas else f"{falhas} teste(s) falharam")
    return 1 if falhas else 0


if __name__ == "__main__":
    acao = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        if acao == "testar":
            sys.exit(cmd_testar())
        if acao == "exportar":
            sys.exit(cmd_exportar(ler_data(sys.argv[2]) if len(sys.argv) > 2 else None))
        if acao == "conferir":
            sys.exit(cmd_conferir())
        sys.exit(__doc__)
    except CotaEsgotada as e:
        sys.exit(f"warehouse indisponível (cota diária do Free Edition): {e}")
