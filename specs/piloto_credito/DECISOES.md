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
| D-004 | 06/12/2026 | G7 | meta de acerto da avaliação da Genie: 90% das perguntas com gabarito, em cada espaço | 100%; 80% | P21, P24 | dono, no chat |
| D-005 | 06/12/2026 | G3 | script e LLM do agente | híbrido com a Genie; só o script | SPEC § 13, R11 | dono, no chat |
| D-006 | 06/12/2026 | G10 | computação: perfil `piloto-credito` em `governanca/tags_obrigatorias.yml` (project `piloto_credito`, team `squad-credito-piloto`, cost_center `cc-piloto-credito`, provisório), environment pelo target; as tags de tabela seguem a lista do projeto e entram na E5 | usar o perfil do pos_venda (misturaria o custo) | P44, `governanca/tags_obrigatorias.yml` | dono, no chat (proposta do agente) |
| D-007 | 06/12/2026 | G0 | não se aplica: a linhagem não acha nenhum ativo a jusante nem espaço Genie (LINHAGEM.md), então o modelo nasce do zero | A e B (não há o que avaliar) | SPEC § 14, P45 | evidência da T0.0b |
| D-008 | 06/12/2026 | — | o piloto ganha um painel de qualidade por regra (% que atende e % que não atende, por base, dimensão e dia), sobre `dq_metricas_regras` (T4A.4), e uma apresentação no fechamento (T6.4) | só o painel; nenhum dos dois (o SPEC não pede apresentação) | P12, P48 | dono, no chat |
| D-009 | 06/12/2026 | G5 | código em `dominios/piloto_credito/` (padrão do SPEC), com gerador próprio; a bronze é a própria origem (só leitura); cada execução reprocessa tudo (INSERT OVERWRITE nas tabelas criadas com comentário, que preserva os metadados) e o SCD2 do cliente vai por MERGE; job sem agenda | copiar e adaptar `carga_diaria/` (pos_venda, uma base, eventos gerados); Auto CDC a partir de snapshot (D-003), que fica para quando a origem receber fotos novas | P05, P06, R1, R7 | agente, com o sim do dono para a E3 |
| D-010 | 06/12/2026 | — | plano de ação (T4.9): quem age é cadastro (`origem_a`), originação (`origem_b`), cobrança (`origem_c`) e tesouraria (`origem_d`), as duas áreas juntas nas regras entre bases; limite de 1% nos 6 avisos, como versão 2 com vigência a partir de 06/12/2026 (P41); as falhas até 06/12/2026 triadas como `esperado` (defeitos plantados); rito semanal de triagem às segundas de manhã sobre `v_triagem_pendente` | um papel só; limite zero ou nulo; triar como `dado_ruim` ou deixar para o rito; sexta à tarde | P41, 05 · plano de ação | dono, no chat |
| D-011 | 06/12/2026 | — | E5: os scripts de governança passam a receber um domínio (`--dominio`, registro em `governanca/dominios.py`), com o pos_venda como padrão e o conteúdo do piloto (ontologia, chaves, Wiki) em `dominios/piloto_credito/`; semântica no nível completo (tags governadas, domínio e subdomínios, Pages, certificação e Wikis); 4 metric views: carteira em aberto, recebimentos, atraso e qualidade, com saldo semiaditivo e início e fechamento no total (L86) | scripts próprios do piloto; nível N0; menos metric views | P13 a P19, P42, P43 | dono, no chat |
| D-012 | 06/12/2026 | G7 | Genie do piloto (T6.1): 2 espaços, negócio (carteira, atraso e recebimentos) e qualidade (os donos das regras e a triagem); as fontes são só a ontologia do piloto (entidades e as 4 metric views), sem coluna pessoal, então não há máscara e o acesso segue a C01 (grupo que lê só as fontes dos espaços) | ontologia e gold sem máscara; máscara na gold (ABAC); 1 ou 3 espaços | P15, P17, P21, C01 | dono, no chat |
| D-013 | 06/12/2026 | — | a próxima versão de entrega do framework fecha com o piloto completo (E6 a E8): a reaplicação provada de ponta a ponta, com resiliência, conformidade e sustentação, e não só até o consumo; o fechamento segue `docs/VERSOES.md` (tag e release com o sim do dono) | fechar já até a E6, com E7 e E8 como limitação conhecida | docs/VERSOES.md | dono, no chat |
| D-014 | 06/12/2026 | G5 | sustentação do piloto (E8) num schema próprio, `sustentacao` do catálogo do piloto, gerada pelo mesmo `sustentacao/gerar_sustentacao.py` com `--dominio piloto_credito` (conteúdo em `dominios/piloto_credito/sustentacao.py`); agenda do job às 07:00 (liga no T7.4) e meta provisória às 07:30, revista com 20 execuções da agenda; alerta às 07:35, pausado | visões multiprojeto em `pos_venda.sustentacao`; agenda às 05:30 com meta às 06:00, junto da carga do pós-venda | P28, P40, D-011 | dono, no chat |

## Plano de ação (T4.9)

> **Aprovado pelo dono em 06/12/2026 (D-010).** Números da última execução do job (fonte `dqx` da
> `{catalogo_piloto}.regras.v_falhas_regras`; nas regras de erro, iguais à barreira). Quem age é um papel, nunca uma
> pessoa. A base é fictícia: cada falha é um defeito plantado pelo gerador (gabarito em MAPEAMENTO), então "corrigir
> na origem" aqui quer dizer corrigir o gerador ou aceitar o defeito como esperado. O critério de pronto segue o
> [05](../../docs/05_SKILLS_E_GANHOS.md): a regra volta a zero, ou fica abaixo do limite aceito.

| Regra (base) | Tipo | Reprovadas | Período com falha | Quem age | Ação | Pronto quando |
|---|---|---|---|---|---|---|
| `saldo_inconsistente` (origem_c) | erro | 1.758 | 30 dias de nov/2026 | cobrança (dona da posição) | recalcular o saldo na origem (principal + juros + multa) | a barreira não barra mais nenhuma linha por esse motivo |
| `contrato_nulo` (origem_c) | erro | 642 | 30 dias de nov/2026 | cobrança | preencher o contrato na posição ou tirar a linha da foto | zero barradas |
| `atraso_negativo` (origem_c) | erro | 302 | 30 dias de nov/2026 | cobrança | corrigir o cálculo dos dias de atraso | zero barradas |
| `moeda_invalida` (origem_b) | erro | 94 | mai/2024 a out/2026 | originação (dona dos contratos) | corrigir a moeda ou converter para BRL | zero barradas |
| `valor_contratado_negativo` (origem_b) | erro | 48 | mai/2024 a out/2026 | originação | corrigir o valor na origem | zero barradas |
| `nascimento_no_futuro` (origem_a) | erro | 19 | dez/2018 a mai/2026 | cadastro | corrigir a data de nascimento | zero barradas |
| `pagamento_no_futuro` (origem_d) | erro | 100 | 25/12/2026 (1 dia) | tesouraria (dona dos pagamentos) | confirmar se é agendamento ou erro de data; se agendamento, a regra vira versão nova | zero barradas, ou versão nova aprovada |
| `posicao_duplicada` (origem_c) | aviso | 2.456 linhas (1.228 repetidas) | 30 dias de nov/2026 | cobrança | uma linha por contrato e dia na foto | zero, ou abaixo do limite aceito |
| `contrato_inexistente` (origem_c) | aviso | 1.770 | 30 dias de nov/2026 | cobrança + originação | achar os contratos que faltam na base de contratos | zero, ou abaixo do limite |
| `pagamento_duplicado` (origem_d) | aviso | 392 linhas (195 repetidas) | jun a dez/2026 | tesouraria | deduplicar na origem | zero, ou abaixo do limite |
| `contrato_sem_cliente` (origem_b) | aviso | 205 | mai/2024 a out/2026 | originação + cadastro | cadastrar o cliente ou corrigir o vínculo | zero, ou abaixo do limite |
| `cliente_duplicado` (origem_a) | aviso | 184 linhas (92 repetidas) | out/2018 a out/2026 | cadastro | unificar o cadastro | zero, ou abaixo do limite |
| `cpf_nulo` (origem_a) | aviso | 60 | abr/2019 a out/2026 | cadastro | completar o CPF | zero, ou abaixo do limite |
| `data_pagamento_invalida`, `pagamento_negativo_sem_estorno` (origem_d) | erro | 0 | — | — | nenhuma: continuam medidas com zero (L84) | já está |

**Limite dos avisos:** 1%, como versão 2 de cada aviso, valendo para o dado a partir de 06/12/2026; o dado anterior
continua julgado pela versão 1 (P41).

**Triagem inicial:** as falhas até 06/12/2026 são defeitos plantados e foram triadas como `esperado`, uma triagem por
regra (12 regras; `gerar_medalhao.py aplicar triagem`, que só insere). A pauta caiu de 561 para 3 linhas.

**Rito semanal:** segunda de manhã, sobre `{catalogo_piloto}.regras.v_triagem_pendente`. Cada linha recebe uma
classificação em `triagem_regras` (`dado_ruim`, `regra_errada`, `fora_da_vigencia` ou `esperado`). Pauta do primeiro
rito, todas da semana de 21/12/2026:
- `pagamento_no_futuro`: 100 de 100 pagamentos com data de 25/12, nas duas fontes. A tesouraria confirma se é
  agendamento (vira versão nova da regra) ou erro de data (dado ruim);
- `pagamento_duplicado` (versão 2): 2 de 100 linhas, 2%, acima do limite de 1%.

## Bloqueios e lições novas

| Data | O que aconteceu | Regra que fica | Tarefa |
|---|---|---|---|
| 06/12/2026 | o catálogo entrou como "outro nome" de `origem_a`, e o CENARIO disse "Destino: `origem_a`" | catálogo e schema ganham apelido próprio no mapa local (`catalogo_piloto`, `schema_origem_piloto`) | T0.0 |
| 06/12/2026 | a análise física escreve o nome curto (`schema.tabela`), que o mapa só com o nome completo não troca | o mapa local leva também o nome curto de cada tabela em `outros_nomes` | T0.5 |
| 06/12/2026 | o `gerar_catalogo.py` supõe uma tabela só (`padrao.coluna_data`) e tem os nomes do pos_venda fixos no código (`S`, `BRONZE`, `QUARENTENA`, `DQX_YAML`) | um catálogo por base, no mesmo formato, validado com `validar_catalogo()`; parametrizar o gerador fica para a E3 (o `gerar`, o `aplicar` e o `conferir` precisam do destino). **Resolvido na T4.8 (06/12):** `ddl(cat, destino)` e `multibase()`, com o pos_venda igual byte a byte | T2.3, T4.8 |
| 06/12/2026 | a regra candidata `pagamento_no_futuro` achou 100 pagamentos no futuro, defeito plantado pelo gerador que faltava no gabarito | o gabarito ganhou o D6, com nota de que entrou depois; a regra nova paga a si mesma | T2.3 |
| 06/12/2026 | o SPEC não tem tarefa de apresentação, e a T4A.4 pede o painel sem dizer o que medir; o dono pediu os dois | a T4A.4 do piloto diz o que medir (% que atende e que não atende por regra) e o piloto ganhou a T6.4 (apresentação, P48); levar as duas para o modelo de TAREFAS do SPEC fica para o fechamento | T4A.4, T6.4 |
| 06/12/2026 | o G10 (tags de computação) vem antes do primeiro deploy, e o CI barra job sem as tags de um perfil | o gerador só grava o job com `TAGS_JOB` preenchido; as camadas rodaram pelo warehouse com o mesmo SQL enquanto o G10 espera | T3.6 |
