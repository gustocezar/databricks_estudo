# Deriva do deploy (N79)

Gerado por `python3 governanca/deriva_deploy.py verificar --gravar` (só leitura, pela API). Compara o commit do último deploy de cada bundle com o Git e, para cada arquivo mudado, a cópia do workspace com o Git.

| Bundle (pasta) | Commit do deploy | Situação | Arquivos com deriva |
|---|---|---|---|
| `carga_diaria` | `631618e` | em dia (deploy feito antes do commit) | - |
| `conformidade` | `9eabd31` | em dia no que roda (docs ou gerador mudaram) | `conferencia.json`, `conformidade.sql`, `conformidade_n0.sql`, `gerar_conformidade.py` |
| `dominios/piloto_credito` | `d8e0a64` | deriva | `gerar_medalhao.py`, `modelo.py`, `src/regras/catalogo_regras.sql` |
| `dominios/piloto_sinistros` | `66636de` | deriva | `gerar_qualidade.py`, `src/regras/catalogo_regras.sql` |
| `dqx_codigo` | `a7191d5` | em dia no que roda (docs ou gerador mudaram) | `README.md` |
| `dqx_studio/painel` | `d1f925d` | em dia no que roda (docs ou gerador mudaram) | `README.md`, `descricoes_painel.py` |
| `medalhao` | `5519b76` | em dia | - |
| `paineis_financeiros` | `a5a89ff` | em dia no que roda (docs ou gerador mudaram) | `README.md`, `powerbi/README.md`, `powerbi/VALORES_DE_REFERENCIA.md`, `powerbi/gerar_powerbi.py`, `powerbi/projeto/pos_venda_diretoria.Report/definition/pages/p03_recuperao/page.json`, `powerbi/projeto/pos_venda_diretoria.Report/definition/pages/p03_recuperao/visuals/v09_linechart/visual.json`, `powerbi/projeto/pos_venda_negocio.Report/definition/pages/p02_recuperao/page.json`, `powerbi/projeto/pos_venda_negocio.Report/definition/pages/p02_recuperao/visuals/v10_linechart/visual.json` |
| `sustentacao` | `52c9625` | em dia no que roda (docs ou gerador mudaram) | `README.md`, `conferencia.json`, `gerar_sustentacao.py` |
| `tuning` | `5237d58` | em dia | - |
