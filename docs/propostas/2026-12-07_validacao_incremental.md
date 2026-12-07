# Proposta · custo da qualidade e validação incremental (lacuna 9 da diretoria de dados)

Escrita pelo loop da madrugada de 07/12/2026 (item N55 do [backlog](../../noturno/BACKLOG.md)). É uma proposta: nada
foi mudado no workspace, e a escolha é do dono.

## O custo medido

Fonte: `pos_venda.finops.uso_jobs_diario`, últimos 30 dias, lida em 07/12 às 01:40, a preço de lista (`ListCost`; no
Free Edition não há fatura). Os jobs fora do pos_venda e os sem projeto ficam de fora. A tabela de billing chega com
algumas horas de atraso, então os jobs de 06/12 (os dois pilotos) ainda aparecem quase sem custo.

| Job | Papel | Execuções | Custo (US$) | Por execução | Duração média |
|---|---|---|---|---|---|
| `dqx-studio-task-runner` | qualidade, trilha B (app) | 288 em 14 dias | 31,47 | 0,122 | 3,1 min |
| `pos_venda_conformidade_sonda` | conformidade e chaves | 14 | 2,83 | 0,213 | 10,4 min |
| `pos_venda_dqx_codigo` | qualidade, trilha A | 3 | 0,12 | 0,036 | 5,4 min |
| `pos_venda_carga_diaria` | a carga, para comparar | 25 | 3,22 | 0,142 | 15,5 min |

O que isso diz:
- **A qualidade custa quase 10 vezes a carga.** Só o DQX Studio custou 31,47 contra 3,22 da carga, em 30 dias.
- **O Studio roda cerca de 20 vezes por dia** (288 execuções em 14 dias). Por que tantas vezes ainda não foi conferido;
  a hipótese é uma execução por conjunto de regras e tabela.
- **O DQX como código também relê tudo.** No piloto de sinistros, foram cerca de 5,5 minutos para 65 mil linhas.

## O que propomos

1. **Indicador de custo da qualidade** (feito em 07/12, `pos_venda.qualidade_central.v_custo`; veja o CHANGELOG), na visão central (`pos_venda.qualidade_central`): custo por dia e por mil
   linhas avaliadas, por domínio, juntando `finops.uso_jobs_diario` com as linhas avaliadas de `v_falhas`. Só código e
   leitura. É o próximo passo natural, e o loop pode fazê-lo numa noite.
2. **Validação incremental no DQX como código (trilha A).** Avaliar só o dia novo do dado (`data_extracao` da carga)
   em vez da bronze inteira, e acumular o resultado. A visão de falhas já lê por dia, então nada muda para quem
   consulta. A vigência (P41) continua valendo, porque o filtro da versão é pela data do dado. Pede teste de paridade
   (incremental × completo) em pelo menos 7 dias antes de trocar.
3. **Change Data Feed na bronze**, como alternativa ao filtro por data, quando a origem reenvia dias antigos. Pede
   ligar o CDF na tabela, o que é mudança de propriedade de tabela e precisa do sim do dono.
4. **Frequência do DQX Studio.** Primeiro, conferir de onde vêm as 20 execuções por dia (trilha B, `registro_studio.py`).
   Se a hipótese se confirmar, juntar os conjuntos de regras por tabela, ou rodar uma vez por dia depois da carga, deve cortar a maior parte do
   custo. Esta é decisão do dono: a agenda do Studio está na lista do que não se muda sem ele.

## O que fica com o dono

- se a trilha A passa a ser incremental (item 2) e se a bronze ganha CDF (item 3);
- a frequência e o agrupamento do DQX Studio (item 4);
- se o custo da qualidade ganha uma meta (por exemplo, no máximo o custo da carga).
