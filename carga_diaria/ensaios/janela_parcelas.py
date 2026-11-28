"""Ensaio da janela de parcelas do gerador de eventos (achado 2 da análise independente de 26/11, L103).

Monta o SQL do notebook 10_gerar_eventos.py para cada intervalo (sem gravar nada e sem a guarda de dias já
carregados) e compara a impressão digital dos eventos (linhas e soma de hash por tipo de evento):
  1. lote longo (mais de 8 meses) = soma de lotes curtos (até 2 meses), que a janela antiga já gerava certo;
  2. a janela antiga ("j_max - 7", contada do fim) perde eventos no lote longo;
  3. por dia, a janela nova gera exatamente o que a antiga gerava (a carga diária não muda).
Uso: python3 carga_diaria/ensaios/janela_parcelas.py
"""
import sys
from datetime import date, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1] / "governanca"))
from sql_util import CotaEsgotada, executar  # noqa: E402

NOTEBOOK = (AQUI.parent / "src" / "notebooks" / "10_gerar_eventos.py").read_text()
JANELA_NOVA = "sequence(least(j_min, j_max), j_max)"
JANELA_ANTIGA = "sequence(greatest(0, j_max - 7), j_max)"
assert JANELA_NOVA in NOTEBOOK, "o notebook não tem a janela nova; rode python3 gerar_carga.py"


class _Widgets:
    def __init__(self, valores):
        self.valores = valores

    def text(self, nome, padrao, *_):   # widget que o job não passa (incidentes) fica no padrão do notebook
        self.valores.setdefault(nome, padrao)

    def get(self, nome):
        return self.valores[nome]


class _Spark:
    class catalog:  # noqa: N801
        @staticmethod
        def tableExists(_):  # noqa: N802 - sem bronze: sem a guarda de dias já carregados
            return False

    def sql(self, *_):
        raise RuntimeError("o ensaio não executa nada no notebook")


def sql_eventos(ini, fim, antiga=False):
    celulas = NOTEBOOK.split("\n# COMMAND ----------\n")
    ns = {"dbutils": type("D", (), {"widgets": _Widgets({"data_inicio": ini, "data_fim": fim})})(), "spark": _Spark()}
    exec("\n".join(celulas[:-1]), ns)  # noqa: S102 - o notebook é gerado por gerar_carga.py, deste repositório
    s = ns["SQL_EVENTOS"]
    return s.replace(JANELA_NOVA, JANELA_ANTIGA) if antiga else s


def digital(ini, fim, antiga=False):
    consulta = f"""SELECT tipo_evento, count(*) AS n, sum(CAST(xxhash64(to_json(struct(*))) AS DECIMAL(38,0))) AS h
FROM (SELECT * EXCEPT (_ingestao_ts) FROM ({sql_eventos(ini, fim, antiga)})) GROUP BY tipo_evento"""
    estado, erro, linhas = executar(consulta)
    if estado != "SUCCEEDED":
        sys.exit(f"consulta falhou ({ini} a {fim}): {erro[:400]}")
    return {r["tipo_evento"]: (int(r["n"]), int(r["h"])) for r in linhas}


def somar(partes):
    total = {}
    for p in partes:
        for k, (n, h) in p.items():
            a = total.get(k, (0, 0))
            total[k] = (a[0] + n, a[1] + h)
    return total


def linhas(d):
    return {str(k): v[0] for k, v in sorted(d.items(), key=lambda kv: str(kv[0]))}   # há tipo_evento nulo (incidente)


erros = 0


def conferir(rotulo, ok, detalhe=""):
    global erros
    erros += not ok
    print(f"{'ok   ' if ok else 'FALHA'} {rotulo}{': ' + detalhe if detalhe else ''}", flush=True)


INI, FIM = date(2026, 5, 19), date(2027, 2, 21)   # 9 meses, mais que as 8 parcelas da janela antiga
cortes, d = [], INI
while d <= FIM:
    f = min(d + timedelta(days=60), FIM)
    cortes.append((d.isoformat(), f.isoformat()))
    d = f + timedelta(days=1)
try:
    longo = digital(INI.isoformat(), FIM.isoformat())
    curtos = somar(digital(a, b) for a, b in cortes)
    conferir(f"lote de {INI} a {FIM} = soma de {len(cortes)} lotes de até 61 dias", longo == curtos, str(linhas(longo)))
    antigo = digital(INI.isoformat(), FIM.isoformat(), antiga=True)
    falta = {k: curtos[k][0] - antigo.get(k, (0, 0))[0] for k in curtos}
    conferir("a janela antiga perde eventos no lote longo", any(v > 0 for v in falta.values()), f"faltavam {falta}")
    for dia in ("2026-05-19", "2026-08-31", "2026-11-28", "2027-01-31", "2027-02-21"):
        conferir(f"carga do dia {dia}: janela nova = antiga", digital(dia, dia) == digital(dia, dia, antiga=True))
except CotaEsgotada as e:
    sys.exit(f"warehouse indisponível (cota diária do Free Edition): {e}")
print("ensaio ok" if not erros else f"{erros} conferência(s) falharam")
sys.exit(1 if erros else 0)
