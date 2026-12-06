# Decisões e plano de ação · piloto_credito

> Uma linha por decisão, com a origem (`P##`, `M#`, `L##` ou arquivo) e quem aprovou. Contrato:
> [SPEC](../aplicar-base-bruta/SPEC.md).

## Decisões

| Id | Data | Gate | Decisão | Alternativa descartada | Origem | Aprovado por |
|---|---|---|---|---|---|---|
| D-000 | 06/12/2026 | G0 | 4 bases fictícias (`origem_a` a `origem_d`), desenho 3: dois fatos (posição e pagamento) com clientes e contratos conformados; matriz em ORIGENS.md | desenhos 1 e 2 | SPEC § 10, R9 | dono, no chat |
| D-001 | 06/12/2026 | G1 | catálogo `catalogo_piloto`, schemas novos `silver`, `gold` e `dq`; o schema de origem (`schema_origem_piloto`) só é lido (R1); código na pasta do piloto, com os nomes reais só em tempo de execução | outro catálogo | P01, R1 | dono, no chat |
| D-002 | 06/12/2026 | G2 | trilha A: DQX como código, num job (`dqx_codigo/` como modelo); nunca misturar com o Studio na mesma tabela | trilha B (DQX Studio, já instalado) | P38, SPEC § 8 | dono, no chat |
| D-003 | 06/12/2026 | — | `origem_c` é foto completa diária (Auto CDC a partir de snapshot); `origem_a` e `origem_b`, carga completa (snapshot, SCD2 no cadastro); `origem_d`, eventos (append) | tratar a posição como eventos | P06 | agente, pela T1.2b (30 fotos de ~20 mil linhas) |
| D-004 | | G7 | meta de acerto da Genie | | P21, P24 | |
| D-005 | 06/12/2026 | G3 | script e LLM do agente | híbrido com a Genie; só o script | SPEC § 13, R11 | dono, no chat |
| D-006 | | G10 | tags obrigatórias de computação e de tabela, e os perfis de custo (project, team, centro de custo e política de uso) | | P44, `governanca/tags_obrigatorias.yml` | |
| D-007 | 06/12/2026 | G0 | não se aplica: a linhagem não acha nenhum ativo a jusante nem espaço Genie (LINHAGEM.md), então o modelo nasce do zero | A e B (não há o que avaliar) | SPEC § 14, P45 | evidência da T0.0b |
| D-008 | 06/12/2026 | — | o piloto ganha um painel de qualidade por regra (% que atende e % que não atende, por base, dimensão e dia), sobre `dq_metricas_regras` (T4A.4), e uma apresentação no fechamento (T6.4) | só o painel; nenhum dos dois (o SPEC não pede apresentação) | P12, P48 | dono, no chat |

## Plano de ação (T4.9)

| Regra ou achado | Reprovadas | Quem age | Ação | Pronto quando |
|---|---|---|---|---|
| | | | | |

## Bloqueios e lições novas

| Data | O que aconteceu | Regra que fica | Tarefa |
|---|---|---|---|
| 06/12/2026 | o catálogo entrou como "outro nome" de `origem_a`, e o CENARIO disse "Destino: `origem_a`" | catálogo e schema ganham apelido próprio no mapa local (`catalogo_piloto`, `schema_origem_piloto`) | T0.0 |
| 06/12/2026 | a análise física escreve o nome curto (`schema.tabela`), que o mapa só com o nome completo não troca | o mapa local leva também o nome curto de cada tabela em `outros_nomes` | T0.5 |
| 06/12/2026 | o `gerar_catalogo.py` supõe uma tabela só (`padrao.coluna_data`) e tem os nomes do pos_venda fixos no código (`S`, `BRONZE`, `QUARENTENA`, `DQX_YAML`) | um catálogo por base, no mesmo formato, validado com `validar_catalogo()`; parametrizar o gerador fica para a E3 (o `gerar`, o `aplicar` e o `conferir` precisam do destino) | T2.3 |
| 06/12/2026 | a regra candidata `pagamento_no_futuro` achou 100 pagamentos no futuro, defeito plantado pelo gerador que faltava no gabarito | o gabarito ganhou o D6, com nota de que entrou depois; a regra nova paga a si mesma | T2.3 |
| 06/12/2026 | o SPEC não tem tarefa de apresentação, e a T4A.4 pede o painel sem dizer o que medir; o dono pediu os dois | a T4A.4 do piloto diz o que medir (% que atende e que não atende por regra) e o piloto ganhou a T6.4 (apresentação, P48); levar as duas para o modelo de TAREFAS do SPEC fica para o fechamento | T4A.4, T6.4 |
