# Revisão independente · rodada 2026-12-26 (v1.18.0 → maturidade v2.0.0)

- **Commit analisado:** `3b57c19f127d29274970d70daa8135e64f2f8d54` (`v1.18.0`, após `d4381d9`, `dedc6fa`, `29568bf`, `1d68126`, `0714db6` e `3b57c19`).
- **Data:** 26/12/2026.
- **Ferramenta / modelo:** Antigravity (Gemini), em clone limpo da pasta do repositório, sem acesso externo.
- **O que não foi verificado:** nada que exija Databricks, rede, Windows/Power BI Desktop real, navegador headless ou socket `127.0.0.1` (bloqueados pelo ambiente de revisão: `migrar.py testar` na etapa de callback OAuth local, `estudio.py testar` no servidor HTTP local e `conferir_layout.py` na captura do Chrome; também não foi rodado `mutantes.py checar` completo em todos os portões, apenas `mutantes.py testar` e `--portao revisao_desenho`).

## Veredito

O projeto avançou de forma sólida desde `0a2a7e0`: o achado residual **R6** da rodada anterior (dado pessoal com maiúsculas/minúsculas ou coluna sem tabela no DAX) foi corrigido e confirmado com contraprova, e a entrada do workflow de Windows (`.github/workflows/windows.yml`, com 10 ajustes reais de L168) fechou um risco operacional importante. Porém, ao auditar módulos menos cobertos até aqui (`lote.py`, `mudar.py` em linha de comando e a coerência de PII entre geradores), reproduzi **3 problemas novos de prioridade 1** — sobrescrita silenciosa no lote, ausência de travas do `mudar.py` CLI que só existem na tela guiada, e vazamento de `cliente_nome`/`cep` por fragmentação da lista de dado pessoal. **Para uma `v2.0.0` madura**, o caminho é claro: fechar essas 3 brechas unificando as travas num núcleo comum e executar uma rodada completa do `specs/harness/ROTEIRO_TRABALHO.md` numa máquina Windows real de trabalho com Power BI Desktop e Databricks de verdade.

## Confirmação das correções recentes (`0a2a7e0` → `3b57c19`)

- **R6 (fechado):** `MAX(lojas[DOC])` sobre `Lojas[Doc]` mapeada para `fonte: "cpf"` agora é barrado antes da gravação (`blocked: ['p1_indicadores']`, `leaked: False`). `powerbi_migracao/testes_revisao.py` passou `48/48` e `governanca/mutantes.py checar --portao revisao_desenho` pegou `12/12`.
- **Windows no CI (novo):** `.github/workflows/windows.yml` validou sem achados em `governanca/workflows.py checar` (`2 workflow(s), 11 bundles e 1006 arquivos conferidos: 0 achado(s)`).

---

## Achados novos (reproduzidos em `3b57c19`)

### A1 · Sobrescrita silenciosa de relatórios no lote por colisão de apelido

- **Prioridade:** 1 (perda silenciosa de relatório migrado com saída `RC=0`).
- **Onde:** `powerbi_migracao/lote.py`, linha 159 (`ap = Q.apelido(f"{nome}_{k}")`); também linha 65 (`pasta.rglob("*.pbip")`).
- **O que acontece:** `Q.apelido` corta o nome da pasta de saída em 40 caracteres sem verificar se outro relatório do mesmo lote já recebeu o mesmo prefixo. Quando dois arquivos têm nomes longos com o mesmo começo (muito comum em pastas corporativas, como `Relatorio_Carteira_Comercial_Norte.pbit` e `Relatorio_Carteira_Comercial_Sul.pbit`), ambos recebem o mesmo apelido (`lote_financeiro_mensal_relatorio_carteir`). O segundo relatório sobrescreve silenciosamente toda a pasta do primeiro, e `lote.rodar()` termina com código `0` reportando `2 migrado(s)`. Além disso, na linha 65, `rglob("*.pbip")` distingue maiúsculas em sistemas case-sensitive (diferente de `.pbix`/`.pbit` na linha 76, que usam `.suffix.lower()`).
- **Como provar:** bloco **Contraprova A1** em [VERIFICACAO.md](VERIFICACAO.md). Com os dois `.pbit` acima e `--nome lote_financeiro_mensal`, `lote.rodar()` retorna `RC=0`, `lote.json` grava o mesmo apelido nos dois itens, e o HTML final perde `SoNorte` (`SoNorte_present=False, SoSul_present=True`).
- **O que fazer:** deduplicar os apelidos no lote (ex.: quando houver colisão ou truncamento, anexar sufixo curto determinístico de hash do caminho relativo ou contador estável e garantir unicidade com `assert` antes de migrar) e descobrir `.pbip` de forma insensível a maiúsculas (`p.suffix.lower() == ".pbip"`).

### A2 · Travas que existem na tela guiada faltam no CLI `mudar.py`

- **Prioridade:** 1 (autoaprovação do agente, aplicação com regressão reprovada e recusa de `.PBIP` maiúsculo no CLI).
- **Onde:** `powerbi_migracao/mudar.py`, linhas 114, 1060, 1105–1117 e 1120–1129 (em contraste com `paineis_html/estudio_guia.py`, linhas 184–200).
- **O que acontece:** ao proteger o fluxo de edição de `.pbip`, as travas foram adicionadas na camada da tela guiada (`estudio_guia.py`), mas o módulo subjacente `mudar.py` — que é o comando documentado para agentes e uso direto pela skill `/mudar-powerbi` — ficou sem elas:
  1. **Autoaprovação aceita:** `mudar.aplicar(saida, "agente")` (ou `"claude"`, `"copilot"`, `"codex"`) é aceito sem erro e altera os arquivos do `.pbip`, enquanto `homologar.py`, `melhorias.py` e `estudio_guia.py` bloqueiam nomes em `NAO_ASSINA`.
  2. **Aplicação com regressão reprovada:** `mudar.aplicar(saida, "Maria")` altera o projeto mesmo quando `REGRESSAO.md` na mesma pasta de proposta diz explicitamente `**Parecer: reprovada.**` (ou quando a regressão nunca foi rodada).
  3. **`.PBIP` maiúsculo recusado no CLI:** `mudar.carregar` (L114) e `mudar.propor` (L1060) testam `suffix == ".pbip"` em vez de `.lower()`, recusando `POS_VENDA.PBIP` com `não achei a pasta do projeto` (o bug foi corrigido em `estudio_guia.py` em `b105151`, mas ficou em `mudar.py`).
  4. *(Só lido no código, sem reprodução de trava do Windows)* **Escrita não atômica em `_trocar` (L1105–1117):** grava arquivos um a um direto no destino sem rollback. No Windows, se o Power BI Desktop mantiver lock no 2º arquivo de uma mudança multiarquivo, o 1º já foi sobrescrito e `desfazer` recusa restaurar porque `carregar(alvo) != depois`.
- **Como provar:** bloco **Contraprova A2** em [VERIFICACAO.md](VERIFICACAO.md) reproduz os itens 1, 2 e 3 diretamente em `3b57c19`.
- **O que fazer:** mover a validação de `NAO_ASSINA` e a leitura/exigência de `REGRESSAO.md` (permitindo só `aprovada`, ou `parcial`/`nao_avaliada` com flag explícita de ciência como na tela guiada) para dentro de `mudar.aplicar()`; normalizar `suffix.lower() == ".pbip"` em `carregar` e `propor`; em `_trocar`, capturar falha parcial e restaurar os arquivos já tocados a partir de `antes/`.

### A3 · Detecção de dado pessoal (PII) fragmentada em 4 listas deixa vazar `cliente_nome` e `cep`

- **Prioridade:** 1 (vazamento de dado pessoal em HTML gerado e falha silenciosa da regra H06).
- **Onde:** `governanca/padroes_pii.py:17`, `paineis_html/estudio_fontes.py:42-60`, `powerbi_migracao/migrar.py:71,339` e `paineis_html/painel_html.py:65,182,244`.
- **O que acontece:** o repositório declara `governanca/padroes_pii.py` como *"fonte única da regra de nome de coluna que indica dado pessoal"*, e `estudio_fontes.py` ainda criou uma segunda heurística por tokens (observando na linha 41 que `P.PESSOAL` não pega `cliente_nome`, mas ainda deixando passar `corretor_nome`, `logradouro` e `nome_completo`). Enquanto isso, `migrar.py` e `painel_html.py` mantêm regexes próprias ainda mais estreitas. Resultado reproduzido: colunas comuns em bases brasileiras como `cliente_nome`, `corretor_nome`, `titular_nome`, `cep`, `logradouro` e `nome_completo` passam sem barreira tanto em `migrar.consultar()` (gravando `"Joao da Silva"` e `"01310-100"` dentro de `html/relatorio.html`) quanto na regra **H06** de `painel_html.checar()` (retornando `[]`, zero erros).
- **Como provar:** bloco **Contraprova A3** em [VERIFICACAO.md](VERIFICACAO.md).
- **O que fazer:** unificar a detecção em `governanca/padroes_pii.py` (com lista explícita de exceções conhecidas como `produto_nome`, `cpf_invalido`, `email_ausente` já tratadas ali) e fazer `migrar.py`, `painel_html.py` e `estudio_fontes.py` importarem a mesma função, com teste de paridade e mutante no CI impedindo que as listas voltem a divergir.

### A4 · Robustez de saída e peso de manutenção (Prioridade 3)

- **Aviso de RLS ausente no próprio `html/relatorio.html` (`powerbi_migracao/migrar.py:244-274`):** quando o modelo original tem RLS (`modelo.papeis`), o aviso vai para `FIDELIDADE.md` e `MODELO.md`, mas quem recebe apenas o arquivo autocontido `html/relatorio.html` por e-mail/Teams não vê faixa de aviso dizendo que a segurança por linha do Power BI não foi migrada.
- **Escopo real do `converter.conferir()` (`powerbi_migracao/converter.py:231-241`):** a conferência de round-trip compara `ler_tmsl(doc)` com `ler_tmdl(arquivos)`, ou seja, valida apenas o subconjunto que o próprio `leitor` extrai (tabelas, colunas, medidas, relações, papéis, partições), sem conferir `summarizeBy`, `formatStringDefinition`, `calculationGroup` ou `annotations`. Vale explicitar esse escopo em `CONVERSAO.md` para evitar falsa sensação de equivalência 100% binária antes do teste no Power BI Desktop.
- **Volume de documentação (`268` arquivos `.md`, `docs/CHANGELOG.md` com `9.310` linhas):** o custo cognitivo e de manutenção por mudança cresce rápido; arquivar o histórico antigo do CHANGELOG por ciclo/versão mantém o arquivo ativo curto sem perder rastreabilidade.

---

## Como chegar a uma versão madura (`v2.0.0`)

| Nível | O que fazer | Por que destrava a `v2.0.0` |
|---|---|---|
| **1. Bloqueadores técnicos** (antes de cortar `v2.0.0`) | Corrigir **A1** (colisão no lote), **A2** (travas no `mudar.py` CLI + rollback em `_trocar`) e **A3** (fonte única de PII em todos os geradores), com testes e mutantes correspondentes. | Elimina as 3 falhas silenciosas de perda de saída, bypass de governança via CLI e vazamento de PII. |
| **2. Prova de campo obrigatória** (maior lacuna real do projeto) | Executar 1 vez, de ponta a ponta, `specs/harness/ROTEIRO_TRABALHO.md` em **Windows corporativo real** com: (a) Power BI Desktop abrindo um `.pbip` convertido (`converter.py`) e um `.pbip` editado (`mudar.py`), (b) 1 relatório real no Databricks (incl. `Execute Queries` DAX real e comparação visual de foto real), (c) 1 usuário não técnico percorrendo a tela guiada sem ajuda. | Hoje quase toda a suíte de migração/edição de Power BI (`migrar`, `converter`, `mudar`, `homologar`, `recortes`) está provada só em dados fictícios e respostas simuladas, como o próprio `docs/09_TESTADO_E_PENDENTE.md` registra. Sem essa 1 rodada real, a `v2.0.0` continua "provada em laboratório". |
| **3. Maturidade arquitetural** (reduzir deriva futura) | Centralizar 3 invariantes num pacote compartilhado (`governanca/`): (1) detector de PII, (2) validador de aprovador humano (`NAO_ASSINA`) + contrato de regressão, (3) escrita atômica de pastas. Adicionar banner de RLS no `html/relatorio.html` e política de rotação/arquivo do `docs/CHANGELOG.md`. | Nos últimos ciclos, a maior fonte de bugs residuais foi regra existir numa camada (ex.: tela guiada ou `padroes_pii.py`) e não na outra (CLI ou `migrar.py`). Centralizar corta essa classe de defeito pela raiz. |
| **4. Pode ficar após `v2.0.0`** | Integração ativa com Teams/Azure Bot, publicação direta no Power BI Service e suporte a recursos raros de TMSL (`calculationGroup` complexo, traduções, KPIs legados). | Não bloqueiam o uso diário seguro nem a promessa central do projeto. |

## O que está bom e não deve mudar

- **Cultura de prova por mutantes e registro honesto de lacunas:** `docs/09_TESTADO_E_PENDENTE.md` e `governanca/mutantes.py` mantêm transparência rara sobre o que está provado vs. simulado.
- **Portões offline rápidos e determinísticos:** `mudar.py` (108/108), `painel_html.py` (79/79), `apresentacao.py` (50/50), `testes_revisao.py` (48/48), `guarda.py` (111/111) e o novo workflow de Windows dão rede de segurança excelente.
- **Separação entre dado calculado e texto de modelo:** nenhum número vem de LLM sem passar pelo SQL/warehouse e pelo conferidor.

## Opinião

A engenharia de testes offline do repositório já está em nível muito alto — superior ao de muitos projetos em produção. O principal risco agora não é "falta de funcionalidade", e sim **continuar adicionando novas features antes da primeira validação real no ambiente de trabalho** (Windows + Power BI Desktop + Databricks + usuário real). Fechar A1, A2 e A3 leva pouco esforço, e fazer uma única rodada completa no ambiente real vai trazer mais maturidade para a `v2.0.0` do que qualquer novo módulo de código.
