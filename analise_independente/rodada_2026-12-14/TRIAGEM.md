# Triagem da rodada de 14/12/2026 · o que o projeto fez com cada achado

> Escrita pelo projeto, não pelo revisor. O parecer do revisor fica sem edição no [README](README.md), com as
> contraprovas em [VERIFICACAO.md](VERIFICACAO.md). Cada achado foi triado em separado (L41, L71): reproduzido no
> `main`, julgado e, quando procede, corrigido com teste.

**Ponto de corte para a próxima rodada:** commit `3366bfb` (14/12/2026). Os relatórios abaixo avaliaram o `380b62e`,
anterior às correções.

## 1 · Revisor independente (Codex), commit avaliado `7261447`, publicado em `380b62e`

| Achado | Procede? | O que o projeto fez | Prova |
|---|---|---|---|
| Alta · a fábrica (P54) declara `PRONTO` com checklist só com título e com o G0 aberto "aguardando escolha do dono" | sim, reproduzido | checklist sem tarefa dá `BLOQUEADO`; só uma dispensa explícita no começo do Resultado (`DE_LADO`) põe tarefa de lado; gate, só com a D-### do dono registrada | `3366bfb`; `fabrica.py testar` 26/26; a contraprova dá `BLOQUEADO` e `ESPERA_DONO` |
| Alta · o E9 aceita a execução de outra base, outra versão e 0 linhas avaliadas como prova da regra | sim, reproduzido | cada regra de cada base precisa de resultado com a mesma base, uma versão aprovada do catálogo e linhas avaliadas (`regras_sem_medida`) | `3366bfb`; `antes_depois.py testar` 23/23; a contraprova dá saída 1 e "0 de 9" |

**Critério ajustado:** o parecer pede a "versão vigente na janela avaliada". O projeto não usa esse critério, porque a
vigência segue a data do dado (P41). No piloto de crédito, as versões 2 de 06/12 avaliaram 0 linhas da janela
anterior, de propósito, e a versão 1 da mesma regra mediu as linhas. Exigir a v2 recusaria um piloto correto. O
critério adotado: alguma versão aprovada da mesma regra, na mesma base, mediu linhas.

## 2 · Relatório externo (Kimi), 6ª edição, commit avaliado `380b62e`

O relatório fica fora do repositório (é do dono); aqui vai só a triagem das afirmações, conferidas no `main`.

| Afirmação | Conferência | Julgamento |
|---|---|---|
| Os 2 limites altos de 14/12 se reproduzem | reproduzidos também aqui no `380b62e`; fechados no `3366bfb` | procedia; **já corrigido**. A recomendação de usar a fábrica "como navegador, não como juiz" vale para o `380b62e` |
| 12 releases em 10 dias | `git tag`: v1.0.0 a v1.7.0, 12 tags, de 04/12 a 13/12 | correto |
| ~788 arquivos, ~47 mil linhas de Python, ~37,3 mil de Markdown | `git ls-files`: 788; 47.054; 37.327 | correto |
| C30: os bundles não fixam o host | `host` só aparece em comentários dos `databricks.yml` | correto; ele fala em "7 bundles" num ponto e em "10" noutro: são 10 `databricks.yml` |
| `fact_baixa` virou visão sobre `fact_movimento_financeiro` | `carga_diaria/gerar_carga.py` (N101) | correto |
| Base real do C08 criada e vazia | CHANGELOG: `piloto_real.bruto.entrada`, volume vazio | correto |
| Maturidade 2,8 de 3 | [quadro de maturidade](../../governanca/maturidade/MATURIDADE.md) | correto |
| "Qualidade subiu ao nível 2; falta a regra P0 para o 3" | o quadro dá **Qualidade e completude: 3 · gerido**; os pilares no nível 2 são Catálogo (tags e DOC01) e Genie e apps (scanner) | **incorreto**. As regras P0 seguem pendentes no 09 (P51), mas não seguram o nível do pilar |
| O E9 deve cruzar a "versão vigente na janela" | — | mesmo ajuste de critério da seção 1 |

## 3 · Para a próxima rodada

- Partir do `3366bfb` ou depois, e rodar de novo as contraprovas de [VERIFICACAO.md](VERIFICACAO.md). As asserções de
  lá registram o comportamento antigo e agora devem falhar: a fábrica dá `BLOQUEADO` e `ESPERA_DONO`, e o E9 dá saída
  1.
- Seguem abertos, por depender do dono ou de dado real: um piloto real conduzido só pelo `NEXT=` (C08), o ganho
  financeiro e a adoção por pessoas medidos, e as regras P0 com a meta do score.
