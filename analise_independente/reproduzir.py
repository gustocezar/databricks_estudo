"""Reproduz dois exemplos sintéticos das fórmulas do commit 16438c9."""

import sqlite3
from datetime import date, timedelta


def conferir(rotulo, obtido, esperado):
    if obtido != esperado:
        raise SystemExit(f"Falha em {rotulo}: esperado {esperado!r}, obtido {obtido!r}")


def parcelas_candidatas(inicio, fim):
    """Seleção de vencimentos que podem gerar NOVA, para uma apólice mensal desta amostra."""
    primeira = date(2025, 1, 20)
    corte = fim - timedelta(days=1)
    # Usamos execuções no dia 21. Assim months_between(corte, primeira) é inteiro.
    if corte.day != primeira.day:
        raise ValueError("Neste experimento, o dia seguinte ao vencimento deve ser 21.")
    j_max = (corte.year - primeira.year) * 12 + corte.month - primeira.month
    candidatas = set()
    for j in range(max(0, j_max - 7), j_max + 1):
        ano, mes = divmod(primeira.year * 12 + primeira.month - 1 + j, 12)
        vencimento = date(ano, mes + 1, primeira.day)
        if inicio <= vencimento + timedelta(days=1) <= fim:
            candidatas.add(vencimento)
    return candidatas


def verificar_backfill():
    inicio = date(2026, 5, 21)
    fim = date(2027, 2, 21)
    # NOVA ocorre no dia seguinte ao vencimento. Só o dia 21 de cada mês
    # pode contribuir para esta apólice. O sorteio de inadimplência fica fora do exemplo.
    por_dia = set()
    for deslocamento in range((fim - inicio).days + 1):
        dia = inicio + timedelta(days=deslocamento)
        if dia.day == 21:
            por_dia.update(parcelas_candidatas(dia, dia))
    lote = parcelas_candidatas(inicio, fim)
    controle = parcelas_candidatas(inicio, date(2026, 6, 21))
    omitidas = {date(2026, 5, 20), date(2026, 6, 20)}
    conferir("controle do backfill de dois meses", controle, omitidas)
    conferir("total de parcelas candidatas por dia", len(por_dia), 10)
    conferir("parcelas candidatas no backfill longo", lote, por_dia - omitidas)
    print("O backfill de dois meses inclui ambas as parcelas.")
    print(f"De maio/2026 a fevereiro/2027 há {len(por_dia)} candidatas nas cargas diárias e {len(lote)} no lote.")
    print("O lote omite os vencimentos de", " e ".join(d.isoformat() for d in sorted(por_dia - lote)))


def verificar_comparacao_30_dias():
    inicio = date(2026, 5, 1)
    referencia = date(2026, 6, 1)
    datas = [inicio + timedelta(days=i) for i in range((referencia - inicio).days + 1)]
    # Saldo fictício e distinto por dia para tornar visível a diferença dos indicadores.
    fotos = [(dia.isoformat(), 100 + i) for i, dia in enumerate(datas)]
    consulta = """
        WITH comparacao AS (
            SELECT dia, LAG(dia, 30) OVER (ORDER BY dia) AS dia_anterior,
                   LAG(saldo, 30) OVER (ORDER BY dia) AS saldo_anterior
            FROM fotos
        )
        SELECT c.dia_anterior, c.saldo_anterior, exata.dia, exata.saldo
        FROM comparacao c LEFT JOIN fotos exata ON exata.dia = date(c.dia, '-30 days')
        WHERE c.dia = ?
    """
    db = sqlite3.connect(":memory:")
    try:
        db.execute("CREATE TABLE fotos (dia TEXT PRIMARY KEY, saldo INTEGER)")
        db.executemany("INSERT INTO fotos VALUES (?, ?)", fotos)
        completo = db.execute(consulta, (referencia.isoformat(),)).fetchone()
        conferir("D-30 com série completa", completo, ("2026-05-02", 101, "2026-05-02", 101))
        db.execute("DELETE FROM fotos WHERE dia = '2026-05-16'")
        lacuna = db.execute(consulta, (referencia.isoformat(),)).fetchone()
        conferir("D-30 sem 16/05", lacuna, ("2026-05-01", 100, "2026-05-02", 101))
    finally:
        db.close()
    print(f"Com a série completa em 01/06, ambas as fórmulas selecionam {completo[0]} e saldo {completo[1]}.")
    print(f"Sem 16/05, LAG seleciona {lacuna[0]} e saldo {lacuna[1]}. D-30 seleciona {lacuna[2]} e saldo {lacuna[3]}.")


if __name__ == "__main__":
    verificar_backfill()
    verificar_comparacao_30_dias()
