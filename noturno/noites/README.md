# Relatórios das noites

Um arquivo por noite, `AAAA-MM-DD.md` (a data em que a rodada começou), escrito pelo agente noturno ([roteiro](../PROMPT.md)).
O mais recente é o que o dono lê de manhã.

## Modelo

```markdown
# Noite de DD/MM/AAAA

- **Rodada:** início HH:MM, fim HH:MM, modo janela|manual, prazo HH:MM; DBU do dia no início: N
- **Noites sem relatório desde a última:** nenhuma | DD/MM, DD/MM (do preflight)
- **Resultado:** N itens feitos, N bloqueados, N lacunas novas; CI do último commit: success|failure

## Feitos
| Item | O que mudou | Commit | Conferência |
|---|---|---|---|

## Bloqueados
| Item | Motivo | O que destrava |
|---|---|---|

## Fontes
| Fonte | O que mudou | Veredito | Por quê |
|---|---|---|---|

## Lacunas novas
| Item | Classe | Por que entrou |
|---|---|---|

## Para o dono
1. decisão ou ação, em ordem de impacto, com o item C

## Avisos e erros
- ...

<!-- briefspec:outcome:v1 -->
## Outcome Brief

Status: DONE | REVIEW | DECIDE | BLOCKED | FAILED
Outcome: uma frase com o que ficou verdadeiro depois da noite.
Human action: None | a menor ação do dono

Proof:
- [direct/pass] `comando rodado nesta noite` → resultado visto
- [reported/info] `gh run view` do commit abc1234 → o que outra fonte diz

Gaps:
- None | o que não foi provado

Next:
- None | até 3 passos

Open:
- None | até 3 decisões em aberto
<!-- /briefspec -->
```

### O Outcome Brief do fim (desde 16/12/2026)

O relatório termina com o bloco acima, que separa o que a noite **provou** do que ela só **relatou**.
`docs/validar_docs.py` (no CI) reprova o relatório sem o bloco ou fora do contrato; para conferir antes do commit, rode
`python3 noturno/brief.py validar noturno/noites/AAAA-MM-DD.md`.

- **Status:** `DONE` só quando tudo o que a noite fez tem prova direta e não há lacuna nem decisão do dono; `REVIEW`
  quando há o que o dono conferir; `DECIDE` quando um item espera decisão (o item C vai em Open); `BLOCKED` quando a
  rodada parou por algo de fora (cota, preflight); `FAILED` quando o que foi tentado não deu certo.
- **Proof:** de 1 a 5 itens, cada um com `[base/resultado]` e onde conferir (comando, caminho, URL ou commit).
  - `direct`: o agente rodou nesta rodada e viu a saída;
  - `derived`: inferido de uma prova direta, com a inferência escrita;
  - `reported`: dito por outra fonte que o agente não conferiu, como o CI de outro commit ou o relatório de ontem.
- **Gaps:** o que ficou sem prova. Uma lacuna não vai escondida em Next.
- O contrato é o do Outcome Brief (skill `outcome-brief` do brief-spec); `noturno/brief.py` o confere sem o CLI.
