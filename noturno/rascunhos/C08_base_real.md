# Rascunho · rodar o spec numa base real (C08)

> 30/11/2026. O [spec](../../specs/aplicar-base-bruta/SPEC.md) está pronto e foi ensaiado com o pos_venda. O que falta é
> uma base real e as suas aprovações nos 9 gates (G1 a G9). Este rascunho junta o que você precisa decidir antes de
> começar, para a primeira sessão render.

## Antes da sessão

| Pergunta | Por que importa | Gate |
|---|---|---|
| Qual base (catálogo e tabela bruta) e quem é o dono do negócio dela? | define a pasta `specs/<nome>/` e quem responde o questionário | G1 |
| Você pode conceder privilégio no catálogo da base? | decide a trilha do DQX: A (código, sem privilégio) ou B (Studio como app) | G2 |
| A base tem dado pessoal real? | decide a tag `dado_pessoal` e, se a Genie for aberta a mais gente, a máscara | G7 |
| Há vaga de app e de Lakebase? | hoje há 1 vaga de app e o Lakebase já está em uso; sem vaga, só a trilha A | G8 |
| Qual a cota disponível por dia? | a criação dos objetos e a primeira carga gastam cota | G5, G6 |

O detector diz o que cabe no seu acesso, só com leitura:

```bash
python3 governanca/cenario.py detectar
```

Para simular só código, acrescente `--nivel-max N0`.

## Na sessão

1. `mkdir -p specs/<nome> && cp specs/aplicar-base-bruta/modelos/*.md specs/<nome>/`
2. Seguir `specs/<nome>/TAREFAS.md` de cima para baixo. O agente para em cada gate e espera a sua aprovação.
3. Anotar no `specs/<nome>/` o que o spec não previu. Isso volta para o spec e para o guia 06 como ajuste.

## O que o loop pode adiantar sem a base

Nada que gaste cota. Pode revisar o spec contra as mudanças das fontes (o vigia já cobre os aceleradores citados) e
manter o `PASSO_A_PASSO.md` em dia com a CLI v1.28.0.
