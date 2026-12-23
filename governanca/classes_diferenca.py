#!/usr/bin/env python3
"""Classe de cada diferença entre o número novo e o antigo (fase 8 do specs/harness; usado pela homologação do Power BI e
pelo `linhagem_base.py comparar`).

O código só sugere uma classe que bloqueia. As que explicam a diferença são do dono, com motivo e quem aprovou: o código
sabe que os números diferem, não qual dos dois está certo.

  python3 governanca/classes_diferenca.py testar      # sem rede, no CI
"""
from __future__ import annotations

import sys

NOSSO, AMBIGUO, SEM = "defeito nosso", "contrato ambíguo", "sem explicação"
ORIGEM, ANTIGO, MUDANCA = "defeito na origem", "defeito no antigo", "mudança aprovada"
BLOQUEIAM, EXPLICADAS = (NOSSO, AMBIGUO, SEM), (ORIGEM, ANTIGO, MUDANCA)
AGENTES = ("agente", "claude", "copilot", "codex", "ia")


def bloqueia(classe) -> bool:
    """Classe que ninguém conhece também bloqueia."""
    return classe not in EXPLICADAS


def validar(onde: str, a) -> dict:
    """Só o dono explica uma diferença: classe que explica, motivo e o nome de uma pessoa."""
    if not isinstance(a, dict) or a.get("classe") not in EXPLICADAS:
        raise SystemExit(f"{onde}: a classe tem de ser uma destas: {', '.join(EXPLICADAS)}. As outras ({', '.join(BLOQUEIAM)}) não se aceitam: corrija ou pergunte")
    if not str(a.get("motivo") or "").strip() or not str(a.get("aprovado_por") or "").strip() or str(a["aprovado_por"]).strip().lower() in AGENTES:
        raise SystemExit(f"{onde}: precisa de motivo e de aprovado_por (uma pessoa; o agente não aceita)")
    return a


def da_paridade(resultado: dict, campo: str) -> str:
    """Sugestão para um agregado que difere entre o modelo existente e o novo."""
    u = resultado.get("ultimo_dia") or {}
    e, n = (u.get(x) or resultado.get(x) or {} for x in ("existente", "novo"))
    dif = set(resultado.get("diferentes") or ())
    try:
        dobrou = "linhas" in dif and "chaves" in e and str(e["chaves"]) == str(n["chaves"]) and int(n["linhas"]) > int(e["linhas"])
    except (KeyError, TypeError, ValueError):
        dobrou = False
    return NOSSO if dobrou else SEM      # as mesmas chaves com mais linhas: a nossa junção repetiu linhas


def testar() -> int:
    casos = []

    def recusa(a):
        try:
            validar("x", a)
        except SystemExit:
            return True
        return False
    certo = {"classe": ANTIGO, "motivo": "m", "aprovado_por": "Ana"}
    casos.append(("as 3 classes que explicam passam, com motivo e pessoa", not any(recusa({**certo, "classe": c}) for c in EXPLICADAS)))
    casos.append(("as 3 que bloqueiam não se aceitam", all(recusa({**certo, "classe": c}) for c in BLOQUEIAM)))
    casos.append(("classe desconhecida ou ausente é recusada e bloqueia", recusa({**certo, "classe": "outra"}) and recusa({"motivo": "m", "aprovado_por": "Ana"}) and bloqueia("outra") and bloqueia(None)))
    casos.append(("sem motivo, sem pessoa ou com agente, é recusada", recusa({**certo, "motivo": " "}) and recusa({**certo, "aprovado_por": ""}) and recusa({**certo, "aprovado_por": "Copilot"})))
    r = {"existente": {"linhas": 10, "chaves": 10, "soma_v": 5}, "novo": {"linhas": 20, "chaves": 10, "soma_v": 10}, "diferentes": ["linhas", "soma_v"]}
    casos.append(("mais linhas com as mesmas chaves é defeito nosso", da_paridade(r, "soma_v") == NOSSO))
    casos.append(("por dia, vale o último dia em comum", da_paridade({"ultimo_dia": {"existente": r["existente"], "novo": r["novo"]}, "diferentes": r["diferentes"]}, "linhas") == NOSSO))
    casos.append(("valor diferente sem padrão fica sem explicação", da_paridade({**r, "novo": {"linhas": 10, "chaves": 10, "soma_v": 7}, "diferentes": ["soma_v"]}, "soma_v") == SEM))
    casos.append(("a sugestão do código nunca explica", all(bloqueia(da_paridade(x, "v")) for x in (r, {}, {"diferentes": ["linhas"]}))))
    for n, ok in casos:
        print(f"{'ok   ' if ok else 'FALHA'} {n}")
    print(f"{sum(ok for _, ok in casos)}/{len(casos)} testes passaram")
    return 0 if all(ok for _, ok in casos) else 1


if __name__ == "__main__":
    if sys.argv[1:] == ["testar"]:
        sys.exit(testar())
    print(__doc__)
    sys.exit(2)
