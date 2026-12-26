"""Quem pode aprovar: uma pessoa. O agente propõe, não assina. Fonte única da regra, usada pela mudança do Power BI, pelas
melhorias, pela homologação e pelas telas do estúdio. É um nome registrado, não uma assinatura.

  python3 governanca/aprovador.py testar     casos sem rede (CI, pelo mudar.py testar)
"""
import re
import sys

AGENTES = {"agente", "agent", "assistente", "ia", "ai", "llm", "bot", "claude", "copilot", "codex", "cursor", "chatgpt", "gpt", "gemini"}
JUNTO = {"code", "github", "microsoft", "google", "openai", "anthropic", "cli", "o", "a", "de", "do", "da"}      # "Claude Code", "o agente de IA"


def eh_pessoa(nome) -> bool:
    """Falso para vazio e para nome só de agente. "Claude Dupont" é uma pessoa; "Claude Code" não."""
    ps = re.findall(r"[^\W\d_]+", nome.lower()) if isinstance(nome, str) else []
    return bool(ps) and not (set(ps) & AGENTES and set(ps) <= AGENTES | JUNTO)


def testar() -> int:
    casos = [("vazio, espaço, número e outro tipo não assinam", not any(map(eh_pessoa, ("", " ", "123", None, 1, ["Ana"])))),
             ("nome de agente não assina, em qualquer escrita", not any(map(eh_pessoa, ("agente", "Claude", " COPILOT ", "codex", "ia", "Claude Code", "GitHub Copilot", "o agente de IA", "gpt-5", "claude_code")))),
             ("pessoa assina, mesmo com nome parecido", all(map(eh_pessoa, ("Maria", "Ana de Souza", "eu", "Claude Dupont", "Jean-Claude", "Iara"))))]
    for n, ok in casos:
        print(("ok    " if ok else "FALHA ") + "aprovador: " + n)
    return sum(not ok for _, ok in casos)


if __name__ == "__main__":
    sys.exit(1 if testar() else 0)
