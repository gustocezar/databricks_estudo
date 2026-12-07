# Piloto de sinistros · segunda base da prova da P50 (framework por módulos)

> 06/12/2026. Base **fictícia** de sinistros de seguro de vida, gerada por
> [`base_ficticia_sinistros.py`](../aplicar-base-bruta/base_ficticia_sinistros.py) a pedido do dono, com 10 defeitos
> plantados. O dono escolheu aplicar **só os módulos regras e qualidade** (G11, D-008); o núcleo e o antes × depois
> entram sempre. Só apelidos aqui (R10).

| Arquivo | O que tem |
|---|---|
| [MODULOS.md](MODULOS.md) | o assessment por módulo, hoje (`modulos.py avaliar`) |
| [PLANO.md](PLANO.md) | o plano: núcleo → regras → qualidade → antes × depois, e o que ficou de fora |
| [TAREFAS.md](TAREFAS.md) | só as tarefas do plano (`planejar --gravar-tarefas`), com o resultado de cada uma |
| [ORIGENS.md](ORIGENS.md), [LINHAGEM.md](LINHAGEM.md), [CENARIO.md](CENARIO.md), [DESCOBERTA.md](DESCOBERTA.md) | o núcleo (E0 e E1) |
| [DECISOES.md](DECISOES.md) | G0 a G11, as respostas do G3 (no lugar da ficha) e o plano de ação |
| [regras/](regras/) | as 12 regras aprovadas no G4 (no lugar do mapeamento, que só serve ao medalhão) |
| [qualidade_conferencia.json](qualidade_conferencia.json) | o que cada regra reprovou na execução do DQX |
| [ANTES_DEPOIS.md](ANTES_DEPOIS.md) | Qualidade medida dos dois lados; as outras 8 dimensões "fora do plano" |

O código fica em [`dominios/piloto_sinistros/`](../../dominios/piloto_sinistros/gerar_qualidade.py).

## Gabarito × regras (o que o framework achou)

| Defeito plantado | Linhas | Regra que mede | Reprovadas |
|---|---|---|---|
| E1 aviso duplicado | 76 | `aviso_duplicado` (aviso) | 152 (o DQX conta as duas linhas do par) |
| E2 CPF nulo | 109 | `cpf_segurado_nulo` (aviso) | 109 |
| E3 aviso antes da ocorrência | 172 | `aviso_antes_da_ocorrencia` (aviso, candidata do agente) | 172 |
| E4 ocorrência no futuro | 25 | `ocorrencia_no_futuro` (erro) | 25 |
| E5 valor reclamado zero | 39 | `valor_reclamado_nao_positivo` (erro) | 39 |
| E6 causa fora do domínio | 79 | `causa_fora_do_dominio` (aviso) | 79 |
| F1 indenização órfã | 68 | `indenizacao_sem_sinistro` (erro) | 68 |
| F2 pago acima do reclamado | 88 | nenhuma: compara duas tabelas por linha (fora no G4) | — |
| F3 pagamento antes do aviso | 47 | nenhuma: compara duas tabelas por linha (fora no G4) | — |
| F4 indenização duplicada | 30 | `indenizacao_duplicada` (aviso) | 60 |

8 dos 10 defeitos medidos com o número exato do gabarito; os 2 de fora pedem uma checagem por conjunto (junção), não
por linha. `aviso_no_futuro` (25) e `pagamento_no_futuro` (9) reprovam linhas que vêm do E4: aviso e pagamento de
ocorrência no futuro. `status_fora_do_dominio` e `forma_pagamento_fora_do_dominio` ficaram em zero, e aparecem assim.
