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
```
