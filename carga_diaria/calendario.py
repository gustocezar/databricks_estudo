"""Calendário de feriados nacionais da dim_data (N103).

Feriado nacional é o que a lei federal fixa e a portaria anual do Ministério da Gestão (MGI) divulga; para 2026, a
Portaria MGI nº 11.460/2025 (DOU de 30/12/2025): 10 feriados nacionais, só o 15/11 num domingo. Ponto facultativo
(Carnaval, Quarta-feira de Cinzas e Corpus Christi) não é feriado: fica marcado à parte, para o dono decidir se o prazo
de cobrança o conta como dia útil (o calendário bancário da ANBIMA, por exemplo, não conta o Carnaval).

- fixos: 01/01, 21/04, 01/05, 07/09, 12/10, 02/11, 15/11 e 25/12 (Leis 662/1949, 6.802/1980 e 10.607/2002);
- 20/11, Dia Nacional de Zumbi e da Consciência Negra: feriado nacional desde 2024 (Lei 14.759/2023);
- móvel: Sexta-feira da Paixão, dois dias antes da Páscoa (calculada pelo algoritmo de Meeus/Jones/Butcher).

Dia útil = segunda a sexta que não é feriado nacional. O período contábil é o mês civil (ano_mes) até o dono definir
outra regra: a coluna existe para que a troca não mude as consultas.

Este módulo só monta os dados; o gerador escreve a lista como VALUES no SQL da dim_data. `python3 carga_diaria/calendario.py
testar` confere, sem rede, a Páscoa de anos conhecidos e os 252 dias úteis de 2026.
"""
import datetime as dt

ANO_INI, ANO_FIM = 2015, 2030   # o mesmo intervalo da dim_data

FIXOS = [((1, 1), "Confraternização Universal"), ((4, 21), "Tiradentes"), ((5, 1), "Dia Mundial do Trabalho"),
         ((9, 7), "Independência do Brasil"), ((10, 12), "Nossa Senhora Aparecida"), ((11, 2), "Finados"),
         ((11, 15), "Proclamação da República"), ((12, 25), "Natal")]
CONSCIENCIA_NEGRA_DE = 2024     # Lei 14.759/2023


def pascoa(ano):
    """Domingo de Páscoa (calendário gregoriano, algoritmo de Meeus/Jones/Butcher)."""
    a, b, c = ano % 19, ano // 100, ano % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes = (h + l - 7 * m + 114) // 31
    dia = ((h + l - 7 * m + 114) % 31) + 1
    return dt.date(ano, mes, dia)


def datas(ano):
    """[(data, nome, feriado_nacional)] do ano: feriados nacionais (True) e pontos facultativos federais (False)."""
    p = pascoa(ano)
    out = [(dt.date(ano, m, d), nome, True) for (m, d), nome in FIXOS]
    if ano >= CONSCIENCIA_NEGRA_DE:
        out.append((dt.date(ano, 11, 20), "Dia Nacional de Zumbi e da Consciência Negra", True))
    out.append((p - dt.timedelta(days=2), "Paixão de Cristo", True))
    out += [(p - dt.timedelta(days=48), "Carnaval (ponto facultativo)", False),
            (p - dt.timedelta(days=47), "Carnaval (ponto facultativo)", False),
            (p - dt.timedelta(days=46), "Quarta-feira de Cinzas (ponto facultativo até as 14h)", False),
            (p + dt.timedelta(days=60), "Corpus Christi (ponto facultativo)", False)]
    return sorted(out)


def todas():
    return [x for ano in range(ANO_INI, ANO_FIM + 1) for x in datas(ano)]


def sql_values():
    """Subconsulta (data, nome_feriado, feriado_nacional) para o LEFT JOIN da dim_data."""
    linhas = ",\n    ".join(f"(DATE'{d.isoformat()}', '{n}', {str(f).lower()})" for d, n, f in todas())
    return f"SELECT * FROM VALUES\n    {linhas}\n    AS f(data, nome_feriado, feriado_nacional)"


def dias_uteis(ano):
    fer = {d for d, _, f in datas(ano) if f}
    d, n = dt.date(ano, 1, 1), 0
    while d.year == ano:
        n += d.weekday() < 5 and d not in fer
        d += dt.timedelta(days=1)
    return n


def _testar():
    casos = {2015: dt.date(2015, 4, 5), 2019: dt.date(2019, 4, 21), 2024: dt.date(2024, 3, 31),
             2025: dt.date(2025, 4, 20), 2026: dt.date(2026, 4, 5), 2027: dt.date(2027, 3, 28)}
    erros = [f"Páscoa {a}: {pascoa(a)} != {e}" for a, e in casos.items() if pascoa(a) != e]
    fer26 = [d for d, _, f in datas(2026) if f]
    if len(fer26) != 10:
        erros.append(f"2026: {len(fer26)} feriados nacionais, a portaria diz 10")
    fds = [d for d in fer26 if d.weekday() >= 5]
    if fds != [dt.date(2026, 11, 15)]:
        erros.append(f"2026: feriados no fim de semana {fds}, a portaria diz só 15/11")
    if dias_uteis(2026) != 252:
        erros.append(f"2026: {dias_uteis(2026)} dias úteis, esperados 252")
    if any(n == "Dia Nacional de Zumbi e da Consciência Negra" for _, n, _ in datas(2023)):
        erros.append("20/11 entrou antes de 2024")
    for e in erros:
        print("ERRO", e)
    print(f"calendario: {len(casos) + 4 - len(erros)}/{len(casos) + 4} ok · dias úteis 2026 = {dias_uteis(2026)}")
    return not erros


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["testar"]:
        sys.exit(0 if _testar() else 1)
    sys.exit("uso: python3 carga_diaria/calendario.py testar")
