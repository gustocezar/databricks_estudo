# Rascunho · abrir o PBIP no Windows e rodar o powerbi-analyzer de novo (C07 e D02)

> 30/11/2026. O C07 é seu, porque o Power BI Desktop só existe para Windows. O D02 espera o C07: o `pba databricks` só
> avalia o preparo de dados depois que o Power BI consultar o warehouse. Os passos vêm do
> [README do Power BI](../../paineis_financeiros/powerbi/README.md) e da
> [auditoria](../../paineis_financeiros/powerbi/auditoria/README.md).

## C07 · lista para a sessão no Windows (ou no Fabric)

| # | Passo | Conferir |
|---|---|---|
| 1 | Power BI Desktop de 2025 ou mais novo; se for antigo, ligar o formato PBIR em *Opções > Recursos em versão prévia* | o Desktop abre a pasta do projeto |
| 2 | Abrir `paineis_financeiros/powerbi/projeto/pos_venda_negocio.pbip` | sem erro de TMDL nem de DAX |
| 3 | *Atualizar*; a credencial do conector Databricks é sua (token pessoal ou OAuth), digitada por você | a carga termina em 1 a 2 minutos |
| 4 | Comparar os cartões, sem filtro, com `VALORES_DE_REFERENCIA.md` | valores idênticos |
| 5 | Repetir 2 a 4 com o PBIP da diretoria | idem |
| 6 | Anotar a hora da atualização | é o marco para o D02 |

- **Sem Windows:** o caminho é o Fabric ligado ao Git (importa a pasta `projeto/`), tudo pelo navegador. Precisa de
  capacidade Fabric ou de avaliação.
- **Cota:** a atualização consulta o warehouse e gasta cota do dia. Faça fora da janela das 05:00 às 07:00.

## D02 · o que rodar depois da primeira atualização

```bash
cd paineis_financeiros/powerbi
python3 gerar_powerbi.py bim
.venv-pba/bin/pba pbix auditoria/modelo_bim --out auditoria/pba_powerbi.md
.venv-pba/bin/python auditoria/pba_oauth.py databricks --profile dbx-workshop --warehouse-id 5f010b8396e591fb \
  --out auditoria/pba_databricks.md
```

O que muda em relação a 22/11:

- **DP-001 a DP-010 (preparo de dados):** passam a ser avaliadas de fato, porque o histórico terá consultas com
  `client_application` Power BI. Triar achado por achado (L41, L71).
- **DP-004 (`RELY`):** o `pba` continua sem ver o `RELY`, porque lê colunas que o `information_schema` não tem. O
  `RELY` está aplicado e provado em `governanca/aplicar_rely.py`.
- **SS-005, 006, 009 e 010:** continuam como limite do Free Edition.

Depois da triagem, atualize a tabela "Resultado" e a "Triagem" da auditoria, e registre no CHANGELOG.

**Gatilho que o loop pode vigiar:** a primeira linha de `system.query.history` com `client_application` do Power BI.
Quando ela aparecer, o D02 passa de `aguardando_gatilho` para `aberto`.
