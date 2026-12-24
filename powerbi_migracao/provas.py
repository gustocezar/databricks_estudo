"""Mais caminhos para o mesmo número, para um erro não passar por ter uma prova só.

  Power BI Desktop aberto   pergunta em DAX ao modelo que está aberto nesta máquina (Windows): o relatório em arquivo passa a ser
                            conferido inteiro e sozinho, sem ninguém digitar número
  dados de dentro do .pbix  roda a consulta traduzida sobre os dados que o próprio arquivo guarda (modo Import), no DuckDB, sem
                            Databricks. Com o Databricks e o Power BI, fecha um triângulo que separa erro de fórmula de dado diferente

Os dados do .pbix ficam só na memória. Prova que não roda diz o que faltou, e não conta como aprovada (L41).

  python3 powerbi_migracao/provas.py testar"""
from __future__ import annotations

import base64
import json
import os
import pathlib
import re
import subprocess
import sys

import dax as X
import desenho as Q
import homologar as H
import leitor as L

MAX_LINHAS_PBIX = 20_000_000
TIPOS = {"int64": "BIGINT", "double": "DOUBLE", "decimal": "DOUBLE", "currency": "DOUBLE", "datetime": "TIMESTAMP", "date": "TIMESTAMP", "boolean": "BOOLEAN"}


class SemProva(Exception):
    """A prova não rodou. A mensagem diz o que falta."""


# ---------- Power BI Desktop aberto ----------

PERGUNTA = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Add-Type -Path $env:PBI_DLL
$c = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$($env:PBI_PORTA)")
$c.Open()
try {
  $q = $c.CreateCommand(); $q.CommandText = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String([Console]::In.ReadToEnd())); $r = $q.ExecuteReader(); $l = New-Object System.Collections.ArrayList
  while ($r.Read()) {
    $o = [ordered]@{}
    for ($i = 0; $i -lt $r.FieldCount; $i++) {
      $v = $r.GetValue($i)
      if ($v -is [DBNull]) { $v = $null } elseif ($v -is [DateTime]) { $v = $v.ToString('yyyy-MM-ddTHH:mm:ss') } elseif ($v -is [Decimal]) { $v = [double]$v }
      $o["c$i"] = $v
    }
    [void]$l.Add([pscustomobject]$o)
  }
  ConvertTo-Json -InputObject @{ linhas = @($l) } -Depth 4 -Compress
} finally { $c.Close() }
"""


def portas(raizes=None) -> list[int]:
    """As portas dos modelos abertos no Power BI Desktop: ele escreve cada uma num arquivo da pasta de trabalho."""
    if raizes is None:
        a, b = os.environ.get("LOCALAPPDATA"), os.environ.get("USERPROFILE")
        raizes = [pathlib.Path(a) / "Microsoft/Power BI Desktop/AnalysisServicesWorkspaces"] if a else []
        raizes += [pathlib.Path(b) / "Microsoft/Power BI Desktop Store App/AnalysisServicesWorkspaces"] if b else []
    out = []
    for r in raizes:
        for f in sorted(r.glob("*/Data/msmdsrv.port.txt")) if r.is_dir() else []:
            m = re.search(r"\d{2,5}", f.read_bytes().replace(b"\x00", b"").decode("ascii", "ignore"))
            if m and 0 < int(m[0]) < 65536:
                out.append(int(m[0]))
    return out


def biblioteca() -> str | None:
    """A biblioteca de consulta que vem com o Power BI Desktop (ou com o SQL Server). PBI_ADOMD aponta outra."""
    if x := os.environ.get("PBI_ADOMD"):
        return x if pathlib.Path(x).exists() else None
    pastas = [pathlib.Path(c) / r for k in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA") if (c := os.environ.get(k)) for r in ("Microsoft Power BI Desktop/bin", "WindowsApps", "Microsoft.NET/ADOMD.NET", "Microsoft SQL Server")]
    for p in pastas:
        for n in ("Microsoft.PowerBI.AdomdClient.dll", "Microsoft.AnalysisServices.AdomdClient.dll"):
            try:
                if (p / n).exists():
                    return str(p / n)
                if p.name != "bin" and (f := next(p.glob(f"*PowerBI*/bin/{n}") if p.name == "WindowsApps" else p.glob(f"**/{n}"), None)):
                    return str(f)
            except OSError:                    # pasta que a pessoa não pode listar
                continue
    return None


def _powershell(porta: int, dll: str, dax: str) -> list[dict]:
    cod = base64.b64encode(PERGUNTA.encode("utf-16-le")).decode()
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-EncodedCommand", cod], input=base64.b64encode(dax.encode()), capture_output=True, timeout=300, env={**os.environ, "PBI_PORTA": str(porta), "PBI_DLL": dll})
    except (OSError, subprocess.TimeoutExpired) as e:
        raise L.Erro(f"o PowerShell não respondeu ({type(e).__name__})")
    if r.returncode:
        raise L.Erro("o Power BI Desktop não aceitou a pergunta em DAX")
    return json.loads(r.stdout.decode("utf-8-sig", "replace"))["linhas"]


def do_desktop(modelo: dict, raizes=None, dll=None, perguntar=_powershell):
    """perguntar(dax) do modelo aberto no Power BI Desktop, com as mesmas tabelas do relatório. SemProva se não achar um só."""
    ps = portas(raizes)
    if not ps:
        raise SemProva("nenhum relatório aberto no Power BI Desktop nesta máquina")
    dll = dll or biblioteca()
    if not dll:
        raise SemProva("o Power BI Desktop está aberto, mas não achei a biblioteca de consulta dele; aponte o arquivo AdomdClient.dll em PBI_ADOMD")
    ts = [t for t, x in modelo["tabelas"].items() if x["colunas"]]
    if not ts:
        raise SemProva("o relatório foi lido sem o modelo")
    teste = "EVALUATE ROW(" + ", ".join(f'"t{i}", COUNTROWS(\'{t.replace(chr(39), chr(39) * 2)}\')' for i, t in enumerate(ts)) + ")"
    bons = []
    for p in ps:
        try:
            perguntar(p, dll, teste)
            bons.append(p)
        except L.Erro:
            continue
    if len(bons) != 1:
        raise SemProva("nenhum dos relatórios abertos no Power BI Desktop tem as tabelas deste" if not bons else f"{len(bons)} relatórios abertos no Power BI Desktop têm as mesmas tabelas: deixe só o certo aberto")
    return lambda q: perguntar(bons[0], dll, q)


# ---------- os dados de dentro do .pbix ----------

def arquivo_pbix(pasta: pathlib.Path, dado=None) -> pathlib.Path:
    """O .pbix com dados: o que a pessoa apontou ou o que foi lido no `tudo`."""
    o = json.loads((pasta / "origem.json").read_text(encoding="utf-8")) if (pasta / "origem.json").exists() else {}
    for x in (dado, o.get("origem"), o.get("modelo")):
        if x and str(x).lower().endswith(".pbix"):
            p = pathlib.Path(x).expanduser()
            if p.is_file():
                return p
    raise SemProva("o relatório não veio de um .pbix com dados: aponte um com --dados <arquivo.pbix>")


def _ler_pbix(caminho):
    """tabela(nome, colunas) → pedaços (DataFrame) dos dados que o arquivo guarda."""
    try:
        from pbixray import PBIXRay
    except ImportError:
        raise SemProva("falta a biblioteca pbixray: rode com `uv run --with pbixray --with duckdb --with pyyaml python …`")
    px = PBIXRay(str(caminho), on_disk=caminho.stat().st_size > L.GRANDE)
    return lambda t, cs: px.iter_table(t, columns=cs, strings_as_categorical=False)


def carregar(inv: dict, tabela):
    """(executor, inventário apontado, tabelas sem dado). Só entram as colunas que o modelo tem na origem."""
    try:
        import duckdb
    except ImportError:
        raise SemProva("falta a biblioteca duckdb")
    import ficticio as F
    import prova
    falso, onde, _ = F.apontar(inv)
    con, vazias, total = duckdb.connect(), [], 0
    con.execute(prova.MACROS)
    aspas = lambda s: '"' + s.replace('"', '""') + '"'          # noqa: E731
    for t, (obj, fis) in onde.items():
        cols, feitas = [], set()
        for c, f in fis.items():
            if f.lower() not in feitas:
                feitas.add(f.lower())
                cols.append((c, f, TIPOS.get((inv["modelo"]["tabelas"][t]["colunas"][c].get("tipo") or "").lower(), "VARCHAR")))
        a, b, _n = obj.split(".")
        alvo = ".".join(aspas(x) for x in obj.split("."))
        con.execute(f"ATTACH IF NOT EXISTS ':memory:' AS {aspas(a)}")
        con.execute(f"CREATE SCHEMA IF NOT EXISTS {aspas(a)}.{aspas(b)}")
        con.execute(f"CREATE TABLE {alvo} ({', '.join(f'{aspas(f)} {tipo}' for _, f, tipo in cols)})")
        n = 0
        try:
            for df in tabela(t, [c for c, *_ in cols]):
                n += len(df)
                if (total := total + len(df)) > MAX_LINHAS_PBIX:
                    raise SemProva(f"o arquivo tem mais de {MAX_LINHAS_PBIX:,} linhas: use o link ou o Power BI Desktop aberto".replace(",", "."))
                if isinstance(df, list):           # linhas soltas, na ordem das colunas pedidas
                    con.executemany(f"INSERT INTO {alvo} VALUES ({', '.join(f'CAST(? AS {tipo})' for _, _, tipo in cols)})", df)
                elif len(df):
                    con.register("_pedaco", df)
                    con.execute(f"INSERT INTO {alvo} SELECT {', '.join(f'CAST({aspas(c)} AS {tipo})' for c, _, tipo in cols)} FROM _pedaco")
                    con.unregister("_pedaco")
        except SemProva:
            raise
        except Exception:                      # noqa: BLE001  DirectQuery não guarda dado, e a biblioteca falha de muitas formas
            n = 0
            con.execute(f"DELETE FROM {alvo}")
        if not n:
            vazias.append(t)
        for _, f, tipo in cols if n else []:           # data sem hora é DATE, como na origem: as contas de calendário dependem disso
            if tipo == "TIMESTAMP" and not con.execute(f"SELECT count(*) FROM {alvo} WHERE {aspas(f)} <> date_trunc('day', {aspas(f)})").fetchone()[0]:
                con.execute(f"ALTER TABLE {alvo} ALTER {aspas(f)} TYPE DATE")
    return F.executor(con), falso, vazias


def recontar(pasta: pathlib.Path, inv: dict, decisoes: dict | None, tabela) -> tuple[dict, dict[str, str]]:
    """({consulta: {chave: {coluna: valor}}}, {consulta: por que não rodou}), com os dados do .pbix no lugar do Databricks."""
    import escopo as S
    import migrar as M
    inv = S.aplicar(inv, S.ler(pasta))
    real = json.loads((pasta / "plano.json").read_text(encoding="utf-8"))
    rodar, falso, vazias = carregar(inv, tabela)
    if vazias and len(vazias) == len([t for t in inv["modelo"]["tabelas"].values() if any(not c["dax"] for c in t["colunas"].values())]):
        raise SemProva("o .pbix não guarda dados: o modelo lê a origem na hora (DirectQuery) ou é só o relatório")
    plano = Q.Plano(falso, {k: v for k, v in (decisoes or {}).items() if k not in ("fontes", "aceites")}).dic()
    out, fora = {}, {}
    for n, d in real["datasets"].items():
        f = plano["datasets"].get(n)
        if not f or f["colunas"] != d["colunas"]:
            fora[n] = "a consulta muda quando lê o arquivo"
            continue
        if falta := [t for t in f["tabelas"] if t in vazias]:
            fora[n] = f"sem dado no arquivo: {', '.join(falta)}"
            continue
        estado, erro, ls = rodar(f["sql_html"])
        if estado != "SUCCEEDED":
            fora[n] = "a consulta não roda no DuckDB: " + erro[:120]
            continue
        nk, ks = d["chaves"], [f"filtro_{i + 1}" for i in range(len(d["filtros"]))]
        out[n] = {tuple(norma(M.valor(ln[c], True)) for c in d["colunas"][:nk]): {c: M.valor(ln[c]) for c in d["colunas"][nk:]} for ln in ls if all(ln[k] == X.TODOS for k in ks)}
    return out, fora


def norma(x) -> str:
    """A chave de uma linha, escrita igual vinda do Databricks, do Power BI ou do arquivo."""
    s = "" if x is None else str(x)
    return s[:10] if re.match(r"\d{4}-\d\d-\d\d[T ]", s) else re.sub(r"^(-?\d+)\.0+$", r"\1", s)


def triangular(comps: list[dict], arquivo: dict) -> None:
    """Põe em cada valor comparado o que a mesma consulta dá com os dados do .pbix."""
    for c in comps:
        d = arquivo.get(c["dataset"])
        if d is not None:
            c["arquivo"] = (d.get(tuple(norma(k) for k in c["chave"])) or {}).get(c["coluna"])


def itens_pbix(pasta: pathlib.Path, arquivo: dict, fora: dict, mapa: dict) -> list[dict]:
    """Databricks × dados do .pbix, em todas as linhas de todas as consultas. Não bloqueia: quem diz qual é o número certo é o Power BI."""
    import migrar as M
    dados, out = json.loads((pasta / "dados.json").read_text(encoding="utf-8")), []
    plano = json.loads((pasta / "plano.json").read_text(encoding="utf-8"))
    for n, deles in arquivo.items():
        d, p = dados["datasets"].get(n), plano["datasets"][n]
        if not d:
            continue
        nossas = {tuple(norma(x) for x in ln[:p["chaves"]]): dict(zip(d["colunas"], ln)) for ln in M._todos(d)}
        for c in p["colunas"][p["chaves"]:]:
            if (n, c) not in mapa:
                continue
            ks = sorted(set(nossas) | set(deles))
            ruins = [k for k in ks if not M._bate((nossas.get(k) or {}).get(c), (deles.get(k) or {}).get(c))]
            info = mapa[(n, c)]
            ex = f"; ex.: {' · '.join(ruins[0]) or 'total'}: Databricks {(nossas.get(ruins[0]) or {}).get(c)}, arquivo {(deles.get(ruins[0]) or {}).get(c)}" if ruins else ""
            out.append(H._item(f"P:{n}:{c}", "dados do .pbix", f"{info['pagina']} / {info['visual']} · {info['rotulo']}", f"{len(deles)} linha(s)", f"{len(nossas)} linha(s)", H.REPROVADO if ruins else H.APROVADO if ks else H.NAO_CONFERIDO, False,
                               f"{len(ks) - len(ruins)} de {len(ks)} iguais com a mesma consulta sobre os dados do arquivo{ex}"))
    return out + [H._item(f"P:{n}", "dados do .pbix", n, None, None, H.NAO_CONFERIDO, False, m) for n, m in fora.items()]


if __name__ == "__main__":
    import testes_layout
    sys.exit(testes_layout.testar("provas") if sys.argv[1:] == ["testar"] else __doc__)
