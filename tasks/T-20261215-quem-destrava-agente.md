---
id: T-20261215-quem-destrava-agente
title: "A regra QUEM reconhece \"agente\" na coluna Espera do 09"
status: ready
format_version: 3
profile: standard
effort: XS
budget_iterations: 15
agent: any
parent: (none)
depends_on: []
supersedes: (none)
touches_paths: [docs/funcionalidades.py]
creates_paths: []
source_note: "docs/11_FUNCIONALIDADES.md, lacuna 28 (Espera \"agente\" classificada como \"não anotado\")"
created: "2026-12-15T00:00:00Z"
tags: []
owner: (none)
priority: P2
severity: feature
due_date: (none)
precondition: (none)
blocked_reason: (none)
security_class: (none)
source_action_item: (none)
tracker_ref: (none)
execution_backend: claude-code
signed_off: true
signed_off_by: dono
signed_off_at: 2026-12-16T00:35:01Z
accepted: true
accepted_by: dono
accepted_at: 2026-12-16T00:35:52Z
signed_off_sig: hmac-sha256-v3:3b57e5e5:ec36de002985e06c22429ea0b232978c27895339bbff78fa5ae4108d47726617
accepted_tier: 1
accepted_attempt_id: a1e7d799-b6da-4b07-9dde-a5c82bc8e090
accepted_authorization_ref: hmac-sha256-v3:3b57e5e5:ec36de002985e06c22429ea0b232978c27895339bbff78fa5ae4108d47726617
acceptance_record_digest: sha256:4b52014024d518edb046383d01253115010b2e7f92cd14ab3cf9215b48ed9a64
---

# A regra QUEM reconhece "agente" na coluna Espera do 09

> **Why:** O 09 anota "agente" na coluna Espera do bloco Completude por coluna crítica, mas a regra QUEM de docs/funcionalidades.py só reconhece cota, tempo, agenda, gerador e um dia. A lacuna cai em "não anotado", no fim da ordem de impacto, e o mapa de funcionalidades conta uma lacuna de agente a menos.

## Goal

quem_destrava devolve "agente" quando a Espera diz "agente", sem mudar a ordem das regras (pessoas, depois dono, depois agente) nem o "não anotado" da Espera vazia; o testar do script ganha o caso.

## Context

Só a fonte docs/funcionalidades.py. Os arquivos gerados (docs/11_FUNCIONALIDADES.md, docs/funcionalidades/*) não se editam à mão: o gerar roda depois do aceite, fora desta tarefa (tabela Fonte x gerado do AGENTS.md). Sem rede, sem Databricks.

## Behavior

- **B-1** — GIVEN a coluna Espera do 09 com o texto "agente" (sozinho ou com outras palavras de agente) WHEN quem_destrava classifica a Espera THEN devolve "agente"
- **B-2** — GIVEN Esperas que já casavam antes (pessoas, dono, cota) ou vazias WHEN quem_destrava classifica THEN o resultado não muda, e "pessoas e agente" continua "pessoas" (o primeiro padrão vence)
- **B-3** — GIVEN o testar sem rede do script WHEN roda THEN tem um caso próprio para a Espera "agente" e esse caso passa

## Success Criteria

```bash
# eval_1: tabela de Esperas reais e de borda classificada pela função (independe do teste que o executor escreve)
eval_1() {
  python3 -c "import sys; sys.path.insert(0, 'docs'); import funcionalidades as f; c = {'agente': 'agente', 'Agente': 'agente', 'agente; cota': 'agente', 'pessoas e agente': 'pessoas', 'dono e agente': 'dono', 'segredos': 'dono', 'cota': 'agente', '': 'não anotado', 'o 09 não diz o que espera': 'não anotado'}; r = {k: f.quem_destrava(k) for k in c}; assert r == c, r"
}

# eval_2: o testar do script tem o caso da Espera "agente" e ele passa
eval_2() {
  python3 -c "import subprocess, sys; o = subprocess.run([sys.executable, 'docs/funcionalidades.py', 'testar'], capture_output=True, text=True).stdout; ok = [l for l in o.splitlines() if l.startswith('ok    ') and 'agente' in l and 'Espera' in l]; sys.exit(0 if ok else 1)"
}

```

## Validation Card

```yaml
success_criteria:
  - id: eval_1
    description: "tabela de Esperas reais e de borda classificada pela função (independe do teste que o executor escreve)"
    runnable: bash
    check_type: deterministic
    verifies: [B-1, B-2]
    terminal: false
    expected_duration_sec: 5
  - id: eval_2
    description: "o testar do script tem o caso da Espera \"agente\" e ele passa"
    runnable: bash
    check_type: deterministic
    verifies: [B-3]
    terminal: true
    expected_duration_sec: 10
retry_policy:
  max_iterations: 15
  circuit_breaker_no_progress: 3
  on_terminal_failure: park_with_context
agent_contract:
  version: 2
  read: [intent, behavior, contract, guardrails]
  produce: [code, tests]
  required_tools: [git, bash]
  timeout_minutes: 30
  sandbox_type: host
  output_artifacts: []
  mcp_dependencies: []
  emit: [pass, fail, retry_with_reason, parked_with_context]
  backend_metadata: {}
```

## Exit Check

```bash
eval_1 && eval_2
```

## Rollback Plan

Revert only the declared write surface and park the task with context.

## Observability Hooks

(none — no runtime observability required)

## Anti-Patterns

- Editar docs/11_FUNCIONALIDADES.md ou docs/funcionalidades/* à mão (são gerados).
- Mudar a ordem de QUEM ou criar uma regra que faça "pessoas e agente" virar "agente".
- Fazer o testar passar por um caso que não chama quem_destrava.

## Do-Not-Touch

- `docs/11_FUNCIONALIDADES.md`
- `docs/funcionalidades/`
- `docs/CHANGELOG.md`
- `docs/validar_docs.py`
- `.github/workflows/ci.yml`
- `noturno/noites/`
- `noturno/PROMPT.md`

## Open Questions

(none — this task is fully specified)
